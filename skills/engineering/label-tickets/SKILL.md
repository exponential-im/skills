---
name: label-tickets
description: Add missing repo labels, and a Pillar where one fits, to open Exponential tickets — product and workspace resolved from the repo you're standing in, labels chosen from the workspace's label rubric. Only adds clear-cut labels, never removes one, and lists the rest for a human. Has a dry-run mode. Use when the user says "label the tickets", "run the label sweep", "/label-tickets", "which tickets have no repo label", or a Pillar page is missing tickets.
---

# Label tickets

Open Tickets with a label gap in, clear-cut labels added, a "left for a human" list out.

A **gap** is a ticket with no repo label, when the work touches code. A missing
Pillar is not a gap on its own: the rule is "a Pillar when one fits". The sweep adds
a Pillar when the rubric says one clearly applies (the "Implies" column of a
topic or repo label) or the ticket's words put it in one Pillar's area.
Open means every status except `DONE`, `DEPLOYED` and `ARCHIVED`.

The defining constraint: **add only what is clear-cut, and never remove a label.**
A wrong label hides a ticket on the wrong Pillar page. A missing one only leaves it
on the human list. When in doubt, leave it for a human.

## Prerequisites

- `exponential auth status` succeeds. If not, tell the user to run `exponential auth login --token <jwt> --api-url <url>` and stop.
- If the repo's `CLAUDE.md` says agents need a `HOME=` prefix on `exponential` calls, put the same prefix on every `python3` command below. The scripts call `exponential` and read the CLI's token from `$HOME`.

## Process

### 1. Resolve the coordinates and the rubric

Do as `/estimate-points` does: `git rev-parse --show-toplevel`, then read
`<root>/docs/agents/issue-tracker.md`. Take **Workspace** and **Product** (first
backticked token is the slug, the second the CUID; prefer the CUID). In a worktree
where the file is absent, retry from the main checkout (`git rev-parse --git-common-dir`).

Find the line that contains `Label rubric`. Its first backticked token is an
Exponential page id or a path to a Markdown file (relative to the repo root):

```
- **Label rubric**: Exponential page `cmx1xdbcr000wl208qi4ft6ou` (https://…)
```

A rubric the user names beats the file. **No rubric → stop** and say so. This skill
does not guess labels without one.

### 2. Decide the mode

| User says | Mode |
|---|---|
| "dry run", "preview", "what would you add" | dry run: report only, write nothing |
| a scheduled or unattended run | dry run, unless the schedule says "apply" |
| anything else | dry run first, show the report, apply on the user's yes |

### 3. Parse the rubric and fetch

```bash
python3 <skill-dir>/rubric.py <page-id-or-path> --out <scratch>/rubric.json
python3 <skill-dir>/fetch.py --workspace <ws> --product <product> --rubric <scratch>/rubric.json --out <scratch>/todo.json
```

`fetch.py` reads every open ticket's tags (tRPC `tag.listForEntity`, 6 at a time;
about a minute for 500 tickets). It adds these labels by rule, with no judgement:

- a repo label when the PR URL or the body links to that repo on GitHub;
- `bug` when the type is `BUG`;
- the replacement for a retired label, when the rubric names exactly one;
- the Pillar a topic label or a repo label implies (the "Implies" column of either table).

It prints how many tickets still have a gap. Zero → say so and stop.

### 4. Judge the gaps

Each ticket in `todo.json` with a non-empty `gaps` list needs a judgement. ≤ 60:
judge them yourself. More: split into batches of ~80 and give each to a subagent
with **the rubric's Pillar, Repo and Topic tables pasted verbatim**. Every judge must
read the **body**, not only the title, and write `<scratch>/judged<n>.json`:

```json
{"<ticket id>": {"add": ["Reliability", "shop-api"], "no_repo": false, "human": null}}
```

- `add`: labels by name or id, from the rubric only.
- A **Pillar** only when the ticket's own words put it in that Pillar's "Use when" area. Process or meta work with no Pillar gets `Process`.
- A **repo label** only when the body names that repo, its files, or a surface only that repo owns. "The map" or "the API" alone is not enough when two repos could own it.
- `no_repo: true` for research, design and process work with no code change.
- **Topic labels** that clearly fit. They are optional; never add one to fill a gap.
- `human`: one short reason when the repo gap stays open ("repo unclear: API or pipeline", "empty body").

Judges see every picked ticket, so they can also add a clear-cut Pillar to a ticket
that is only there for its repo gap. They never leave a ticket for a human only
because it has no Pillar.

### 5. Check, then apply

```bash
python3 <skill-dir>/apply.py <scratch>/rubric.json <scratch>/todo.json <scratch>/judged*.json --report <scratch>/report.md --dry-run
```

`apply.py` refuses on unjudged tickets or labels not in the rubric. It adds the
Pillar a judged topic or repo label implies. Read the report: a batch where most tickets
get the same Pillar is suspect. Re-judge it before you apply.

To apply, run the same command without `--dry-run`. It adds each ticket's labels in
one `tickets update --add-label …` call (which keeps every existing tag), reads the
tags back, and fails a ticket that lost a tag or is missing one it added.

### 6. Report

Give the user the report path and the counts: tickets labelled, labels added by
rule and by judgement, and the "left for a human" list with each reason.

## Scheduled runs

A scheduled run needs: a checkout with the `Label rubric` line, the `HOME=` prefix
if the repo uses one, and a decision on dry run or apply. Post the report where the
team reads it (a ticket comment or a page). Never apply from a schedule without
the user's standing yes.
