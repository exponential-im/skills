"""Meetings → Exponential → Proposed time (decision 2026-11-29).

Two jobs, both run as the `claude` external agent through daily_worklog's CLI helpers:

1. import_granola(): the scheduled task fetches the day's Granola meetings with the
   Granola MCP and writes them to a JSON file; this imports each one as an
   Exponential Meeting, PRIVATE by default (the user's Personal workspace, no project),
   keyed `granola:<id>` so a re-run returns the existing meeting. A Meeting already
   recorded in Exponential at the same time (a "Meet:" recording of the same call)
   is not duplicated; it only gets its duration filled in.

2. log_meetings(): every Meeting the user attended on the day becomes one Proposed
   time entry (source `meeting`) on an Action keyed to the meeting. Placement:
   the meeting's own project (the user filed it → confidence high), else the same
   AI project pick as Claude sessions.

Input file for import_granola, one object per meeting:
    {"granolaId": "...", "title": "...", "startedAt": "2026-11-26T13:30:40+01:00",
     "minutes": 61, "summary": "markdown", "url": "https://notes.granola.ai/d/..."}
"""

from __future__ import annotations

import datetime as dt
import json
import os
import tempfile

import daily_worklog as w

MATCH_WINDOW = dt.timedelta(minutes=15)
MAX_FALLBACK = dt.timedelta(hours=4)
# A recording shorter than this is a note, not a meeting worth time.
MIN_MINUTES = 2


def _settings():
    return w.PLACEMENTS.get("meetings", {})


def _parse(ts):
    return dt.datetime.fromisoformat(ts.replace("Z", "+00:00")) if ts else None


def visible_meetings():
    data = w.cli_json(["meetings", "list"]) or {}
    return data.get("meetings", data if isinstance(data, list) else [])


def _attended(meeting) -> bool:
    if (meeting.get("sessionId") or "").startswith("granola:"):
        return True  # imported for the user by this routine
    emails = {e.lower() for e in _settings().get("selfEmails", [])}
    return any((p.get("email") or "").lower() in emails for p in meeting.get("participants") or [])


def meeting_window(meeting):
    """(start, end) of a meeting, or None when its end can't be known."""
    start = _parse(meeting.get("meetingDate"))
    if not start:
        return None
    if meeting.get("durationSeconds"):
        return start, start + dt.timedelta(seconds=meeting["durationSeconds"])
    # A live recording lands right after it ends: createdAt is a fair end when
    # it follows the start closely. Imports land days later and are skipped.
    created = _parse(meeting.get("createdAt"))
    if created and dt.timedelta(minutes=5) <= created - start <= MAX_FALLBACK:
        return start, created
    return None


# ------------------------------------------------------------------ import


OFF = ("meetings are off: set meetings.enabled to true in placements.json to turn them on "
       "(they send meeting text to the AI pick and can file titles in shared workspaces)")


def enabled():
    return _settings().get("enabled") is True


def import_granola(path, dry_run=False):
    if not enabled():
        return [("(none)", OFF, None)]
    items = json.load(open(path))
    existing = visible_meetings()
    by_external = {m.get("sessionId"): m for m in existing if m.get("sessionId")}
    results = []
    for item in items:
        external = f"granola:{item['granolaId']}"
        start = _parse(item["startedAt"])
        minutes = int(item.get("minutes") or 0)
        if external in by_external:
            results.append((item["title"], "already imported", by_external[external]["id"]))
            continue
        twin = next(
            (m for m in existing
             if _attended(m) and _parse(m.get("meetingDate"))
             and abs(_parse(m["meetingDate"]) - start) <= MATCH_WINDOW),
            None,
        )
        if twin:
            outcome = "recorded in Exponential already"
            if not twin.get("durationSeconds") and minutes > 0 and not dry_run:
                w.run_cli(["meetings", "update", "--id", twin["id"], "--duration-minutes", str(minutes)])
                outcome += " — duration filled in"
            results.append((item["title"], outcome, twin["id"]))
            continue
        if minutes < MIN_MINUTES:
            results.append((item["title"], f"skipped: {minutes} min recording", None))
            continue
        if dry_run:
            results.append((item["title"], "would import (private)", None))
            continue
        summary = (item.get("summary") or "").strip()
        with tempfile.TemporaryDirectory() as tmp:
            notes = os.path.join(tmp, "notes.md")
            transcript = os.path.join(tmp, "transcript.md")
            with open(notes, "w") as fh:
                fh.write(summary or "(no summary)")
            with open(transcript, "w") as fh:
                fh.write(f"Imported from Granola — the full transcript stays there: {item.get('url', '')}\n\n"
                         + (summary or item["title"]))
            created = w.cli_json([
                "meetings", "create", "-t", item["title"][:200],
                "--date", start.isoformat(),
                "--duration-minutes", str(minutes),
                "--external-id", external,
                "--workspace", _settings().get("privateWorkspace", w.WORKSPACE),
                "--notes-file", notes, "--transcript-file", transcript,
            ]) or {}
        meeting = created.get("meeting", created)
        results.append((item["title"], "imported (private)", meeting.get("id")))
    return results


# --------------------------------------------------------------------- time


def _cli_takes_meeting_source():
    proc = w.run_cli(["time", "log", "--help"], check=False)
    return "meeting" in (proc.stdout + proc.stderr)


def log_meetings(day, directories, args):
    """One Proposed entry per attended Meeting that started on `day`."""
    if not enabled():
        return [], OFF
    if not _cli_takes_meeting_source():
        return [], "CLI too old for the meeting time source (needs exponential-cli 1.41.0+)"
    records = []
    for meeting in visible_meetings():
        window = meeting_window(meeting)
        if not window or not _attended(meeting):
            continue
        start, end = window
        if start.astimezone(w.TZ).date() != day:
            continue
        records.append(_log_one(meeting, start, end, directories, args))
    return records, None


def _log_one(meeting, start, end, directories, args):
    workspace = (meeting.get("workspace") or {}).get("slug") or meeting.get("workspaceId")
    private = workspace == _settings().get("privateWorkspace")
    placed = w.PLACEMENTS.get("meetings", {}).get("placed", {}).get(meeting["id"]) or {}
    if placed.get("ticket") or placed.get("project"):
        # Placed by hand: never re-resolve it, and never file the meeting itself
        # (filing shares a private meeting with the project's team).
        kind = "ticket" if placed.get("ticket") else "project"
        resolution = {"kind": kind, "id": placed[kind], "confidence": "high",
                      "label": placed.get("label", placed[kind]), "how": "placements.json"}
        workspace = placed.get("workspace", workspace)
    elif meeting.get("projectId") and not private:
        resolution = {"kind": "project", "id": meeting["projectId"], "confidence": "high",
                      "label": (meeting.get("project") or {}).get("name", meeting["projectId"]),
                      "how": "the meeting's own project"}
    else:
        # The list has no notes; the summary is what tells the AI what it was about.
        detail = {}
        try:
            detail = w.cli_json(["meetings", "get", meeting["id"]]) or {}
            detail = detail.get("meeting", detail)
        except RuntimeError:
            pass
        evidence = "\n\n".join(
            t for t in (meeting.get("description"), detail.get("notes"), detail.get("summary")) if t
        )[:3000]
        pseudo = {"sessionId": meeting["id"], "title": meeting.get("title"),
                  "openingTexts": [evidence], "cwd": None, "branch": None, "prUrl": None}
        picked = None
        if not args.no_ai:
            try:
                picked = w.ai_place(pseudo, workspace or w.WORKSPACE, "default", directories)
            except Exception as exc:  # the AI is a nicety
                picked = {"kind": "none", "how": f"AI failed: {str(exc)[:100]}", "label": None}
        resolution = picked or {"kind": "none", "how": "no project", "label": None}
        if resolution["kind"] != "none":
            workspace = resolution.get("workspace", workspace)
        resolution.setdefault("confidence", "none")

    upsert = ["actions", "upsert", "--source-type", "exponential-meeting", "--source-id", meeting["id"],
              "-t", (meeting.get("title") or "Meeting")[:80], "--workspace", workspace or w.WORKSPACE]
    if resolution["kind"] in ("project", "ticket"):
        upsert += [f"--{resolution['kind']}", resolution["id"]]
    record = {"title": meeting.get("title"), "start": start, "end": end, "resolution": resolution,
              "workspace": workspace}
    if args.dry_run:
        record["outcomes"] = {"would log": 1}
        return record
    action = (w.cli_json(upsert) or {})
    action = action.get("action", action)
    entry = {"actionId": action["id"], "startedAt": start.isoformat(), "endedAt": end.isoformat(),
             "source": "meeting", "sourceRef": f"meeting:{meeting['id']}", "note": "Meeting"}
    entry = w.with_confidence([entry], resolution)[0]
    logged = w.run_cli(["time", "log", "--from-file", "-", "--json"], stdin=json.dumps([entry]))
    record["outcomes"] = w.tally_outcomes(logged.stdout.strip())
    return record
