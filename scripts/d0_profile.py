"""D0: descriptive profile of the Goodreads poetry subset (contracts/D0-data-profile.md).

Run:  python scripts/d0_profile.py
Reads configs/paths.yaml and configs/D0.yaml. Writes results/D0/<run-id>/: one CSV per measure,
figures, summary.md and run.json. Numbers only, no interpretation.
"""

import gzip
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
import yaml

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
PATHS = yaml.safe_load((REPO / "configs" / "paths.yaml").read_text(encoding="utf-8"))
CFG = yaml.safe_load((REPO / "configs" / "D0.yaml").read_text(encoding="utf-8"))
RAW = Path(PATHS["data_root"]) / "raw"
DATE_COLS = ["date_added", "date_updated", "started_at", "read_at"]
DATE_FMT = "%a %b %d %H:%M:%S %z %Y"   # e.g. "Sun Jul 30 07:44:10 -0700 2017"


# ---------------------------------------------------------------- helpers

def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest().upper()


def git_commit() -> str | None:
    try:
        return subprocess.run(["git", "-C", str(REPO), "rev-parse", "--short", "HEAD"],
                              capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def md_table(df: pd.DataFrame) -> str:
    """Markdown table without extra dependencies."""
    def fmt(v):
        if isinstance(v, float):
            return f"{v:,.4f}" if abs(v) < 1 and v != 0 else f"{v:,.1f}"
        if isinstance(v, (int, np.integer)):
            return f"{v:,}"
        return str(v)
    cols = [str(c) for c in df.columns]
    rows = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    rows += ["| " + " | ".join(fmt(v) for v in r) + " |" for r in df.itertuples(index=False)]
    return "\n".join(rows)


class Report:
    def __init__(self, out: Path):
        self.out, self.parts = out, []

    def add(self, n: int, title: str, df: pd.DataFrame, name: str, note: str = ""):
        df.to_csv(self.out / f"{n:02d}_{name}.csv", index=False)
        self.parts.append(f"## {n}. {title}\n\n{note + chr(10) + chr(10) if note else ''}{md_table(df)}\n")

    def text(self, s: str):
        self.parts.append(s + "\n")

    def write(self, header: str):
        (self.out / "summary.md").write_text(header + "\n\n" + "\n".join(self.parts), encoding="utf-8")


# ---------------------------------------------------------------- load

def load():
    for key, spec in CFG["files"].items():
        got = sha256(RAW / spec["name"])
        if got != spec["sha256"].upper():
            raise SystemExit(f"Checksum mismatch for {spec['name']}: {got}")

    inter = pd.read_json(RAW / CFG["files"]["interactions"]["name"], lines=True, dtype=False)
    for c in ["user_id", "book_id", "review_id", "review_text_incomplete"]:
        inter[c] = inter[c].fillna("").astype(str)

    reviewed_ids = set()
    with gzip.open(RAW / CFG["files"]["reviews"]["name"], "rt", encoding="utf-8") as f:
        n_review_rows = 0
        for line in f:
            r = json.loads(line)
            n_review_rows += 1
            if str(r.get("review_text") or "").strip():
                reviewed_ids.add(r["review_id"])

    with gzip.open(RAW / CFG["files"]["books"]["name"], "rt", encoding="utf-8") as f:
        n_books_meta = sum(1 for _ in f)

    # Parse dates; keep raw emptiness and parse failures apart for measure 3.
    lo, hi = (pd.Timestamp(d, tz="UTC") for d in CFG["valid_date_range"])
    status = {}
    for c in DATE_COLS:
        raw = inter[c].fillna("").astype(str)
        parsed = pd.to_datetime(raw.where(raw != ""), format=DATE_FMT, utc=True, errors="coerce")
        empty = raw == ""
        unparseable = ~empty & parsed.isna()
        out_of_range = parsed.notna() & ((parsed < lo) | (parsed > hi))
        status[c] = {"empty": empty, "unparseable": unparseable, "out_of_range": out_of_range}
        inter[c] = parsed.where(~out_of_range)   # invalid dates treated as missing from here on

    inter["read"] = inter["is_read"].astype(bool)
    inter["rated"] = inter["rating"].fillna(0).astype(int) > 0
    inter["reviewed"] = inter["review_id"].isin(reviewed_ids)
    return inter, status, n_review_rows, len(reviewed_ids), n_books_meta


# ---------------------------------------------------------------- measures

def m1_counts(inter, n_review_rows, n_reviewed, n_books_meta, rep, out):
    counts = pd.DataFrame([
        ("users", inter["user_id"].nunique()),
        ("books (in interactions)", inter["book_id"].nunique()),
        ("books (metadata file)", n_books_meta),
        ("interactions (user-book rows)", len(inter)),
        ("review records (reviews file)", n_review_rows),
        ("review records with non-empty text", n_reviewed),
    ], columns=["quantity", "count"])
    rep.add(1, "Counts", counts, "counts")

    per_user = inter.groupby("user_id").size()
    per_book = inter.groupby("book_id").size()
    qs = [0, .25, .5, .75, .9, .99, 1]
    dist = pd.DataFrame({
        "statistic": ["min", "p25", "median", "p75", "p90", "p99", "max", "mean"],
        "interactions per user": [*per_user.quantile(qs).tolist(), per_user.mean()],
        "interactions per book": [*per_book.quantile(qs).tolist(), per_book.mean()],
    })
    rep.add(1, "Interactions per user and per book", dist, "per_user_per_book")

    fig, ax = plt.subplots(1, 2, figsize=(10, 4))
    for a, s, label in [(ax[0], per_user, "user"), (ax[1], per_book, "book")]:
        vc = s.value_counts().sort_index()
        a.loglog(vc.index, vc.values, ".", ms=3)
        a.set_xlabel(f"interactions per {label}")
        a.set_ylabel(f"number of {label}s")
    fig.tight_layout()
    fig.savefig(out / "fig1_per_user_per_book.png", dpi=150)
    plt.close(fig)


def m2_kcore(inter, rep):
    rows = []
    base = inter[["user_id", "book_id"]]
    for k in CFG["kcore_thresholds"]:
        df, rounds = base, 0
        while True:
            rounds += 1
            u = df.groupby("user_id")["book_id"].transform("size")
            b = df.groupby("book_id")["user_id"].transform("size")
            keep = (u >= k) & (b >= k)
            if keep.all():
                break
            df = df[keep]
        rows.append((k, df["user_id"].nunique(), df["book_id"].nunique(), len(df),
                     len(df) / len(base), rounds))
    rep.add(2, "Minimum-interactions filter (k-core, users and books alike)",
            pd.DataFrame(rows, columns=["k", "users", "books", "interactions", "share of interactions kept", "rounds"]),
            "kcore", "Iterative: users and books with fewer than k interactions are removed until none remain. All shelf rows count as interactions.")


def m3_timestamps(inter, status, rep):
    n = len(inter)
    rows = []
    for c in DATE_COLS:
        s = status[c]
        rows.append((c, int(s["empty"].sum()), int(s["unparseable"].sum()), int(s["out_of_range"].sum()),
                     int(inter[c].notna().sum()), inter[c].notna().sum() / n))
    rep.add(3, "Timestamps: missing and invalid",
            pd.DataFrame(rows, columns=["timestamp", "empty", "unparseable", "outside valid range", "valid", "share valid"]),
            "timestamps_missing", f"Valid range: {CFG['valid_date_range'][0]} to {CFG['valid_date_range'][1]} (assumption in configs/D0.yaml).")

    pairs = [("started_at", "date_added"), ("read_at", "date_added"), ("read_at", "started_at"),
             ("date_updated", "date_added"), ("date_updated", "read_at")]
    rows = []
    for later, earlier in pairs:
        both = inter[later].notna() & inter[earlier].notna()
        d = inter.loc[both, later] - inter.loc[both, earlier]
        rows.append((f"{later} vs {earlier}", int(both.sum()), int((d < pd.Timedelta(0)).sum()),
                     int((d == pd.Timedelta(0)).sum()), int((d > pd.Timedelta(0)).sum()),
                     (d < pd.Timedelta(0)).mean() if len(d) else np.nan))
    rep.add(3, "Timestamps: order agreement", pd.DataFrame(
        rows, columns=["pair (A vs B)", "both present", "A before B", "A equals B", "A after B", "share A before B"]),
        "timestamps_order", "For each pair, the first is expected to come after the second.")


def m4_over_time(inter, rep, out):
    month = inter["date_added"].dropna().dt.tz_convert(None).dt.to_period("M")
    per_month = month.value_counts().sort_index()
    df = pd.DataFrame({"month": per_month.index.astype(str), "interactions (date_added)": per_month.values})
    df.to_csv(out / "04_interactions_per_month.csv", index=False)
    by_year = month.dt.year.value_counts().sort_index()
    rep.add(4, "Interactions over time (by year; monthly counts in the CSV and figure)",
            pd.DataFrame({"year": by_year.index.astype(str), "interactions (date_added)": by_year.values}), "interactions_per_year")
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(per_month.index.to_timestamp(), per_month.values)
    ax.set_xlabel("month (date_added)")
    ax.set_ylabel("interactions")
    fig.tight_layout()
    fig.savefig(out / "fig4_interactions_per_month.png", dpi=150)
    plt.close(fig)


def cutoffs(inter):
    ts = inter[CFG["cutoff_timestamp"]].dropna()
    return [(q, ts.quantile(q)) for q in CFG["cutoff_quantiles"]]


def m5_cutoffs(inter, rep):
    hi_r = CFG["high_rating"]
    t = inter[CFG["cutoff_timestamp"]]
    rows = []
    for q, cut in cutoffs(inter):
        tr, te = inter[t < cut], inter[t >= cut]
        both_users = set(tr["user_id"]) & set(te["user_id"])
        te_known = te[te["user_id"].isin(both_users)]
        hits = te_known[te_known["rating"] >= hi_r]
        rows.append((q, cut.date().isoformat(), len(tr), tr["user_id"].nunique(), tr["book_id"].nunique(),
                     len(te), te["user_id"].nunique(), te["book_id"].nunique(),
                     len(both_users), len(set(tr["book_id"]) & set(te["book_id"])),
                     (te["rating"] >= hi_r).mean(), hits["user_id"].nunique(),
                     hits["user_id"].nunique() / len(both_users) if both_users else np.nan))
    rep.add(5, "Candidate global cutoff dates", pd.DataFrame(rows, columns=[
        "quantile", "cutoff", "train interactions", "train users", "train books",
        "test interactions", "test users", "test books", "users in both", "books in both",
        f"share of test interactions rated {hi_r}-5", f"users in both with a {hi_r}-5 test interaction",
        f"share of users in both with a {hi_r}-5 test interaction"]),
        "cutoffs", f"Cutoffs on `{CFG['cutoff_timestamp']}` (S0 Q3 still open). Interactions with no valid {CFG['cutoff_timestamp']} are excluded.")


def m6_ratings(inter, rep):
    r = inter["rating"].fillna(0).astype(int)
    rows = [("not rated (0)", int((r == 0).sum()), (r == 0).mean())]
    rows += [(f"{s} stars", int((r == s).sum()), (r == s).mean()) for s in range(1, 6)]
    rated = r[r > 0]
    rep.add(6, "Ratings", pd.DataFrame(rows, columns=["rating", "interactions", "share of all"]), "ratings",
            f"Rated interactions: {len(rated):,} ({len(rated) / len(r):.1%}). Among rated: " +
            ", ".join(f"{s}★ {(rated == s).mean():.1%}" for s in range(1, 6)) + ".")


def m7_rating_rule(inter, rep):
    t = inter[CFG["cutoff_timestamp"]]
    rows = []
    for q, cut in cutoffs(inter):
        tr = inter[(t < cut) & inter["rated"]]
        by_upd = tr["date_updated"] < cut
        by_read = tr["read_at"] < cut
        rows.append((q, cut.date().isoformat(), len(tr), by_upd.mean(), by_read.mean(), (by_upd | by_read).mean(),
                     int((by_upd | by_read).sum())))
    rep.add(7, "Rating date rule: training ratings usable at each cutoff", pd.DataFrame(rows, columns=[
        "quantile", "cutoff", "rated training interactions", "share with date_updated before cutoff",
        "share with read_at before cutoff", "share usable (either)", "usable ratings"]), "rating_rule",
        "Rule from S0: a rating counts as a training label only if date_updated or read_at is before the cutoff.")


def m8_maturity(inter, rep, out):
    n = len(inter)
    added = inter["date_added"]
    deltas = {}
    for c in ["started_at", "read_at", "date_updated"]:
        d = (inter[c] - added).dt.total_seconds() / 86400
        deltas[c] = d.where(d > 0)          # an outcome must come strictly after date_added
    deltas["earliest of the three"] = pd.concat(deltas.values(), axis=1).min(axis=1)

    rows = []
    for name, d in deltas.items():
        seen = d.dropna()
        row = [name, len(seen), len(seen) / n, seen.median() if len(seen) else np.nan]
        row += [(seen <= k).mean() if len(seen) else np.nan for k in CFG["maturity_days"]]
        rows.append(row)
    cols = ["outcome", "interactions with an outcome after date_added", "share of all interactions", "median days"]
    cols += [f"share within {k} days" for k in CFG["maturity_days"]]
    rep.add(8, "Label maturity: days from date_added to a later recorded outcome", pd.DataFrame(rows, columns=cols),
            "maturity", "\"Share within k days\" is among interactions that have that outcome. Interactions with no later outcome are not in those shares; their number is all interactions minus column 2.")

    fig, ax = plt.subplots(figsize=(8, 4))
    for name, d in deltas.items():
        seen = np.sort(d.dropna().values)
        if len(seen):
            ax.plot(seen, np.arange(1, len(seen) + 1) / len(seen), label=name)
    for k in CFG["maturity_days"]:
        ax.axvline(k, color="grey", lw=0.5, ls=":")
    ax.set_xscale("log")
    ax.set_xlabel("days after date_added (log scale)")
    ax.set_ylabel("cumulative share")
    ax.legend(loc="lower right")
    fig.tight_layout()
    fig.savefig(out / "fig8_maturity_cdf.png", dpi=150)
    plt.close(fig)


def flow_name(read, rated, reviewed):
    parts = ["shelved"] + [p for p, f in [("read", read), ("rated", rated), ("reviewed", reviewed)] if f]
    return " + ".join(parts) if len(parts) > 1 else "shelved only"


def m9_flows(inter, rep, out):
    dup = int(inter.duplicated(["user_id", "book_id"]).sum())
    inter["flow"] = [flow_name(a, b, c) for a, b, c in zip(inter["read"], inter["rated"], inter["reviewed"])]
    g = inter.groupby("flow")
    df = pd.DataFrame({"pairs": g.size(), "users": g["user_id"].nunique(), "books": g["book_id"].nunique()})
    df["share of pairs"] = df["pairs"] / len(inter)
    ladder = ["shelved only", "shelved + read", "shelved + read + rated", "shelved + read + rated + reviewed"]
    order = ladder + sorted(set(df.index) - set(ladder))
    df = df.reindex([o for o in order if o in df.index]).reset_index()
    rep.add(9, "Interaction flows per user-book pair", df, "flows",
            f"States: read = `is_read`; rated = rating > 0; reviewed = non-empty review text (contract Q4). "
            f"Every pair is shelved. Duplicate user-book pairs found: {dup:,}. "
            f"Pairs with a review_id but no review text: {int(((inter['review_id'] != '') & ~inter['reviewed']).sum()):,}; "
            f"pairs with non-empty review_text_incomplete: {int((inter['review_text_incomplete'].str.strip() != '').sum()):,}.")

    fig, ax = plt.subplots(figsize=(9, 4))
    ax.barh(df["flow"][::-1], df["pairs"][::-1])
    ax.set_xscale("log")
    ax.set_xlabel("user-book pairs (log scale)")
    fig.tight_layout()
    fig.savefig(out / "fig9_flows.png", dpi=150)
    plt.close(fig)


def m10_flow_timestamps(inter, rep):
    rows = []
    for flow, sub in inter.groupby("flow", sort=False):
        expected = ["date_added"] + (["started_at", "read_at"] if sub["read"].iloc[0] else [])
        rows.append((flow, len(sub), *(int(sub[c].notna().sum()) for c in DATE_COLS),
                     int((sub["date_updated"] > sub["date_added"]).sum()),
                     ", ".join(expected), int(sub[expected].notna().all(axis=1).sum()),
                     sub[expected].notna().all(axis=1).mean()))
    df = pd.DataFrame(rows, columns=["flow", "pairs", "date_added", "date_updated", "started_at", "read_at",
                                     "date_updated after date_added", "expected timestamps",
                                     "pairs with all expected", "share with all expected"])
    ladder = ["shelved only", "shelved + read", "shelved + read + rated", "shelved + read + rated + reviewed"]
    df["_o"] = [ladder.index(f) if f in ladder else 99 for f in df["flow"]]
    df = df.sort_values(["_o", "flow"]).drop(columns="_o")
    rep.add(10, "Timestamp completeness per flow", df, "flow_timestamps",
            "Counts are valid timestamps (measure 3). \"Expected\": date_added for every pair; started_at and read_at as well for pairs marked read (Claude's definition, for Miren to check).")


def kcore(df: pd.DataFrame, k: int) -> pd.DataFrame:
    """Iteratively drop users and books with fewer than k interactions."""
    while True:
        u = df.groupby("user_id")["book_id"].transform("size")
        b = df.groupby("book_id")["user_id"].transform("size")
        keep = (u >= k) & (b >= k)
        if keep.all():
            return df
        df = df[keep]


def train_test(inter, k, cut):
    """Training data k-cored on its own; test restricted to surviving users and books."""
    t = inter[CFG["cutoff_timestamp"]]
    tr = kcore(inter[t < cut], k)
    te = inter[(t >= cut) & inter["user_id"].isin(set(tr["user_id"])) & inter["book_id"].isin(set(tr["book_id"]))]
    return tr, te


def m11_m12_combined(inter, rep):
    hi_r = CFG["high_rating"]
    t_col = CFG["cutoff_timestamp"]
    rows11, rows12 = [], []
    for k in CFG["kcore_thresholds"]:
        for q, cut in cutoffs(inter):
            tr, te = train_test(inter, k, cut)
            evaluable = te.loc[te["rating"] >= hi_r, "user_id"].nunique()
            rows11.append((k, q, cut.date().isoformat(), tr["user_id"].nunique(), tr["book_id"].nunique(), len(tr),
                           len(te), te["user_id"].nunique(), evaluable))

            # Prior/post counts within the user's training interactions, ordered by date_added.
            d = tr[["user_id", t_col]].copy()
            d["days"] = (d[t_col] - pd.Timestamp("2000-01-01", tz="UTC")).dt.total_seconds() / 86400
            codes = d["user_id"].astype("category").cat.codes.to_numpy(dtype=np.int64)
            key = codes * 100_000.0 + d["days"].to_numpy()          # users separated by more than any day span
            order = np.sort(key)
            n_user = d.groupby("user_id")["days"].transform("size").to_numpy()
            prior = np.searchsorted(order, key, "left") - np.searchsorted(order, codes * 100_000.0, "left")
            post = n_user - (np.searchsorted(order, key, "right") - np.searchsorted(order, codes * 100_000.0, "left"))
            row = [k, q, len(tr), np.median(prior), np.median(post), (prior == 0).mean(), (post == 0).mean()]
            for u in CFG["maturity_days"]:
                within = np.searchsorted(order, key + u, "right") - np.searchsorted(order, key, "right")
                row.append((within > 0).mean())
            rows12.append(row)

    rep.add(11, "Filter and cutoff together", pd.DataFrame(rows11, columns=[
        "k", "quantile", "cutoff", "train users", "train books", "train interactions",
        "test interactions", "test users", f"evaluable test users (at least one {hi_r}-5 test book)"]),
        "filter_and_cutoff", "k-core computed on training data only; test keeps users and books that survive in training (assumption, see D0 Revisions).")
    cols = ["k", "quantile", "train interactions", "median prior", "median post", "share with no prior", "share with no post"]
    cols += [f"share with a later interaction within {u} days" for u in CFG["maturity_days"]]
    rep.add(12, "Prior and post history per training interaction", pd.DataFrame(rows12, columns=cols),
            "prior_post_history", "Counts the same user's other training interactions strictly before / after each one by date_added. Ties (same timestamp) count as neither.")


# ---------------------------------------------------------------- main

def main():
    started = datetime.now(timezone.utc)
    run_id = started.strftime("%Y%m%d-%H%M%S")
    out = REPO / "results" / "D0" / run_id
    out.mkdir(parents=True)

    inter, status, n_review_rows, n_reviewed, n_books_meta = load()
    rep = Report(out)
    m1_counts(inter, n_review_rows, n_reviewed, n_books_meta, rep, out)
    m2_kcore(inter, rep)
    m3_timestamps(inter, status, rep)
    m4_over_time(inter, rep, out)
    m5_cutoffs(inter, rep)
    m6_ratings(inter, rep)
    m7_rating_rule(inter, rep)
    m8_maturity(inter, rep, out)
    m9_flows(inter, rep, out)
    m10_flow_timestamps(inter, rep)
    m11_m12_combined(inter, rep)

    meta = {"contract": "D0", "run_id": run_id, "commit": git_commit(), "started": started.isoformat(timespec="seconds"),
            "seconds": round((datetime.now(timezone.utc) - started).total_seconds(), 1),
            "config": CFG, "data_root": PATHS["data_root"]}
    (out / "run.json").write_text(json.dumps(meta, indent=2, default=str), encoding="utf-8")
    rep.write(f"# D0 data profile: Goodreads poetry\n\nRun `{run_id}`, commit `{meta['commit']}`, "
              f"config `configs/D0.yaml`, {meta['seconds']} s. Descriptive only: no interpretation.")
    print(out)


if __name__ == "__main__":
    main()
