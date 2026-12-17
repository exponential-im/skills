---
name: correct
description: Make the mistakes agents repeat in this repo impossible — architecture first, then types, then a lint whose error names the fix, then a test, docs last. Sweeps the repo for repeated mistakes, or turns one correction into a check now. Freezes old violations with a ratchet and proves each check fails on a real mistake.
disable-model-invocation: true
argument-hint: "A correction to turn into a check now, or nothing to sweep the repo"
---

# Correct

The operator keeps correcting agents in this repo for the same mistakes. Change the repo so the next agent can't make them.

Assume every contributor is an agent that sees only the files it opened, copies the nearest example, and takes the shortest path that compiles. Design the repo so a change that looks right from one file is right for the whole repo.

## 0. Pick the mode

- **One correction.** The operator named a mistake with the command, or just corrected you in this session. Skip the search in step 1: the correction is enough evidence. Do steps 2 and 3 for that one mistake, then update the rule table (step 4). Finish in the same session, while the mistake is fresh.
- **Sweep.** No mistake named. Do steps 1 to 4 for the whole repo.

## 1. Find the mistake classes (sweep only)

Read the record before you theorise:

- Recent commits and reverts (`git log --oneline -200`, and anything whose subject starts with `revert` or `fix`).
- Review comments on recent PRs (`gh pr list --state merged --limit 30`, then `gh api repos/{owner}/{repo}/pulls/<n>/comments`), including the automated reviewer's.
- The agent instruction files (`CLAUDE.md`, `AGENTS.md`), `GLOSSARY.md`, and the ADRs: rules already written down are the ones that keep failing to hold.
- Code comments that explain a workaround.

Group the mistakes into classes. A class counts once it has happened twice. The correction that brought you here is one occurrence; find the other.

## 2. Fix each class at the highest level that works

1. **Eliminate it with architecture.** Give each piece of state one owner and each task one supported way. Hide internals so the wrong import fails. Replace hand-synced lists with one source of truth. Delete old ways and dead code an agent would copy.
2. **Enforce it with types so the bad state can't be written.** If bad code still compiles, add a lint or CI check whose error names the file, type, or function to use instead. An error that only says "not allowed" invites a workaround. If the pattern is already common, add a ratchet (below).
3. **Test the behaviour.** Fix or delete any test that still passes when the behaviour it checks breaks, or that fails when only the internals change.
4. **Write docs or agent rules last, and only for judgment calls.** Nothing fails when an agent skips them.

When the fix at level 1 is a hard-to-reverse design decision, record it as an ADR with `/domain-modeling`.

**Put the check where every agent meets it.** A hook in one person's home directory or a personal setting protects one laptop. Put hooks in the repo's `.claude/settings.json` (or the harness's repo-level config) and run the check in CI.

### Ratchet for old violations

When the bad pattern already appears many times, do not fix them all in one change. Freeze the count:

1. Count with the linter or the language's AST, not `grep`, so comments and strings don't count.
2. Commit the counts to a baseline file next to the check, one number per pattern (per file when the count is large).
3. CI fails when a count goes **up**, with an error that names the fix. CI also fails when a count goes **down** and the baseline did not: the change that removes a violation lowers the baseline in the same commit, so the baseline never lags.
4. When a count reaches zero, delete its baseline entry and make the rule a plain error.

Fix the violations now instead when there are few, and each fix is mechanical.

### Comments that justify a shortcut

A comment may say why the code is correct. It may not say why the code skips the right approach (`// setTimeout is fine here because…`). The next agent reads it as permission and copies the shortcut. Delete such comments when you fix the class. When the right approach is too hard today, that is an exception (step 3), not a comment.

## 3. Fix and prove

Fix the most frequent classes now, one commit each. Prove each new check fails on a real past mistake: check out the offending commit, or reconstruct the bad code, and show the check go red. Run the same command locally and in CI. Exceptions go on the offending line with a reason, an expiry date, and a human's approval.

Classes you don't fix now go to the tracker, not into prose: one `IMPROVEMENT` Ticket each, with the evidence and the level you would fix it at, using the coordinates in `docs/agents/issue-tracker.md`.

## 4. Keep the rule table

Keep a table in the agent instruction file that pairs each rule with what enforces it. When the operator corrects you, fix the mistake and add the rule. If the rule was already there and nothing enforces it, that is a repeat: fix it at the highest level in the same change. Drop a rule once its mistake can't happen.

**Reply:** each class with its evidence, the level you picked, and why a higher level didn't work. For a ratchet, give the baseline counts.
