# Shared settings for the Exponential hooks. Sourced, not run.
#
# EXPONENTIAL_AGENT_HOME: the fake HOME that holds the agent's own Exponential
# token. Default: ~/.config/agent-homes/claude.
AGENT_HOME="${EXPONENTIAL_AGENT_HOME:-$HOME/.config/agent-homes/claude}"

# The CLI keeps its config where the `conf` library puts it for that HOME:
# Library/Preferences on macOS, .config on Linux.
agent_token_installed() {
  [[ -f "$AGENT_HOME/Library/Preferences/exponential-cli-nodejs/config.json" ]] ||
    [[ -f "$AGENT_HOME/.config/exponential-cli-nodejs/config.json" ]]
}

CONSENT_FILE="$HOME/.claude/state/exponential-decision-consent"
