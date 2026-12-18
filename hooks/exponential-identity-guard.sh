#!/usr/bin/env bash
# PreToolUse/Bash: block an Exponential CLI call that runs as the person.
#
# The CLI finds its token from HOME. Agents call it with the agent home as
# HOME, so their writes are attributed to the agent. A call without that
# prefix does not fail: it writes as the person who runs the session. This
# hook makes that call fail with the fix in the message.
#
# Does nothing until an agent token is installed (see lib.sh).
set -uo pipefail
. "$(dirname "$0")/lib.sh"

agent_token_installed || exit 0

input=$(cat)
cmd=$(jq -r '.tool_input.command // empty' <<<"$input" 2>/dev/null) || exit 0
[[ -z "$cmd" ]] && exit 0

# Leading assignments (`A=1 B="x y" exponential ...`, optionally after
# `env`) still run the CLI. A call counts as prefixed only when the agent-home
# HOME= is the LAST HOME= among them, so `HOME=<agent> HOME=$HOME exponential`
# is still caught. Blank out the calls that pass.
ASSIGN='(?:[A-Za-z_][A-Za-z0-9_]*=(?:"[^"]*"|\x27[^\x27]*\x27|\S*)\s+)'
stripped=$(AGENT_HOME="$AGENT_HOME" ASSIGN="$ASSIGN" perl -pe '
  my $a = $ENV{ASSIGN};
  my $agent = qr{HOME=(?:\Q$ENV{AGENT_HOME}\E|~/\.config/agent-homes/claude|\$HOME/\.config/agent-homes/claude)\s+};
  s{(?:env\s+)?(?:(?!HOME=)$a)*${agent}(?:(?!HOME=)$a)*exponential\b}{__PREFIXED__}g;
' <<<"$cmd")

# After the person's typed yes (exponential-decision-consent.sh), the
# person's own `decisions confirm` passes in this session for 15 minutes.
if [[ -f "$CONSENT_FILE" ]]; then
  session=$(jq -r '.session_id // empty' <<<"$input" 2>/dev/null)
  read -r consent_session consent_at < "$CONSENT_FILE"
  if [[ -n "$session" && "$session" == "$consent_session" ]] && (( $(date +%s) - consent_at < 900 )); then
    stripped=$(ASSIGN="$ASSIGN" perl -pe 'my $a=$ENV{ASSIGN}; s{(^|[;&|(]|\$\(|&&|\|\|)(\s*)(?:env\s+)?$a*exponential\s+decisions\s+confirm\b}{$1$2__CONSENTED__}g' <<<"$stripped")
  fi
fi

# Anything still calling `exponential` in command position, after any
# assignments or `env`, is unprefixed. A bare backtick is not a
# command-position marker: markdown inline code is far more common than
# legacy `cmd` substitution, and counting it would block commands that only
# mention the CLI in their text.
if ASSIGN="$ASSIGN" perl -ne 'my $a=$ENV{ASSIGN}; $f=1 if m{(^|[;&|(]|\$\(|&&|\|\|)\s*(?:env\s+)?$a*exponential(\s|$)}; END{exit($f?0:1)}' <<<"$stripped"; then
  jq -cn --arg home "$AGENT_HOME" '{hookSpecificOutput:{hookEventName:"PreToolUse",permissionDecision:"deny",permissionDecisionReason:("Unprefixed `exponential` call. Without the HOME= prefix it runs as your personal Exponential account, and what it writes is attributed to you, not to the agent. Re-run as: HOME=" + $home + " exponential ...")}}'
  exit 0
fi

exit 0
