#!/usr/bin/env python3
"""Daily worklog — yesterday's Claude conversations into Exponential as Proposed time.

One Action per conversation, one time entry per Worklog segment. Every Exponential
call runs as the `claude` external agent, so the server owns the entries as the user
with the agent recorded as author and forces them to PROPOSED.

See SKILL.md for the contract. Never calls `time confirm`, never deletes, never
touches entries whose source is `plugin` or `manual`.
"""

from __future__ import annotations

import argparse
import datetime as dt
import glob
import json
import os
import re
import subprocess
import sys
import zoneinfo

# Personal data (placements, remembered matches, ignored sessions) lives outside the
# skill, in DATA_DIR, so the skill itself can sit in a public repo.
DATA_DIR = os.path.expanduser(os.environ.get("DAILY_WORKLOG_HOME", "~/.config/daily-worklog"))
# The external agent's own CLI login (see "Identity" in SKILL.md).
AGENT_HOME = os.path.expanduser(os.environ.get("DAILY_WORKLOG_AGENT_HOME", "~/.config/agent-homes/claude"))
PROJECTS_DIR = os.path.expanduser("~/.claude/projects")
DESKTOP_STORES = [
    os.path.expanduser("~/Library/Application Support/Claude/claude-code-sessions"),
    os.path.expanduser("~/Library/Application Support/Claude/local-agent-mode-sessions"),
]
SOURCE_TYPE = "claude-session"

# Content wrappers that are machinery, not something a person typed.
RE_SYSTEM_REMINDER = re.compile(r"<system-reminder>.*?</system-reminder>", re.S)
RE_COMMAND_TAGS = re.compile(
    r"</?(command-message|command-name|command-args|local-command-stdout|"
    r"local-command-stderr|task-notification|ci-monitor-event)>",
    re.S,
)
RE_TAG_BLOCKS = re.compile(
    r"<(local-command-stdout|local-command-stderr|task-notification|ci-monitor-event)>.*?</\1>",
    re.S,
)


# --------------------------------------------------------------------------- CLI


def run_cli(args, stdin=None, check=True):
    """Run the exponential CLI as the `claude` external agent."""
    env = dict(os.environ, HOME=AGENT_HOME)
    proc = subprocess.run(
        ["exponential", *args],
        input=stdin,
        env=env,
        capture_output=True,
        text=True,
    )
    if check and proc.returncode != 0:
        raise RuntimeError(
            f"exponential {' '.join(args)} failed ({proc.returncode}): "
            f"{(proc.stderr or proc.stdout).strip()[:500]}"
        )
    return proc


def cli_json(args, stdin=None):
    proc = run_cli([*args, "--json"] if "--json" not in args else args, stdin=stdin)
    out = proc.stdout.strip()
    if not out:
        return None
    try:
        return json.loads(out)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"exponential {' '.join(args)} returned non-JSON: {out[:300]}") from exc


# ---------------------------------------------------------------- transcripts


def clean_text(content) -> str:
    """Human-visible text of a message, with machinery stripped."""
    if isinstance(content, str):
        text = content
    elif isinstance(content, list):
        parts = [b.get("text", "") for b in content
                 if isinstance(b, dict) and b.get("type") == "text"]
        text = "\n".join(parts)
    else:
        return ""
    text = RE_SYSTEM_REMINDER.sub("", text)
    text = RE_TAG_BLOCKS.sub("", text)
    text = RE_COMMAND_TAGS.sub("", text)
    return text.strip()


def is_human_turn(rec) -> bool:
    """A message the person actually typed.

    Tool results carry no origin; task notifications and sub-agent (sidechain)
    traffic are the agent talking to itself; a scheduled task's injected prompt is
    recorded with origin `human` but nobody was at the keyboard, so it is excluded
    too — otherwise unattended automation would book itself as attention hours.
    """
    if rec.get("type") != "user" or rec.get("isSidechain"):
        return False
    if (rec.get("origin") or {}).get("kind") != "human":
        return False
    raw = (rec.get("message") or {}).get("content")
    if isinstance(raw, list) and not any(
        isinstance(b, dict) and b.get("type") == "text" for b in raw
    ):
        return False  # tool_result only
    text = clean_text(raw)
    if not text or text.startswith("<scheduled-task"):
        return False
    return True


def parse_session(path, day_start, day_end):
    """Read one JSONL transcript. Returns a dict, or None if it has no human turn on the day.

    `messages` is the WHOLE conversation, not just the day: segment numbers are the
    `#<n>` in each entry's sourceRef, so they have to be counted from the conversation's
    first message. Cut per day, a conversation that crosses midnight would restart at
    #0 and its second day would overwrite the first day's entries. The caller keeps only
    the segments that start on the day.
    """
    session_id = os.path.basename(path)[: -len(".jsonl")]
    messages, human_texts = [], []
    day_messages = 0
    title = None
    branch = pr_url = cwd = None
    human_count = 0
    parent_session = None

    with open(path, errors="replace") as fh:
        for line in fh:
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue

            kind = rec.get("type")
            # A forked ("btw") conversation starts with a copy of its parent's records,
            # which keep the parent's sessionId: the first foreign id is the parent.
            rec_sid = rec.get("sessionId")
            if parent_session is None and rec_sid and rec_sid != session_id:
                parent_session = rec_sid
            # Those copied parent records are the parent's time, already logged under
            # the parent. Counting them here double-counted every fork (2026-12-02).
            if rec_sid and rec_sid != session_id:
                continue
            if kind == "custom-title" and rec.get("customTitle"):
                title = rec["customTitle"]

            stamp = rec.get("timestamp")
            if not stamp:
                continue
            try:
                when = dt.datetime.fromisoformat(stamp.replace("Z", "+00:00")).astimezone(TZ)
            except ValueError:
                continue
            on_day = day_start <= when < day_end

            human = is_human_turn(rec)
            role = "user" if human else (
                "assistant" if kind == "assistant" and not rec.get("isSidechain") else None
            )
            if role:
                messages.append({"at": when.isoformat(), "role": role})

            if not on_day:
                continue
            if role:
                day_messages += 1

            # Metadata is only trusted from records inside the day being reported.
            if rec.get("cwd"):
                cwd = rec["cwd"]
            if rec.get("gitBranch"):
                branch = rec["gitBranch"]
            if kind == "pr-link" and rec.get("prUrl"):
                pr_url = rec["prUrl"]

            if human:
                human_count += 1
                human_texts.append(clean_text((rec.get("message") or {}).get("content")))

    if not human_count:
        return None

    messages.sort(key=lambda m: m["at"])
    return {
        "sessionId": session_id,
        "path": path,
        "messages": messages,
        "dayMessages": day_messages,
        "humanTurns": human_count,
        "title": title,
        "firstUserText": human_texts[0] if human_texts else "",
        "openingTexts": human_texts[:3],
        "branch": branch,
        "prUrl": pr_url,
        "cwd": cwd,
        "parentSessionId": parent_session,
    }


def desktop_metadata():
    """cliSessionId -> {title, cwd, scheduledTaskId} from Claude Desktop's own stores.

    Claude Desktop keeps a metadata record per session (Code tab and local agent
    mode alike) that carries the display title and the id of the CLI transcript.
    Conversations held purely on claude.ai are server-side and not readable here.
    """
    meta = {}
    for store in DESKTOP_STORES:
        for path in glob.glob(os.path.join(store, "*", "*", "local_*.json")):
            try:
                with open(path, errors="replace") as fh:
                    rec = json.load(fh)
            except (OSError, json.JSONDecodeError):
                continue
            cli_id = rec.get("cliSessionId")
            if not cli_id:
                continue
            meta[cli_id] = {
                "title": rec.get("title"),
                "cwd": rec.get("cwd") or rec.get("originCwd"),
                "scheduledTaskId": rec.get("scheduledTaskId"),
                "desktopSessionId": rec.get("sessionId"),
            }
    return meta


IGNORE_FILE = os.path.join(DATA_DIR, "ignored-sessions.txt")


PLACEMENTS_FILE = os.path.join(DATA_DIR, "placements.json")


def load_placements():
    """Manual placements: {"sessions": {id: {workspace, ticket|project, label}}, "repos": {name: {workspace}}}.

    An upsert without --ticket/--project clears whatever the user set on /time, so
    every hand placement must be recorded here or the next run undoes it.
    """
    try:
        with open(PLACEMENTS_FILE) as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


PLACEMENTS = load_placements()

# Settings from placements.json. "defaultWorkspace" is the workspace a conversation
# falls back to; "timezone" decides where a day starts (default: this machine's).
WORKSPACE = PLACEMENTS.get("defaultWorkspace")


def _local_zone():
    """This machine's IANA zone (DST-aware), from $TZ or /etc/localtime; UTC if unknown."""
    name = os.environ.get("TZ") or ""
    if not name:
        target = os.path.realpath("/etc/localtime")
        name = target.split("zoneinfo/", 1)[1] if "zoneinfo/" in target else "UTC"
    try:
        return zoneinfo.ZoneInfo(name.lstrip(":"))
    except (zoneinfo.ZoneInfoNotFoundError, ValueError):
        return zoneinfo.ZoneInfo("UTC")


TZ = zoneinfo.ZoneInfo(PLACEMENTS["timezone"]) if PLACEMENTS.get("timezone") else _local_zone()

RESOLVED_FILE = os.path.join(os.path.dirname(PLACEMENTS_FILE), "resolved.json")


def _load_resolved():
    try:
        with open(RESOLVED_FILE) as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


LAST_RESOLVED = _load_resolved()


def save_last_resolved():
    with open(RESOLVED_FILE, "w") as fh:
        json.dump(LAST_RESOLVED, fh, indent=2)


def ignored_sessions():
    """Session ids the user asked not to log, one per line; '#' starts a comment."""
    try:
        with open(IGNORE_FILE) as fh:
            return {line.split("#", 1)[0].strip() for line in fh} - {""}
    except OSError:
        return set()


def discover(day_start, day_end):
    meta = desktop_metadata()
    found = []
    cutoff = day_start.timestamp() - 86400
    # The same session file can sit in two project dirs (e.g. a cwd that was
    # renamed); keep one copy per sessionId, the largest, so it logs once.
    by_session = {}
    for path in glob.glob(os.path.join(PROJECTS_DIR, "*", "*.jsonl")):
        try:
            if os.path.getmtime(path) < cutoff:
                continue  # cannot contain messages from the day
            size = os.path.getsize(path)
        except OSError:
            continue
        sid = os.path.basename(path)[:-len(".jsonl")]
        if sid not in by_session or size > by_session[sid][1]:
            by_session[sid] = (path, size)
    for path, _size in by_session.values():
        try:
            session = parse_session(path, day_start, day_end)
        except OSError:
            continue
        if not session:
            continue
        info = meta.get(session["sessionId"], {})
        session["title"] = session["title"] or info.get("title")
        session["cwd"] = session["cwd"] or info.get("cwd")
        session["client"] = "claude-desktop" if info else "claude-code"
        found.append(session)
    found.sort(key=lambda s: s["messages"][0]["at"])
    return found


# ----------------------------------------------------------------- resolution


class Directory:
    """Lazily-loaded, cached views of the workspace used for resolution."""

    def __init__(self, workspace=WORKSPACE):
        self.workspace = workspace
        self._tickets = None
        self._projects_by_product = None
        self._active_projects = None

    @property
    def active_projects(self):
        """ACTIVE projects with a few recent Action names each — the AI's candidates.

        The Action names (often the user's own hand placements) show the model what
        kind of work each project holds; most project descriptions are empty.
        """
        if self._active_projects is None:
            listing = cli_json(["projects", "list", "--workspace", self.workspace]) or {}
            projects = []
            for stub in listing.get("projects", []):
                if stub.get("status") != "ACTIVE":
                    continue
                actions = cli_json(["actions", "list", "--project", stub["id"]]) or {}
                actions = actions.get("actions", actions) if isinstance(actions, dict) else actions
                actions = sorted(actions or [], key=lambda a: a.get("createdAt") or "", reverse=True)
                projects.append({
                    "id": stub["id"],
                    "workspace": self.workspace,
                    "name": stub["name"],
                    "description": (stub.get("description") or "")[:300],
                    "examples": [a.get("name") for a in actions[:8] if a.get("name")],
                })
            self._active_projects = projects
        return self._active_projects

    @property
    def tickets(self):
        # `tickets list --branch/--pr` are accepted but return nothing, so the
        # index is built per product and matched client-side.
        if self._tickets is None:
            by_branch, by_pr, by_id, by_short, by_number = {}, {}, {}, {}, {}
            products = cli_json(["products", "list", "--workspace", self.workspace]) or {}
            for product in products.get("products", products if isinstance(products, list) else []):
                listing = cli_json([
                    "tickets", "list",
                    "--product", product["id"],
                    "--workspace", self.workspace,
                ]) or {}
                for ticket in listing.get("tickets", []):
                    by_id[ticket["id"]] = ticket
                    if ticket.get("shortId"):
                        by_short.setdefault(ticket["shortId"], ticket)
                    if ticket.get("number") is not None:
                        by_number.setdefault(int(ticket["number"]), []).append(ticket)
                    # Lists, not first-wins: a branch or PR shared by several
                    # tickets is ambiguous and must not pick one at random.
                    if ticket.get("branchName"):
                        by_branch.setdefault(ticket["branchName"], []).append(ticket)
                    if ticket.get("prUrl"):
                        by_pr.setdefault(ticket["prUrl"].rstrip("/"), []).append(ticket)
            self._tickets = {"branch": by_branch, "pr": by_pr, "id": by_id,
                             "short": by_short, "number": by_number}
        return self._tickets

    @property
    def projects_by_product(self):
        # `projects list` omits productId; only `projects get` carries it.
        if self._projects_by_product is None:
            mapping = {}
            listing = cli_json(["projects", "list", "--workspace", self.workspace]) or {}
            for stub in listing.get("projects", []):
                # A finished project is never where today's time belongs.
                if stub.get("status") in ("COMPLETED", "CANCELLED", "ARCHIVED"):
                    continue
                project = cli_json(["projects", "get", stub["id"]]) or {}
                product_id = project.get("productId")
                if product_id:
                    mapping.setdefault(product_id, []).append(project)
            self._projects_by_product = mapping
        return self._projects_by_product


def find_upwards(start, relative):
    node = os.path.abspath(start) if start else None
    while node and node != "/":
        candidate = os.path.join(node, relative)
        if os.path.exists(candidate):
            return candidate
        node = os.path.dirname(node)
    return None


def workspace_from_repo(cwd):
    """Workspace slug declared in the repo's docs/agents/issue-tracker.md, else the default."""
    tracker = find_upwards(cwd, os.path.join("docs", "agents", "issue-tracker.md"))
    if tracker:
        try:
            with open(tracker, errors="replace") as fh:
                match = re.search(r"\*\*Workspace\*\*:\s*`([^`]+)`", fh.read())
            if match:
                return match.group(1)
        except OSError:
            pass
    return WORKSPACE


def declared_workspace(cwd):
    """Workspace from the repo's issue-tracker.md, or None when the repo declares none."""
    tracker = find_upwards(cwd, os.path.join("docs", "agents", "issue-tracker.md"))
    if not tracker:
        return None
    try:
        with open(tracker, errors="replace") as fh:
            match = re.search(r"\*\*Workspace\*\*:\s*`([^`]+)`", fh.read())
    except OSError:
        return None
    return match.group(1) if match else None


def parent_placement(session):
    """The forked-from conversation's placement: (resolution, workspace) or None.

    Hand placements win over the parent's last automatic match. Confidence is
    inherited, so a side question of a hand-placed conversation can auto-confirm
    and one of an AI-placed conversation stays medium at most.
    """
    parent = session.get("parentSessionId")
    if not parent:
        return None
    placed = PLACEMENTS.get("sessions", {}).get(parent) or {}
    if placed.get("ticket") or placed.get("project"):
        kind = "ticket" if placed.get("ticket") else "project"
        return ({"kind": kind, "id": placed[kind], "how": f"parent session {parent[:8]} (placements.json)",
                 "label": placed.get("label", placed[kind]), "confidence": "high"},
                placed.get("workspace") or WORKSPACE)
    remembered = LAST_RESOLVED.get(parent)
    if remembered and remembered.get("resolution", {}).get("kind") in ("ticket", "project"):
        res = dict(remembered["resolution"], how=f"parent session {parent[:8]} (resolved.json)")
        res.setdefault("confidence", "medium")
        return res, remembered["workspace"]
    return None


def workspace_for(session):
    """Where a conversation's work belongs, most specific evidence first.

    1. placements.json session override
    2. placements.json repo default (repos without an issue-tracker.md)
    3. the repo's docs/agents/issue-tracker.md
    4. the PR's GitHub org (placements.json "prOrgs") — a session started in a
       parent folder still names its PR
    5. the longest matching folder prefix (placements.json "paths") — sessions
       started in ~/code/clear rather than inside a repo
    6. the default workspace
    """
    placed = PLACEMENTS.get("sessions", {}).get(session["sessionId"]) or {}
    if placed.get("workspace"):
        return placed["workspace"], "placements.json session"
    cwd = session.get("cwd")
    repo = PLACEMENTS.get("repos", {}).get(repo_name(cwd) or "", {})
    if repo.get("workspace"):
        return repo["workspace"], f"repo {repo_name(cwd)}"
    declared = declared_workspace(cwd)
    if declared:
        return declared, "issue-tracker.md"
    pr = session.get("prUrl") or ""
    match = re.match(r"https://github\.com/([^/]+)/", pr)
    if match:
        org_ws = PLACEMENTS.get("prOrgs", {}).get(match.group(1).lower())
        if org_ws:
            return org_ws, f"PR org {match.group(1)}"
    if cwd:
        real = os.path.realpath(cwd)
        best = None
        for prefix, ws in PLACEMENTS.get("paths", {}).items():
            root = os.path.realpath(os.path.expanduser(prefix))
            if (real == root or real.startswith(root + os.sep)) and (
                best is None or len(root) > len(best[0])
            ):
                best = (root, ws)
        if best:
            return best[1], f"folder {best[0]}"
    return WORKSPACE, "default"


class Directories(dict):
    """One cached Directory per workspace."""

    def get_for(self, workspace):
        if workspace not in self:
            self[workspace] = Directory(workspace)
        return self[workspace]


def product_from_repo(cwd):
    """Product CUID declared in the repo's docs/agents/issue-tracker.md."""
    tracker = find_upwards(cwd, os.path.join("docs", "agents", "issue-tracker.md"))
    if not tracker:
        return None, None
    try:
        with open(tracker, errors="replace") as fh:
            text = fh.read()
    except OSError:
        return None, None
    match = re.search(
        r"\*\*Product\*\*:\s*`([^`]+)`(?:\s*\(CUID\s*`([^`]+)`\))?", text
    )
    if not match:
        return None, tracker
    slug, cuid = match.group(1), match.group(2)
    return (cuid or slug), tracker


GENERIC_BRANCHES = {"HEAD", "main", "master", "dev", "develop", "staging", "prod", "production"}

# Explicit ticket-number references. These are things the user (or /start-ticket) wrote
# on purpose — "#1717", "[geo1709]", a title ending in the number, a worktree named
# "1687-…" — not keyword guesses.
RE_TITLE_NUMBER_REFS = [
    re.compile(r"#(\d{2,5})\b"),
    re.compile(r"\[[a-z][a-z-]*?(\d{3,5})\]", re.I),
    re.compile(r"\s(\d{3,5})\s*$"),
]
RE_PATH_NUMBER_REFS = [
    re.compile(r"/\.claude/worktrees/(\d{2,5})-"),
    re.compile(r"-wt-(\d{2,5})(?:/|$)"),
]
RE_BRANCH_NUMBER_REF = re.compile(r"^(?:[\w-]+/)?(\d{2,5})-")


def in_worktree(cwd):
    """True for a git worktree (one ticket per worktree), False for a main checkout."""
    if not cwd:
        return False
    if "/.claude/worktrees/" in cwd or re.search(r"-wt-\d", cwd):
        return True
    git = find_upwards(cwd, ".git")
    return bool(git and os.path.isfile(git))  # a worktree's .git is a file


def ticket_label(ticket):
    ref = ticket.get("shortId") or (f"#{ticket['number']}" if ticket.get("number") is not None else "")
    return f"{ref} {ticket['title']}".strip()


def ticket_hit(ticket, how):
    return {"kind": "ticket", "id": ticket["id"], "how": how,
            "label": ticket_label(ticket), "confidence": "high"}


def number_refs(session):
    """Distinct ticket numbers the session names explicitly, with where each came from."""
    refs = {}
    title = session.get("title") or ""
    for pattern in RE_TITLE_NUMBER_REFS:
        for n in pattern.findall(title):
            refs.setdefault(int(n), f"#{n} in title")
    cwd = session.get("cwd") or ""
    for pattern in RE_PATH_NUMBER_REFS:
        for n in pattern.findall(cwd):
            refs.setdefault(int(n), f"#{n} in worktree path")
    branch = session.get("branch") or ""
    match = RE_BRANCH_NUMBER_REF.match(branch)
    if match:
        refs.setdefault(int(match.group(1)), f"#{match.group(1)} in branch")
    return refs


def resolve(session, directory):
    """Marker -> branch -> PR -> explicit ticket number -> shortId -> repo product's project -> none.

    Only explicit references count; anything ambiguous (a PR or branch on several
    tickets, two different ticket numbers) is skipped rather than guessed.
    """
    cwd = session.get("cwd")

    marker = find_upwards(cwd, os.path.join(".exponential", "current-ticket"))
    if marker:
        try:
            with open(marker, errors="replace") as fh:
                ticket_id = fh.read().strip()
        except OSError:
            ticket_id = ""
        if ticket_id:
            ticket = directory.tickets["id"].get(ticket_id)
            if ticket:
                return ticket_hit(ticket, f"marker file {marker}")

    # Strongest first. What the person named (title, worktree) beats what the
    # session happened to touch: the branch of a main checkout is whatever was
    # checked out, and a session's PR is the last one linked, often one it only read.
    # Those two place the time but at "medium" confidence, which is never auto-confirmed.
    skipped = []

    refs = number_refs(session)
    found = {n: directory.tickets["number"].get(n, []) for n in refs}
    found = {n: t for n, t in found.items() if len(t) == 1}
    if len(found) == 1:
        (n, (ticket,)), = found.items()
        return ticket_hit(ticket, refs[n])
    if len(found) > 1:
        skipped.append(f"{len(found)} ticket numbers named ({', '.join(f'#{n}' for n in sorted(found))})")

    # A ticket shortId written in the conversation's own title ("959 deep.moon: ...")
    # is an explicit reference, not a keyword guess.
    shorts = {s for s in re.findall(r"\b([a-z]+\.[a-z]+)\b", session.get("title") or "")
              if s in directory.tickets["short"]}
    if len(shorts) == 1:
        short = shorts.pop()
        return ticket_hit(directory.tickets["short"][short], f"shortId {short} in title")

    branch = session.get("branch")
    if branch and branch not in GENERIC_BRANCHES:
        hits = directory.tickets["branch"].get(branch, [])
        if len(hits) == 1:
            hit = ticket_hit(hits[0], f"branch {branch}")
            if not in_worktree(cwd):
                hit["confidence"] = "medium"
                hit["how"] += " (main checkout)"
            return hit
        if hits:
            skipped.append(f"branch on {len(hits)} tickets")

    if session.get("prUrl"):
        hits = directory.tickets["pr"].get(session["prUrl"].rstrip("/"), [])
        if len(hits) == 1:
            return dict(ticket_hit(hits[0], f"PR {session['prUrl']}"), confidence="medium")
        if hits:
            skipped.append(f"PR on {len(hits)} tickets")

    product_id, tracker = product_from_repo(cwd)
    if product_id:
        candidates = directory.projects_by_product.get(product_id, [])
        if len(candidates) == 1:
            project = candidates[0]
            return {"kind": "project", "id": project["id"],
                    "how": f"product {product_id} via {tracker}",
                    "label": project.get("name", project["id"])}
        reason = ("no project is linked to it" if not candidates
                  else f"{len(candidates)} projects are linked to it — ambiguous")
        return {"kind": "none",
                "how": f"repo product {product_id}, but {reason}",
                "label": None}

    how = "workspace only" + (f"; skipped: {'; '.join(skipped)}" if skipped else "")
    return {"kind": "none", "how": how, "label": None}


# ------------------------------------------------------------ AI placement

# Jev (TypeSafe System One) picks a project when no explicit reference does.
# Thresholds are on probabilities[choice] (docs.typesafe.ai/confidence): below
# AI_MIN the conversation stays Unassigned; at or above AI_HIGH it is "high" and
# may be auto-confirmed; in between it is placed at "medium". Tune on real data.
AI_MIN = 0.67
AI_HIGH = 0.93
AI_MODEL = "jev-latest"
AI_ENDPOINTS = {
    "typesafe": "https://api.typesafe.ai/v1/systemone",
    "openrouter": "https://openrouter.ai/api/v1/systemone",
}
# Key lookup: env var, then a macOS Keychain item the user creates once with
#   security add-generic-password -a "$USER" -s daily-worklog-typesafe -w
# (or -s daily-worklog-openrouter for an OpenRouter key).
AI_KEY_SOURCES = [
    ("typesafe", "TYPESAFE_API_KEY", "daily-worklog-typesafe"),
    ("openrouter", "OPENROUTER_API_KEY", "daily-worklog-openrouter"),
]
NONE_KEY = "none"


def ai_credentials():
    for provider, env_var, keychain_service in AI_KEY_SOURCES:
        if os.environ.get(env_var):
            return provider, os.environ[env_var]
    for provider, env_var, keychain_service in AI_KEY_SOURCES:
        proc = subprocess.run(
            ["security", "find-generic-password", "-s", keychain_service, "-w"],
            capture_output=True, text=True,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            return provider, proc.stdout.strip()
    return None, None


def jev(state, questions):
    import urllib.request

    provider, key = ai_credentials()
    if not key:
        raise RuntimeError("no TypeSafe/OpenRouter key (see AI_KEY_SOURCES)")
    body = json.dumps({"model": AI_MODEL, "state": state, "questions": questions}).encode()
    request = urllib.request.Request(
        AI_ENDPOINTS[provider], data=body, method="POST",
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.loads(response.read())


def ai_candidates(workspace, workspace_how, directories):
    """The session's own workspace — or every AI workspace when only a parent folder or the
    default chose it (a session in ~/code/clear can still be another workspace's work)."""
    if workspace_how == "default" or workspace_how.startswith("folder"):
        pool = PLACEMENTS.get("aiWorkspaces") or [WORKSPACE]
    else:
        pool = [workspace]
    projects = []
    for ws in pool:
        projects += directories.get_for(ws).active_projects
    return projects


def ai_place(session, workspace, workspace_how, directories):
    """Ask Jev which active project the conversation belongs to. Returns a resolution or None."""
    candidates = ai_candidates(workspace, workspace_how, directories)
    if not candidates:
        return None
    criteria = {}
    for i, project in enumerate(candidates):
        criteria[f"p{i}"] = {
            "workspace": project["workspace"],
            "project": project["name"],
            "description": project["description"] or None,
            "work already logged here": project["examples"] or None,
        }
    criteria[NONE_KEY] = ("None of the listed projects: the conversation is personal, "
                          "unrelated to every project above, or too general to belong to one.")
    opening = "\n---\n".join(t[:1200] for t in session.get("openingTexts") or [])
    state = {"conversation": {
        "title": session.get("title") or "",
        "opening messages from the person": opening[:3000],
        "repository": repo_name(session.get("cwd")),
        "folder": session.get("cwd"),
        "git branch": session.get("branch"),
        "pull request": session.get("prUrl"),
    }}
    answer = jev(state, {"project": {
        "type": "choice",
        "instructions": (
            "The user spent time in this work conversation (`conversation`). Which project "
            "should that time be logged against? Pick the project whose scope the "
            "conversation's work most directly advances, using each project's name, "
            "description and the work already logged there. Pick none when no project fits."
        ),
        "criteria": criteria,
    }})["answers"]["project"]
    choice = answer.get("choice")
    p = (answer.get("probabilities") or {}).get(choice, 0.0)
    if choice == NONE_KEY or choice not in criteria:
        return {"kind": "none", "how": f"AI: none of the projects (p={p:.2f})", "label": None}
    project = candidates[int(choice[1:])]
    label = f"{project['name']} ({project['workspace']})"
    if p < AI_MIN:
        return {"kind": "none", "how": f"AI unsure — best guess {label}, p={p:.2f}", "label": None}
    return {"kind": "project", "id": project["id"], "label": project["name"],
            "workspace": project["workspace"],
            "how": f"AI pick, p={p:.2f}",
            "confidence": "high" if p >= AI_HIGH else "medium"}


# --------------------------------------------------------------------- writing


def action_title(session):
    title = (session.get("title") or "").strip()
    if not title:
        title = re.sub(r"\s+", " ", session.get("firstUserText", "")).strip()
    title = re.sub(r"\s+", " ", title).strip()
    if len(title) > 80:
        title = title[:80].rstrip()
    return title or f"Claude session {session['sessionId'][:8]}"


def repo_name(cwd):
    """Repository a session worked in, seen through any git worktree."""
    if not cwd:
        return None
    # Worktrees live at <repo>/.claude/worktrees/<name>; the repo is the part before.
    marker = "/.claude/worktrees/"
    if marker in cwd:
        return os.path.basename(cwd.split(marker, 1)[0])
    git = find_upwards(cwd, ".git")
    return os.path.basename(os.path.dirname(git)) if git else None


def note_for(session, resolution):
    bits = []
    repo = repo_name(session.get("cwd"))
    if repo:
        bits.append(repo)
    if session.get("branch"):
        bits.append(session["branch"])
    if session.get("prUrl"):
        bits.append("PR " + session["prUrl"].rstrip("/").rsplit("/", 1)[-1])
    if not bits:
        bits.append(session.get("client", "claude-session"))
    note = " · ".join(bits)
    return note[:120]


def process(session, directories, day, args, scratch):
    placed = PLACEMENTS.get("sessions", {}).get(session["sessionId"])
    workspace, workspace_how = workspace_for(session)
    if placed and (placed.get("ticket") or placed.get("project")):
        # The user placed this conversation by hand; never re-resolve it.
        kind = "ticket" if placed.get("ticket") else "project"
        resolution = {"kind": kind, "id": placed[kind], "how": "placements.json",
                      "label": placed.get("label", placed[kind]), "confidence": "high"}
    else:
        resolution = resolve(session, directories.get_for(workspace))
        # A conversation that moves on to a new branch or PR stops matching the
        # ticket it matched earlier; an upsert without --ticket would then clear
        # it. Keep the last good placement instead of downgrading to Unassigned.
        remembered = LAST_RESOLVED.get(session["sessionId"])
        fresh = True
        if resolution["kind"] == "none" and remembered and (
            remembered.get("workspace") == workspace or workspace_how == "default"
        ):
            # Also reuses an earlier AI pick, so a multi-day conversation is asked once.
            resolution = dict(remembered["resolution"], how="last good placement (resolved.json)")
            # Older records predate confidence; don't let them auto-confirm.
            resolution.setdefault("confidence", "medium")
            workspace = remembered["workspace"]
            fresh = False
        elif resolution["kind"] == "none" and parent_placement(session):
            # A side question belongs wherever the conversation it forked from went.
            inherited, inherited_ws = parent_placement(session)
            resolution = inherited
            workspace = inherited_ws
            workspace_how = "parent session"
        elif resolution["kind"] == "none" and not args.no_ai:
            try:
                picked = ai_place(session, workspace, workspace_how, directories)
            except Exception as exc:  # the AI is a nicety; never fail the day on it
                picked = {"kind": "none", "how": f"AI failed: {str(exc)[:120]}", "label": None}
            if picked:
                picked["how"] = f"{picked['how']}; rules: {resolution['how']}"
                resolution = picked
                if picked["kind"] != "none":
                    workspace = picked.get("workspace", workspace)
                    workspace_how = "AI pick"
        if resolution["kind"] != "none" and fresh and not args.dry_run:
            LAST_RESOLVED[session["sessionId"]] = {"workspace": workspace, "resolution": resolution}
            save_last_resolved()
        if resolution["kind"] == "none":
            # Last resort: the workspace's catch-all project, if the user named one.
            # Low confidence — never auto-confirmed, still worth a look on /time.
            default = PLACEMENTS.get("workspaces", {}).get(workspace, {}).get("defaultProject")
            if default:
                resolution = {"kind": "project", "id": default["id"],
                              "how": f"default project for {workspace} ({resolution['how']})",
                              "label": default.get("label", default["id"]),
                              "confidence": "low"}
    resolution.setdefault("confidence", "high" if resolution["kind"] != "none" else "none")
    title = action_title(session)
    upsert_args = [
        "actions", "upsert",
        "--source-type", SOURCE_TYPE,
        "--source-id", session["sessionId"],
        "-t", title,
        "--workspace", workspace,
    ]
    if resolution["kind"] == "ticket":
        upsert_args += ["--ticket", resolution["id"]]
    elif resolution["kind"] == "project":
        upsert_args += ["--project", resolution["id"]]

    messages_path = os.path.join(scratch, f"messages-{session['sessionId']}.json")
    with open(messages_path, "w") as fh:
        json.dump(session["messages"], fh, indent=2)

    note = note_for(session, resolution)
    ref_prefix = f"{SOURCE_TYPE}:{session['sessionId']}"
    if session.get("parentSessionId"):
        # Forks used to count their parent's copied records, so their old `#n` refs
        # point at the parent's time (many already CONFIRMED and frozen). Own-time
        # segments get a fresh ref space; every old-format ref of a fork is a duplicate.
        ref_prefix += "/own"

    record = {
        "sessionId": session["sessionId"],
        "title": title,
        "workspace": workspace,
        "workspaceHow": workspace_how,
        "humanTurns": session["humanTurns"],
        "messages": session["dayMessages"],
        "resolution": resolution,
        "note": note,
        "upsert": upsert_args,
        "messagesPath": messages_path,
    }

    if args.dry_run:
        entries = with_confidence(
            segments_on_day(segment(messages_path, "<action-id-from-upsert>", ref_prefix, note), day),
            resolution,
        )
        record["actionOutcome"] = "would upsert"
        record["batch"] = json.dumps(entries, indent=2)
        record["segments"] = len(entries)
        return record

    upserted = cli_json(upsert_args) or {}
    action = upserted.get("action", upserted)
    action_id = action.get("id")
    if not action_id:
        raise RuntimeError(f"actions upsert returned no id: {json.dumps(upserted)[:300]}")
    record["actionId"] = action_id
    record["actionOutcome"] = upserted.get("outcome") or action.get("outcome") or "upserted"

    entries = with_confidence(
        segments_on_day(segment(messages_path, action_id, ref_prefix, note), day), resolution
    )
    batch = json.dumps(entries)
    record["batch"] = batch
    record["segments"] = len(entries)

    if not entries:
        record["outcomes"] = {}
        return record

    logged = run_cli(["time", "log", "--from-file", "-", "--json"], stdin=batch)
    record["logRaw"] = logged.stdout.strip()
    record["outcomes"] = tally_outcomes(record["logRaw"])
    return record


def segment(messages_path, action_id, ref_prefix, note):
    """The whole conversation cut into Worklog segments by `exponential time segment`."""
    batch = run_cli([
        "time", "segment",
        "--from-file", messages_path,
        "--action", action_id,
        "--ref-prefix", ref_prefix,
        "--note", note,
    ]).stdout.strip()
    return json.loads(batch) if batch else []


_CLI_TAKES_CONFIDENCE = None


def cli_takes_confidence():
    """exponential-cli 1.37.0+ accepts `placementConfidence` on a --from-file entry.

    Older CLIs reject unknown fields, which would fail every conversation, so
    the field is only sent once the installed CLI advertises the flag.
    """
    global _CLI_TAKES_CONFIDENCE
    if _CLI_TAKES_CONFIDENCE is None:
        proc = run_cli(["time", "log", "--help"], check=False)
        _CLI_TAKES_CONFIDENCE = "--placement-confidence" in (proc.stdout + proc.stderr)
    return _CLI_TAKES_CONFIDENCE


def with_confidence(entries, resolution):
    """Stamp each entry with the placement confidence (ADR-0088 auto-confirm reads it)."""
    confidence = resolution.get("confidence")
    if confidence not in ("high", "medium", "low") or not cli_takes_confidence():
        return entries
    return [dict(entry, placementConfidence=confidence) for entry in entries]


def segments_on_day(entries, day):
    """The whole conversation's segments, narrowed to those that start on `day`.

    Segmenting the whole conversation keeps each segment's `#<n>` fixed for the life
    of the conversation, so every day of a multi-day conversation writes its own refs.
    A segment that runs past midnight belongs to the day it starts on.
    """
    return [
        entry for entry in entries
        if dt.datetime.fromisoformat(entry["startedAt"].replace("Z", "+00:00"))
        .astimezone(TZ).date() == day
    ]


def tally_outcomes(raw):
    """created / updated / left / merged / dropped, however the CLI nests them."""
    counts = {}
    if not raw:
        return counts

    def walk(node):
        if isinstance(node, dict):
            outcome = node.get("outcome")
            if isinstance(outcome, str):
                counts[outcome] = counts.get(outcome, 0) + 1
            for key, value in node.items():
                if key != "outcome":
                    walk(value)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    try:
        walk(json.loads(raw))
    except json.JSONDecodeError:
        for outcome in ("created", "updated", "left", "merged", "dropped"):
            hits = len(re.findall(rf"\b{outcome}\b", raw))
            if hits:
                counts[outcome] = hits
    return counts


# ---------------------------------------------------------------------- report


def main():
    parser = argparse.ArgumentParser(description="Daily worklog into Exponential")
    parser.add_argument("--date", help="YYYY-MM-DD (local); default yesterday")
    parser.add_argument("--dry-run", action="store_true",
                        help="print planned upserts and batch JSON without writing")
    parser.add_argument("--no-ai", action="store_true",
                        help="skip the Jev project pick for conversations rules leave Unassigned")
    parser.add_argument("--import-meetings", metavar="FILE",
                        help="import the Granola meetings in FILE (JSON, see scripts/meetings.py) "
                             "into Exponential, privately, then exit")
    parser.add_argument("--summary", action="store_true",
                        help="end-of-day mode: log TODAY (or --date), then print the short "
                             "summary the 18:00 task emails (scripts/daily_summary.py)")
    parser.add_argument("--meetings-only", action="store_true",
                        help="log only the day's attended Meetings; leave Claude sessions alone "
                             "(for backfilling meetings into days already logged)")
    args = parser.parse_args()

    if not WORKSPACE:
        sys.exit(f"daily-worklog: set \"defaultWorkspace\" in {PLACEMENTS_FILE} "
                 "(see Setup in SKILL.md)")

    if args.import_meetings:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import meetings
        print(f"# Granola → Exponential meetings{'  [DRY RUN]' if args.dry_run else ''}\n")
        for title, outcome, meeting_id in meetings.import_granola(args.import_meetings, args.dry_run):
            print(f"  {outcome:<45} {title[:70]}  {meeting_id or ''}")
        return 0

    if args.summary:
        # Routed through this script so the 18:00 task runs a command that is
        # already allowlisted; daily_summary re-invokes this file without --summary.
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import daily_summary
        sys.argv = [daily_summary.__file__] + (["--date", args.date] if args.date else [])
        return daily_summary.main()

    if args.date:
        day = dt.date.fromisoformat(args.date)
    else:
        day = dt.datetime.now(TZ).date() - dt.timedelta(days=1)
    day_start = dt.datetime.combine(day, dt.time.min, TZ)
    day_end = day_start + dt.timedelta(days=1)

    scratch = os.path.join(
        os.environ.get("TMPDIR", "/tmp"), f"daily-worklog-{day.isoformat()}"
    )
    os.makedirs(scratch, exist_ok=True)

    print(f"# Daily worklog — {day.isoformat()} ({TZ})"
          f"{'  [DRY RUN]' if args.dry_run else ''}\n")

    if args.meetings_only:
        failures = []
        report_meetings(day, Directories(), args, failures)
        for what, err in failures:
            print(f"FAILED {what}: {err}")
        return 1 if failures else 0

    sessions = discover(day_start, day_end)
    ignored = ignored_sessions()
    skipped = [x for x in sessions if x["sessionId"] in ignored]
    sessions = [x for x in sessions if x["sessionId"] not in ignored]
    for x in skipped:
        print(f"Skipping ignored session {x['sessionId']} ({x.get('title') or 'untitled'})")
    print(f"Conversations with human turns: {len(sessions)}\n")
    directories = Directories()
    if not sessions:
        # A day with no conversations can still have meetings.
        failures = []
        report_meetings(day, directories, args, failures)
        print("No conversations to log.")
        return 1 if failures else 0

    records, failures = [], []

    for session in sessions:
        try:
            record = process(session, directories, day, args, scratch)
            records.append(record)
            report_one(record, args)
        except Exception as exc:  # one bad conversation must not sink the day
            failures.append((session["sessionId"], str(exc)))
            print(f"## {session['sessionId'][:8]} — FAILED\n    {exc}\n")

    report_meetings(day, directories, args, failures)
    summarise(day, records, failures, args)
    return 1 if failures else 0


def report_meetings(day, directories, args, failures):
    """Attended Meetings → Proposed time (scripts/meetings.py)."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import meetings
    try:
        records, skipped = meetings.log_meetings(day, directories, args)
    except Exception as exc:  # meetings must never sink the day's sessions
        failures.append(("meetings", str(exc)))
        print(f"## Meetings — FAILED\n    {exc}\n")
        return
    print("## Meetings\n")
    if skipped:
        print(f"    skipped: {skipped}\n")
        return
    if not records:
        print("    none attended on this day\n")
        return
    for r in records:
        res = r["resolution"]
        mins = int((r["end"] - r["start"]).total_seconds() // 60)
        outcomes = ", ".join(f"{k} {v}" for k, v in sorted((r.get("outcomes") or {}).items())) or "none"
        print(f"    {r['start'].astimezone(TZ):%H:%M} {mins:>3}m  {(r['title'] or '')[:55]:<55} "
              f"→ {res.get('label') or 'Unassigned'} ({res.get('confidence')}) [{outcomes}]")
    print()


def report_one(record, args):
    res = record["resolution"]
    target = res["label"] or "Unassigned"
    print(f"## {record['title']}")
    print(f"    session   {record['sessionId']}")
    print(f"    turns     {record['humanTurns']} human / {record['messages']} messages")
    print(f"    workspace {record['workspace']}  ({record['workspaceHow']})")
    print(f"    resolved  {res['kind']} → {target}  ({res['how']}; confidence {res.get('confidence')})")
    print(f"    action    {record.get('actionId', '(dry run)')} [{record['actionOutcome']}]")
    print(f"    note      {record['note']}")
    print(f"    segments  {record['segments']}")
    if args.dry_run:
        print(f"    upsert    exponential {' '.join(shell_quote(a) for a in record['upsert'])}")
        print("    batch JSON:")
        for line in (record.get("batch") or "").splitlines():
            print(f"      {line}")
    else:
        outcomes = record.get("outcomes") or {}
        rendered = ", ".join(f"{k} {v}" for k, v in sorted(outcomes.items())) or "none"
        print(f"    entries   {rendered}")
    print()


def shell_quote(value):
    return value if re.fullmatch(r"[\w./:@-]+", value or "") else json.dumps(value)


def summarise(day, records, failures, args):
    total_outcomes = {}
    unassigned = []
    for record in records:
        for key, value in (record.get("outcomes") or {}).items():
            total_outcomes[key] = total_outcomes.get(key, 0) + value
        if record["resolution"]["kind"] == "none":
            unassigned.append(record["title"])

    created = sum(1 for r in records if r.get("actionOutcome") == "created")
    updated = len(records) - created
    if args.dry_run:
        action_line = f"{len(records)} Action(s) would be upserted"
    else:
        action_line = f"{created} Action(s) created, {updated} updated"

    print("---\n")
    if not args.dry_run:
        print(f"$ exponential time report --date {day.isoformat()}\n")
        proc = run_cli(["time", "report", "--date", day.isoformat(), "--pretty"], check=False)
        print((proc.stdout or proc.stderr).strip() or "(no output)")
        print()

    entries = ", ".join(f"{k} {v}" for k, v in sorted(total_outcomes.items())) or "none"
    print("## Summary\n")
    print(
        f"{len(records)} conversation(s) logged for {day.isoformat()}"
        f"{' (dry run — nothing written)' if args.dry_run else ''}: "
        f"{action_line}. "
        f"Time entries by outcome: {entries}. "
        + (
            f"{len(unassigned)} Action(s) ended up Unassigned and need placing on /time: "
            + "; ".join(unassigned) + "."
            if unassigned else "No Unassigned Actions."
        )
        + (f" {len(failures)} conversation(s) FAILED: "
           + "; ".join(f"{s[:8]} ({e[:80]})" for s, e in failures) + "."
           if failures else "")
    )
    print(
        "\nmerged/dropped are not errors — they mean the user's manual time already "
        "covered those minutes and won."
    )


if __name__ == "__main__":
    sys.exit(main())
