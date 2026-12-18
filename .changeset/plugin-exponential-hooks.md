---
"expo-skills": minor
---

The plugin now ships two hooks, so the Exponential rules hold on every machine that installs it, not only one person's:

- **Identity guard**: blocks an `exponential` CLI call that lacks the agent-home `HOME=` prefix, which would otherwise write as the person running the session.
- **Decision consent**: after a plain typed "yes" to the grilling question "Record these as your decisions in Exponential?", allows the person's own `exponential decisions confirm` in that session for 15 minutes.

Both do nothing until an agent token is installed. The agent home defaults to `~/.config/agent-homes/claude` and can be set with `EXPONENTIAL_AGENT_HOME`; the token is found on macOS and Linux. `bash hooks/test.sh` runs 17 checks.
