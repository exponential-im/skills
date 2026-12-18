#!/usr/bin/env python3
"""Print the last report of every open Claude desktop session, as JSON.

The desktop app keeps one metadata file per session, and Claude Code keeps one
transcript per session. This script joins the two, so a sweep reads all last
reports in one call. It reads files only. It changes nothing.

Usage:
    python3 last_reports.py [--limit N]

Output: one JSON object with
    openTotal   number of open (not archived) sessions on this machine
    sessions    the N most recent, newest first (default: all)

Exit code 2 means the app's session folder was not found. The caller then
reads each session with the app's own tools.
"""

from __future__ import annotations

import argparse
import datetime
import glob
import json
import os
import re
import subprocess
import sys
from pathlib import Path

HOME = Path.home()
APP_DIRS = [
    HOME / "Library" / "Application Support" / "Claude" / "claude-code-sessions",
    HOME / ".config" / "Claude" / "claude-code-sessions",
    Path(os.environ.get("APPDATA", "")) / "Claude" / "claude-code-sessions",
]
TRANSCRIPTS = HOME / ".claude" / "projects"
TEXT_LIMIT = 400


def one_line(text: str | None) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def iso(ms: int | float | str | None) -> str | None:
    try:
        stamp = datetime.datetime.fromtimestamp(int(ms) / 1000, datetime.timezone.utc)
    except (TypeError, ValueError, OverflowError, OSError):
        return None
    return stamp.strftime("%Y-%m-%dT%H:%M:%SZ")


def git(cwd: str, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", cwd, *args], capture_output=True, text=True, check=False
    )


def worktree_state(cwd: str) -> dict | None:
    """The three checks of step 4, for a session whose folder is a worktree."""
    if "/.claude/worktrees/" not in cwd.replace("\\", "/"):
        return None
    if not os.path.isdir(cwd):
        return {"exists": False}
    dirty = git(cwd, "status", "--porcelain").stdout.strip().splitlines()
    upstream = git(cwd, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}")
    has_upstream = upstream.returncode == 0
    unpushed = []
    if has_upstream:
        unpushed = git(cwd, "log", "--oneline", "@{u}..").stdout.strip().splitlines()
    return {
        "exists": True,
        "uncommittedFiles": len(dirty),
        "hasUpstream": has_upstream,
        "unpushedCommits": len(unpushed),
    }


def last_report(path: str) -> dict:
    """The last wrap-up recap, its question, and the last plain text."""
    report = {"recap": None, "ask": None, "blocked": False, "reportAt": None, "lastText": None}
    with open(path, errors="replace") as handle:
        for line in handle:
            if '"assistant"' not in line:
                continue
            try:
                record = json.loads(line)
            except ValueError:
                continue
            if record.get("type") != "assistant" or record.get("isSidechain"):
                continue
            for block in (record.get("message") or {}).get("content") or []:
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "tool_use" and str(block.get("name", "")).endswith("wrap_up"):
                    data = block.get("input") or {}
                    report["recap"] = one_line(data.get("recap"))[:TEXT_LIMIT] or None
                    report["ask"] = one_line(data.get("ask"))[:TEXT_LIMIT] or None
                    report["blocked"] = bool(data.get("blocked"))
                    report["reportAt"] = record.get("timestamp")
                elif block.get("type") == "text" and one_line(block.get("text")):
                    report["lastText"] = one_line(block["text"])[-TEXT_LIMIT:]
                    if not report["recap"]:
                        report["reportAt"] = record.get("timestamp")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--limit", type=int, default=0, help="only the N most recent sessions")
    args = parser.parse_args()

    app_dir = next((d for d in APP_DIRS if d.is_dir()), None)
    if app_dir is None:
        print("session folder of the Claude desktop app not found", file=sys.stderr)
        return 2

    transcripts = {}
    for path in glob.glob(str(TRANSCRIPTS / "*" / "*.jsonl")):
        transcripts.setdefault(os.path.basename(path)[: -len(".jsonl")], path)

    metas = []
    for path in glob.glob(str(app_dir / "*" / "*" / "local_*.json")):
        try:
            with open(path) as handle:
                meta = json.load(handle)
        except (OSError, ValueError):
            continue
        if meta.get("isArchived") or not meta.get("sessionId"):
            continue
        metas.append(meta)
    metas.sort(key=lambda m: m.get("lastActivityAt") or 0, reverse=True)

    rows = []
    for meta in metas[: args.limit] if args.limit > 0 else metas:
        cwd = meta.get("cwd") or ""
        row = {
            "sessionId": meta["sessionId"],
            "title": meta.get("title"),
            "lastActivityAt": iso(meta.get("lastActivityAt")),
            "cwd": cwd,
            "scheduled": bool(meta.get("scheduledTaskId")),
            "worktree": worktree_state(cwd),
            "recap": None,
            "ask": None,
            "blocked": False,
            "reportAt": None,
            "lastText": None,
        }
        transcript = transcripts.get(meta.get("lastAssistantCliSessionId")) or transcripts.get(
            meta.get("cliSessionId")
        )
        if transcript:
            row.update(last_report(transcript))
        rows.append(row)

    json.dump({"openTotal": len(metas), "sessions": rows}, sys.stdout, indent=1)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
