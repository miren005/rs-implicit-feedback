"""Training labels. This is the only part that changes between arms (S0 design principle).

A LabelPolicy turns training interactions into (user, item, target, weight). Shared rules live in the base class:
- label maturity (S0): interactions younger than `maturity_days` at the cutoff are immature;
  treatment "default" gives them the policy's default target, "downweight" multiplies their weight by `downweight`.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

import numpy as np
import pandas as pd

DAY = 86400.0


@dataclass
class Labelled:
    users: np.ndarray
    items: np.ndarray
    target: np.ndarray
    weight: np.ndarray
    immature: np.ndarray

    def summary(self) -> dict:
        return {"interactions": int(len(self.users)), "immature": int(self.immature.sum()),
                "mean target": float(self.target.mean()) if len(self.target) else None,
                "mean weight": float(self.weight.mean()) if len(self.weight) else None}


class LabelPolicy(ABC):
    name: str = ""
    default_target: float = 1.0

    def __init__(self, params: dict):
        self.params = params

    @abstractmethod
    def targets(self, train: pd.DataFrame, cutoff: float) -> np.ndarray:
        """Target per training interaction, using only behaviour before the cutoff."""

    def label(self, train: pd.DataFrame, users: np.ndarray, items: np.ndarray, cutoff: float,
              maturity_days: float, treatment: str, downweight: float | None = None) -> Labelled:
        target = self.targets(train, cutoff).astype(np.float32)
        weight = np.ones(len(train), dtype=np.float32)
        immature = ((cutoff - train["date_added"].to_numpy()) / DAY) < maturity_days
        if treatment == "default":
            target[immature] = self.default_target
        elif treatment == "downweight":
            if downweight is None:
                raise ValueError("downweight treatment needs labels.downweight")
            weight[immature] *= downweight
        else:
            raise ValueError(f"immature treatment must be 'default' or 'downweight', not {treatment!r}")
        return Labelled(users, items, target, weight, immature)


class AllPositive(LabelPolicy):
    """E1: every interaction the user physically did (shelve, read, rate, review) is a positive (target 1)."""
    name = "all_positive"

    def targets(self, train, cutoff):
        return np.ones(len(train), dtype=np.float32)


POLICIES = {p.name: p for p in [AllPositive]}
