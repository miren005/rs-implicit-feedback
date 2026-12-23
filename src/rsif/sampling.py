"""Negative sampling: books a user has not interacted with in training, drawn as negatives (E1 Q2 is still open, so
strategy and ratio are config parameters)."""

from __future__ import annotations

from abc import ABC, abstractmethod

import numpy as np


class NegativeSampler(ABC):
    name: str = ""

    def __init__(self, ratio: int, n_items: int, users: np.ndarray, items: np.ndarray):
        self.ratio, self.n_items = int(ratio), n_items
        self.known = np.unique(users.astype(np.int64) * n_items + items)   # sorted (user, item) codes seen in training

    def is_known(self, users: np.ndarray, items: np.ndarray) -> np.ndarray:
        codes = users.astype(np.int64) * self.n_items + items
        pos = np.clip(np.searchsorted(self.known, codes), 0, len(self.known) - 1)
        return self.known[pos] == codes

    @abstractmethod
    def sample(self, users: np.ndarray, rng: np.random.Generator) -> np.ndarray:
        """Negatives for each row of `users`: shape (len(users), ratio)."""


class UniformSampler(NegativeSampler):
    """Every book the user has not interacted with is equally likely. Rejection sampling until none is known."""
    name = "uniform"

    def sample(self, users, rng):
        u = np.repeat(users, self.ratio)
        neg = rng.integers(0, self.n_items, size=len(u))
        bad = self.is_known(u, neg)
        while bad.any():
            neg[bad] = rng.integers(0, self.n_items, size=int(bad.sum()))
            bad[bad] = self.is_known(u[bad], neg[bad])
        return neg.reshape(len(users), self.ratio)


SAMPLERS = {s.name: s for s in [UniformSampler]}
