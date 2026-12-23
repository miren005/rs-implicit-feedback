"""Run one arm (E1-E4) end to end, stage by stage.

    python scripts/run_arm.py --arm E1 --mode dev --stage data     # load, filter, split, label, sample: no model
    python scripts/run_arm.py --arm E1 --mode dev --stage train    # needs the backbone (S0 Q8)

Mode "dev" fills undecided parameters from dev_values (recorded, never reported); mode "final" refuses to run while
any parameter is undecided. Outputs go to results/<arm>/<run-id>/ (see src/rsif/tracking.py).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "src"))
from rsif.config import RunConfig  # noqa: E402
from rsif.data import FilterPipeline  # noqa: E402
from rsif.goodreads import load_interactions  # noqa: E402
from rsif.labels import POLICIES  # noqa: E402
from rsif.sampling import SAMPLERS  # noqa: E402
from rsif.split import GlobalTimeSplit  # noqa: E402
from rsif.tracking import RunRecorder, sha256  # noqa: E402


def log(msg: str):
    from datetime import datetime
    print(f"[{datetime.now():%H:%M:%S}] {msg}", flush=True)


def load_clean(cfg: RunConfig, rec: RunRecorder) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Raw file -> filters, cached under <data_root>/<cache_dir>/<key>.parquet keyed by input hash and filter config."""
    ds = cfg.require("dataset")
    raw = cfg.data_root / "raw" / ds["interactions_file"]
    digest = sha256(raw)
    if digest != ds["sha256"]:
        raise RuntimeError(f"{raw.name}: SHA-256 {digest} does not match configs/S0.yaml")
    rec.input("interactions", raw, digest)
    filters = cfg.require("filters")
    key = hashlib.sha256(json.dumps({"input": digest, "filters": filters}, sort_keys=True).encode()).hexdigest()[:16]
    cache = cfg.data_root / ds["cache_dir"]
    cache.mkdir(parents=True, exist_ok=True)
    data_path, log_path = cache / f"{key}.parquet", cache / f"{key}_filter_log.csv"
    if data_path.exists() and log_path.exists():
        log(f"cached clean data {data_path.name}")
        df, flog = pd.read_parquet(data_path), pd.read_csv(log_path)
    else:
        log(f"loading {raw.name}")
        df = load_interactions(raw, ds["chunk_rows"])
        context = {"d1_users_table": cfg.data_root / "processed" / "D1_users.csv.gz"}
        df, flog = FilterPipeline(filters, context).run(df)
        df.to_parquet(data_path, index=False)
        flog.to_csv(log_path, index=False)
        log(f"cached -> {data_path}")
    rec.input("clean data", data_path)
    return df, flog


def stage_data(cfg: RunConfig, rec: RunRecorder):
    df, flog = load_clean(cfg, rec)
    rec.table("01_filter_log", flog)
    s = GlobalTimeSplit.from_config(cfg).split(df)
    rec.table("02_split", s.describe())
    rec.json("02_split_dropped", {**s.dropped, "cutoff": pd.to_datetime(s.cutoff, unit="s", utc=True),
                                  "validation start": pd.to_datetime(s.validation_start, unit="s", utc=True),
                                  "train users": s.n_users, "train books": s.n_items})

    train = s.train
    tu, ti = GlobalTimeSplit.encode(train, s)
    policy = POLICIES[cfg.require("labels.policy")](cfg.require("labels"))
    rows = []
    for days in cfg.require("labels.maturity_days"):
        for treatment in cfg.require("labels.immature_treatments"):
            lab = policy.label(train, tu, ti, s.cutoff, days, treatment, cfg.get("labels.downweight"))
            rows.append({"policy": policy.name, "maturity days": days, "treatment": treatment, **lab.summary()})
    rec.table("03_labels", pd.DataFrame(rows))

    sampler = SAMPLERS[cfg.require("sampling.strategy")](cfg.require("sampling.ratio"), s.n_items, tu, ti)
    neg = sampler.sample(tu, np.random.default_rng(cfg.require("seeds")[0]))
    clash = int(sampler.is_known(np.repeat(tu, neg.shape[1]), neg.ravel()).sum())
    rec.json("04_sampling_check", {"strategy": sampler.name, "ratio": sampler.ratio, "positives": int(len(tu)),
                                   "negatives drawn": int(neg.size), "negatives that are training positives": clash})

    test = s.test
    hits = test.groupby("user_id", observed=True)["rating"].max()
    rec.json("05_test_users", {"test users": int(len(hits)),
                               "with a book rated >= min_rating": int((hits >= cfg.require("evaluation.hit_rule")["min_rating"]).sum()),
                               "users_without_hits rule": cfg.require("evaluation.users_without_hits")})
    log(f"data stage done: {len(df):,} clean records, train {len(train):,}, test {len(test):,}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", required=True)
    ap.add_argument("--mode", choices=["dev", "final"], default="dev")
    ap.add_argument("--stage", choices=["data", "train"], default="data")
    args = ap.parse_args()
    cfg = RunConfig.load(args.arm, args.mode)
    if args.stage == "train":
        cfg.require("model.backbone")        # stops here until S0 Q8 is decided
    rec = RunRecorder(cfg, args.stage)
    log(f"{args.arm} {args.mode} {args.stage} -> {rec.out}")
    if cfg.dev_used:
        log("dev values in use: " + ", ".join(f"{k}={v}" for k, v in cfg.dev_used.items()))
    stage_data(cfg, rec)
    rec.finish()


if __name__ == "__main__":
    main()
