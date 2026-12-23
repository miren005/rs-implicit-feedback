"""Read a Goodreads interactions file (UCSD) into one DataFrame with numeric timestamps.

The date parser is the one used by D1-D3 (scripts/d1_users.py), copied here so src/ does not import scripts/.
"""

from __future__ import annotations

import gzip
import json
from itertools import islice
from pathlib import Path

import numpy as np
import pandas as pd

DATE_COLS = ["date_added", "date_updated", "started_at", "read_at"]
MONTHS = {m: i + 1 for i, m in enumerate(["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                                          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])}
_MONTH_KEYS = np.array(sorted((ord(m[0]) << 16) | (ord(m[1]) << 8) | ord(m[2]) for m in MONTHS))
_MONTH_VALS = np.array([MONTHS[chr(k >> 16) + chr((k >> 8) & 255) + chr(k & 255)] for k in _MONTH_KEYS])


def epoch_seconds(strs: list[str]):
    """'Wed May 09 09:33:44 -0700 2007' -> UTC epoch seconds (NaN if empty or unparseable), plus the mask of
    non-empty strings that did not parse."""
    n = len(strs)
    lens = np.fromiter((len(s) for s in strs), dtype=np.int64, count=n)
    b = np.array([s if len(s) == 30 else "" for s in strs], dtype="S30").view(np.uint8).reshape(n, 30).astype(np.int64)
    d = b - 48
    digit_pos = [8, 9, 11, 12, 14, 15, 17, 18, 21, 22, 23, 24, 26, 27, 28, 29]
    digits_ok = ((d[:, digit_pos] >= 0) & (d[:, digit_pos] <= 9)).all(axis=1)
    key = (b[:, 4] << 16) | (b[:, 5] << 8) | b[:, 6]
    idx = np.clip(np.searchsorted(_MONTH_KEYS, key), 0, 11)
    month_ok = _MONTH_KEYS[idx] == key
    month = _MONTH_VALS[idx]
    year = d[:, 26] * 1000 + d[:, 27] * 100 + d[:, 28] * 10 + d[:, 29]
    day = d[:, 8] * 10 + d[:, 9]
    hh, mm, ss = d[:, 11] * 10 + d[:, 12], d[:, 14] * 10 + d[:, 15], d[:, 17] * 10 + d[:, 18]
    sign = np.where(b[:, 20] == ord("-"), -1, 1)
    off_min = (d[:, 21] * 10 + d[:, 22]) * 60 + d[:, 23] * 10 + d[:, 24]
    ok = (lens == 30) & digits_ok & month_ok & (day >= 1) & (day <= 31) & (hh < 24) & (mm < 60) & (ss < 61)
    y = year - (month <= 2)
    era = y // 400
    yoe = y - era * 400
    doy = (153 * ((month + 9) % 12) + 2) // 5 + day - 1
    days = era * 146097 + yoe * 365 + yoe // 4 - yoe // 100 + doy - 719468
    secs = days * 86400 + hh * 3600 + mm * 60 + ss - sign * off_min * 60
    return np.where(ok, secs.astype(np.float64), np.nan), (lens > 0) & ~ok


def load_interactions(path: Path, chunk_rows: int = 1_000_000) -> pd.DataFrame:
    """One row per user-book record. Timestamps are float UTC seconds (NaN = empty). `unparseable` flags a record
    with a non-empty date that did not parse; `year_added` is the calendar year of date_added as written."""
    parts = []
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        while lines := list(islice(fh, chunk_rows)):
            recs = [json.loads(x) for x in lines]
            n = len(recs)
            f = {"user_id": [str(r["user_id"]) for r in recs], "book_id": [str(r["book_id"]) for r in recs],
                 "is_read": np.fromiter((bool(r.get("is_read")) for r in recs), dtype=bool, count=n),
                 "rating": np.fromiter((int(r.get("rating") or 0) for r in recs), dtype=np.int8, count=n),
                 "reviewed": np.fromiter((bool(str(r.get("review_text_incomplete") or "").strip()) for r in recs),
                                         dtype=bool, count=n)}
            bad = np.zeros(n, dtype=bool)
            for c in DATE_COLS:
                strs = [str(r.get(c) or "") for r in recs]
                f[c], unp = epoch_seconds(strs)
                bad |= unp
                if c == "date_added":
                    f["year_added"] = np.array([int(s[26:30]) if len(s) == 30 and s[26:30].isdigit() else -1
                                                for s in strs], dtype=np.int16)
            f["unparseable"] = bad
            parts.append(pd.DataFrame(f))
    df = pd.concat(parts, ignore_index=True)
    df["user_id"] = df["user_id"].astype("category")
    df["book_id"] = df["book_id"].astype("category")
    return df
