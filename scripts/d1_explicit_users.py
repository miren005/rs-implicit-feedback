"""DD-03 evidence: users with at least one explicit interaction (rating or review), from the D1 users table.

Run:  python scripts/d1_explicit_users.py
Reads <data_root>/processed/D1_users.csv.gz (written by scripts/d1_users.py, contract D1) and writes
results/D1/<run-id>-explicit/. No pass over the raw files. Numbers only, no interpretation.

Explicit = rated (rating > 0) or reviewed (non-empty review_text_incomplete), as defined in D1.
The D1 table counts all records, before DD-01 drops invalid ones. Users whose explicit interactions might all
sit in invalid records are bounded below (see section 2), and the exact figure needs a pass over valid records only.
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import yaml

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
from d0_profile import Report, git_commit, sha256  # noqa: E402

PATHS = yaml.safe_load((REPO / "configs" / "paths.yaml").read_text(encoding="utf-8"))
D1CFG = yaml.safe_load((REPO / "configs" / "D1.yaml").read_text(encoding="utf-8"))
TABLE = Path(PATHS["data_root"]) / "processed" / D1CFG["users_table"]
TYPES = ["interactions", "read", "rated", "reviewed", "valid"]


def main():
    started = datetime.now(timezone.utc)
    run_id = started.strftime("%Y%m%d-%H%M%S")
    out = REPO / "results" / "D1" / f"{run_id}-explicit"
    out.mkdir(parents=True)

    t = pd.read_csv(TABLE, compression="gzip", index_col=0)
    t["invalid"] = t["interactions"] - t["valid"]
    explicit = (t["rated"] > 0) | (t["reviewed"] > 0)
    kept, dropped = t[explicit], t[~explicit]

    rep = Report(out)
    rows = []
    for name, df in [("all users", t), ("kept: >= 1 rating or review", kept), ("removed: no rating and no review", dropped)]:
        rows.append({"group": name, "users": len(df), **{c: int(df[c].sum()) for c in TYPES}})
    tab = pd.DataFrame(rows)
    tab["share of users"] = (tab["users"] / len(t)).round(4)
    tab["share of interactions"] = (tab["interactions"] / t["interactions"].sum()).round(4)
    rep.add(1, "Users with and without explicit interactions (all records, before DD-01)", tab, "explicit_split",
            "Counts are sums over users of the D1 per-user columns. 'valid' = records passing the DD-01 checks, so "
            "the 'valid' column of the kept row is the number of records left after DD-01 and DD-03, given the "
            "kept-user set (see section 2 for how far that set can move under DD-01).")

    # Bounds on the kept-user set once invalid records are dropped first (DD-01).
    safe = explicit & ((t["invalid"] == 0) | (t["rated"] > t["invalid"]) | (t["reviewed"] > t["invalid"]))
    at_risk = explicit & ~safe
    rep.add(2, "Kept users if DD-01 is applied first (bounds)", pd.DataFrame([
        ("upper bound: kept on all records", int(explicit.sum())),
        ("lower bound: certain to keep a valid rating or review", int(safe.sum())),
        ("at risk: every explicit record could be among the invalid ones", int(at_risk.sum())),
        ("valid records of at-risk users", int(t.loc[at_risk, "valid"].sum())),
    ], columns=["quantity", "count"]), "dd01_bounds",
        "A user is certain to keep an explicit interaction if they have no invalid records, or more ratings (or "
        "more reviews) than invalid records. The exact count needs a pass over valid records only.")

    qs = [0, .25, .5, .75, .9, .99, 1]
    rep.add(3, "Kept users: explicit and total interactions per user", pd.DataFrame({
        "statistic": ["min", "p25", "median", "p75", "p90", "p99", "max", "mean"],
        **{c: [*kept[c].quantile(qs).tolist(), kept[c].mean()] for c in ["rated", "reviewed", "interactions"]},
    }), "kept_per_user")

    gcols = [c for c in t.columns if c.startswith("genre: ")]
    rep.add(4, "Users per genre file, before and after", pd.DataFrame([
        (c.replace("genre: ", ""), int((t[c] > 0).sum()), int((kept[c] > 0).sum()),
         int(t[c].sum()), int(kept[c].sum())) for c in gcols],
        columns=["genre", "users before", "users kept", "genre rows before", "genre rows of kept users"]),
        "per_genre", "Genre rows are all records in that genre file (genre files were not checked for validity).")

    scripts = ["scripts/d1_explicit_users.py", "scripts/d0_profile.py", "configs/D1.yaml"]
    meta = {"decision": "DD-03", "run_id": f"{run_id}-explicit", "commit": git_commit(),
            "started": started.isoformat(timespec="seconds"),
            "input": {"file": str(TABLE), "sha256": sha256(TABLE), "rows": len(t),
                      "produced_by": "results/D1/20261222-130145 (scripts/d1_users.py)"},
            "rule": "keep user if rated > 0 or reviewed > 0 (D1 definitions)",
            "code_sha256": {s: sha256(REPO / s) for s in scripts},
            "python": sys.version.split()[0], "pandas": pd.__version__}
    (out / "run.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    rep.write(f"# DD-03 evidence: users with explicit interactions\n\nRun `{meta['run_id']}`, commit `{meta['commit']}`. "
              f"Input: D1 users table `{TABLE}` (SHA-256 `{meta['input']['sha256']}`). Descriptive only.")
    print(out)


if __name__ == "__main__":
    main()
