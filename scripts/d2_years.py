"""D2: interactions per year, quarter and month (contracts/D2-interactions-per-year.md).

Run:  python scripts/d2_years.py
One pass over the full de-duplicated interactions file. Invalid records (DD-01) are dropped before counting.
Periods come from date_added as written (calendar date in the user's recorded offset). Writes
results/D2/<run-id>/. Numbers only, no interpretation.
"""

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
from d1_users import DATE_COLS, FLOWS, MONTHS, bound_seconds, epoch_seconds, log  # noqa: E402

PATHS = yaml.safe_load((REPO / "configs" / "paths.yaml").read_text(encoding="utf-8"))
CFG = yaml.safe_load((REPO / "configs" / "D2.yaml").read_text(encoding="utf-8"))
RAW = Path(PATHS["data_root"]) / "raw"
Y0, Y1 = (int(d[:4]) for d in CFG["valid_date_range"])
N_MONTHS = (Y1 - Y0 + 1) * 12
USER_CAP, BOOK_CAP = 1_000_000, 2_500_000   # D1: 876,145 users, 2,360,650 books
COUNT_COLS = ["interactions", "shelved", "read", "rated", "reviewed", *[f"flow: {v}" for v in FLOWS.values()]]


def month_index(strs: list[str]) -> np.ndarray:
    """Month slot (0 = Jan of Y0) from the local calendar fields of 'Wed May 09 09:33:44 -0700 2007'; -1 if outside."""
    out = np.full(len(strs), -1, dtype=np.int64)
    for i, s in enumerate(strs):
        if len(s) == 30 and s[26:30].isdigit() and s[4:7] in MONTHS:
            y = int(s[26:30])
            if Y0 <= y <= Y1:
                out[i] = (y - Y0) * 12 + MONTHS[s[4:7]] - 1
    return out


class Counts:
    def __init__(self):
        self.valid = np.zeros((N_MONTHS, len(COUNT_COLS)), dtype=np.int64)
        self.invalid = np.zeros(N_MONTHS, dtype=np.int64)        # by date_added month, where it is in range
        self.users = np.zeros((N_MONTHS, USER_CAP), dtype=bool)
        self.books = np.zeros((N_MONTHS, BOOK_CAP), dtype=bool)
        self.uid, self.bid = {}, {}
        self.fail = {f"date range: {c}": 0 for c in DATE_COLS} | {
            f"date range: {c} only (record fails nothing else)": 0 for c in DATE_COLS} | {
            "read before started": 0, "updated before added": 0, "rated but not read": 0,
            "invalid (any check)": 0, "invalid, date_added outside the period": 0}
        self.rows = 0

    def add(self, recs: list[dict]):
        lo, hi = bound_seconds(CFG["valid_date_range"][0]), bound_seconds(CFG["valid_date_range"][1]) + 86400 - 1
        n = len(recs)
        col_bad, secs = {}, {}
        for c in DATE_COLS:
            s, unparseable = epoch_seconds([str(r.get(c) or "") for r in recs])
            col_bad[c] = unparseable | (s < lo) | (s > hi)
            secs[c] = s
        read = np.fromiter((bool(r.get("is_read")) for r in recs), dtype=bool, count=n)
        rated = np.fromiter((int(r.get("rating") or 0) > 0 for r in recs), dtype=bool, count=n)
        reviewed = np.fromiter((bool(str(r.get("review_text_incomplete") or "").strip()) for r in recs), dtype=bool, count=n)
        other = {"read before started": secs["read_at"] < secs["started_at"],
                 "updated before added": secs["date_updated"] < secs["date_added"],
                 "rated but not read": rated & ~read}
        any_range = np.zeros(n, dtype=bool)
        for c in DATE_COLS:
            any_range |= col_bad[c]
        any_other = other["read before started"] | other["updated before added"] | other["rated but not read"]
        invalid = any_range | any_other
        for c in DATE_COLS:
            self.fail[f"date range: {c}"] += int(col_bad[c].sum())
            rest = any_other.copy()
            for c2 in DATE_COLS:
                if c2 != c:
                    rest |= col_bad[c2]
            self.fail[f"date range: {c} only (record fails nothing else)"] += int((col_bad[c] & ~rest).sum())
        for k, v in other.items():
            self.fail[k] += int(v.sum())
        self.fail["invalid (any check)"] += int(invalid.sum())

        m = month_index([str(r.get("date_added") or "") for r in recs])
        self.fail["invalid, date_added outside the period"] += int((invalid & (m < 0)).sum())
        np.add.at(self.invalid, m[invalid & (m >= 0)], 1)

        keep = ~invalid
        assert (m[keep] >= 0).all(), "valid record with date_added outside the period"
        code = read.astype(int) * 4 + rated.astype(int) * 2 + reviewed.astype(int)
        mat = np.column_stack([np.ones(n, bool), np.ones(n, bool), read, rated, reviewed,
                               *[code == k for k in FLOWS]]).astype(np.int64)
        np.add.at(self.valid, m[keep], mat[keep])
        u = np.fromiter((self.uid.setdefault(r["user_id"], len(self.uid)) for r in recs), dtype=np.int64, count=n)
        b = np.fromiter((self.bid.setdefault(r["book_id"], len(self.bid)) for r in recs), dtype=np.int64, count=n)
        assert len(self.uid) <= USER_CAP and len(self.bid) <= BOOK_CAP, "raise USER_CAP / BOOK_CAP"
        self.users[m[keep], u[keep]] = True
        self.books[m[keep], b[keep]] = True
        self.rows += n


def stream(c: Counts):
    t0, i = time.time(), 0
    with gzip.open(RAW / CFG["full_file"], "rt", encoding="utf-8") as fh:
        while lines := list(islice(fh, CFG["chunk_rows"])):
            c.add([json.loads(x) for x in lines])
            i += 1
            if i % 10 == 0:
                log(f"{c.rows:,} rows, {time.time() - t0:,.0f} s")
    log(f"done: {c.rows:,} rows, {len(c.uid):,} users, {len(c.bid):,} books")


def period_table(c: Counts, groups: np.ndarray, labels: list[str], name: str) -> pd.DataFrame:
    """Sum month rows into periods (groups[m] = period index); unique users/books by OR over months."""
    k = len(labels)
    vals = np.zeros((k, len(COUNT_COLS)), dtype=np.int64)
    inval = np.zeros(k, dtype=np.int64)
    np.add.at(vals, groups, c.valid)
    np.add.at(inval, groups, c.invalid)
    users = [int(c.users[groups == p].any(axis=0).sum()) for p in range(k)]
    books = [int(c.books[groups == p].any(axis=0).sum()) for p in range(k)]
    df = pd.DataFrame(vals, columns=COUNT_COLS)
    df.insert(0, name, labels)
    df["unique users"], df["unique books"] = users, books
    df["share"] = (df["interactions"] / df["interactions"].sum()).round(4)
    df["cumulative share"] = df["share"].cumsum().round(4)
    df["invalid records dropped (DD-01)"] = inval
    return df


def main():
    started = datetime.now(timezone.utc)
    run_id = started.strftime("%Y%m%d-%H%M%S")
    out = REPO / "results" / "D2" / run_id
    out.mkdir(parents=True)

    c = Counts()
    stream(c)

    months = np.arange(N_MONTHS)
    years = [str(Y0 + y) for y in range(Y1 - Y0 + 1)]
    rep = Report(out)
    yearly = period_table(c, months // 12, years, "year")
    rep.add(1, "Interactions per year (valid records)", yearly, "per_year",
            "Year of date_added as recorded. Shelved = every record (each interaction is a shelving). "
            "Reviewed = non-empty review_text_incomplete. Flows as D1. Invalid column: records dropped by DD-01 "
            "whose date_added falls in that year.")
    quarterly = period_table(c, months // 3, [f"{Y0 + q // 4} Q{q % 4 + 1}" for q in range(N_MONTHS // 3)],
                             "quarter")
    rep.add(2, "Interactions per quarter (valid records)", quarterly, "per_quarter")
    monthly = period_table(c, months, [f"{Y0 + m // 12}-{m % 12 + 1:02d}" for m in months], "month")
    rep.add(3, "Interactions per month (valid records)", monthly, "per_month")
    rep.add(4, "Invalid records (DD-01) by failed check and date column", pd.DataFrame(
        list(c.fail.items()), columns=["check", "records"]), "invalid_by_check",
        f"All {c.rows:,} records. A record can fail several checks. 'Only' rows: the record would be valid "
        "if that one date column were ignored.")

    fig, ax = plt.subplots(figsize=(8, 4))
    for col in ["interactions", "read", "rated", "reviewed"]:
        ax.plot(yearly["year"], yearly[col] / 1e6, marker="o", label="all (shelved)" if col == "interactions" else col)
    ax.set_xlabel("year of date_added")
    ax.set_ylabel("interactions (millions)")
    ax.set_title("Goodreads interactions per year, valid records")
    ax.legend(frameon=False)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(out / "fig1_interactions_per_year.png", dpi=200)
    fig.savefig(out / "fig1_interactions_per_year.pdf")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(monthly["month"], monthly["interactions"] / 1e6, lw=1)
    ax.set_xticks(range(0, N_MONTHS, 12), years)
    ax.set_ylabel("interactions (millions)")
    ax.set_title("Goodreads interactions per month, valid records")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(out / "fig2_interactions_per_month.png", dpi=200)
    plt.close(fig)

    scripts = ["scripts/d2_years.py", "scripts/d1_users.py", "scripts/d0_profile.py", "configs/D2.yaml"]
    meta = {"contract": "D2", "run_id": run_id, "commit": git_commit(), "started": started.isoformat(timespec="seconds"),
            "seconds": round((datetime.now(timezone.utc) - started).total_seconds(), 1), "config": CFG,
            "input": {"file": CFG["full_file"], "sha256": sha256(RAW / CFG["full_file"]), "rows": c.rows},
            "code_sha256": {s: sha256(REPO / s) for s in scripts},
            "python": sys.version.split()[0], "pandas": pd.__version__, "numpy": np.__version__}
    (out / "run.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    rep.write(f"# D2 interactions per year\n\nRun `{run_id}`, commit `{meta['commit']}`, config `configs/D2.yaml`, "
              f"{meta['seconds']:,} s. Input SHA-256 `{meta['input']['sha256']}`; code hashes in `run.json`. "
              "Invalid records dropped (DD-01). Descriptive only: no interpretation.")
    log(f"done -> {out}")


if __name__ == "__main__":
    main()
