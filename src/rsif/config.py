"""Run configuration: configs/S0.yaml with an arm's yaml merged on top.

Every parameter the code uses comes from here. Deferred parameters are null in the yaml:
- mode "final" refuses to build a config while any parameter is null;
- mode "dev" fills nulls from the files' dev_values sections and records each one it used.
A value that is still null in dev mode can only be read through require(), which names the missing decision.
"""

from __future__ import annotations

import copy
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

REPO = Path(__file__).resolve().parents[2]
MODES = ("dev", "final")


class DeferredValueError(RuntimeError):
    """A parameter needed by this step has not been decided yet."""


def platform_path(p: str) -> Path:
    """'C:/data/x' on Windows; '/mnt/c/data/x' under WSL or Linux, so one paths.yaml serves both."""
    if os.name != "nt" and re.match(r"^[A-Za-z]:[/\\]", p):
        return Path("/mnt") / p[0].lower() / p[3:].replace("\\", "/")
    return Path(p)


def merge(base: dict, over: dict) -> dict:
    """Deep merge: dicts merge key by key, anything else in `over` replaces `base`."""
    out = copy.deepcopy(base)
    for k, v in over.items():
        out[k] = merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else copy.deepcopy(v)
    return out


def _step(node: Any, key: str):
    """One level of a dotted path. Lists of dicts are addressed by their 'name' (e.g. filters.year_window)."""
    if isinstance(node, dict):
        return node[key]
    if isinstance(node, list):
        for item in node:
            if isinstance(item, dict) and item.get("name") == key:
                return item
    raise KeyError(key)


def get_path(d: dict, dotted: str):
    node = d
    for k in dotted.split("."):
        node = _step(node, k)
    return node


def set_path(d: dict, dotted: str, value):
    *parents, last = dotted.split(".")
    node = d
    for k in parents:
        node = _step(node, k)
    if last not in node:
        raise KeyError(f"{dotted}: dev value for a key that is not in the config")
    node[last] = value


def null_leaves(node: Any, prefix: str = "") -> list[str]:
    if isinstance(node, dict):
        return [p for k, v in node.items() for p in null_leaves(v, f"{prefix}{k}.")]
    if isinstance(node, list) and all(isinstance(i, dict) and "name" in i for i in node) and node:
        return [p for i in node for p in null_leaves(i, f"{prefix}{i['name']}.")]
    return [prefix[:-1]] if node is None else []


@dataclass
class RunConfig:
    arm: str
    mode: str
    values: dict
    dev_used: dict = field(default_factory=dict)
    unset: list = field(default_factory=list)
    data_root: Path = Path(".")
    artefacts_root: Path = Path(".")
    files: list = field(default_factory=list)

    @classmethod
    def load(cls, arm: str, mode: str = "dev", configs: Path = REPO / "configs") -> "RunConfig":
        if mode not in MODES:
            raise ValueError(f"mode must be one of {MODES}")
        s0 = yaml.safe_load((configs / "S0.yaml").read_text(encoding="utf-8"))
        armcfg = yaml.safe_load((configs / f"{arm}.yaml").read_text(encoding="utf-8"))
        dev = {**(s0.pop("dev_values", None) or {}), **(armcfg.pop("dev_values", None) or {})}
        values = merge(s0, armcfg)
        nulls = null_leaves(values)
        if mode == "final" and nulls:
            raise DeferredValueError("final run refused, these parameters are still undecided: " + ", ".join(nulls))
        used = {}
        if mode == "dev":
            for key in nulls:
                if dev.get(key) is not None:
                    set_path(values, key, dev[key])
                    used[key] = dev[key]
        paths = yaml.safe_load((configs / "paths.yaml").read_text(encoding="utf-8"))
        return cls(arm=arm, mode=mode, values=values, dev_used=used, unset=null_leaves(values),
                   data_root=platform_path(paths["data_root"]), artefacts_root=platform_path(paths["artefacts_root"]),
                   files=[configs / "S0.yaml", configs / f"{arm}.yaml", configs / "paths.yaml"])

    def get(self, dotted: str):
        """A value that may legitimately be null (e.g. no year window in dev mode)."""
        return get_path(self.values, dotted)

    def require(self, dotted: str):
        """A value this step cannot run without."""
        v = get_path(self.values, dotted)
        if v is None:
            raise DeferredValueError(f"'{dotted}' is not decided yet (null in configs, no dev value). "
                                     "See the deferred parameters in the contracts.")
        return v

    def snapshot(self) -> dict:
        return {"arm": self.arm, "mode": self.mode, "values": self.values,
                "dev_values_used": self.dev_used, "still_unset": self.unset}
