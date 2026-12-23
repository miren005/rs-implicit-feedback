"""Ranking evaluation (S0), independent of the model.

A model only supplies score_fn(user_indices) -> scores of shape (len(users), n_items). The evaluator:
- ranks every training book for each test user ("full" ranking), hiding the user's training books if
  mask_train_items;
- counts a hit when a held-out book the user rated >= min_rating is in the top K (S0 hit rule);
- handles users whose hold-out has no such book per the arm's users_without_hits: "exclude" leaves them out of the
  means, "zero" counts them as 0 (Q6).
Metrics: ndcg@K (binary relevance), recall@K (hits / relevant books), hr@K (any hit), coverage@K (share of books
appearing in at least one user's top K).
"""

from __future__ import annotations

import re
from typing import Callable

import numpy as np
import pandas as pd

METRIC = re.compile(r"^(ndcg|recall|hr|coverage)@(\d+)$")


class Evaluator:
    def __init__(self, metrics: list[str], min_rating: int, ranking, mask_train_items: bool, users_without_hits: str,
                 batch_users: int = 1024):
        self.metrics = [(m, *METRIC.match(m).groups()) for m in metrics]
        self.k_max = max(int(k) for _, _, k in self.metrics)
        if ranking != "full":
            raise NotImplementedError(f"ranking {ranking!r}: only 'full' is implemented (S0 Q7 is deferred)")
        if users_without_hits not in ("exclude", "zero"):
            raise ValueError("users_without_hits must be 'exclude' or 'zero'")
        self.min_rating, self.mask, self.without = min_rating, mask_train_items, users_without_hits
        self.batch = batch_users

    @classmethod
    def from_config(cls, cfg) -> "Evaluator":
        return cls(cfg.require("evaluation.metrics"), cfg.require("evaluation.hit_rule")["min_rating"],
                   cfg.require("evaluation.ranking"), cfg.require("evaluation.mask_train_items"),
                   cfg.require("evaluation.users_without_hits"))

    def evaluate(self, score_fn: Callable[[np.ndarray], np.ndarray], n_items: int,
                 train_users: np.ndarray, train_items: np.ndarray,
                 test_users: np.ndarray, test_items: np.ndarray, test_ratings: np.ndarray):
        """All arrays are integer indices from the split. Returns (metrics dict, per-user DataFrame)."""
        users = np.unique(test_users)
        rel = test_ratings >= self.min_rating
        rel_sets = pd.Series(test_items[rel]).groupby(test_users[rel]).apply(set).to_dict()
        order = np.argsort(train_users, kind="stable")
        tu, ti = train_users[order], train_items[order]
        starts = np.searchsorted(tu, users)
        ends = np.searchsorted(tu, users, side="right")
        rows, covered = [], {int(k): np.zeros(n_items, dtype=bool) for _, name, k in self.metrics if name == "coverage"}
        discounts = 1.0 / np.log2(np.arange(2, self.k_max + 2))
        for b0 in range(0, len(users), self.batch):
            ub = users[b0:b0 + self.batch]
            scores = np.asarray(score_fn(ub), dtype=np.float64).copy()
            if scores.shape != (len(ub), n_items):
                raise ValueError(f"score_fn returned {scores.shape}, expected {(len(ub), n_items)}")
            if self.mask:
                for r, i in enumerate(range(b0, b0 + len(ub))):
                    scores[r, ti[starts[i]:ends[i]]] = -np.inf
            top = np.argpartition(-scores, self.k_max - 1, axis=1)[:, :self.k_max]
            top = np.take_along_axis(top, np.argsort(-np.take_along_axis(scores, top, axis=1), axis=1), axis=1)
            for k, cov in covered.items():
                cov[top[:, :k].ravel()] = True
            for r, u in enumerate(ub):
                relevant = rel_sets.get(int(u), set())
                hit = np.fromiter((i in relevant for i in top[r]), dtype=bool, count=self.k_max)
                row = {"user": int(u), "relevant": len(relevant)}
                for m, name, k in self.metrics:
                    k = int(k)
                    if name == "ndcg":
                        ideal = discounts[:min(len(relevant), k)].sum()
                        row[m] = (discounts[:k] * hit[:k]).sum() / ideal if ideal else np.nan
                    elif name == "recall":
                        row[m] = hit[:k].sum() / len(relevant) if relevant else np.nan
                    elif name == "hr":
                        row[m] = float(hit[:k].any()) if relevant else np.nan
                rows.append(row)
        per_user = pd.DataFrame(rows)
        out = {"users evaluated": int(len(per_user)), "users with a relevant held-out book": int((per_user["relevant"] > 0).sum()),
               "users_without_hits": self.without}
        for m, name, k in self.metrics:
            if name == "coverage":
                out[m] = float(covered[int(k)].mean())
                continue
            v = per_user[m]
            out[m] = float(v.fillna(0).mean() if self.without == "zero" else v.dropna().mean())
        return out, per_user
