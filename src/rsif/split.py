"""Global time split (S0): one cutoff date for all users.

    fit         order_by < validation            used to fit models during tuning / early stopping
    validation  validation <= order_by < cutoff  used to pick epochs and hyperparameters
    test        order_by >= cutoff               used once, for the reported metrics

The final model trains on fit + validation ("train"). Users and books get integer indices from "train".
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


def resolve_time(value, ts: np.ndarray) -> float:
    """A cut point given as a date 'YYYY-MM-DD' or {quantile: q} of the ordering timestamps."""
    if isinstance(value, dict) and "quantile" in value:
        return float(np.quantile(ts, value["quantile"]))
    if isinstance(value, str):
        return pd.Timestamp(value, tz="UTC").timestamp()
    raise ValueError(f"cut point must be 'YYYY-MM-DD' or {{quantile: q}}, not {value!r}")


@dataclass
class Split:
    fit: pd.DataFrame
    validation: pd.DataFrame
    test: pd.DataFrame
    cutoff: float
    validation_start: float
    user_index: pd.Index           # user_id -> position
    item_index: pd.Index           # book_id -> position
    dropped: dict

    @property
    def train(self) -> pd.DataFrame:
        return pd.concat([self.fit, self.validation], ignore_index=True)

    @property
    def n_users(self) -> int:
        return len(self.user_index)

    @property
    def n_items(self) -> int:
        return len(self.item_index)

    def describe(self) -> pd.DataFrame:
        rows = []
        for name, d in [("fit", self.fit), ("validation", self.validation), ("test", self.test)]:
            rows.append([name, len(d), d["user_id"].nunique(), d["book_id"].nunique(),
                         int(d["is_read"].sum()), int((d["rating"] > 0).sum()), int((d["rating"] >= 4).sum()),
                         pd.to_datetime(d["date_added"].min(), unit="s", utc=True) if len(d) else None,
                         pd.to_datetime(d["date_added"].max(), unit="s", utc=True) if len(d) else None])
        return pd.DataFrame(rows, columns=["part", "records", "users", "books", "read", "rated", "rated 4-5",
                                           "first date_added", "last date_added"])


class GlobalTimeSplit:
    def __init__(self, order_by: str, cutoff, validation, unseen_test_items: str, unseen_test_users: str):
        self.order_by, self.cutoff, self.validation = order_by, cutoff, validation
        self.unseen_items, self.unseen_users = unseen_test_items, unseen_test_users
        for v in (unseen_test_items, unseen_test_users):
            if v not in ("drop", "keep"):
                raise ValueError(f"unseen test users/items must be 'drop' or 'keep', not {v!r}")

    @classmethod
    def from_config(cls, cfg) -> "GlobalTimeSplit":
        return cls(cfg.require("split.order_by"), cfg.require("split.cutoff"), cfg.require("split.validation"),
                   cfg.require("split.unseen_test_items"), cfg.require("split.unseen_test_users"))

    def split(self, df: pd.DataFrame) -> Split:
        t = df[self.order_by].to_numpy()
        cut = resolve_time(self.cutoff, t)
        val = resolve_time(self.validation, t)
        if not val < cut:
            raise ValueError("validation start must be before the cutoff")
        fit, validation, test = df[t < val], df[(t >= val) & (t < cut)], df[t >= cut]
        train_users = pd.Index(pd.unique(pd.concat([fit, validation])["user_id"].astype(str)))
        train_items = pd.Index(pd.unique(pd.concat([fit, validation])["book_id"].astype(str)))
        dropped = {}
        for name, part in [("validation", "validation"), ("test", "test")]:
            d = validation if part == "validation" else test
            known = fit if part == "validation" else pd.concat([fit, validation])
            ku, ki = set(known["user_id"].astype(str)), set(known["book_id"].astype(str))
            m = np.ones(len(d), dtype=bool)
            if self.unseen_users == "drop":
                mu = d["user_id"].astype(str).isin(ku).to_numpy()
                dropped[f"{name}: records of users unseen before it"] = int((~mu).sum())
                m &= mu
            if self.unseen_items == "drop":
                mi = d["book_id"].astype(str).isin(ki).to_numpy()
                dropped[f"{name}: records of books unseen before it"] = int((~mi).sum())
                m &= mi
            if part == "validation":
                validation = d[m]
            else:
                test = d[m]
        return Split(fit.reset_index(drop=True), validation.reset_index(drop=True), test.reset_index(drop=True),
                     cut, val, train_users, train_items, dropped)

    @staticmethod
    def encode(d: pd.DataFrame, s: Split) -> tuple[np.ndarray, np.ndarray]:
        """Integer user and item indices; -1 where a user or book is not in the training index."""
        return (s.user_index.get_indexer(d["user_id"].astype(str)),
                s.item_index.get_indexer(d["book_id"].astype(str)))
