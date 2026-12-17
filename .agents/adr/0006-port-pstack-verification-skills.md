# Port four pstack skills instead of installing pstack

[pstack](https://github.com/cursor/plugins/tree/main/pstack) is Lauren Tan's engineering-rigour skill set (MIT). Its entry point, `/poteto-mode`, routes a task to one of 22 playbooks and 24 one-rule principle skills. It is Cursor-first: Claude Code gets a generated copy plus an adapter that maps tool names, model slugs and subagent fields, and three of its dependencies live in a separate Cursor plugin.

Compared against this repo's idea-to-ship spine, pstack is complementary in **execution and verification** and in conflict in **discovery**: it ships no planning skills by design, and its never-block-on-the-human principle is the opposite of `/grill-with-docs`. Installed whole it would give the team two routers (`/poteto-mode` and `/ask-matt`), two `tdd` skills, and GitHub-only shipping playbooks that bypass the Exponential ticket lifecycle.

## Decision

Port the four skills that fill real gaps, as Exponential-aware skills in `skills/engineering/`, with attribution in the README entries and here:

| Skill | Gap it fills | Adaptation |
|---|---|---|
| `interrogate` | Run-proven adversarial review. `/code-review` checks standards and spec; nothing here tried to make the diff fail. | Scope defaults to the merge base with the `featureBase` from `docs/agents/git-flow.md`; intent comes from the Ticket and PRD first; adversaries run as `general-purpose` Agents in worktrees; the report offers `/to-bug` and `/tdd`. |
| `blast-radius` | Risk outside the diff, proven by running code. | Model-invoked so `/code-review` can reach it; pstack's `arena` step becomes independent sub-agents; the "before you merge" test is a candidate Ticket action. |
| `correct` | Turning repeated corrections into enforcement, not more prose. Extends the `CONTEXT.md`/ADR habit from recording to enforcing. | Sources name `gh` and the automated reviewer; level-1 fixes that are design decisions go through `/domain-modeling` as ADRs; unfixed classes become `IMPROVEMENT` Tickets. |
| `reflect` | Per-task capture of lessons into skill edits. `/writing-great-skills` covers authoring, not capture. | Destinations resolve through the `~/.claude/skills` symlinks to this checkout; a "skill that should have fired" tunes a description or `/ask-matt`; enforceable items go to `/correct`. |

Not ported, and why: `poteto-mode` (a second router), the bug-fix playbook and `tdd` (duplicate `/diagnosing-bugs` and `/tdd`), the babysit, shipping and autopilot playbooks (bypass `/start-ticket` → `/ship-ticket` → `/cleanup`), `prototype` and `worktree-cleanup` (duplicates), the writing-style skills (opinions, not gaps). The 24 principles are worth reading but are referenced, not copied.

## Consequences

- `interrogate`, `correct` and `reflect` are user-invoked, like the other skills with side effects or judgment calls. `blast-radius` is model-invoked and pays context load for one description.
- The skills are rewritten in this repo's voice and invocation rules, so upstream pstack changes are ported by hand, as with the mattpocock/skills upstream.
- Fork-specific skills get no `docs/` page, per the fork conventions in `CLAUDE.md`.
