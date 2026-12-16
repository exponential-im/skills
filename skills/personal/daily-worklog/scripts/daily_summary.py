#!/usr/bin/env python3
"""End-of-day summary — the 18:00 shutdown, built on the Daily worklog.

1. Runs the worklog for TODAY (idempotent), so /time is current tonight
   instead of tomorrow at 07:00.
2. Prints a short plain-text summary from Exponential's own day report —
   the same numbers /time shows — for the scheduled task to email.

No mapping of its own: placement is the worklog's job (SKILL.md). Every
Exponential call runs as the `claude` external agent.

    python3 ~/.claude/skills/daily-worklog/scripts/daily_summary.py [--date YYYY-MM-DD]
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
import zoneinfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from daily_worklog import TZ  # noqa: E402  same day boundary as the worklog
AGENT_HOME = os.path.expanduser(os.environ.get("DAILY_WORKLOG_AGENT_HOME", "~/.config/agent-homes/claude"))
WORKLOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "daily_worklog.py")


def hm(minutes: int) -> str:
    return f"{minutes // 60}h {minutes % 60:02d}m"


def day_report(day: dt.date) -> dict:
    proc = subprocess.run(
        ["exponential", "time", "report", "--date", day.isoformat()],
        env=dict(os.environ, HOME=AGENT_HOME), capture_output=True, text=True,
    )
    out = proc.stdout
    if proc.returncode != 0 or "{" not in out:
        raise RuntimeError(f"time report failed: {(proc.stderr or out).strip()[:300]}")
    return json.loads(out[out.index("{"):])


def summarise(day: dt.date, report: dict, worklog_ok: bool) -> str:
    entries = report.get("entries", [])
    lines = [f"Daily work summary – {day.isoformat()}", ""]
    lines.append(
        f"{hm(report.get('attentionMinutes', 0))} attention · "
        f"{hm(report.get('agentRunMinutes', 0))} agent-run"
    )
    lines.append("")

    by_product = [p for p in report.get("byProduct", []) if p.get("minutes", 0) > 0]
    if by_product:
        lines.append("By product")
        for p in sorted(by_product, key=lambda p: -p["minutes"]):
            lines.append(f"  {hm(p['minutes']):>8}  {p.get('name') or 'Unassigned'}")
        lines.append("")

    actions = [a for a in report.get("byAction", []) if a.get("minutes", 0) > 0]
    if actions:
        lines.append("Top actions")
        for a in sorted(actions, key=lambda a: -a["minutes"])[:8]:
            where = a.get("projectName") or (f"#{a['ticket']['number']}" if a.get("ticket") else "Unassigned")
            lines.append(f"  {hm(a['minutes']):>8}  {(a.get('name') or 'Untitled')[:60]}  [{where}]")
        lines.append("")

    worklog = [e for e in entries if e.get("source") == "claude-desktop"]
    unassigned = [e for e in worklog if not e.get("ticket") and not e.get("projectId")]
    proposed = report.get("proposedCount", 0)
    lines.append("Needs you")
    lines.append(f"  {proposed} proposed entries; {len(unassigned)} worklog entries Unassigned — place them on /time")
    forgotten = [e for e in entries if "forgotten-timer" in (e.get("flags") or [])]
    for e in forgotten:
        lines.append(f"  Forgotten Timer? {(e.get('actionName') or 'Untitled')[:60]} — fix it on /time")
    if not worklog_ok:
        lines.append("  The worklog run for today reported a failure; tomorrow's 07:00 run will retry.")
    lines.append("")
    lines.append("https://www.exponential.im/time")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="End-of-day summary from the Daily worklog")
    parser.add_argument("--date", help="YYYY-MM-DD (local); default today")
    args = parser.parse_args()
    day = dt.date.fromisoformat(args.date) if args.date else dt.datetime.now(TZ).date()

    run = subprocess.run([sys.executable, WORKLOG, "--date", day.isoformat()], capture_output=True, text=True)
    worklog_ok = run.returncode == 0

    try:
        report = day_report(day)
    except RuntimeError as exc:
        print(f"Daily work summary – {day.isoformat()}\n\nCould not read the day report: {exc}")
        return 1
    if not report.get("entries"):
        print(f"Daily work summary – {day.isoformat()}\n\nNothing recorded today.")
        return 0
    print(summarise(day, report, worklog_ok))
    return 0 if worklog_ok else 1


if __name__ == "__main__":
    sys.exit(main())
