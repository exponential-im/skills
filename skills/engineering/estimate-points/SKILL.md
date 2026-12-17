---
name: estimate-points
description: Give story points to Exponential tickets that have none — product and workspace resolved from the repo you're standing in, scored against a fixed rubric and anchor tickets so every run scores the same way. Use when the user says "estimate points", "point the tickets", "run the point estimation", "estimate ticket #123", or the Metrics page's Points delivered line is flat because tickets are unestimated.
---

# Estimate points

Unestimated Tickets in, story points out. Retrospective (done work, so the
Metrics page's Points delivered line means something) or forward (planned work).

The defining constraint: **the scale doesn't drift between runs.** The rubric and
anchors are fixed, so a ticket scored next week gets the same points it would
today. If the anchors feel wrong, change them in a file (with the user) — never
recalibrate inside one run.

## Prerequisites

- `exponential auth status` succeeds. If not, tell the user to run `exponential auth login --token <jwt> --api-url <url>` and stop.
- If the repo's `CLAUDE.md` says agents need a `HOME=` prefix on `exponential` calls, put the same prefix on the `python3` commands below — the scripts shell out to `exponential` and inherit `HOME`.

## Process

### 1. Resolve the coordinates from the repo

Exactly as `/to-bug` does: `git rev-parse --show-toplevel`, then read
`<root>/docs/agents/issue-tracker.md` and take **Workspace** and **Product** —
first backticked token is the slug, the second (if present) the CUID; prefer
the CUID. In a worktree where the file is absent, retry from the main checkout
(`git rev-parse --git-common-dir`).

Precedence: a coordinate in the user's sentence beats the file. If neither
gives a product, run `exponential products list --workspace <slug|id> --json`
and ask. **Never guess a product from the folder name** — a near-miss writes
points into someone else's backlog.

### 2. Decide the scope

| User says | Pass to `fetch.py` |
|---|---|
| nothing specific | `--status DONE,DEPLOYED` (default) |
| "planned" / "upcoming" | `--status READY_TO_PLAN,COMMITTED` |
| a ticket ("#123", a CUID, a shortId) | `--ticket <number\|cuid>` (repeatable) |

`--ticket` scores the named tickets even if they already have points (it's a
deliberate re-score); the status scope only ever picks up `points = null`.

### 3. Fetch

```bash
python3 <skill-dir>/fetch.py --workspace <ws> --product <product> [--status … | --ticket …] --out <scratch>/todo.json
```

Prints the count and how many have empty/stub bodies. Zero → say so and stop.

### 4. Load the anchors

If `<root>/docs/agents/estimation.md` exists, its anchors table **replaces** the
default one below (same format), and its reference distribution, if it has one,
replaces the default distribution in step 6 — that's how a repo calibrates to its own
team's past estimates. Otherwise use the defaults.

### 5. Score

≤ 60 tickets: score them yourself. More: split into batches of ~80 and give each
to a subagent with **the Rubric and the active Anchors pasted verbatim**. Every
scorer must:

- read each ticket's **body**, not just its title — a title-only pass changed
  ~70% of estimates on re-check in the first run;
- answer the rubric questions, then snap to the nearest anchor;
- write `{"<ticket id>": points}` covering every input id to `<scratch>/est<n>.json`.

A subagent that reports it skimmed ("mostly from titles", "from body length")
gets sent back to redo the batch.

### 6. Check and apply

```bash
python3 <skill-dir>/apply.py <scratch>/todo.json <scratch>/est*.json --dry-run
python3 <skill-dir>/apply.py <scratch>/todo.json <scratch>/est*.json
```

`apply.py` refuses on missing/unknown ids or off-scale values and prints the
distribution. Compare it with the reference below: a batch with > 20% 1s, or no
5s at all, is suspect — re-score it before applying.

### 7. Report

Count written, the distribution, every 13 (each one is a ticket that should have
been split), and the tickets scored from an empty body (title-only, lowest
confidence).

## Rubric

Points measure **total effort to done** — review, tests and deploy included,
not just code size. Ask, in order:

1. **How many repos / surfaces?** One file or copy → 1. One component or endpoint → 2–3. Front + API, or API + pipeline → 5. Three+ repos or a new subsystem → 8.
2. **New concepts?** Schema change, new entity, new job, ADR → at least 3. Several new concepts or a data-model redesign → 8.
3. **Unknowns?** Spike / research with a written outcome → 3–5 (timeboxed). Root-causing an unknown production failure → 5–8.
4. **Non-code work** (meetings, emails, reviews, inviting users) → 1–2.
5. **13** = a multi-week migration or rebuild that should have been split. Rare; always flagged.

Empty or stub body: score from title + type, take the lower of two candidate
values, and list it as low-confidence.

## Default anchors

Made-up tickets for an online shop. They show the size of each step on the scale.
A repo with its own history replaces them in `docs/agents/estimation.md` (step 4).

| Pts | Ticket | Why |
|---|---|---|
| 1 | Cart button overlaps the logo on small screens | one CSS fix |
| 1 | Remove the old banner from the home page | deletion |
| 1 | Add "Parcel" to the glossary and link its ADR | doc line |
| 1 | Ask the courier for a new test account | an email |
| 2 | "Download invoice" and "View order" buttons do nothing | wire two handlers |
| 2 | Add a phone number to the account page | one field end-to-end |
| 2 | Run the version tag inside the build job | single CI change |
| 2 | Make sold-out sizes easier to see | styling on one component |
| 3 | Refresh stock levels: age limit, daily minimum and manual override | one rule, several cases, tests |
| 3 | Add `orders.paidAt`, read from the payment message | column + parser |
| 3 | Spike: compare two search services | timeboxed spike + write-up |
| 3 | Price filter with a slider on the category page | one UI feature |
| 5 | Decide who can get a refund, and tell the customer and the warehouse | several rules + fan-out |
| 5 | "My returns" in the account area | new view over a new query |
| 5 | Side panel that previews and edits an order | substantial new UI |
| 5 | Import delivery zones from the courier's service | cross-system ingest |
| 8 | Workers run out of memory and block the order queue | prod root-cause + infra |
| 8 | Rebuild product recommendations so that each part updates alone | pipeline redesign |
| 8 | Show the whole shop in Spanish | app-wide |
| 13 | Move all production systems to a new host | multi-week migration |
| 13 | Find and fix everything that makes checkout slow | open-ended prod investigation |

## Reference distribution

A typical backlog of a few hundred done tickets: 1 ≈ 7% · 2 ≈ 23% · 3 ≈ 32% · 5 ≈ 26% · 8 ≈ 11% · 13 < 1%.
A run over similar work should land within a few points of each share.
