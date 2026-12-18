---
name: daily-worklog
description: Read yesterday's Claude Desktop / Claude Code conversations on this machine and write them into Exponential as Proposed time — one Action per conversation, one entry per Worklog segment. Use when running the morning worklog, backfilling a past day's time, or checking what yesterday's sessions would log.
---

# Daily worklog

Turns yesterday's conversations on this machine into **Proposed time** in Exponential,
so `/time` shows the day without anybody having pressed start on a Timer.

Vocabulary (Worklog segment, Proposed time, Agent-run time, Unassigned time) is in
`CONTEXT.md` → "Time" in the Exponential app repo. Spec: the Agent PRD of the Daily
worklog feature in Exponential → "The routine (outside the app)".

## Run it

```bash
python3 ~/.claude/skills/daily-worklog/scripts/daily_worklog.py
```

| Flag | Meaning |
| --- | --- |
| *(none)* | yesterday, in the configured timezone |
| `--date YYYY-MM-DD` | run for another day |
| `--dry-run` | print the planned upserts and the batch JSON, write nothing (still asks Jev — read-only) |
| `--no-ai` | skip the AI project pick |
| `--meetings-only` | log only the day's attended Meetings and leave the Claude conversations alone. Use it to backfill meetings into days already logged: re-running a whole old day can double-count fork entries and clear hand placements |
| `--summary` | end-of-day: log today (or `--date`), then print the short summary the 18:00 task emails (`scripts/daily_summary.py`) |

Exit code is non-zero if any conversation failed; the others still get written.
Print the script's output as the report — it already ends with
`exponential time report` and a one-paragraph summary.

## Setup

The skill holds no personal data. Everything personal lives in a **data folder**,
`~/.config/daily-worklog/` (override with `DAILY_WORKLOG_HOME`), never in the repo:

| File | What |
| --- | --- |
| `placements.json` | settings and every hand placement (below) |
| `resolved.json` | each session's last good match; the script writes it |
| `ignored-sessions.txt` | session ids never to log, one per line |

Settings in `placements.json`:

| Key | Meaning |
| --- | --- |
| `defaultWorkspace` | **required**: the workspace slug a conversation falls back to |
| `timezone` | IANA zone where a day starts, e.g. `Europe/Lisbon` (default: this machine's) |
| `aiWorkspaces` | workspaces the AI pick may choose from when only a folder or the default chose one (default: `[defaultWorkspace]`) |
| `paths`, `repos`, `prOrgs` | workspace by folder prefix, repo name, PR org |
| `meetings.selfEmails`, `meetings.privateWorkspace` | who you are in meeting invites; where imported meetings go |
| `sessions` | hand placements per session id |
| `meetings.enabled` | `true` turns meetings on; **off by default**, because the AI pick reads meeting text and a meeting title can land in a shared workspace |
| `meetings.placed` | hand placements per Exponential meeting id, same shape as `sessions` |

The agent's CLI login lives in `~/.config/agent-homes/claude` (override with
`DAILY_WORKLOG_AGENT_HOME`). Granola imports are written to `inbox/` in the skill folder,
which git ignores.

## Identity — non-negotiable

Every Exponential call runs as the `claude` external agent:

```bash
HOME=~/.config/agent-homes/claude exponential ...
```

The script does this itself for every call. Never use the user's personal CLI login:
under the agent key the server owns the entries **as the user** with the agent recorded
as author, forces them to `PROPOSED`, and refuses `time confirm` — confirming the day
is the user's to do on `/time`.

## What it does, per conversation

1. **Find the conversations.** Transcripts are JSONL at
   `~/.claude/projects/<project-dir>/<sessionId>.jsonl`. Claude Desktop keeps a
   metadata record per session — title, `cliSessionId`, cwd — under
   `~/Library/Application Support/Claude/claude-code-sessions/` and
   `.../local-agent-mode-sessions/`; those are joined to the transcript by
   `cliSessionId`, which is the `<sessionId>` used everywhere below.
   A conversation with no human turns on the day is skipped.

   A turn counts as human only when `origin.kind == "human"`, it is not a sidechain
   (sub-agent) message, it is not a tool result, and it survives stripping
   `<system-reminder>` and command wrappers. A **scheduled task's injected prompt is
   recorded with `origin.kind == "human"` but nobody was at the keyboard**, so it is
   excluded — otherwise unattended automation (this routine included) would book
   itself as the user's attention hours.

2. **Pick the workspace**, first hit wins: `placements.json` session → `placements.json`
   `repos` → the repo's `issue-tracker.md` → the PR's GitHub org (`prOrgs`) → longest
   folder prefix (`paths`, e.g. `~/code/acme` → acme) → `defaultWorkspace`. Sessions started in
   a parent folder like `~/code/acme` used to fall through to the default workspace, where no acme
   ticket could ever match.

3. **Resolve where it belongs**, first hit wins. Each result carries a **confidence**:

   | # | Rule | Result | Confidence |
   | --- | --- | --- | --- |
   | a | `.exponential/current-ticket` marker in the session's repo | `--ticket` | high |
   | b | one ticket number named explicitly: `#1717` or `[geo1709]` in the title, a title ending in the number, a worktree named `1687-…` / `…-wt-1369`, a branch named `1687-…` | `--ticket` | high |
   | c | one ticket shortId in the title (`deep.moon`) | `--ticket` | high |
   | d | the session's git branch (not HEAD/main/dev…) on exactly one ticket | `--ticket` | high in a worktree, **medium** in a main checkout |
   | e | the session's PR URL on exactly one ticket | `--ticket` | **medium** (often a PR it only read) |
   | f | the repo's `issue-tracker.md` product → its linked Project, **only if exactly one** | `--project` | high |
   | g | the last good placement for this session (`resolved.json`, includes earlier AI picks) | as before | as before (medium if older) |
   | h | **AI pick**: Jev (TypeSafe) Choice over the ACTIVE projects of the workspace — of every workspace in `aiWorkspaces` when only a parent folder or the default chose the workspace — each shown with its description and up to 8 recent Action names, plus a "none" option | `--project` (and its workspace) | **high** if p ≥ 0.93, **medium** if p ≥ 0.67, else Unassigned with the best guess in the report |
   | i | `placements.json` `workspaces.<slug>.defaultProject` | `--project` | low |
   | j | the workspace alone | Unassigned | none |

   Rules a–f never guess: anything ambiguous (two ticket numbers, a branch or PR on several
   tickets) is skipped and the report says what was skipped. Rule h is the only judgment
   call, and it only places at a project, never a ticket. Its key is read from
   `TYPESAFE_API_KEY` / `OPENROUTER_API_KEY`, else the Keychain item `daily-worklog-typesafe`
   / `daily-worklog-openrouter`. With no key, or if the call fails, the session just stays
   Unassigned. `--no-ai` skips it. Thresholds are `AI_MIN` / `AI_HIGH` in the script.
   Every entry is logged with its `placementConfidence` (needs exponential-cli 1.37.0+; the
   script checks `time log --help` and leaves the field off on older CLIs). With auto-confirm
   on (`/time` toggle, ADR-0088), the app confirms **high** entries nobody touched for 48h.
   **Unassigned is a signal the day view acts on**, not a failure.

4. **Upsert the Action** — `--source-type claude-session --source-id <sessionId>`, so a
   re-run updates and never duplicates. Title is the session's own title, else the first
   user message trimmed to 80 characters. The server also applies the user's remembered
   `TimeResolutionRule` for a title with no Ticket or Project.

5. **Segment and log.** Messages are written as `[{"at": ISO, "role": "user"|"assistant"}]`
   and piped straight through:

   ```bash
   HOME=~/.config/agent-homes/claude exponential time segment \
     --from-file messages.json --action <actionId> \
     --ref-prefix claude-session:<sessionId> --note "<short note>" \
   | HOME=~/.config/agent-homes/claude exponential time log --from-file -
   ```

   The CLI does the cutting: a gap over 30 minutes between the person's messages ends a
   segment, bounds round outward to 5 minutes, assistant-only stretches become
   **agent-run** entries. Refs are `claude-session:<sessionId>#<n>`, so re-runs are idempotent.

   **Needs exponential-cli 1.18.1 or later** (exponential-sdk 1.20.1). Older segmenters
   fold a stray assistant reply into a segment however late it comes and never end an
   agent-run, which logged single entries of 100+ hours in the 2026-08 backfill.

   **The messages are the whole conversation, not just the day.** The script segments
   every message in the transcript and then logs only the segments that *start* on the
   day (a segment running past midnight belongs to the day it starts on). That keeps
   `#<n>` fixed for the life of the conversation. Segmenting only the day's messages
   restarts at `#0` every day, so a conversation that crosses midnight has its second
   day **overwrite and move** the first day's entries — the 2026-08 backfill did exactly
   that before this was fixed. Transcripts are append-only, so earlier segments keep
   their numbers as a conversation grows.

6. **Report** — `exponential time report --date <day>`, then one paragraph: conversations
   found, Actions created vs updated, entries by outcome, and which Actions ended up
   Unassigned so the user can place them on `/time`.

### Outcomes

`created` · `updated` · `left` · `merged` · `dropped`.

**`merged` and `dropped` are not errors** — they mean the user's manual time already covered
those minutes and won. **`left`** means the entry is already CONFIRMED (he confirmed or
edited it); the routine never touches it again, including its start and end.

## Meetings (decision 2026-11-29)

**Off by default.** Nothing below runs unless `meetings.enabled` is `true` in `placements.json`. With it off, `--import-meetings` and the meetings section only print that meetings are off.

Meetings become Proposed time too, in two steps (`scripts/meetings.py`):

1. **Granola → Exponential, privately.** Each scheduled run first has Claude fetch the day's
   Granola meetings with the Granola MCP (id, title, `meeting_at`, `recording_minutes`, the
   **summary only**, never private notes or transcripts) into
   `inbox/granola-YYYY-MM-DD.json`, then runs `daily_worklog.py --import-meetings <file>`.
   Each meeting is created in the user's **Personal workspace** (`placements.json`
   `meetings.privateWorkspace`), so only the user sees it, with `--external-id granola:<id>`,
   which makes a re-run return the existing meeting. A meeting already recorded in
   Exponential within 15 minutes of the same start is not duplicated; it only gets its
   duration filled in. Recordings under 2 minutes are skipped.
2. **Attended Meetings → time.** Every run logs each Meeting the user attended (a participant
   email in `meetings.selfEmails`, or imported by this routine) that started on the day:
   one Action per meeting (`--source-type exponential-meeting`), one entry with source
   `meeting` and ref `meeting:<id>`. The end is `meetingDate + durationSeconds`, else the
   recording's `createdAt` when it lands within 4h. **Placement:** a hand placement in
   `meetings.placed.<meetingId>` (`{workspace, ticket|project, label}`) first; then the
   meeting's own project (the user filed it, so high confidence); a private, unfiled
   meeting gets the AI project pick instead. Filing a meeting into a project shares it
   with that project's team and moves its time on the next run, so to move only the
   time of a private meeting, use `meetings.placed`.

A day with no conversations still logs its meetings. To backfill a past range, write one
inbox file per day, then for each day run `--import-meetings <file>` and
`--date <day> --meetings-only` (`--dry-run` first). Leave out personal meetings before
the import: each meeting imported becomes Proposed time.

Needs exponential-cli 1.41.0+ (`meetings create --external-id`, `time log --source meeting`);
on an older CLI the meetings section prints that it was skipped.

## Rules

- `placements.json` (in the data folder) holds every hand placement: `sessions.<id>` → `{workspace, ticket|project}` wins over resolution, and `repos.<name>` → `{workspace}` covers repos without an issue-tracker.md (e.g. `acme-api` → `acme`). **Record every manual move there**: an upsert without `--ticket`/`--project` clears what the user set on /time, and changing a session's workspace creates a new Action (cancel the empty old one).
- `resolved.json` remembers each session's last ticket/project match; when a conversation moves to a branch or PR with no ticket, the run keeps that placement instead of clearing it.
- Forked ("btw") side questions inherit their parent conversation's placement (hand placement first, else its last match) when they don't resolve on their own. The parent is the first foreign `sessionId` in the fork's transcript.
- A fork's transcript starts with a copy of the parent's records (they keep the parent's `sessionId`). Those are skipped, so a fork logs only its own turns, under refs `claude-session:<forkSid>/own#n`. Before 2026-12-02 forks logged the copied records too (refs `claude-session:<forkSid>#n`, no `/own`), double-counting the parent's minutes; those old entries are to be rejected on /time.
- The same session file can exist in two project dirs (e.g. `-Users-you-code-acme` and `-Users-you-code-acme-home`); `discover()` keeps one copy per sessionId (the largest).
- Sessions listed in `ignored-sessions.txt` (in the data folder, one id per line) are never logged. Add one there when the user says to ignore a conversation.

- Never touch entries whose source is `plugin` or `manual`.
- Never call `time confirm`. Never delete anything.
- Log failures per conversation and carry on; exit non-zero if any failed.
- Running twice for the same day changes nothing the second time, except where the user
  edited or confirmed entries in between — those are left alone. The server enforces
  this; the skill just reports it.

## Known edges on this machine

- `exponential tickets list --branch/--pr` are accepted but return nothing even for an
  exact match, so the ticket index is built per product and matched client-side.
  Drop the client-side matching if those flags are ever fixed.
- `exponential projects list` omits `productId`; only `projects get <id>` carries it, so
  rule (c) costs one call per project (cached per run). Today **no** project in the default workspace
  is linked to a Product, so rule (c) never fires and repo-only conversations land
  Unassigned by design.
- Conversations held purely on claude.ai (no local agent session) are stored server-side
  and are not readable from this machine; they are not logged.

## Schedule

Runs as the Claude Desktop scheduled task **`daily-worklog`** at **07:00 local time**,
daily. The scheduled task **`daily-shut-down---local`** runs `--summary` at 18:00 and emails the
result, so `/time` is current the same evening; the 07:00 run then finishes yesterday. By hand, use the commands under "Run it" — `--dry-run` first when in doubt.
