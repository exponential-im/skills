# Engineering

Skills I use daily for code work.

## User-invoked

Reachable only when you type them (Claude Code: `disable-model-invocation: true`; Codex: `policy.allow_implicit_invocation: false` in `agents/openai.yaml`).

- **[ask-matt](./ask-matt/SKILL.md)**: Ask which skill or flow fits your situation. A router over the user-invoked skills in this repo.
- **[grill-with-docs](./grill-with-docs/SKILL.md)**: Grilling session that also builds your project's domain model, sharpening terminology and updating `GLOSSARY.md` and ADRs inline.
- **[triage](./triage/SKILL.md)**: Move issues through a state machine of triage roles.
- **[improve-codebase-architecture](./improve-codebase-architecture/SKILL.md)**: Scan a codebase for deepening opportunities, present them as a visual HTML report, then grill through whichever one you pick.
- **[setup-expo-skills](./setup-expo-skills/SKILL.md)**: Configure this repo for the engineering skills (issue tracker, triage labels, domain doc layout). Run once per repo.
- **[to-prd](./to-prd/SKILL.md)**: Turn the current conversation into the human PRD: a page linked to a Feature in Exponential, with EARS requirements as native rows.
- **[to-robo-prd](./to-robo-prd/SKILL.md)**: Append the Agent PRD (implementation detail, scope map, tracer bullets) to the bottom of a feature's PRD page.
- **[to-tickets](./to-tickets/SKILL.md)**: Turn a feature's Agent PRD into few tickets (default one per scope) with the vertical-slice steps as ordered actions.
- **[implement](./implement/SKILL.md)**: Build the work described by a spec or set of tickets, driving `/tdd` at pre-agreed seams and closing out with `/code-review` before committing.
- **[interrogate](./interrogate/SKILL.md)**: Adversarial review of a diff or design: several sub-agents try to break it, and only findings a rerun proves survive. Reports, never fixes. Ported from pstack.
- **[correct](./correct/SKILL.md)**: Make the mistakes agents repeat in this repo impossible — architecture first, then types, then a lint whose error names the fix, then a test, docs last. Sweeps the repo, or turns one correction into a check now; freezes old violations with a ratchet. Ported from pstack.
- **[reflect](./reflect/SKILL.md)**: Mine this conversation for durable learnings and route each to a concrete edit on a skill the session used; nothing is edited before you approve. Ported from pstack.
- **[session-retro](./session-retro/SKILL.md)**: Retrospective on a hard coding session: suggests fixes to the agent's environment (navigation pointers, checks, coding standards, tool economy, information access), most severe first. Proposes only. Upstream's `retro`, renamed.
- **[wayfinder](./wayfinder/SKILL.md)**: Plan a huge chunk of work (more than one agent session can hold) as a shared map of decision tickets on the issue tracker, resolved one at a time until the way to the destination is clear.

## Model-invoked

Model- or user-reachable (rich trigger phrasing so the model can reach for them).

- **[prototype](./prototype/SKILL.md)**: Build a throwaway prototype to answer a design question: a single shareable HTML file for state/logic, or several toggleable UI variations.

- **[diagnosing-bugs](./diagnosing-bugs/SKILL.md)**: Disciplined diagnosis loop for hard bugs and performance regressions: build a feedback loop that goes red on this bug → minimise → hypothesise → instrument → fix → regression-test.
- **[research](./research/SKILL.md)**: Investigate a question against high-trust primary sources and capture the findings as a cited Markdown file in the repo, run as a background agent.
- **[tdd](./tdd/SKILL.md)**: Test-driven development with a red-green-refactor loop. Builds features or fixes bugs one vertical slice at a time.
- **[domain-modeling](./domain-modeling/SKILL.md)**: Actively build and sharpen a project's domain model by challenging terms, stress-testing with scenarios, and updating `GLOSSARY.md` and ADRs inline.
- **[codebase-design](./codebase-design/SKILL.md)**: Shared discipline and vocabulary for designing deep modules: small interfaces, clean seams, testable through the interface.
- **[to-bug](./to-bug/SKILL.md)**: File one known defect as a `BUG` ticket in [Exponential](https://www.exponential.im): coordinates read from the repo you're standing in, expected/actual/repro captured from the failing output already on screen.
- **[estimate-points](./estimate-points/SKILL.md)**: Story-point unestimated Exponential tickets on a fixed rubric + anchors, coordinates read from the repo; done tickets by default, planned or named ones on request.
- **[label-tickets](./label-tickets/SKILL.md)**: Add missing repo labels, and a Pillar where one fits, to open Exponential tickets from the workspace's label rubric; only adds clear-cut labels, lists the rest for a human; dry-run mode.
- **[to-expo](./to-expo/SKILL.md)**: Break any plan, spec, or PRD into independently-grabbable tickets in [Exponential](https://www.exponential.im) using vertical slices.
- **[start-ticket](./start-ticket/SKILL.md)**: Start work on an Exponential Ticket: fetch it, transition to `IN_PROGRESS`, check out (or create) its branch, and write the `.exponential/current-ticket` marker.
- **[ship-ticket](./ship-ticket/SKILL.md)**: Ship one Exponential Ticket: commit leftovers, run pre-ship checks, open or extend a PR, link it back to the Ticket, transition to `QA`, then run the review + autofix loop. Merges only with `--merge`.
- **[ship-this](./ship-this/SKILL.md)**: Ship the current working copy end-to-end with zero hand-holding: branch if needed, commit, push, open a PR, wait for the repo's automated reviewer (PR-Agent, CodeRabbit, or local `/pr-review`) and apply its findings, wait for CI, and squash-merge.
- **[cleanup](./cleanup/SKILL.md)**: Tear down after work that landed: remove the worktree, delete its branch, promote its Exponential Tickets from `QA` to `DONE`, and end with the all-clear on whether anything is still in flight. `/ship-this` and `/ship-ticket` hand off to it once a merge is real; `--all` sweeps the whole repo.
- **[setup-git-flow](./setup-git-flow/SKILL.md)**: Detect this repo's branching model and persist the resulting Promotion chain to `docs/agents/git-flow.md`.
- **[setup-merge-hook](./setup-merge-hook/SKILL.md)**: Scaffold the GitHub Action that promotes Exponential Tickets to `DONE` and/or ticks the merged scope's feature requirements, on merge to the deploy trigger.
- **[code-review](./code-review/SKILL.md)**: Two-axis review of the diff since a fixed point: **Standards** (does it follow the repo's coding standards, plus a Fowler smell baseline?) and **Spec** (does it faithfully implement the originating issue/spec?), run as parallel sub-agents.
- **[blast-radius](./blast-radius/SKILL.md)**: Find what a small-looking change could break beyond its diff, and prove the one fact it is safe because of by running real code. Ported from pstack.
- **[pr](./pr/SKILL.md)**: The shape a pull request body should take: a summary as the smallest visual that makes the change clear, before/after evidence that it works, and a merge-danger call (one-way or two-way door, plus blast radius).
- **[wizard](./wizard/SKILL.md)**: Generate an interactive bash wizard that walks a human through steps only they can perform: provisioning infrastructure, setting up credentials or CI secrets, walking an unfamiliar third-party dashboard, or running a one-off migration or cutover.
