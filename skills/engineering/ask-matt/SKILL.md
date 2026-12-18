---
name: ask-matt
description: Ask which skill or flow fits your situation. A router over the skills in this repo.
disable-model-invocation: true
---

# Ask Matt

You don't remember every skill, so ask.

A **flow** is a path through the skills. Most paths run along one **main flow**, and two **on-ramps** merge onto it. Everything else is standalone, or a vocabulary layer that runs underneath.

## The main flow: idea → ship

The route most work travels. You have an idea and want it built.

1. **`/grill-with-docs`** — sharpen the idea by interview. Start here when you **have a codebase**: it's stateful, retaining what it learns in `CONTEXT.md` and ADRs. (No codebase? Use `/grill-me` — see Standalone. Both run the same `/grilling` primitive; `grill-with-docs` is the one that leaves a paper trail.)
2. **Branch — can you settle every question in conversation?** If a question needs a runnable answer (state, business logic, a UI you have to see), detour through a prototype, bridged by **`/handoff`** in both directions (see Crossing sessions):
   - **`/handoff`** out, then open a fresh session against that file,
   - **`/prototype`** to answer the question with throwaway code,
   - **`/handoff`** back what you learned, and reference it from the original idea thread.
3. **Branch — is this a multi-session build?**
   - **Yes** → **`/to-prd`** (turn the thread into the human PRD: a page linked to an Exponential Feature, with EARS requirement rows), then **`/to-robo-prd`** to append the Agent PRD (implementation decisions, scope map, tracer bullets), then **`/to-tickets`** to cut the work into few tickets — default one per scope, with the vertical slices as ordered actions and native blocking edges between tickets. Any ticket whose blockers are done can be grabbed — kick off **`/implement`** per ticket, **clearing context between each one**. (For work outside the Exponential feature registry — a cross-product epic, standalone chores — `/to-expo` is the standalone slicer; it is manual-only because it files many thin tickets and clogs a backlog when pointed at feature work.)
   - **No** → **`/implement`** right here, in the same context window.

   Either way, **`/implement`** builds each issue by driving **`/tdd`** internally — one red-green slice at a time — then closes out by running **`/code-review`**, a two-axis review (Standards + Spec) of the diff, before committing. Reach for **`/tdd`** on its own when you just want to build a concrete behaviour test-first without a full spec, and **`/code-review`** on its own whenever you want to review a branch or PR against a fixed point.

### Context hygiene

Keep steps 1–3 in **one unbroken context window** — don't compact or clear until after `/to-tickets` — so the grilling, spec, and tickets all build on the same thinking. Each `/implement` then starts fresh, working from the ticket.

The limit on this is the **[smart zone](https://www.aihero.dev/ai-coding-dictionary/smart-zone)**: the window (~120k tokens on state-of-the-art models) within which the model still reasons sharply. If a session approaches it before `/to-tickets`, don't push on degraded — `/handoff` and continue in a fresh thread.

### Adversarial verification

Two skills, ported from Lauren Tan's pstack, that sit between `/implement` and `/ship-ticket` for a change you don't trust yet. `/code-review` asks whether the diff follows the standards and matches the spec; these ask whether it can be made to *fail*, and only a run counts as proof.

- **`/interrogate`** — several sub-agents, each in its own worktree, try to break the diff (or a design, before `/to-tickets` cuts it). A finding survives only when rerunning its command reproduces the failure. Reports, never fixes; offers `/to-bug` to file each finding or `/tdd` to fix it with the repro as the red test.
- **`/blast-radius`** — for the small diff that could break something *outside* the diff. It finds the one fact the change is safe because of and proves it by running real code, saying which rung of the certainty ladder it reached. Model-invoked, so `/code-review` can reach for it too.

## On-ramps

A starting situation that generates work, then merges onto the main flow.

- **Bugs and requests piling up** → **`/triage`**. It moves issues through triage roles and produces agent-ready issues, which **`/implement`** later picks up.

  Triage is only for issues **you didn't create** — bug reports, incoming feature requests, anything that arrives raw. Tickets that `/to-tickets` produced are already agent-ready, so **don't triage them**.

- **Something's broken** → **`/diagnosing-bugs`**. For the hard ones: the bug that resists a first glance, the intermittent flake, the regression that crept in between two known-good states. It refuses to theorise until it has a **tight feedback loop** — one command that already goes red on *this* bug — then fixes with a regression test. Its post-mortem hands off to **`/improve-codebase-architecture`** when the real finding is that there's no good seam to lock the bug down.

- **You just hit a defect and don't want to stop and fix it** → **`/to-bug`**. One defect in, one `BUG` Ticket out — product and workspace read from the repo you're standing in, expected/actual/repro lifted from the failing output already on screen. It's the *capture* on-ramp, not the fix: reach for it when the bug is real but now isn't the moment. Its one hard rule is that it **never invents a repro** — an unconfirmed symptom is filed `NEEDS_REFINEMENT` rather than dressed up with steps nobody has run. Distinguish it from its two neighbours: **`/diagnosing-bugs`** is when you're fixing it *now*, and **`/triage`** is for issues that are already filed, by someone else, and need routing. Filing one bug through **`/to-expo`** is the wrong shape — that slices plans, and it'll spin up a worktree to do it.
- **The Metrics page's Points delivered line is flat, or a batch of tickets has no points** → **`/estimate-points`**. It reads the product from the repo, fetches the tickets with no points (done by default, planned on request, or named ones), scores them against a fixed rubric and anchor tickets, and writes the points back. The scale is fixed on purpose: change the anchors in `docs/agents/estimation.md`, never inside one run.
- **A Pillar page is missing tickets, or open tickets have no repo label** → **`/label-tickets`**. It reads the product and the label rubric from the repo, adds the labels that are clear-cut (by rule, or from the ticket body), never removes one, and lists the rest for a human. Run it with a dry run first. `/to-expo` and `/to-bug` use the same rubric when they create tickets, so the sweep only catches what slipped through.

- **A huge, foggy effort — a greenfield project or a huge feature build, too big for one session** → **`/wayfinder`**, the most cognitively demanding flow here. When the way from here to the destination isn't visible yet, it charts a **shared map** of **decision tickets** on the issue tracker and resolves them one at a time — producing **decisions, not deliverables** — until the fog is pushed back and the way is clear. Where **`/grill-with-docs`** sharpens an idea you can hold in one session, wayfinder is for the idea you can't — and it's slower and denser, so save it for exactly that, never a well-scoped feature.

  When the map clears, **it hands off, it doesn't build**: merge onto the main flow at **`/to-prd`**, which collapses the map's linked decisions into a buildable PRD, then `/to-robo-prd`, `/to-tickets`, and `/implement` as usual. Looping the map straight into `/implement` skips that collapse and throws the linked detail away — go straight to `/implement` only when the effort turned out genuinely small.

## Codebase health

Not feature work — upkeep.

- **`/improve-codebase-architecture`** — run whenever you have a spare moment to keep the codebase good for agents to operate in. It surfaces **deepening opportunities**; picking one _generates an idea_ you can take into the main flow at `/grill-with-docs`. It's the survey that finds the candidates; **`/codebase-design`** (below) is the bench you design the chosen one on.
- **`/cleanup`** — upkeep of the *desk*, not the codebase, and the last step of a session. After work merges, its worktree stays on disk and its Ticket stays in `QA`; this tears down both, but only where GitHub confirms the PR actually merged. It ends with the **all-clear**: an explicit "nothing left in flight, close the tab" — or the list of what still wants you. What it declines to touch — a dirty worktree, a `QA` Ticket whose PR is still open — is the point. `/ship-this` and `/ship-ticket` hand off to it automatically once a merge is real; reach for it by hand when `QA` has become a graveyard, or with `--all` to sweep every stale worktree at once. Where a repo has `/setup-merge-hook` wired, the Ticket half happens on every merge and you only need this for the worktrees and the verdict.

- **`/correct`** — when you keep correcting agents for the same mistake, or right after one correction you want enforced (`/correct <the correction>` skips the search). It mines commits, reverts, and review comments for mistake *classes*, then makes each impossible at the highest level that works — architecture, then types, then a lint whose error names the fix, then a test, docs last — proving each check fails on a real past mistake. Where a pattern is already common, it freezes the count with a ratchet instead of fixing every case. It keeps a rule table in the agent instruction file pairing each rule with what enforces it.

## Vocabulary underneath

Two model-invoked references that run *beneath* the other skills — each the single source of truth for its vocabulary. Reach for them directly when the **words**, not the process, are the problem; or let the skills above pull them in.

- **`/domain-modeling`** — sharpen the project's *domain* language: challenge a fuzzy term, resolve an overloaded word ("account" doing three jobs), record a hard-to-reverse decision as an ADR. It's the active discipline `/grill-with-docs` drives to keep `CONTEXT.md` a clean glossary.
- **`/codebase-design`** — the deep-module vocabulary (module, interface, depth, seam, adapter, leverage, locality) for designing a module's *shape*: a lot of behaviour behind a small interface at a clean seam. `/tdd` and `/improve-codebase-architecture` both speak it.

## Crossing sessions

- **`/handoff`** — when a thread is full or you need to branch off (e.g. into a `/prototype` session), this compacts the conversation into a markdown file. You don't continue in place — you **open a new session and reference that file** to carry the context across. It's the bridge between context windows, in either direction. Use it when you want a **fresh session** but need the **current conversation preserved**.
- **`/compact`** (built-in) — stay in the **same conversation**, letting the earlier turns be summarized. Use it at **intentional breaks between phases**, when you don't mind losing the verbatim history. Don't compact mid-phase — the agent can lose its way. `/handoff` forks; `/compact` continues.

## Standalone

Off the main flow entirely.

- **`/grill-me`** — the same relentless interview as `/grill-with-docs`, but for when you have **no codebase**. Stateless: it saves nothing locally, builds no `CONTEXT.md`. Reach for it to sharpen any plan or design that doesn't live in a repo.
- **`/prototype`** — a small, throwaway program that answers one design question: does this state model feel right, or what should this UI look like. Throwaway from day one — keep the answer, delete the code. It's the detour in step 2 of the main flow, but reach for it any time a design question is hard to settle on paper.
- **`/research`** — delegate reading legwork to a **background agent**: it investigates a question against **primary sources**, then leaves a cited Markdown file in the repo. Keep working while it reads. The file it produces is something to take *into* the main flow at `/grill-with-docs` — research feeds the thinking, it doesn't replace it.
- **`/teach`** — learn a concept over multiple sessions, using the current directory as a stateful workspace.
- **`/ste`** — write or rewrite a ticket, PR body, PRD, page or report so that a person with no context can act on it. `/to-prd`, `/to-tickets`, `/to-expo`, `/to-bug`, `/ship-ticket` and the other skills that write text already use it, so type it only for text written outside them.
- **`/writing-great-skills`** — reference for writing and editing skills well.
- **`/reflect`** — at the end of a long session, mine the transcript for lessons that will still hold in six months and route each to an edit on a skill the session used. It presents Accepted, Rejected, and a Backlog of what should become a check (that's `/correct`'s job) and edits nothing until you approve.
- **`/session-retro`** — after a session that was harder than it should have been, review how the agent worked and propose fixes to its *environment*: a navigation pointer, an automated check, a coding standard for `/code-review`, a cheaper tool, wider read access, or a pruned `AGENTS.md`. Where `/reflect` edits the skills a session used, this edits the repo around the agent; it hands skill edits to `/reflect` and repeated mechanical mistakes to `/correct`.

## Precondition

**`/setup-expo-skills`** — run before your first engineering flow to configure the issue tracker, triage labels, and doc layout the other skills assume. Custom issue trackers also work. It invokes **`/setup-git-flow`** as a sub-step to record the repo's branching model.

**`/setup-merge-hook`** — optional, once per repo, after `/setup-git-flow`. Scaffolds the GitHub Action that fires when a PR merges to the deploy trigger: promote Tickets `QA` → `DONE`, tick the merged scope's feature requirements as met, or both. Without it, those are manual steps after `/ship-ticket`.
