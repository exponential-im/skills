# Skills for teams that ship with AI agents

Good skills exist for thinking and coding with an agent. These cover the rest: from an agreed plan to a merged pull request that people can trust.

We use them every day in a small team. They are built on [Matt Pocock's skills](https://github.com/mattpocock/skills), and work in Claude Code, Codex and other agents that read the Agent Skills format.

## The workflow

| Step | Skill | What you get |
|---|---|---|
| 1. Agree | [`/grill-with-docs`](./skills/engineering/grill-with-docs/SKILL.md) | The agent asks you questions until the plan is clear. It records the terms and the decisions. |
| 2. Specify | [`/to-prd`](./skills/engineering/to-prd/SKILL.md), then [`/to-robo-prd`](./skills/engineering/to-robo-prd/SKILL.md) | One page with two parts: the requirements for people, and the build details for agents. |
| 3. Slice | [`/to-tickets`](./skills/engineering/to-tickets/SKILL.md) | A few tickets, usually one for each scope. Each ticket is one branch and one pull request. |
| 4. Build | [`/start-ticket`](./skills/engineering/start-ticket/SKILL.md), then [`/implement`](./skills/engineering/implement/SKILL.md) | The right branch, tests first, and a review before the commit. |
| 5. Ship | [`/ship-ticket`](./skills/engineering/ship-ticket/SKILL.md) | Your checks run, the pull request opens, and the agent works through the automated review. |
| 6. Close | [`/cleanup`](./skills/engineering/cleanup/SKILL.md) | The worktree is gone, the ticket is closed, and you know if anything is still open. |

You do not need all of it. Each skill also works alone.

### Skills that keep quality up

- [`/ste`](./skills/productivity/ste/SKILL.md) writes tickets, pull requests and specs in short, plain sentences. A second agent with no background then says what it cannot understand.
- [`/correct`](./skills/engineering/correct/SKILL.md) turns a mistake that agents repeat into a check, so that it cannot happen again.
- [`/interrogate`](./skills/engineering/interrogate/SKILL.md) tries to break a change or a design. It reports only what it can prove.
- [`/blast-radius`](./skills/engineering/blast-radius/SKILL.md) finds what a small change could break somewhere else.

## Install

**Choose the skills you want.** This copies them into your project:

```bash
npx skills@latest add exponential-im/skills
```

**Or install all of them as a Claude Code plugin.** It updates when we release a new version:

```bash
claude plugin marketplace add exponential-im/skills
claude plugin install expo-skills@exponential
```

Use one way, not both. With both, you get each skill twice.

Then run `/setup-expo-skills` once in each repo. It asks where your tickets live, where your docs go, and if your team has a list of agreed terms. If you choose the skills one by one, include this one.

## What you need

The skills that write or read tickets and PRDs need [Exponential](https://www.exponential.im), which is open source, and its [CLI](https://github.com/exponential-im/exponential-cli). These are `/to-prd`, `/to-robo-prd`, `/to-tickets`, `/to-expo`, `/to-bug`, `/start-ticket`, `/ship-ticket`, `/estimate-points`, `/label-tickets` and `/setup-merge-hook`.

The others work without it, for example `/grill-me`, `/tdd`, `/ship-this`, `/ste`, `/correct` and `/code-review`.

## Where they come from

- **Matt Pocock.** This repo is a fork of [mattpocock/skills](https://github.com/mattpocock/skills). Most of the skills for thinking and building are Matt's, such as `/grilling`, `/tdd` and `/domain-modeling`. Read Matt's README for the reasons behind them.
- **pstack.** `/interrogate`, `/correct`, `/reflect` and `/blast-radius` are ported from [pstack](https://github.com/cursor/plugins/tree/main/pstack).
- **Us.** The path from a PRD to a merged pull request, and `/ste`.

The licence is [MIT](./LICENSE), the same as the original.

## If you work with us

Read [EXPONENTIAL-TEAM.md](./EXPONENTIAL-TEAM.md). It has the full setup, the daily workflow, and how to change a skill.

## All skills

These split on one axis — who can invoke them. **User-invoked** skills are reachable only when you type them (e.g. `/grill-me`); their job is to orchestrate. **Model-invoked** skills can be invoked by you _or_ reached for automatically by the agent when the task fits; they hold the reusable discipline. A user-invoked skill may invoke model-invoked skills, but never another user-invoked one.

### Engineering

Skills for daily code work.

**User-invoked**

- **[ask-matt](./skills/engineering/ask-matt/SKILL.md)** — Ask which skill or flow fits your situation. A router over the user-invoked skills in this repo.
- **[grill-with-docs](./skills/engineering/grill-with-docs/SKILL.md)** — Grilling session that also builds your project's domain model, sharpening terminology and updating `GLOSSARY.md` and ADRs inline.
- **[triage](./skills/engineering/triage/SKILL.md)** — Move issues through a state machine of triage roles.
- **[improve-codebase-architecture](./skills/engineering/improve-codebase-architecture/SKILL.md)** — Scan a codebase for deepening opportunities, present them as a visual HTML report, then grill through whichever one you pick.
- **[setup-expo-skills](./skills/engineering/setup-expo-skills/SKILL.md)** — Configure this repo for the engineering skills (issue tracker, triage labels, domain doc layout). Run once per repo before using the other engineering skills.
- **[to-prd](./skills/engineering/to-prd/SKILL.md)** — Turn the current conversation into the human PRD: a page linked to a Feature in Exponential, with EARS requirements as native rows. No interview — just synthesizes what you've already discussed.
- **[to-robo-prd](./skills/engineering/to-robo-prd/SKILL.md)** — Append the Agent PRD (implementation detail, scope map, tracer bullets) to the bottom of a feature's PRD page.
- **[to-tickets](./skills/engineering/to-tickets/SKILL.md)** — Turn a feature's Agent PRD into few tickets (default one per scope) with the vertical-slice steps as ordered actions.
- **[implement](./skills/engineering/implement/SKILL.md)** — Build the work described by a spec or set of tickets, driving `/tdd` at pre-agreed seams and closing out with `/code-review` before committing.
- **[interrogate](./skills/engineering/interrogate/SKILL.md)** — Adversarial review of a diff or design: several sub-agents try to break it, and only findings a rerun proves survive. Reports, never fixes. Ported from [pstack](https://github.com/cursor/plugins/tree/main/pstack).
- **[correct](./skills/engineering/correct/SKILL.md)** — Make the mistakes agents repeat in this repo impossible — architecture first, then types, then a lint whose error names the fix, then a test, docs last. Sweeps the repo, or turns one correction into a check now; freezes old violations with a ratchet. Ported from [pstack](https://github.com/cursor/plugins/tree/main/pstack).
- **[reflect](./skills/engineering/reflect/SKILL.md)** — Mine this conversation for durable learnings and route each to a concrete edit on a skill the session used; nothing is edited before you approve. Ported from [pstack](https://github.com/cursor/plugins/tree/main/pstack).
- **[session-retro](./skills/engineering/session-retro/SKILL.md)** — Retrospective on a coding session that was harder than it should have been: suggests fixes to the agent's environment (navigation pointers, checks, coding standards, tool economy, information access), most severe first. Proposes only. Ported from upstream `retro`, renamed so it does not clash with gstack's `/retro`.
- **[wayfinder](./skills/engineering/wayfinder/SKILL.md)** — Plan a huge chunk of work, more than one agent session can hold, as a shared map of investigation tickets on the issue tracker — resolve them one at a time until the way to the destination is clear.

**Model-invoked**

- **[prototype](./skills/engineering/prototype/SKILL.md)** — Build a throwaway prototype to answer a design question — a runnable terminal app for state/logic questions, or several radically different UI variations toggleable from one route.
- **[diagnosing-bugs](./skills/engineering/diagnosing-bugs/SKILL.md)** — Disciplined diagnosis loop for hard bugs and performance regressions: reproduce → minimise → hypothesise → instrument → fix → regression-test.
- **[research](./skills/engineering/research/SKILL.md)** — Investigate a question against high-trust primary sources and capture the findings as a cited Markdown file in the repo, run as a background agent.
- **[tdd](./skills/engineering/tdd/SKILL.md)** — Test-driven development with a red-green-refactor loop. Builds features or fixes bugs one vertical slice at a time.
- **[domain-modeling](./skills/engineering/domain-modeling/SKILL.md)** — Actively build and sharpen a project's domain model — challenge terms against the glossary, stress-test with edge-case scenarios, and update `GLOSSARY.md` and ADRs inline.
- **[codebase-design](./skills/engineering/codebase-design/SKILL.md)** — Shared discipline and vocabulary for designing deep modules: a lot of behaviour behind a small interface, placed at a clean seam, testable through that interface.
- **[to-bug](./skills/engineering/to-bug/SKILL.md)** — File one known defect as a `BUG` ticket in [Exponential](https://www.exponential.im) in a single shot: product and workspace resolved from the repo you're standing in, expected/actual/repro captured from the failing output already on screen. Never invents a repro — files as `NEEDS_REFINEMENT` instead.
- **[estimate-points](./skills/engineering/estimate-points/SKILL.md)** — Give story points to unestimated [Exponential](https://www.exponential.im) tickets: product and workspace read from the repo you're standing in, scored against a fixed rubric and anchor tickets so estimates don't drift between runs.
- **[label-tickets](./skills/engineering/label-tickets/SKILL.md)** — Add missing repo labels, and a Pillar where one fits, to open [Exponential](https://www.exponential.im) tickets, chosen from the workspace's label rubric. Adds only clear-cut labels, never removes one, lists the rest for a human, and has a dry-run mode.
- **[to-expo](./skills/engineering/to-expo/SKILL.md)** — Break any plan, spec, or PRD into independently-grabbable tickets in [Exponential](https://www.exponential.im) using vertical slices.
- **[start-ticket](./skills/engineering/start-ticket/SKILL.md)** — Start work on an Exponential Ticket: fetch it, transition to `IN_PROGRESS`, check out (or create) its branch, and write the `.exponential/current-ticket` marker.
- **[ship-ticket](./skills/engineering/ship-ticket/SKILL.md)** — Ship one Exponential Ticket: commit leftovers, run pre-ship checks, open or extend a PR, link it back to the Ticket, transition to `QA`, then wait for the repo's automated reviewer and apply its findings. Merges only with `--merge`.
- **[ship-this](./skills/engineering/ship-this/SKILL.md)** — Ship the current working copy end-to-end with zero hand-holding: branch if needed, commit, push, open a PR against the right base, wait for whichever automated reviewer the repo has (PR-Agent, CodeRabbit, or a local `/pr-review`) and apply its findings, wait for CI, and squash-merge. The ticket-free sibling of `/ship-ticket`.
- **[cleanup](./skills/engineering/cleanup/SKILL.md)** — Tear down after work that landed: remove the git worktree, delete its branch, promote its Exponential Tickets from `QA` to `DONE`, and close with the all-clear — an explicit statement of whether anything is still in flight, so you know whether you can close the tab. `/ship-this` and `/ship-ticket` hand off to it once a merge is real; `--all` sweeps the whole repo.
- **[setup-git-flow](./skills/engineering/setup-git-flow/SKILL.md)** — Detect this repo's branching model and persist the resulting Promotion chain to `docs/agents/git-flow.md` so `/ship-ticket` and `/setup-merge-hook` know the featureBase and deploy trigger.
- **[setup-merge-hook](./skills/engineering/setup-merge-hook/SKILL.md)** — Scaffold the GitHub Action that reacts to a merge into the deploy trigger: promote Exponential Tickets from `QA` to `DONE`, tick the merged scope's feature requirements as met, or both.
- **[code-review](./skills/engineering/code-review/SKILL.md)** — Two-axis review of the diff since a fixed point: **Standards** (does it follow the repo's coding standards, plus a Fowler smell baseline?) and **Spec** (does it faithfully implement the originating issue/PRD?), run as parallel sub-agents so neither pollutes the other.
- **[blast-radius](./skills/engineering/blast-radius/SKILL.md)** — Find what a small-looking change could break beyond its diff, and prove the one fact it is safe because of by running real code. Ported from [pstack](https://github.com/cursor/plugins/tree/main/pstack).
- **[pr](./skills/engineering/pr/SKILL.md)**: The shape a pull request body should take: a summary as the smallest visual that makes the change clear, before/after evidence that it works, and a merge-danger call (one-way or two-way door, plus blast radius).
- **[wizard](./skills/engineering/wizard/SKILL.md)**: Generate an interactive bash wizard that walks a human through steps only they can perform: provisioning infrastructure, setting up credentials or CI secrets, walking an unfamiliar third-party dashboard, or running a one-off migration or cutover.

### Productivity

General workflow tools, not code-specific.

**User-invoked**

- **[grill-me](./skills/productivity/grill-me/SKILL.md)** — Get relentlessly interviewed about a plan or design until every branch of the decision tree is resolved.
- **[handoff](./skills/productivity/handoff/SKILL.md)** — Compact the current conversation into a handoff document so another agent can continue the work.
- **[teach](./skills/productivity/teach/SKILL.md)** — Teach the user a new skill or concept over multiple sessions, using the current directory as a stateful teaching workspace.
- **[to-questionnaire](./skills/productivity/to-questionnaire/SKILL.md)**: Turn a decision you can't answer alone into a Markdown questionnaire for the one person who can, filled in async, or together over a meeting. It grills you about the send (who it's for, what you need back), not the subject.
- **[wait-what](./skills/productivity/wait-what/SKILL.md)**: Fire this the moment a message doesn't land. The agent re-pitches it with the context you're missing, in plain English, using your `GLOSSARY.md` vocabulary.

**Model-invoked**

- **[grilling](./skills/productivity/grilling/SKILL.md)** — Interview the user relentlessly about a plan, decision, or idea until every branch of the decision tree is resolved. The reusable loop behind `grill-me` and `grill-with-docs`.
- **[ste](./skills/productivity/ste/SKILL.md)** — The writing standard for text that other people read, based on ASD-STE100 Simplified Technical English: point first, one word for one meaning, short active sentences. Uses the repo's terms file, checks the draft with a script, and tests it on a reader with no context. Every skill that writes a ticket, PR body, PRD or report uses it.
- **[writing-for-agents](./skills/productivity/writing-for-agents/SKILL.md)**: Writing documents for agents: skills, AGENTS.md/CLAUDE.md, and any doc an agent reaches by a pointer.
