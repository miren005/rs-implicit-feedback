"""Write status/masters-status.json: a read-only summary of the repo for the life dashboard.

Run from anywhere:  python scripts/update_status.py
Standard library only. Every field is computed from files in this repo; nothing is typed in by hand.
A field that cannot be computed yet is null, never a guess.
"""

import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
OUT = REPO / "status" / "masters-status.json"
STATUSES = ["draft", "approved", "running", "done"]


def front_matter(path: Path) -> dict:
    """Read the simple `key: value` YAML front matter at the top of a contract."""
    text = path.read_text(encoding="utf-8")
    match = re.match(r"^---\s*\n(.*?)\n---", text, re.S)
    if not match:
        return {}
    fields = {}
    for line in match.group(1).splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            fields[key.strip()] = value.split("#", 1)[0].strip()
    return fields


def git_commit() -> str | None:
    try:
        return subprocess.run(
            ["git", "-C", str(REPO), "rev-parse", "--short", "HEAD"],
            capture_output=True, text=True, check=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def main() -> None:
    contracts = [
        front_matter(p) for p in sorted((REPO / "contracts").glob("*.md"))
        if not p.name.startswith(("_", "README"))
    ]
    by_status = {s: sum(c.get("status") == s for c in contracts) for s in STATUSES}
    arms = [c for c in contracts if c.get("id", "").startswith("E")]

    # A finished run is a folder under results/ that holds a metrics.json.
    runs_done = len(list((REPO / "results").glob("**/metrics.json")))

    bib = REPO / "references" / "library.bib"
    refs = len(re.findall(r"^@\w+\s*\{", bib.read_text(encoding="utf-8"), re.M)) if bib.exists() else 0

    status = {
        "updated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "commit": git_commit(),
        "contracts": {"total": len(contracts), **by_status},
        "arms_done": sum(c.get("status") == "done" for c in arms),
        "arms_total": len(arms),
        "runs_done": runs_done,
        "runs_total": None,  # set once approved contracts fix seeds per arm
        "refs": refs,
        "paper_pages": None,  # needs a compiled PDF; papers compile on Overleaf for now
        "thesis_pages": None,
    }
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(status, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(status, indent=2))


if __name__ == "__main__":
    main()
