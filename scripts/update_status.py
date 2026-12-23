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


def section(path: Path, heading: str) -> list[str]:
    """Lines under a `## heading` up to the next `## ` heading."""
    lines, inside = [], False
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            inside = line[3:].strip().lower() == heading.lower()
            continue
        if inside:
            lines.append(line)
    return lines


def open_questions(path: Path, contract_id: str) -> list[dict]:
    """Numbered items in a contract's Open questions section, verbatim (markdown bold removed).
    Indented lines under an item are joined onto it. Whether an item is answered is left to Miren."""
    items = []
    for line in section(path, "Open questions"):
        match = re.match(r"^(\d+)\.\s+(.*)", line)
        if match:
            items.append({"contract": contract_id, "n": int(match.group(1)), "text": match.group(2)})
        elif items and line.strip():
            items[-1]["text"] += " " + line.strip()
    for item in items:
        item["text"] = item["text"].replace("**", "").strip()
        item["file"] = f"contracts/{path.name}"
    return items


def reading_list() -> list[str]:
    """First column of each row in references/to-read.md."""
    path = REPO / "references" / "to-read.md"
    if not path.exists():
        return []
    rows = [l for l in path.read_text(encoding="utf-8").splitlines() if l.startswith("|")]
    return [r.split("|")[1].strip() for r in rows[2:]]  # skip header and separator


def main() -> None:
    paths = [p for p in sorted((REPO / "contracts").glob("*.md")) if not p.name.startswith(("_", "README"))]
    contracts = [front_matter(p) | {"file": f"contracts/{p.name}"} for p in paths]
    questions = [q for p, c in zip(paths, contracts) for q in open_questions(p, c.get("id", p.stem))]
    awaiting_approval = [
        {"contract": c.get("id"), "title": c.get("title"), "file": c["file"]}
        for c in contracts if c.get("status") == "draft"
    ]
    to_read = reading_list()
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
        # For Miren: things waiting on a decision or action.
        "awaiting_approval": awaiting_approval,
        "open_questions_count": len(questions),
        "open_questions": questions,
        "to_read": to_read,
    }
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(status, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(status, indent=2))


if __name__ == "__main__":
    main()
