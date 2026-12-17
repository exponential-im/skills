---
name: interrogate
description: Adversarial review of a diff or design — several sub-agents try to break it, and only findings a rerun proves survive. Reports, never fixes.
disable-model-invocation: true
---

# Interrogate

Adversaries try to break a change or a design. A finding survives only when a run proves it. Report the findings; apply no fixes.

`/code-review` asks whether the diff follows the standards and matches the spec. Interrogate asks whether it can be made to fail. Run it after `/implement` and before `/ship-ticket` on any change you don't trust yet, and on a design before `/to-tickets` cuts it into work.

## 1. Frame

**Scope** is what the user names: a diff, or a design or plan that has no code yet. Otherwise it is the branch diff from its merge base with the **featureBase** in `docs/agents/git-flow.md` (`main` when the file is absent), through the working tree. For a diff scope, confirm the diff is non-empty before spawning anything; a design scope needs no diff.

**Intent** is a restatement, in your own words, of what the change is meant to do. Take it from the best source available:

1. The Ticket named in `.exponential/current-ticket` (`exponential tickets get --id <id>`) and the PRD page it links to. Its EARS requirements are the contract.
2. The PR description and the commits.
3. The user's message.

Ask when the intent is still unclear. An adversary without an intent can only find style.

## 2. Fan out

Spawn at least two adversaries in one message, each a `general-purpose` Agent with `isolation: "worktree"` so their repros never collide. Copy the scope's uncommitted changes into each worktree. Vary the seat where the harness offers a choice: a different `model` or `effort` per adversary finds different failures. Give each the scope, the intent, and this brief verbatim:

> Break this change. Prove each finding with a run against the real code: a failing test, a repro script, or command output that shows the wrong behaviour. For a design or plan, run a prototype or probe the current tree. Keep repros in your own worktree. Report each finding with a title, the exact command, the output it printed, and the output the intent requires. Leave out anything you did not run. That excludes style, naming, structure, and risks that need a future change to matter. No findings is a valid result.

## 3. Verify

Rerun each finding's command yourself. Keep it when the output shows the failure and the failure breaks the intent. Drop the rest. Merge findings that share a root cause. Every adversary's verified findings go in: this is a union, not a vote.

## 4. Report

- **Intent**: the restatement.
- **Findings**: for each verified finding, the command, its output, how it breaks the intent, and which adversaries found it. Write "no verified findings" when none survive.
- **Dropped**: for each adversary, how many findings were dropped and why.

Then offer, without acting on either: file each finding as a Ticket with `/to-bug` (the command and its output are the repro), or fix it now with `/tdd` using the repro as the red test.
