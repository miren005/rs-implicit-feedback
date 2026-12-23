"""D3: timestamp audit (contracts/D3-timestamp-audit.md).

Run:  python scripts/d3_timestamps.py [--max-rows N]
Pass 1 streams the full de-duplicated interactions file once. Invalid records (DD-01) are dropped; every
measure is reported for all valid records and for the users kept by DD-03, and by year of date_added.
Record-level measures (1, 3, 4, 6, 7) are counted during the pass. The per-user measures (2, 5) use per-user
arrays and a packed (user, date_added) key per record, saved to <artefacts_root>/D3/<run-id>/ so pass 2 can be
re-run. Writes results/D3/<run-id>/. Numbers only, no interpretation.
"""

import argparse
import gzip
import json
import sys
import time
from datetime import datetime, timezone
from itertools import islice
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import yaml  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
from d0_profile import Report, git_commit, sha256  # noqa: E402
from d1_users import DATE_COLS, FLOWS, bound_seconds, epoch_seconds, log  # noqa: E402

PATHS = yaml.safe_load((REPO / "configs" / "paths.yaml").read_text(encoding="utf-8"))
CFG = yaml.safe_load((REPO / "configs" / "D3.yaml").read_text(encoding="utf-8"))
RAW = Path(PATHS["data_root"]) / "raw"
PROCESSED = Path(PATHS["data_root"]) / "processed"
ARTEFACTS = Path(PATHS["artefacts_root"]) / "D3"
Y0, Y1 = (int(d[:4]) for d in CFG["valid_date_range"])
NY = Y1 - Y0 + 1
NF = len(FLOWS)
POP = ["all valid", "DD-03 kept"]
CELLS = 2 * NY * NF                       # (population flag, year, flow)
USER_CAP = 1_048_576                      # 2**20, packed into the burst key; D1: 876,145 users
KEY_CAP = 230_000_000                     # D1: 227,255,801 valid records
EPOCH0 = int(bound_seconds(CFG["valid_date_range"][0]))
PAIRS = [("read_at", "date_added"), ("started_at", "date_added"), ("read_at", "started_at"),
         ("date_updated", "date_added"), ("date_updated", "read_at")]
ORDER_COLS = ["both present", "A before B", "A equals B (same second)", "A after B", "same calendar day"]
GAPS = {"read_at - date_added": ("read_at", "date_added"), "started_at - date_added": ("started_at", "date_added"),
        "read_at - started_at": ("read_at", "started_at")}
DAY = 86400.0


def local_fields(strs: list[str]):
    """Written UTC offset (minutes) and written year of 'Wed May 09 09:33:44 -0700 2007'; offset 0, year -1 if absent."""
    n = len(strs)
    b = np.array([s if len(s) == 30 else "" for s in strs], dtype="S30").view(np.uint8).reshape(n, 30).astype(np.int64)
    d = b - 48
    ok = ((d[:, [21, 22, 23, 24, 26, 27, 28, 29]] >= 0) & (d[:, [21, 22, 23, 24, 26, 27, 28, 29]] <= 9)).all(axis=1)
    sign = np.where(b[:, 20] == ord("-"), -1, 1)
    off = sign * ((d[:, 21] * 10 + d[:, 22]) * 60 + d[:, 23] * 10 + d[:, 24])
    year = d[:, 26] * 1000 + d[:, 27] * 100 + d[:, 28] * 10 + d[:, 29]
    return np.where(ok, off, 0), np.where(ok, year, -1)


class Audit:
    def __init__(self, kept_ids: set, sample_ids: list):
        self.kept_ids, self.sample = kept_ids, set(sample_ids)
        self.uid, self.kept_flag = {}, np.zeros(USER_CAP, dtype=bool)
        self.cov = np.zeros((CELLS, 4), dtype=np.int64)                    # records, started_at, read_at, both
        self.order = np.zeros((CELLS, len(PAIRS), len(ORDER_COLS)), dtype=np.int64)
        self.offsets = {c: {} for c in DATE_COLS}                           # (pop, year, offset) -> count
        self.gaps = {g: [] for g in GAPS}                                   # (gap s, year, flow, kept) per chunk
        self.nread = np.zeros(USER_CAP, dtype=np.int64)
        self.nread_ra = np.zeros(USER_CAP, dtype=np.int64)
        self.nrated = np.zeros(USER_CAP, dtype=np.int64)
        self.nvalid = np.zeros(USER_CAP, dtype=np.int64)
        self.keys = np.empty(KEY_CAP, dtype=np.int64)
        self.nkeys = self.rows = self.invalid = 0
        self.timeline = []

    def user_index(self, ids: list[str]) -> np.ndarray:
        out = np.empty(len(ids), dtype=np.int64)
        for i, u in enumerate(ids):
            j = self.uid.get(u)
            if j is None:
                j = self.uid[u] = len(self.uid)
                assert j < USER_CAP, "raise USER_CAP"
                self.kept_flag[j] = u in self.kept_ids
            out[i] = j
        return out

    def add(self, recs: list[dict]):
        lo, hi = bound_seconds(CFG["valid_date_range"][0]), bound_seconds(CFG["valid_date_range"][1]) + DAY - 1
        n = len(recs)
        secs, off, year_w, bad = {}, {}, {}, np.zeros(n, dtype=bool)
        for c in DATE_COLS:
            strs = [str(r.get(c) or "") for r in recs]
            s, unparseable = epoch_seconds(strs)
            bad |= unparseable | (s < lo) | (s > hi)
            secs[c] = s
            off[c], year_w[c] = local_fields(strs)
        read = np.fromiter((bool(r.get("is_read")) for r in recs), dtype=bool, count=n)
        rated = np.fromiter((int(r.get("rating") or 0) > 0 for r in recs), dtype=bool, count=n)
        reviewed = np.fromiter((bool(str(r.get("review_text_incomplete") or "").strip()) for r in recs),
                               dtype=bool, count=n)
        invalid = (bad | (secs["read_at"] < secs["started_at"]) | (secs["date_updated"] < secs["date_added"])
                   | (rated & ~read))                                       # DD-01, as D1 Q4
        keep = ~invalid
        self.rows += n
        self.invalid += int(invalid.sum())

        u_all = self.user_index([r["user_id"] for r in recs])
        if self.sample:
            for i, r in enumerate(recs):
                if keep[i] and r["user_id"] in self.sample:
                    self.timeline.append({"user_id": r["user_id"], "book_id": r["book_id"],
                                          "flow": int(read[i]) * 4 + int(rated[i]) * 2 + int(reviewed[i]),
                                          **{c: secs[c][i] for c in DATE_COLS}})

        u = u_all[keep]
        s = {c: secs[c][keep] for c in DATE_COLS}
        o = {c: off[c][keep] for c in DATE_COLS}
        present = {c: ~np.isnan(s[c]) for c in DATE_COLS}
        rd, rt, rv = read[keep], rated[keep], reviewed[keep]
        flow = rd.astype(np.int64) * 4 + rt.astype(np.int64) * 2 + rv.astype(np.int64)
        yr = np.clip(year_w["date_added"][keep] - Y0, 0, NY - 1)
        kept = self.kept_flag[u]
        cell = (kept.astype(np.int64) * NY + yr) * NF + flow

        # 1. coverage
        both = present["started_at"] & present["read_at"]
        for k, w in enumerate([None, present["started_at"], present["read_at"], both]):
            self.cov[:, k] += np.bincount(cell, weights=w, minlength=CELLS).astype(np.int64)

        # 3 and 6. order between timestamps
        lday = {c: np.floor((s[c] + o[c] * 60) / DAY) for c in DATE_COLS}   # calendar day in the written offset
        for p, (a, b) in enumerate(PAIRS):
            for k, w in enumerate([present[a] & present[b], s[a] < s[b], s[a] == s[b], s[a] > s[b],
                                   lday[a] == lday[b]]):
                self.order[:, p, k] += np.bincount(cell, weights=w, minlength=CELLS).astype(np.int64)

        # 4. gaps (seconds, exact)
        for g, (a, b) in GAPS.items():
            m = present[a] & present[b]
            self.gaps[g].append((( s[a][m] - s[b][m]).astype(np.int32), yr[m].astype(np.int8),
                                 flow[m].astype(np.int8), kept[m]))

        # 7. written offsets
        for c in DATE_COLS:
            m = present[c]
            key = (kept[m].astype(np.int64) * NY + yr[m]) * 4000 + o[c][m] + 2000
            vals, cnt = np.unique(key, return_counts=True)
            d = self.offsets[c]
            for v, k in zip(vals.tolist(), cnt.tolist()):
                d[v] = d.get(v, 0) + k

        # 2. per-user read_at fill
        np.add.at(self.nvalid, u, 1)
        np.add.at(self.nread, u, rd.astype(np.int64))
        np.add.at(self.nread_ra, u, (rd & present["read_at"]).astype(np.int64))
        np.add.at(self.nrated, u, rt.astype(np.int64))

        # 5. packed burst key: user(20) | date_added since 2006 (29) | year (4) | has read_at (1) | read_at < date_added (1)
        da = s["date_added"].astype(np.int64) - EPOCH0
        lvl4 = present["read_at"] & (s["read_at"] < s["date_added"])
        key = (u << 35) | (da << 6) | (yr << 2) | (present["read_at"].astype(np.int64) << 1) | lvl4.astype(np.int64)
        k = len(key)
        assert self.nkeys + k <= KEY_CAP, "raise KEY_CAP"
        self.keys[self.nkeys:self.nkeys + k] = key
        self.nkeys += k


def stream(a: Audit, max_rows: int | None):
    t0, i = time.time(), 0
    with gzip.open(RAW / CFG["full_file"], "rt", encoding="utf-8") as fh:
        while lines := list(islice(fh, CFG["chunk_rows"])):
            a.add([json.loads(x) for x in lines])
            i += 1
            if i % 10 == 0:
                log(f"{a.rows:,} rows, {time.time() - t0:,.0f} s")
            if max_rows and a.rows >= max_rows:
                break
    log(f"pass 1 done: {a.rows:,} rows, {a.invalid:,} invalid dropped, {a.nkeys:,} valid, {len(a.uid):,} users")


# ---------------------------------------------------------------- tables

def cube(arr: np.ndarray) -> np.ndarray:
    return arr.reshape(2, NY, NF, *arr.shape[1:])


def by_pop(x: np.ndarray):
    """x has leading population axis (0 = not kept, 1 = kept): return [all valid, DD-03 kept]."""
    return [x.sum(axis=0), x[1]]


def coverage_tables(a: Audit):
    c = cube(a.cov)
    rows = []
    for p, x in zip(POP, by_pop(c.sum(axis=1))):            # sum over years -> (flow, 4)
        for f, name in FLOWS.items():
            r, st, ra, bo = x[f]
            rows.append([p, name, r, st, ra, bo, st / r if r else None, ra / r if r else None, bo / r if r else None])
    flow_t = pd.DataFrame(rows, columns=["population", "flow", "records", "started_at", "read_at", "both",
                                         "share started_at", "share read_at", "share both"])
    rows = []
    readf = [f for f in FLOWS if f >= 4]
    for p, x in zip(POP, by_pop(c)):                         # (year, flow, 4)
        for y in range(NY):
            r = x[y, readf].sum(axis=0)
            rows.append([p, Y0 + y, int(x[y, :, 0].sum()), int(r[0]), int(r[1]), int(r[2]),
                         r[1] / r[0] if r[0] else None, r[2] / r[0] if r[0] else None])
    year_t = pd.DataFrame(rows, columns=["population", "year", "valid records", "read records",
                                         "read with started_at", "read with read_at",
                                         "share started_at (read)", "share read_at (read)"])
    return flow_t, year_t


def order_tables(a: Audit):
    c = cube(a.order)                                        # (2, NY, NF, pairs, cols)
    rows = []
    for p, x in zip(POP, by_pop(c.sum(axis=1))):            # (flow, pairs, cols)
        for i, (A, B) in enumerate(PAIRS):
            for f, name in [(None, "all flows"), *FLOWS.items()]:
                v = x[:, i].sum(axis=0) if f is None else x[f, i]
                if v[0] == 0:
                    continue
                rows.append([p, f"{A} vs {B}", name, *v.tolist(), *(v[1:] / v[0]).round(4).tolist()])
    flow_t = pd.DataFrame(rows, columns=["population", "pair (A vs B)", "flow", *ORDER_COLS,
                                         "share before", "share same second", "share after", "share same day"])
    rows = []
    for p, x in zip(POP, by_pop(c.sum(axis=2))):            # (year, pairs, cols)
        for i, (A, B) in enumerate(PAIRS):
            for y in range(NY):
                v = x[y, i]
                if v[0]:
                    rows.append([p, f"{A} vs {B}", Y0 + y, int(v[0]), *(v[1:] / v[0]).round(4).tolist()])
    year_t = pd.DataFrame(rows, columns=["population", "pair (A vs B)", "year", "both present", "share before",
                                         "share same second", "share after", "share same day"])
    return flow_t, year_t


def gap_arrays(a: Audit):
    out = {}
    for g, parts in a.gaps.items():
        out[g] = tuple(np.concatenate([p[k] for p in parts]) if parts else np.array([]) for k in range(4))
        a.gaps[g] = None
    return out


def gap_tables(gaps: dict):
    qs = CFG["gap_quantiles"]
    rows, year_rows = [], []
    for g, (gap, yr, flow, kept) in gaps.items():
        for p, pm in zip(POP, [np.ones(len(gap), bool), kept]):
            parts = [("negative", gap < 0), ("zero", gap == 0), ("positive", gap > 0)] \
                if g == "read_at - date_added" else [("all", np.ones(len(gap), bool))]
            for flow_name, fm in [("all flows", np.ones(len(gap), bool)),
                                  *[(FLOWS[f], flow == f) for f in FLOWS if f >= 4]]:
                for part, m in parts:
                    x = gap[pm & fm & m] / DAY
                    if len(x) == 0:
                        continue
                    rows.append([g, p, flow_name, part, len(x), *np.quantile(x, qs).round(3).tolist(),
                                 round(float(x.mean()), 3)])
            for y in range(NY):
                m = pm & (yr == y)
                x = gap[m] / DAY
                if len(x) == 0:
                    continue
                row = [g, p, Y0 + y, len(x), round(float(np.median(x)), 3)]
                if g == "read_at - date_added":
                    neg, pos = x[x < 0], x[x > 0]
                    row += [round(len(neg) / len(x), 4), round(float(np.median(neg)), 3) if len(neg) else None,
                            round(float(np.median(pos)), 3) if len(pos) else None]
                else:
                    row += [None, None, None]
                year_rows.append(row)
    cols = ["gap", "population", "flow", "part", "records", *[f"q{q:g}" for q in qs], "mean"]
    return (pd.DataFrame(rows, columns=cols),
            pd.DataFrame(year_rows, columns=["gap", "population", "year", "records", "median (days)",
                                             "share negative", "median of negative", "median of positive"]))


def offset_tables(a: Audit):
    rows, year_rows = [], []
    for c, d in a.offsets.items():
        if not d:
            continue
        keys = np.array(list(d.keys()))
        cnt = np.array(list(d.values()))
        offm = keys % 4000 - 2000
        cell = keys // 4000
        kept, yr = cell // NY, cell % NY
        for p, pm in zip(POP, [np.ones(len(keys), bool), kept == 1]):
            s = pd.Series(cnt[pm]).groupby(offm[pm]).sum().sort_values(ascending=False)
            tot = s.sum()
            for o, k in s.head(10).items():
                rows.append([c, p, f"{'+' if o >= 0 else '-'}{abs(o) // 60:02d}{abs(o) % 60:02d}", int(k),
                             round(k / tot, 4)])
            rows.append([c, p, "all other offsets", int(s.iloc[10:].sum()), round(s.iloc[10:].sum() / tot, 4)])
            for y in range(NY):
                m = pm & (yr == y)
                t = cnt[m].sum()
                if t:
                    pac = cnt[m & np.isin(offm, [-420, -480])].sum()
                    year_rows.append([c, p, Y0 + y, int(t), round(pac / t, 4)])
    return (pd.DataFrame(rows, columns=["column", "population", "written offset", "records", "share"]),
            pd.DataFrame(year_rows, columns=["column", "population", "year", "records", "share -0700 or -0800"]))


def fill_tables(a: Audit):
    n = len(a.uid)
    nread, nra, nrated, kept = a.nread[:n], a.nread_ra[:n], a.nrated[:n], a.kept_flag[:n]
    has = nread > 0
    rate = np.where(has, nra / np.maximum(nread, 1), np.nan)
    band = np.full(n, -1)
    band[has & (rate == 0)] = 0
    band[has & (rate == 1)] = 5
    mid = has & (rate > 0) & (rate < 1)
    band[mid] = 1 + np.digitize(rate[mid], [0.25, 0.5, 0.75])
    labels = ["0%", "above 0 to below 25%", "25% to below 50%", "50% to below 75%", "75% to below 100%", "100%"]
    rows, dec_rows = [], []
    for p, pm in zip(POP, [np.ones(n, bool), kept]):
        tot_users, tot_read, tot_rated = int((pm & has).sum()), int(nread[pm].sum()), int(nrated[pm].sum())
        for b, lab in enumerate(labels):
            m = pm & (band == b)
            rows.append([p, lab, int(m.sum()), round(m.sum() / tot_users, 4) if tot_users else None,
                         int(nread[m].sum()), int(nra[m].sum()), int(nrated[m].sum()),
                         round(nrated[m].sum() / tot_rated, 4) if tot_rated else None])
        rows.append([p, "users with no read record", int((pm & ~has & (a.nvalid[:n] > 0)).sum()), None,
                     0, 0, int(nrated[pm & ~has].sum()), None])
        dec_rows.append([p, tot_users, *np.nanquantile(rate[pm & has], np.linspace(0.1, 0.9, 9)).round(4).tolist(),
                         round(float(np.nanmean(rate[pm & has])), 4)])
    t = pd.DataFrame(rows, columns=["population", "read_at fill-rate band", "users", "share of users with a read record",
                                    "read records", "read records with read_at", "rated records",
                                    "share of all rated records"])
    d = pd.DataFrame(dec_rows, columns=["population", "users with a read record",
                                        *[f"d{k}" for k in range(1, 10)], "mean"])
    return t, d, rate[has]


def burst_tables(a: Audit, art: Path):
    keys = a.keys[:a.nkeys]
    np.save(art / "burst_keys.npy", keys)
    log(f"saved {a.nkeys:,} packed keys -> {art / 'burst_keys.npy'}")
    keys.sort()
    grp = keys >> 6
    starts = np.concatenate([[0], np.flatnonzero(np.diff(grp)) + 1])
    sizes = np.diff(np.concatenate([starts, [len(keys)]])).astype(np.int64)
    g_user = (grp[starts] >> 29).astype(np.int64)
    g_year = ((keys[starts] >> 2) & 15).astype(np.int64)
    g_kept = a.kept_flag[g_user]
    edges = CFG["burst"]["size_bands"]
    labels = [f"{lo}" if hi == lo + 1 else (f"{lo}-{hi - 1}" if hi else f"{lo}+")
              for lo, hi in zip(edges, [*edges[1:], None])]
    g_band = np.digitize(sizes, edges[1:])
    r_band = np.repeat(g_band.astype(np.int8), sizes)
    r_kept = np.repeat(g_kept, sizes)
    lvl4 = (keys & 1).astype(bool)
    ra_late = ((keys >> 1) & 1).astype(bool) & ~lvl4
    del grp
    nb = len(labels)
    rows, user_rows, year_rows, lvl_rows = [], [], [], []
    for p, gm, rm in zip(POP, [np.ones(len(sizes), bool), g_kept], [np.ones(len(keys), bool), r_kept]):
        recs = np.bincount(g_band[gm], weights=sizes[gm], minlength=nb)
        grps = np.bincount(g_band[gm], minlength=nb)
        tot = recs.sum()
        for b, lab in enumerate(labels):
            rows.append([p, lab, int(grps[b]), int(recs[b]), round(recs[b] / tot, 4) if tot else None])
        users_any = np.unique(g_user[gm])
        users_burst = np.unique(g_user[gm & (sizes >= 2)])
        user_rows.append([p, len(users_any), len(users_burst), round(len(users_burst) / max(len(users_any), 1), 4)])
        for y in range(NY):
            m = gm & (g_year == y)
            ry = sizes[m].sum()
            bm = m & (sizes >= 2)
            if ry:
                year_rows.append([p, Y0 + y, int(ry), int(bm.sum()), int(sizes[bm].sum()), round(sizes[bm].sum() / ry, 4)])
        for name, rmask in [("read_at before date_added (E3 level 4)", lvl4),
                            ("read_at on or after date_added", ra_late)]:
            x = np.bincount(r_band[rm & rmask], minlength=nb)
            t = x.sum()
            lvl_rows.append([p, name, int(t), *[round(v / t, 4) if t else None for v in x],
                             round(x[1:].sum() / t, 4) if t else None])
    del r_band, r_kept
    return (pd.DataFrame(rows, columns=["population", "group size (records sharing user and date_added second)",
                                        "groups", "records", "share of records"]),
            pd.DataFrame(user_rows, columns=["population", "users with a valid record", "users with at least one burst",
                                             "share"]),
            pd.DataFrame(year_rows, columns=["population", "year", "records", "bursts (size 2+)", "records in bursts",
                                             "share of records in bursts"]),
            pd.DataFrame(lvl_rows, columns=["population", "records", "count",
                                            *[f"share in group size {lab}" for lab in labels], "share in a burst (2+)"]))


# ---------------------------------------------------------------- figures

def figures(out: Path, gaps: dict, fill_rate: np.ndarray, timeline: list, sample_ids: list):
    gap, *_ = gaps["read_at - date_added"]
    bins = np.logspace(np.log10(1 / DAY), np.log10(13 * 365), 120)
    fig, ax = plt.subplots(figsize=(8, 4))
    for name, x in [("read_at after date_added", gap[gap > 0] / DAY), ("read_at before date_added", -gap[gap < 0] / DAY)]:
        ax.hist(x, bins=bins, histtype="step", lw=1.5, label=f"{name} ({len(x):,})")
    ax.set_xscale("log")
    ax.set_xlabel("|read_at - date_added| (days, log scale)")
    ax.set_ylabel("records")
    ax.set_title("Gap between shelving and finishing, valid records with both dates")
    ax.legend(frameon=False)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(out / "fig1_gap_read_at_vs_date_added.png", dpi=200)
    fig.savefig(out / "fig1_gap_read_at_vs_date_added.pdf")
    plt.close(fig)

    dur = gaps["read_at - started_at"][0] / DAY
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.hist(dur[dur > 0], bins=bins, histtype="step", lw=1.5, label=f"above 0 ({(dur > 0).sum():,})")
    ax.set_xscale("log")
    ax.set_xlabel("read_at - started_at (days, log scale)")
    ax.set_ylabel("records")
    ax.set_title(f"Reading duration, valid records with both dates ({(dur == 0).sum():,} at exactly 0 not shown)")
    ax.legend(frameon=False)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(out / "fig2_reading_duration.png", dpi=200)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 4))
    ax.hist(fill_rate, bins=np.linspace(0, 1, 41), color="#4C72B0")
    ax.set_xlabel("share of the user's read records that have read_at")
    ax.set_ylabel("users")
    ax.set_title("read_at fill rate per user (users with at least one valid read record)")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(out / "fig3_read_at_fill_rate.png", dpi=200)
    plt.close(fig)

    if not timeline:
        return pd.DataFrame()
    t = pd.DataFrame(timeline)
    label = {u: f"user {i + 1}" for i, u in enumerate(sample_ids)}
    t["user"] = t["user_id"].map(label)
    t["flow"] = t["flow"].map(FLOWS)
    marks = {"date_added": ("o", "#4C72B0"), "date_updated": ("x", "#DD8452"),
             "started_at": (">", "#55A868"), "read_at": ("s", "#C44E52")}
    fig, axes = plt.subplots(4, 2, figsize=(12, 13))
    for ax, u in zip(axes.flat, sample_ids):
        d = t[t["user_id"] == u].sort_values("date_added").reset_index(drop=True)
        for c, (mk, col) in marks.items():
            x = pd.to_datetime(d[c], unit="s", utc=True)
            ax.scatter(x, d.index, marker=mk, s=14, color=col, label=c, alpha=0.8)
        for i, r in d.iterrows():
            xs = [r[c] for c in DATE_COLS if not np.isnan(r[c])]
            ax.plot(pd.to_datetime([min(xs), max(xs)], unit="s", utc=True), [i, i], color="grey", lw=0.5, alpha=0.5)
        ax.set_title(f"{label[u]}: {len(d)} valid records", fontsize=10)
        ax.set_ylabel("record (ordered by date_added)")
        ax.grid(alpha=0.3)
    axes.flat[0].legend(frameon=False, fontsize=8)
    fig.suptitle("Example user timelines: the four timestamps of each record (UTC)")
    fig.tight_layout()
    fig.savefig(out / "fig4_example_timelines.png", dpi=200)
    fig.savefig(out / "fig4_example_timelines.pdf")
    plt.close(fig)
    for c in DATE_COLS:
        t[c] = pd.to_datetime(t[c], unit="s", utc=True).dt.strftime("%Y-%m-%d %H:%M:%S")
    return t[["user", "book_id", "flow", *DATE_COLS]].sort_values(["user", "date_added"])


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-rows", type=int, default=None, help="smoke test: stop after this many rows")
    args = ap.parse_args()
    started = datetime.now(timezone.utc)
    run_id = started.strftime("%Y%m%d-%H%M%S") + ("-smoke" if args.max_rows else "")
    out = REPO / "results" / "D3" / run_id
    art = ARTEFACTS / run_id
    out.mkdir(parents=True)
    art.mkdir(parents=True)

    users = pd.read_csv(PROCESSED / CFG["dd03"]["users_table"], compression="gzip", index_col=0,
                        usecols=["Unnamed: 0", "rated", "reviewed", "valid"])
    kept_ids = set(users.index[(users["rated"] > 0) | (users["reviewed"] > 0)].astype(str))
    pool = np.sort(users.index[users["valid"] > 0].astype(str).to_numpy())
    rng = np.random.default_rng(CFG["timelines"]["seed"])
    sample_ids = rng.choice(pool, CFG["timelines"]["n_users"], replace=False).tolist()
    log(f"DD-03 kept users: {len(kept_ids):,}; timeline sample drawn from {len(pool):,} users")
    del users, pool

    a = Audit(kept_ids, sample_ids)
    stream(a, args.max_rows)

    rep = Report(out)
    flow_t, year_t = coverage_tables(a)
    rep.add(1, "Timestamp coverage by flow (valid records)", flow_t, "coverage_by_flow",
            "Valid = passes DD-01. DD-03 kept = users with at least one rating or review (D1 table). "
            "Shelved-only records are included for completeness.")
    rep.add(2, "Timestamp coverage of read records by year of date_added", year_t, "coverage_by_year")

    fill_t, dec_t, fill_rate = fill_tables(a)
    rep.add(3, "read_at fill rate per user: bands", fill_t, "fill_rate_bands",
            "Fill rate = the user's valid read records with read_at / the user's valid read records. "
            "Rated records: all of the user's valid rated records (every valid rated record is read, DD-01).")
    rep.add(4, "read_at fill rate per user: deciles", dec_t, "fill_rate_deciles")

    ord_f, ord_y = order_tables(a)
    rep.add(5, "Order between timestamps, by flow", ord_f, "order_by_flow",
            "Before / same second / after compare UTC seconds. Same calendar day compares each field's date in its "
            "own written offset (Q5) and overlaps the other columns. Shares are of 'both present'. "
            "date_updated vs date_added, same second = one-action records (measure 6).")
    rep.add(6, "Order between timestamps, by year of date_added", ord_y, "order_by_year")

    gaps = gap_arrays(a)
    gap_t, gap_y = gap_tables(gaps)
    rep.add(7, "Gap distributions (days)", gap_t, "gaps",
            "Gap = A - B in days (UTC seconds / 86400). read_at - date_added is split by sign; negative = read_at "
            "before date_added. Read flows only carry read_at.")
    rep.add(8, "Gaps by year of date_added", gap_y, "gaps_by_year")

    off_t, off_y = offset_tables(a)
    rep.add(9, "Written UTC offsets per date column (top 10)", off_t, "offsets")
    rep.add(10, "Share of -0700 or -0800 offsets by year", off_y, "offsets_by_year")

    b_size, b_users, b_year, b_lvl = burst_tables(a, art)
    rep.add(11, "Same-second groups: records sharing user and date_added to the second", b_size, "bursts_by_size",
            "A burst is a group of size 2 or more (Q2). Group size 1 = no other record from the user in that second.")
    rep.add(12, "Users with at least one burst", b_users, "bursts_users")
    rep.add(13, "Bursts by year of date_added", b_year, "bursts_by_year")
    rep.add(14, "Read-before-shelving records inside bursts", b_lvl, "bursts_read_before_shelving",
            "Compares records with read_at before date_added (E3 level 4) with records with read_at on or after it.")

    tl = figures(out, gaps, fill_rate, a.timeline, sample_ids)
    if len(tl):
        rep.add(15, "Example timelines: records plotted in fig4", tl.head(60), "timelines",
                f"{len(tl):,} records for {len(sample_ids)} random users (seed {CFG['timelines']['seed']}); the CSV "
                "has every record, this table the first 60. Times in UTC.")

    np.savez_compressed(art / "per_user.npz", nread=a.nread[:len(a.uid)], nread_ra=a.nread_ra[:len(a.uid)],
                        nrated=a.nrated[:len(a.uid)], nvalid=a.nvalid[:len(a.uid)], kept=a.kept_flag[:len(a.uid)])
    scripts = ["scripts/d3_timestamps.py", "scripts/d1_users.py", "scripts/d0_profile.py", "configs/D3.yaml"]
    meta = {"contract": "D3", "run_id": run_id, "commit": git_commit(), "started": started.isoformat(timespec="seconds"),
            "seconds": round((datetime.now(timezone.utc) - started).total_seconds(), 1), "config": CFG,
            "input": {"file": CFG["full_file"], "sha256": sha256(RAW / CFG["full_file"]), "rows": a.rows,
                      "invalid_dropped": a.invalid, "valid": a.nkeys},
            "dd03_users_table": {"file": CFG["dd03"]["users_table"],
                                 "sha256": sha256(PROCESSED / CFG["dd03"]["users_table"])},
            "timeline_users": {f"user {i + 1}": u for i, u in enumerate(sample_ids)},
            "artefacts": str(art), "code_sha256": {s: sha256(REPO / s) for s in scripts},
            "python": sys.version.split()[0], "pandas": pd.__version__, "numpy": np.__version__}
    (out / "run.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    rep.write(f"# D3 timestamp audit\n\nRun `{run_id}`, commit `{meta['commit']}`, config `configs/D3.yaml`, "
              f"{meta['seconds']:,} s. {a.rows:,} records read, {a.invalid:,} invalid dropped (DD-01), {a.nkeys:,} "
              f"valid. Input SHA-256 `{meta['input']['sha256']}`; code hashes in `run.json`. Intermediate files in "
              f"`{art}` (not in git). Descriptive only: no interpretation.")
    log(f"done -> {out}")


if __name__ == "__main__":
    main()
