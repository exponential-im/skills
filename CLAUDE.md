Skills are organized into bucket folders under `skills/`:

- `engineering/`: daily code work
- `productivity/`: daily non-code workflow tools
- `misc/`: kept around but rarely used, not promoted
- `personal/`: tied to one person's setup, not promoted
- `in-progress/`: beta: public on purpose, feedback wanted, not shipped in the plugin
- `deprecated/`: no longer used

Every skill in `engineering/` or `productivity/` (the **promoted** buckets) must have a reference in the top-level `README.md` and an entry in `.claude-plugin/plugin.json`'s `skills` array (the Claude Code plugin ships exactly the promoted set). Skills in `misc/`, `personal/`, `in-progress/`, and `deprecated/` must not appear in either.

The repo is also its own single-plugin Claude Code marketplace: `.claude-plugin/marketplace.json` lists the one `expo-skills` plugin. Claude uses the plugin `version` to decide when installed users see an update, so `.claude-plugin/plugin.json`'s `version` must equal `package.json`'s. Do not edit either by hand: add a changeset, and the Release workflow's `npm run version` raises both together (`npm run check-plugin-version` reports a drift). Run `claude plugin validate . --strict` after touching either manifest. [ADR 0002](./.agents/adr/0002-ship-as-a-claude-code-plugin.md) records why the repo ships as a plugin.

Each skill entry in the top-level `README.md` must link the skill name to its `SKILL.md`.

Each bucket folder has a `README.md` that lists every skill in the bucket with a one-line description, with the skill name linked to its `SKILL.md`. The promoted buckets' `README.md`s and the top-level `README.md` group entries into **User-invoked** and **Model-invoked**; non-promoted bucket `README.md`s (`misc/`, `personal/`, `in-progress/`) use a flat list.

Skills in `engineering/` and `productivity/` also have a human-facing docs page at `docs/<bucket>/<skill-name>.md` (the docs tree mirrors those two bucket folders under `skills/`). The published URL is `https://aihero.dev/skills-<skill-name>` regardless of bucket: the docs path is repo organisation only. When you add, rename, or change the behaviour of a skill in `engineering/` or `productivity/`, create or re-sync its docs page following [.agents/writing-docs.md](./.agents/writing-docs.md). A finished page carries four sections: **What it does**, **When to reach for it**, **Common questions**, and **It's working if**. `writing-docs.md` holds the template, the section order, and where to hunt for the questions. Skills in the non-promoted buckets (`misc/`, `personal/`, `in-progress/`, `deprecated/`) get **no** docs page. The one exception is a promoted skill removed outright: its page stays, marked archived (see `writing-docs.md`).

Every `SKILL.md` is either user-invoked (`disable-model-invocation: true` plus `policy.allow_implicit_invocation: false` in `agents/openai.yaml`, reachable only by the human) or model-invoked (model- or user-reachable). See [.agents/invocation.md](./.agents/invocation.md).

[`ask-matt`](./skills/engineering/ask-matt/SKILL.md) is the router that maps every user-reachable skill and how they relate. The same trigger that re-syncs a docs page applies to it: whenever you add, rename, remove, or change how a user-reachable skill fits the flows, re-read `ask-matt`'s `SKILL.md` and update it so the map stays accurate: a new skill it never mentions, or a stale one it still routes to, is a router that lies.

To (re)link every skill outside `deprecated/` and `misc/` into the local harness skill directories (`~/.claude/skills`, `~/.agents/skills`), run `scripts/link-skills.sh`. Each entry is a symlink into this repo, so a `git pull` keeps installed skills current; re-run the script after adding, removing, or renaming a skill.

No em-dashes in new prose (`SKILL.md` files, docs, `README.md`, `CHANGELOG.md`, ADRs, changesets, code comments). Where a sentence reaches for one, rewrite it instead with a comma, colon, period, parentheses, or a conjunction, whichever the sentence actually wants; never do a blind character substitution. Upstream's files already follow this rule. The fork-specific skills and `EXPONENTIAL-TEAM.md` were written before it and still contain em-dashes: fix a sentence when you edit it, and do not convert a file wholesale.

Every skill that dispatches a subagent says to start it with a fresh context window. Some harnesses (Codex, for one) fork the parent conversation by default, and a fork inherits the parent's context, which is what the subagent was meant to escape.

## Fork conventions (exponential-im/skills)

This fork keeps its own planning-suite names: `/to-prd` (two-zone PRD pages), `/to-robo-prd`, and `/to-tickets` (Exponential, one ticket per scope with ordered actions). Upstream's `to-spec` and its tracker-agnostic `to-tickets` are superseded by these. When syncing upstream, resolve collisions on those paths in this fork's favour and port content improvements instead.

Upstream's `setup-matt-pocock-skills` is renamed **`setup-expo-skills`** here (same behaviour, Exponential-aware). When syncing upstream, apply upstream's changes to that skill onto `skills/engineering/setup-expo-skills/` and re-run the rename substitution on any new references in `skills/`, `docs/` and `README.md`.

Upstream's `retro` is renamed **`session-retro`** here, because gstack installs its own `/retro` into `~/.claude/skills` and `scripts/link-skills.sh` deletes any real folder with the same name. When syncing upstream, apply upstream's changes to `skills/engineering/retro/` onto `skills/engineering/session-retro/` and `docs/engineering/retro.md` onto `docs/engineering/session-retro.md`, and rename new `/retro` references in `skills/`. Keep the step that hands skill edits to `/reflect` and repeated mechanical mistakes to `/correct`.

Upstream's `implement-spec` is not in this fork. It builds a whole spec on one integration branch, and this fork's rule is one ticket, one branch, one PR, with the merge hook closing each ticket. `skills/in-progress/orchestrate-feature` is the fork's equivalent. When syncing upstream, delete `skills/engineering/implement-spec/` again and remove new references to it from `skills/`.

The `docs/engineering/` and `docs/productivity/` pages are vendored from upstream and may reference upstream skill names (`to-spec`, `implement-spec`, `retro`, the tracker-agnostic `to-tickets`). Do not treat them as this fork's canon: `EXPONENTIAL-TEAM.md` is the team-facing guide. Fork-specific skills don't have docs pages.

Upstream's contributor-facing files are not kept here: `CONTRIBUTING.md`, `.github/ISSUE_TEMPLATE/`, and the `needs-info` and `triage-label` workflows. They would run on this fork's GitHub repo and route contributors to upstream's issues and discussions, and this fork tracks work in Exponential. When syncing upstream, delete them again. `SCOPE.md`, `.out-of-scope/` and `.agents/install-block.md` are kept as upstream's reference only: they describe upstream's bar and upstream's install commands. This fork's install story is in `EXPONENTIAL-TEAM.md`.

Upstream changesets name the package `mattpocock-skills`, and `changeset version` fails on that name. When a sync brings new files into `.changeset/`, delete them and describe the sync in one changeset for `expo-skills`.

## Keep it general

These skills are public and any team can install them. Do not put a team's names, tickets, data or terms in them. Use made-up examples from an online shop. A team's own content goes in its own repo, under `docs/agents/`, where the skills read it. No personal data either: no home-folder paths that name a person (`/Users/<name>/`), no Claude project-folder names made from them, no email addresses, no personal ids. A skill that needs personal settings reads them from a local file outside the repo (see `skills/personal/daily-worklog`). `scripts/check_private_names.py` checks all of this: it fails in CI, and in the pre-commit hook in `.githooks/` (`npm install` turns it on, or run `git config core.hooksPath .githooks`). To add a private name or id, run it with `--add <name>`: the list holds only hashes, so the names are not public.

## Agent skills

### Issue tracker

Issues live in Exponential (workspace: `syntrofi`, product: `agent-skills`) via the `exponential` CLI. See `docs/agents/issue-tracker.md`.

### Triage labels

Five canonical triage roles, each mapped to an Exponential `ticket.status`. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: `GLOSSARY.md` + `.agents/adr/` at the repo root. See `docs/agents/domain.md`.
