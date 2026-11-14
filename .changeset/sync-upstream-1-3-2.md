---
"syntro-skills": major
---

Sync with upstream `mattpocock/skills` 1.3.2 (242 commits since July 2026).

**Do this after `scripts/upgrade.sh`:**

- In each repo that has a `CONTEXT.md`, rename it: `git mv CONTEXT.md GLOSSARY.md` (and `CONTEXT-MAP.md` to `GLOSSARY-MAP.md`). Then change the name in `docs/agents/domain.md` and in the repo's `CLAUDE.md` / `AGENTS.md`. `/setup-syntro-skills` offers to do the rename. The skills now read and write only `GLOSSARY.md`.
- Use `/writing-for-agents` where you used `/writing-great-skills`.
- Start a new agent session. The skill list loads at session start.

**New skills:**

- `/session-retro` (upstream's `retro`, renamed because gstack already installs a `/retro`): after a session, it proposes changes to the agent's environment.
- `pr`: the shape of a pull request body. `/ship-ticket` and `/ship-this` keep their own template and add its sections.
- `wizard` (was a draft): an interactive bash script for steps only a human can do.
- `/wait-what`: the agent says its last message again in plain English.
- `/to-questionnaire` (was a draft): a questionnaire for the person who holds the answer.
- `writing-for-agents`: replaces `writing-great-skills`.
- Drafts, not in the plugin: `chief-of-staff`, `software-factory`.

**Changed skills:**

- `grilling` asks its questions in rounds, not one at a time. `/grill-me` and `/grill-with-docs` still record each question in Exponential.
- `code-review`, `tdd`, `diagnosing-bugs`, `implement`, `triage`, `wayfinder`, `prototype`, `research`, `domain-modeling`, `codebase-design`, `improve-codebase-architecture`, `handoff` and `teach` take upstream's improvements.
- `setup-syntro-skills` takes upstream's fixes and keeps the Exponential and git-flow steps.

**Removed skills:**

- `resolving-merge-conflicts` and `writing-great-skills` (upstream removed them).
- `batch-grill-me` (its rounds are now in `grilling`), the `personal/` bucket (`edit-article`, `obsidian-vault`) and the four `deprecated/` skills.
- `scripts/link-skills.sh` no longer links `misc/`.

**Not taken from upstream:** `to-spec` and upstream's `to-tickets` (this fork has `/to-prd`, `/to-robo-prd`, `/to-tickets`), and `implement-spec` (this fork keeps one ticket, one branch, one PR).
