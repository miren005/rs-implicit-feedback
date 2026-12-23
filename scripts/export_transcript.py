"""Copy Miren's messages and Claude's replies from a Claude Code session into transcripts/ (git-ignored).

Run by a Stop hook after every reply (hook JSON on stdin gives transcript_path and session_id), or by hand:
    python scripts/export_transcript.py <path-to-session.jsonl>
Output: transcripts/<YYYY-MM-DD>/<session-id-8>.md, one file per session per local day, appended as the session
goes on. Only the human messages and Claude's visible text replies are copied: no tool calls, tool output or thinking.
Progress per session is kept in transcripts/.state.json (byte offset), so each run only reads what is new.
"""

import json
import re
import sys
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
OUT = REPO / "transcripts"
STATE = OUT / ".state.json"
TAGS = re.compile(r"<(system-reminder|ide_[a-z_]+|command-[a-z-]+|local-command-[a-z-]+)\b[^>]*>.*?</\1>", re.S)


def text_of(content) -> str:
    if isinstance(content, str):
        parts = [content]
    else:
        parts = [b.get("text", "") for b in content or [] if isinstance(b, dict) and b.get("type") == "text"]
    return TAGS.sub("", "\n\n".join(parts)).strip()


def local_time(ts: str) -> datetime:
    return datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone()


def export(path: Path, session: str):
    OUT.mkdir(exist_ok=True)
    state = json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {}
    offset = state.get(session, 0)
    if path.stat().st_size < offset:   # file replaced or rewritten: start again
        offset = 0
    blocks: dict[str, list[str]] = {}
    with open(path, "rb") as fh:
        fh.seek(offset)
        for raw in fh:
            if not raw.endswith(b"\n"):       # incomplete last line: pick it up next time
                break
            offset += len(raw)
            if b'"type":"user"' not in raw and b'"type":"assistant"' not in raw:
                continue
            d = json.loads(raw)
            if d.get("isSidechain") or d.get("isMeta") or d.get("isCompactSummary") or "timestamp" not in d:
                continue
            msg = d.get("message") or {}
            if d.get("type") == "user":
                if (d.get("origin") or {}).get("kind") != "human" and d.get("turnOrigin") != "human":
                    continue
                who = "Miren"
            elif d.get("type") == "assistant":
                who = "Claude"
            else:
                continue
            text = text_of(msg.get("content"))
            if not text:
                continue
            t = local_time(d["timestamp"])
            blocks.setdefault(t.strftime("%Y-%m-%d"), []).append(f"### {who} · {t:%H:%M}\n\n{text}\n")
    for day, items in blocks.items():
        f = OUT / day / f"{session[:8]}.md"
        f.parent.mkdir(exist_ok=True)
        new = not f.exists()
        with open(f, "a", encoding="utf-8") as out:
            if new:
                out.write(f"# Session {session[:8]} · {day}\n\nSource: `{path.name}`. Human messages and Claude's replies only.\n\n")
            out.write("\n".join(items) + "\n")
    state[session] = offset
    STATE.write_text(json.dumps(state, indent=1), encoding="utf-8")


def main():
    if len(sys.argv) > 1:
        p = Path(sys.argv[1])
        export(p, p.stem)
        return
    hook = json.loads(sys.stdin.read() or "{}")
    if hook.get("transcript_path"):
        export(Path(hook["transcript_path"]), hook.get("session_id") or Path(hook["transcript_path"]).stem)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:      # never block the session over a transcript copy
        print(f"export_transcript: {e}", file=sys.stderr)
