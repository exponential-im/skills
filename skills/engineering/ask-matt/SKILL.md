---
name: ask-matt
description: Ask which skill or flow fits your situation. A router over the skills in this repo.
disable-model-invocation: true
---

# Ask Matt

You don't remember every skill, so ask.

Before stating what a skill does or recommending a step be skipped, read that skill's SKILL.md: the summaries here are for orientation only.

A **flow** is a path through the skills. Most paths run along one **main flow**, and two **on-ramps** merge onto it. Everything else is standalone, or a vocabulary layer that runs underneath.

## The main flow: idea → ship

The route most work travels. You have an idea and want it built.

1. **`/grill-with-docs`** sharpens the idea by interview. Start here whenever you are **working in a working directory**: it's stateful, retaining what it learns in `GLOSSARY.md` and ADRs. (No working directory? Use `/grill-me` instead, covered under Standalone. Both run the same `/grilling` primitive; `grill-with-docs` is the one that leaves a paper trail, which makes it the better of the two whenever a repo is there to leave it in.)
2. **Branch: can you settle every question in conversation?** If a question needs a runnable answer (state, business logic, a UI you have to see), detour through a prototype, bridged by **`/handoff`** in both directions (a prototype lives in its own directory, which is exactly what `/handoff` is for; see Phase boundaries):
   - **`/handoff`** out, then open a fresh session against that file,
   - **`/prototype`** to answer the question with throwaway code,
   - **`/handoff`** back what you learned, and reference it from the original idea thread.
3. **Branch: is this a multi-session build?**
   - **Yes** → **`/to-prd`** (turn the thread into the human PRD: a page linked to an Exponential Feature, with EARS requirement rows), then **`/to-robo-prd`** to append the Agent PRD (implementation decisions, scope map, tracer bullets), then **`/to-tickets`** to cut the work into few tickets: default one per scope, with the vertical slices as ordered actions and native **blocking edges** between tickets. Any ticket whose blockers are done can be grabbed. Work each one in a fresh session, bracketed by the ticket lifecycle: **`/start-ticket`** (fetch it, move it to `IN_PROGRESS`, check out its branch), **`/implement`**, then **`/ship-ticket`** (open the PR, link it, move the ticket to `QA`). Each ticket is self-contained, so the last one's context is disposable. (For work outside the Exponential feature registry, `/to-expo` is the standalone slicer.)
   - **No** → **`/implement`** right here, in the same context window.

   Either way, the code gets built by driving **`/tdd`** (one red-green slice at a time) and closes out with **`/code-review`**, a two-axis review (Standards + Spec) of the diff. `/implement` runs both per ticket. Reach for **`/tdd`** on its own when you just want to build a concrete behaviour test-first without a full spec, and **`/code-review`** on its own whenever you want to review a branch or PR against a fixed point.

   When the work goes up as a pull request, **`/pr`** shapes the body: the smallest visual that shows the change, before/after evidence that it works, and a one-way or two-way door call. It's model-invoked, so the agent reaches for it whenever it writes a PR. `/ship-ticket` and `/ship-this` carry their own body template (the `Ships:` line, the acceptance criteria, the Exponential link); `/pr`'s sections are added to that template, never swapped for it.

4. **`/session-retro`** closes the loop. After a build, and especially one that went sideways, it looks back over the session and suggests changes to the agent's **environment**, not the code: navigation pointers, automated checks, the coding standards `/code-review` enforces, steering files, tooling. Mechanical mistakes become deterministic checks; judgement calls become coding standards. The next build then starts from a better environment.

### Context hygiene

Keep steps 1–3 in **one unbroken context window** (don't compact or clear until after `/to-tickets`) so the grilling, PRD, and tickets all build on the same thinking. Each `/implement` then starts fresh, working from the ticket. Run `/session-retro` in the session it's looking back on, before you clear; after clearing, point it at that session's log instead.

The limit on this is the **[smart zone](https://www.aihero.dev/ai-coding-dictionary/smart-zone)**: the window (~150k tokens on state-of-the-art models) within which the model still reasons sharply. If a session approaches it before `/to-tickets`, don't push on degraded; `/compact` at the nearest phase boundary and carry on (see Phase boundaries).

### Adversarial verification

Two skills, ported from Lauren Tan's pstack, that sit between `/implement` and `/ship-ticket` for a change you don't trust yet. `/code-review` asks whether the diff follows the standards and matches the spec; these ask whether it can be made to *fail*, and only a run counts as proof.

- **`/interrogate`** — several sub-agents, each in its own worktree, try to break the diff (or a design, before `/to-tickets` cuts it). A finding survives only when rerunning its command reproduces the failure. Reports, never fixes; offers `/to-bug` to file each finding or `/tdd` to fix it with the repro as the red test.
- **`/blast-radius`** — for the small diff that could break something *outside* the diff. It finds the one fact the change is safe because of and proves it by running real code, saying which rung of the certainty ladder it reached. Model-invoked, so `/code-review` can reach for it too.

## On-ramps

A starting situation that generates work, then merges onto the main flow.

- **Bugs and requests piling up** → **`/triage`**. It moves issues through triage roles and produces agent-ready issues, which **`/implement`** later picks up.

  Triage is only for issues **you didn't create**: bug reports, incoming feature requests, anything that arrives raw. Tickets that `/to-tickets` produced are already agent-ready, so **don't triage them**.

- **Something's broken** → **`/diagnosing-bugs`**. For the hard ones: the bug that resists a first glance, the intermittent flake, the regression that crept in between two known-good states. It refuses to theorise until it has a **tight feedback loop** (one command that already goes red on *this* bug), then fixes with a regression test. Once the fix is in, run **`/session-retro`** in the same session to ask what would have prevented the bug; where the real finding is that there's no good seam to lock it down, that's a job for **`/improve-codebase-architecture`**.

- **You just hit a defect and don't want to stop and fix it** → **`/to-bug`**. One defect in, one `BUG` Ticket out — product and workspace read from the repo you're standing in, expected/actual/repro lifted from the failing output already on screen. It's the *capture* on-ramp, not the fix: reach for it when the bug is real but now isn't the moment. Its one hard rule is that it **never invents a repro** — an unconfirmed symptom is filed `NEEDS_REFINEMENT` rather than dressed up with steps nobody has run. Distinguish it from its two neighbours: **`/diagnosing-bugs`** is when you're fixing it *now*, and **`/triage`** is for issues that are already filed, by someone else, and need routing. Filing one bug through **`/to-expo`** is the wrong shape — that slices plans, and it'll spin up a worktree to do it.
- **The Metrics page's Points delivered line is flat, or a batch of tickets has no points** → **`/estimate-points`**. It reads the product from the repo, fetches the tickets with no points (done by default, planned on request, or named ones), scores them against a fixed rubric and anchor tickets, and writes the points back. The scale is fixed on purpose: change the anchors in `docs/agents/estimation.md`, never inside one run.
- **A Pillar page is missing tickets, or open tickets have no repo label** → **`/label-tickets`**. It reads the product and the label rubric from the repo, adds the labels that are clear-cut (by rule, or from the ticket body), never removes one, and lists the rest for a human. Run it with a dry run first. `/to-expo` and `/to-bug` use the same rubric when they create tickets, so the sweep only catches what slipped through.

- **A huge, foggy effort: a greenfield project or a huge feature build, too big for one session** → **`/wayfinder`**, the most cognitively demanding flow here. When the way from here to the destination isn't visible yet, it charts a **shared map** of **decision tickets** on the issue tracker and resolves them one at a time, producing **decisions, not deliverables**, until the fog is pushed back and the way is clear. Where **`/grill-with-docs`** sharpens an idea you can hold in one session, wayfinder is for the idea you can't, and it's slower and denser, so save it for exactly that, never a well-scoped feature.

  When the map clears, **it hands off, it doesn't build**: merge onto the main flow at **`/to-prd`**, which collapses the map's linked decisions into a buildable PRD, then `/to-robo-prd`, `/to-tickets`, and `/implement` as usual. Looping the map straight into `/implement` skips that collapse and throws the linked detail away, so go straight to `/implement` only when the effort turned out genuinely small.

## Codebase health

Not feature work, just upkeep.

- **`/improve-codebase-architecture`** runs whenever you have a spare moment to keep the codebase good for agents to operate in. It surfaces **deepening opportunities**; picking one _generates an idea_ you can take into the main flow at `/grill-with-docs`. It's the survey that finds the candidates; **`/codebase-design`** (below) is the bench you design the chosen one on.
- **`/cleanup`** — upkeep of the *desk*, not the codebase, and the last step of a session. After work merges, its worktree stays on disk and its Ticket stays in `QA`; this tears down both, but only where GitHub confirms the PR actually merged. It ends with the **all-clear**: an explicit "nothing left in flight, close the tab" — or the list of what still wants you. What it declines to touch — a dirty worktree, a `QA` Ticket whose PR is still open — is the point. `/ship-this` and `/ship-ticket` hand off to it automatically once a merge is real; reach for it by hand when `QA` has become a graveyard, or with `--all` to sweep every stale worktree at once. Where a repo has `/setup-merge-hook` wired, the Ticket half happens on every merge and you only need this for the worktrees and the verdict.

- **`/correct`** — when you keep correcting agents for the same mistake, or right after one correction you want enforced (`/correct <the correction>` skips the search). It mines commits, reverts, and review comments for mistake *classes*, then makes each impossible at the highest level that works — architecture, then types, then a lint whose error names the fix, then a test, docs last — proving each check fails on a real past mistake. Where a pattern is already common, it freezes the count with a ratchet instead of fixing every case. It keeps a rule table in the agent instruction file pairing each rule with what enforces it.

## Vocabulary underneath

Two model-invoked references that run *beneath* the other skills, each the single source of truth for its vocabulary. Reach for them directly when the **words**, not the process, are the problem; or let the skills above pull them in.

- **`/domain-modeling`**: sharpen the project's *domain* language: challenge a fuzzy term, resolve an overloaded word ("account" doing three jobs), record a hard-to-reverse decision as an ADR. It's the active discipline `/grill-with-docs` drives to keep `GLOSSARY.md` a clean glossary.
- **`/codebase-design`** is the deep-module vocabulary (module, interface, depth, seam, adapter, leverage, locality) for designing a module's *shape*: a lot of behaviour behind a small interface at a clean seam. `/tdd` and `/improve-codebase-architecture` both speak it.

## Phase boundaries

A **phase** is a chunk of work inside a session: the grilling, the implementation, the QA. At the **boundary** between two of them you have five options, and picking between them is the fuzziest decision in this whole map:

- **Continue**: stay put. Costs nothing, loses nothing.
- **`/clear`**: empty the window, when nothing here matters to what's next.
- **`/handoff`** writes a portable markdown file. Narrow: only for a **new harness**, a **new directory**, a **colleague**, or forking a side task **mid-phase**. What it buys is portability.
- **Subagent**: send a tightly-scoped task to its own window and get a report back.
- **`/compact`** compresses this context and seeds a fresh session with it. The **default**, at the bottom of the tree rather than the first reach.

Read [PHASE-BOUNDARIES.md](PHASE-BOUNDARIES.md) for the ordered tree: the five questions, the reasoning behind each branch, and why the primary-source cost makes **Continue** the one to rule out first. Make the decision **at** a boundary; mid-phase, continue or split the rest into subagents.

## Standalone

Off the main flow entirely.

- **`/grill-me`**: the same relentless interview as `/grill-with-docs`, but **stateless**: it saves nothing locally and builds no `GLOSSARY.md`. Reach for it when you are **not working in a working directory** (sharpening a plan, a design, a piece of writing, anything with no repo under it). If you are in a working directory, use `/grill-with-docs` instead: it runs the same interview and leaves a paper trail, so it is strictly the better one.
- **`/grilling`** is the interview primitive itself: rounds, the frontier, facts are the agent's job and decisions are yours. `/grill-me` and `/grill-with-docs` are the two named ways in, and `/triage`, `/wayfinder` and `/improve-codebase-architecture` all run it internally. Reach for it directly only when you want the interview with no wrapper around it.
- **`/prototype`** is a small, throwaway program that answers one design question: does this state model feel right, or what should this UI look like. Throwaway is a constraint on how the code is written, not a promise to destroy it: the answer folds into the real code, and the prototype itself is kept as a **primary source** on a `prototype/<name>` branch out of main, pointed at from the implementation issue. It's the detour in step 2 of the main flow, but reach for it any time a design question is hard to settle on paper.
- **`/research`**: delegate reading legwork to a **background agent**: it investigates a question against **primary sources**, then leaves a cited Markdown file in the repo. Keep working while it reads. The file it produces is something to take *into* the main flow at `/grill-with-docs`, since research feeds the thinking rather than replacing it.
- **`/to-questionnaire`** comes in when the thing blocking you isn't in your head or the codebase but in **someone else's**, and it writes them a questionnaire to fill in. It's the inverse of `/grill-me`: instead of interviewing you about the subject, it interviews you about the **send** (who it's going to, what you need back) and aims the questions at the gap. What comes back is material for `/grill-with-docs` or `/to-prd`.
- **`/wizard`** is for the steps only a **human** can take: provisioning infrastructure, setting up credentials or CI secrets, clicking through an unfamiliar third-party dashboard, running a one-off migration or cutover. It generates an interactive bash script that opens each URL, captures each value, and writes it into `.env` and GitHub secrets, so the procedure stops being something you re-explain to an agent every time. Model-invoked, so the agent reaches for it the moment it hits a wall only you can pass. If the agent could just do it itself, it should; this is for where a human is genuinely in the loop.
- **`/wait-what`** is the corrective for a message that didn't land. Use it mid-conversation, inside any other skill, and the agent re-pitches what it just said with the context you were missing, in plain English, using the `GLOSSARY.md` vocabulary. It works after the fact; `/grill-with-docs` is the upfront cure, because a shared language agreed early is what stops the jargon arriving at all.
- **`/ship-this`**: ship the current working copy with no ticket ceremony: commit, PR against the right base, the repo's automated review and its fixes, CI, squash-merge. It is the ticket-free sibling of `/ship-ticket`; use it for a one-off change that never had a ticket.
- **`/teach`**: learn a concept over multiple sessions, using the current directory as a stateful workspace.
- **`/writing-for-agents`** is the reference for writing documents agents consume: skills, AGENTS.md, pointed-at docs.
- **`/ste`** — write or rewrite a ticket, PR body, PRD, page or report so that a person with no context can act on it. `/to-prd`, `/to-tickets`, `/to-expo`, `/to-bug`, `/ship-ticket` and the other skills that write text already use it, so type it only for text written outside them.
- **`/reflect`** — at the end of a long session, mine the transcript for lessons that will still hold in six months and route each to an edit on a skill the session used. It presents Accepted, Rejected, and a Backlog of what should become a check (that's `/correct`'s job) and edits nothing until you approve.
- **`/session-retro`** — after a session that was harder than it should have been, review how the agent worked and propose fixes to its *environment*: a navigation pointer, an automated check, a coding standard for `/code-review`, a cheaper tool, wider read access, or a pruned `AGENTS.md`. Where `/reflect` edits the skills a session used, this edits the repo around the agent; it hands skill edits to `/reflect` and repeated mechanical mistakes to `/correct`.

## Precondition

**`/setup-expo-skills`**: run before your first engineering flow to configure the issue tracker, triage labels, and doc layout the other skills assume. Custom issue trackers also work. It invokes **`/setup-git-flow`** as a sub-step to record the repo's branching model.

**`/setup-merge-hook`**: optional, once per repo, after `/setup-git-flow`. Scaffolds the GitHub Action that fires when a PR merges to the deploy trigger: promote Tickets `QA` → `DONE`, tick the merged scope's feature requirements as met, or both. Without it, those are manual steps after `/ship-ticket`.
