"""Run records: results/<arm>/<run-id>/ with the resolved config, outputs and every hash needed to replicate."""

from __future__ import annotations

import hashlib
import json
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from .config import REPO, RunConfig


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


class RunRecorder:
    """Dev runs go to results/<arm>/<run-id>-dev/ (git-ignored, never reported); final runs to results/<arm>/<run-id>/."""

    def __init__(self, cfg: RunConfig, stage: str):
        self.cfg, self.stage = cfg, stage
        self.started = datetime.now(timezone.utc)
        self.run_id = self.started.strftime("%Y%m%d-%H%M%S") + f"-{stage}" + ("-dev" if cfg.mode == "dev" else "")
        self.out = REPO / "results" / cfg.arm / self.run_id
        self.out.mkdir(parents=True)
        self.inputs: dict = {}

    def table(self, name: str, df: pd.DataFrame):
        df.to_csv(self.out / f"{name}.csv", index=False)

    def json(self, name: str, obj):
        (self.out / f"{name}.json").write_text(json.dumps(obj, indent=2, default=str), encoding="utf-8")

    def input(self, label: str, path: Path, digest: str | None = None):
        self.inputs[label] = {"path": str(path), "sha256": digest or sha256(path)}

    def finish(self, extra: dict | None = None):
        code = sorted((REPO / "src" / "rsif").glob("*.py")) + sorted((REPO / "scripts").glob("run_arm.py"))
        meta = {"arm": self.cfg.arm, "stage": self.stage, "run_id": self.run_id, "mode": self.cfg.mode,
                "commit": git_commit(), "started": self.started.isoformat(timespec="seconds"),
                "seconds": round((datetime.now(timezone.utc) - self.started).total_seconds(), 1),
                "config": self.cfg.snapshot(), "inputs": self.inputs,
                "code_sha256": {str(p.relative_to(REPO)): sha256(p) for p in code + self.cfg.files},
                "platform": platform.platform(), "python": sys.version.split()[0],
                "numpy": np.__version__, "pandas": pd.__version__, **(extra or {})}
        self.json("run", meta)
        return meta
