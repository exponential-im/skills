# In Progress

Beta. These skills are public on purpose: try them and tell me what breaks. They're excluded from the plugin and the top-level README until they graduate to a stable bucket, they get no docs pages, and they can change or disappear without warning.

The plugin won't give you these. A clone-and-symlink install (`scripts/link-skills.sh`) links them along with the promoted skills.

- **[loop-me](./loop-me/SKILL.md)**: Grill yourself into implementable workflow specs over multiple sessions, using the current directory as a stateful workspace. User-invoked.
- **[pr-review](./pr-review/SKILL.md)**: Adversarial staff-engineer-level PR review focused on production risk: correctness, security, performance, architecture, missing tests. High signal, low noise.
- **[pr-fix-all](./pr-fix-all/SKILL.md)**: Address open review comments on a PR end-to-end: fix → commit per-finding → push → prepend `✅ Addressed in <sha>` to each comment → optionally resolve threads. Pairs with `/pr-review`.
- **[writing-beats](./writing-beats/SKILL.md)**: Shape an article as a journey of beats, choose-your-own-adventure style. Pick a starting beat, write only that beat, then pivot to the next, until the article reaches a natural end.
- **[writing-fragments](./writing-fragments/SKILL.md)**: Grilling session that mines you for fragments (heterogeneous nuggets of writing) and appends them to a single document as raw material for a future article.
- **[writing-shape](./writing-shape/SKILL.md)**: Take a markdown file of raw material and shape it into an article paragraph by paragraph, arguing format choices at each step.
- **[claude-handoff](./claude-handoff/SKILL.md)**: Hand the current conversation off to a fresh background agent that picks up the work immediately, seeded with a handoff summary via `claude --bg`. User-invoked.
- **[setup-ts-deep-modules](./setup-ts-deep-modules/SKILL.md)**: Wire dependency-cruiser into a TypeScript repo so each package is a deep module: implementation hidden in subfolders, reachable only through its entry-point files, tests exercising it through those. User-invoked.
- **[software-factory](./software-factory/SKILL.md)**: Shared language for designing a software factory: the tasks it runs and the services it plugs into. Call it alongside a grilling session. User-invoked.
- **[chief-of-staff](./chief-of-staff/SKILL.md)**: Pursue a long-running goal in a single session by co-ordinating subagents, keeping its memory in a dated wiki. User-invoked.
- **[orchestrate-feature](./orchestrate-feature/SKILL.md)**: Drive the main flow from a settled grill to open PRs (`/to-prd`, `/to-robo-prd`, `/to-tickets`, then one build agent per unblocked ticket), delegating each phase to a subagent on the right model. User-invoked.
