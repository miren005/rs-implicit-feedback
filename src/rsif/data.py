"""Data restrictions as named filters (DD-01, DD-02, DD-03, S0 Q2), applied in the order configs/S0.yaml lists them.

Each filter only decides which rows to keep; FilterPipeline applies them and logs what each one removed. That log is
the methods table for the paper.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

import numpy as np
import pandas as pd

from .goodreads import DATE_COLS


class Filter(ABC):
    name: str = ""

    def __init__(self, params: dict, context: dict | None = None):
        self.params, self.context = params, context or {}
        self.decision = params.get("decision", "")

    @abstractmethod
    def keep(self, df: pd.DataFrame) -> np.ndarray:
        """Boolean mask of rows to keep."""

    def describe(self) -> str:
        return ", ".join(f"{k}={v}" for k, v in self.params.items() if k not in ("name", "decision"))


class ValidRecords(Filter):
    """DD-01: drop records with an unparseable or out-of-range date, read_at before started_at, date_updated before
    date_added, or a rating without is_read (D1 Q4)."""
    name = "valid_records"

    def keep(self, df):
        lo, hi = (pd.Timestamp(d, tz="UTC").timestamp() for d in self.params["valid_date_range"])
        hi += 86400 - 1
        bad = df["unparseable"].to_numpy().copy()
        for c in DATE_COLS:
            s = df[c].to_numpy()
            bad |= (s < lo) | (s > hi)
        bad |= (df["read_at"] < df["started_at"]).to_numpy()
        bad |= (df["date_updated"] < df["date_added"]).to_numpy()
        bad |= ((df["rating"] > 0) & ~df["is_read"]).to_numpy()
        return ~bad


class YearWindow(Filter):
    """DD-02: keep records whose date_added year (as written) is in [first, last]. years = null keeps all (dev only)."""
    name = "year_window"

    def keep(self, df):
        years = self.params.get("years")
        if years is None:
            return np.ones(len(df), dtype=bool)
        y = df["year_added"].to_numpy()
        return (y >= years[0]) & (y <= years[1])


class ExplicitUsers(Filter):
    """DD-03: keep users with at least one rating or review. scope 'dataset' looks at the data as loaded and filtered
    so far; scope 'full_file' uses the D1 users table (all genres, counted before DD-01)."""
    name = "explicit_users"

    def keep(self, df):
        scope = self.params["scope"]
        if scope == "dataset":
            explicit = (df["rating"] > 0) | df["reviewed"]
            users = set(df.loc[explicit, "user_id"].astype(str))
        elif scope == "full_file":
            t = pd.read_csv(self.context["d1_users_table"], compression="gzip", index_col=0,
                            usecols=["Unnamed: 0", "rated", "reviewed"])
            users = set(t.index[(t["rated"] > 0) | (t["reviewed"] > 0)].astype(str))
        else:
            raise ValueError(f"explicit_users.scope must be 'dataset' or 'full_file', not {scope!r}")
        return df["user_id"].astype(str).isin(users).to_numpy()


class MinInteractions(Filter):
    """S0 Q2: keep users with >= min_user records and books with >= min_item records; iterative repeats until both
    hold at once (k-core)."""
    name = "min_interactions"

    def keep(self, df):
        mu, mi, it = self.params["min_user"], self.params["min_item"], self.params["iterative"]
        mask = np.ones(len(df), dtype=bool)
        u, b = df["user_id"].cat.codes.to_numpy(), df["book_id"].cat.codes.to_numpy()
        while True:
            uc = np.bincount(u[mask], minlength=u.max() + 1)
            bc = np.bincount(b[mask], minlength=b.max() + 1)
            new = mask & (uc[u] >= mu) & (bc[b] >= mi)
            if not it or new.sum() == mask.sum():
                return new
            mask = new


FILTERS = {f.name: f for f in [ValidRecords, YearWindow, ExplicitUsers, MinInteractions]}


class FilterPipeline:
    def __init__(self, steps: list[dict], context: dict | None = None):
        self.filters = [FILTERS[s["name"]](s, context) for s in steps]

    def run(self, df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
        rows = [("input", "", "", len(df), 0, df["user_id"].nunique(), df["book_id"].nunique())]
        for f in self.filters:
            before = len(df)
            df = df[f.keep(df)].reset_index(drop=True)
            df["user_id"] = df["user_id"].cat.remove_unused_categories()
            df["book_id"] = df["book_id"].cat.remove_unused_categories()
            rows.append((f.name, f.decision, f.describe(), len(df), before - len(df),
                         df["user_id"].nunique(), df["book_id"].nunique()))
        log = pd.DataFrame(rows, columns=["step", "decision", "parameters", "records", "records removed",
                                         "users", "books"])
        return df, log
