"""D1: users across all Goodreads genres (contracts/D1-users-all-genres.md).

Run:  python scripts/d1_users.py
Streams the full de-duplicated interactions file in chunks (net totals per user), then each genre file
one at a time (per-genre counts). Writes the users table to <data_root>/processed/ and the summary to
results/D1/<run-id>/. Numbers only, no interpretation.
"""

import gzip
import json
import re
import subprocess
import sys
import time
from collections import Counter
from itertools import islice
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
from d0_profile import Report, git_commit  # noqa: E402  (shared markdown/CSV helpers)

PATHS = yaml.safe_load((REPO / "configs" / "paths.yaml").read_text(encoding="utf-8"))
CFG = yaml.safe_load((REPO / "configs" / "D1.yaml").read_text(encoding="utf-8"))
RAW = Path(PATHS["data_root"]) / "raw"
PROCESSED = Path(PATHS["data_root"]) / "processed"
DATE_COLS = ["date_added", "date_updated", "started_at", "read_at"]
DATE_FMT = "%a %b %d %H:%M:%S %z %Y"
FLOWS = {  # code = read*4 + rated*2 + reviewed
    0: "shelved only", 1: "shelved + reviewed", 2: "shelved + rated", 3: "shelved + rated + reviewed",
    4: "shelved + read", 5: "shelved + read + reviewed", 6: "shelved + read + rated",
    7: "shelved + read + rated + reviewed",
}
CHECKS = ["fail_date_range", "fail_read_before_start", "fail_updated_before_added", "fail_rated_not_read"]
LINE_IDS = re.compile(r'^\{"user_id": "([^"]+)", "book_id": "([^"]+)"')


def log(msg: str):
    print(f"[{datetime.now():%H:%M:%S}] {msg}", flush=True)


# ---------------------------------------------------------------- fast fixed-layout date parsing

MONTHS = {m: i + 1 for i, m in enumerate(["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                                          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])}
MONTH_KEYS = np.array(sorted((ord(m[0]) << 16) | (ord(m[1]) << 8) | ord(m[2]) for m in MONTHS))
MONTH_VALS = np.array([MONTHS[chr(k >> 16) + chr((k >> 8) & 255) + chr(k & 255)] for k in MONTH_KEYS])


def epoch_seconds(strs: list[str]):
    """Parse 'Wed May 09 09:33:44 -0700 2007' (fixed 30-char layout) to UTC epoch seconds.
    Returns (seconds as float with NaN for missing/unparseable, mask of non-empty but unparseable).
    Equivalent to pandas format '%a %b %d %H:%M:%S %z %Y', checked against it in testing."""
    n = len(strs)
    lens = np.fromiter((len(s) for s in strs), dtype=np.int64, count=n)
    b = np.array([s if len(s) == 30 else "" for s in strs], dtype="S30").view(np.uint8).reshape(n, 30).astype(np.int64)
    d = b - 48
    digit_pos = [8, 9, 11, 12, 14, 15, 17, 18, 21, 22, 23, 24, 26, 27, 28, 29]
    digits_ok = ((d[:, digit_pos] >= 0) & (d[:, digit_pos] <= 9)).all(axis=1)
    key = (b[:, 4] << 16) | (b[:, 5] << 8) | b[:, 6]
    idx = np.clip(np.searchsorted(MONTH_KEYS, key), 0, 11)
    month_ok = MONTH_KEYS[idx] == key
    month = MONTH_VALS[idx]
    year = d[:, 26] * 1000 + d[:, 27] * 100 + d[:, 28] * 10 + d[:, 29]
    day = d[:, 8] * 10 + d[:, 9]
    hh, mm, ss = d[:, 11] * 10 + d[:, 12], d[:, 14] * 10 + d[:, 15], d[:, 17] * 10 + d[:, 18]
    sign = np.where(b[:, 20] == ord("-"), -1, 1)
    off_min = (d[:, 21] * 10 + d[:, 22]) * 60 + d[:, 23] * 10 + d[:, 24]
    ok = (lens == 30) & digits_ok & month_ok & (day >= 1) & (day <= 31) & (hh < 24) & (mm < 60) & (ss < 61)
    # days from civil date (proleptic Gregorian), vectorised
    y = year - (month <= 2)
    era = y // 400
    yoe = y - era * 400
    doy = (153 * ((month + 9) % 12) + 2) // 5 + day - 1
    days = era * 146097 + yoe * 365 + yoe // 4 - yoe // 100 + doy - 719468
    secs = days * 86400 + hh * 3600 + mm * 60 + ss - sign * off_min * 60
    out = np.where(ok, secs.astype(np.float64), np.nan)
    return out, (lens > 0) & ~ok


def bound_seconds(date: str) -> float:
    return pd.Timestamp(date, tz="UTC").timestamp()


# ---------------------------------------------------------------- full file: net totals per user

def chunk_aggregate(recs: list[dict]) -> pd.DataFrame:
    lo, hi = (bound_seconds(x) for x in CFG["valid_date_range"])
    hi += 86400 - 1   # inclusive of the last day
    n = len(recs)
    bad_date = np.zeros(n, dtype=bool)
    dates = {}
    for col in DATE_COLS:
        secs, unparseable = epoch_seconds([str(r.get(col) or "") for r in recs])
        bad_date |= unparseable | (secs < lo) | (secs > hi)      # NaN compares False
        dates[col] = secs

    read = np.fromiter((bool(r.get("is_read")) for r in recs), dtype=bool, count=n)
    rated = np.fromiter((int(r.get("rating") or 0) > 0 for r in recs), dtype=bool, count=n)
    reviewed = np.fromiter((bool(str(r.get("review_text_incomplete") or "").strip()) for r in recs), dtype=bool, count=n)
    f = pd.DataFrame({
        "user_id": [str(r["user_id"]) for r in recs],
        "interactions": 1,
        "read": read, "rated": rated, "reviewed": reviewed,
        "fail_date_range": bad_date,
        "fail_read_before_start": dates["read_at"] < dates["started_at"],      # NaN compares False
        "fail_updated_before_added": dates["date_updated"] < dates["date_added"],
        "fail_rated_not_read": rated & ~read,
    })
    f["valid"] = ~f[CHECKS].any(axis=1)
    code = read.astype(int) * 4 + rated.astype(int) * 2 + reviewed.astype(int)
    for k, name in FLOWS.items():
        f[f"flow: {name}"] = code == k
    return f.groupby("user_id").sum().astype("int32")


def stream_full():
    path = RAW / CFG["full_file"]
    partials, books, rows, t0 = [], set(), 0, time.time()
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        i = 0
        while True:
            lines = list(islice(fh, CFG["chunk_rows"]))
            if not lines:
                break
            i += 1
            recs = [json.loads(line) for line in lines]
            books.update(str(r["book_id"]) for r in recs)
            partials.append(chunk_aggregate(recs))
            rows += len(recs)
            if len(partials) >= 20:   # fold partial aggregates to keep RAM bounded
                partials = [pd.concat(partials).groupby(level=0).sum().astype("int32")]
            if i % 10 == 0:
                log(f"full file: {rows:,} rows, {time.time() - t0:,.0f} s")
    users = pd.concat(partials).groupby(level=0).sum().astype("int32")
    users.index.name = "user_id"
    log(f"full file done: {rows:,} rows, {len(users):,} users, {len(books):,} books")
    return users, books, rows


# ---------------------------------------------------------------- genre files: per-genre counts

def stream_genre(genre: str):
    path = RAW / CFG["genre_file_pattern"].format(genre=genre)
    counts, books, rows, misses = Counter(), set(), 0, 0
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        for line in fh:
            m = LINE_IDS.match(line)
            if m is None:               # unexpected layout: fall back to a full parse
                misses += 1
                r = json.loads(line)
                u, b = str(r["user_id"]), str(r["book_id"])
            else:
                u, b = m.group(1), m.group(2)
            counts[u] += 1
            books.add(b)
            rows += 1
    log(f"{genre}: {rows:,} rows, {len(counts):,} users, {len(books):,} books ({misses} fallback parses)")
    return pd.Series(counts, name=f"genre: {genre}", dtype="int32"), books, rows


# ---------------------------------------------------------------- main

def main():
    started = datetime.now(timezone.utc)
    run_id = started.strftime("%Y%m%d-%H%M%S")
    out = REPO / "results" / "D1" / run_id
    out.mkdir(parents=True)
    PROCESSED.mkdir(parents=True, exist_ok=True)

    users, full_books, full_rows = stream_full()

    genre_rows, genre_cols = [], []
    for g in CFG["genres"]:
        s, books, rows = stream_genre(g)
        genre_cols.append(s)
        genre_rows.append((g, rows, len(s), len(books),
                           len(set(s.index) - set(users.index)), len(books - full_books)))

    genres = pd.concat(genre_cols, axis=1).fillna(0).astype("int32")
    table = users.join(genres, how="outer").fillna(0).astype("int32")
    table["valid share"] = (table["valid"] / table["interactions"].where(table["interactions"] > 0)).round(4)
    gcols = [c for c in table.columns if c.startswith("genre: ")]
    table["genres present"] = (table[gcols] > 0).sum(axis=1)
    table.to_csv(PROCESSED / CFG["users_table"], compression="gzip")
    log(f"users table: {len(table):,} rows -> {PROCESSED / CFG['users_table']}")

    rep = Report(out)
    tot = users.sum()
    rep.add(1, "Full file totals", pd.DataFrame([
        ("users", len(users)), ("books", len(full_books)), ("interactions", full_rows),
        ("read", int(tot["read"])), ("rated", int(tot["rated"])), ("reviewed", int(tot["reviewed"])),
        ("valid records", int(tot["valid"])), *[(c, int(tot[c])) for c in CHECKS],
    ], columns=["quantity", "count"]), "full_totals",
        "Reviewed = non-empty review_text_incomplete (D1 Q3). A record can fail more than one check.")
    flows = pd.DataFrame([(name, int(tot[f"flow: {name}"])) for name in FLOWS.values()], columns=["flow", "pairs"])
    flows["share"] = flows["pairs"] / full_rows
    rep.add(2, "Flows across all genres", flows, "flows")

    g = pd.DataFrame(genre_rows, columns=["genre", "rows", "users", "books", "users not in full file", "books not in full file"])
    g.loc[len(g)] = ["sum of genre files", g["rows"].sum(), None, None, None, None]
    g.loc[len(g)] = ["full file (net)", full_rows, len(users), len(full_books), None, None]
    rep.add(3, "Genre files vs the full file", g.astype(object).where(g.notna(), ""), "genres",
            "If the sum of genre rows exceeds the full file, books (and so user-book rows) sit in more than one genre. "
            "'Not in full file' is the ID check.")

    gp = table["genres present"].value_counts().sort_index()
    rep.add(4, "Number of genres each user appears in", pd.DataFrame(
        {"genres": gp.index.astype(str), "users": gp.values, "share": gp.values / len(table)}), "genres_per_user",
        "0 = the user's books are in no genre file.")

    focus = f"genre: {CFG['focus_genre']}"
    fu = table[table[focus] > 0]
    qs = [0, .25, .5, .75, .9, .99, 1]
    share = (fu[focus] / fu["interactions"].where(fu["interactions"] > 0)).clip(upper=1)
    rep.add(5, f"{CFG['focus_genre'].title()} users: activity inside vs outside the genre", pd.DataFrame({
        "statistic": ["min", "p25", "median", "p75", "p90", "p99", "max", "mean"],
        f"{CFG['focus_genre']} interactions": [*fu[focus].quantile(qs).tolist(), fu[focus].mean()],
        "all interactions (net)": [*fu["interactions"].quantile(qs).tolist(), fu["interactions"].mean()],
        f"share that is {CFG['focus_genre']}": [*share.quantile(qs).tolist(), share.mean()],
    }), "focus_users", f"{len(fu):,} users with at least one {CFG['focus_genre']} interaction. "
        "Share is capped at 1 (a book can be in several genres).")
    rep.add(5, f"{CFG['focus_genre'].title()} users also present in other genres", pd.DataFrame(
        [(c.replace("genre: ", ""), int((fu[c] > 0).sum()), (fu[c] > 0).mean()) for c in gcols if c != focus],
        columns=["genre", f"{CFG['focus_genre']} users present", "share"]), "focus_overlap")

    vs = table.loc[table["interactions"] > 0, "valid share"]
    rep.add(6, "Valid share per user (all users in the full file)", pd.DataFrame({
        "statistic": ["min", "p25", "median", "p75", "p90", "p99", "max", "mean"],
        "valid share": [*vs.quantile(qs).tolist(), vs.mean()],
        "interactions per user": [*users["interactions"].quantile(qs).tolist(), users["interactions"].mean()],
    }), "per_user")

    meta = {"contract": "D1", "run_id": run_id, "commit": git_commit(), "started": started.isoformat(timespec="seconds"),
            "seconds": round((datetime.now(timezone.utc) - started).total_seconds(), 1), "config": CFG,
            "users_table": str(PROCESSED / CFG["users_table"]), "users_table_columns": list(table.columns)}
    (out / "run.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    rep.write(f"# D1 users across all genres\n\nRun `{run_id}`, commit `{meta['commit']}`, config `configs/D1.yaml`, "
              f"{meta['seconds']:,} s. Users table: `{meta['users_table']}` ({len(table):,} rows, not in git). "
              "Descriptive only: no interpretation.")
    log(f"done -> {out}")


if __name__ == "__main__":
    main()
