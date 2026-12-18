#!/usr/bin/env bash
# Tests for the Exponential hooks. Run: bash hooks/test.sh
set -uo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
fails=0

guard() { # $1 = command, $2 = session id; prints "deny" or "allow"
  out=$(jq -cn --arg c "$1" --arg s "${2:-s1}" '{session_id:$s,tool_input:{command:$c}}' |
    HOME="$tmp/home" EXPONENTIAL_AGENT_HOME="$tmp/agent" bash "$here/exponential-identity-guard.sh")
  grep -q '"deny"' <<<"$out" && echo deny || echo allow
}
expect() { # $1 = want, $2 = got, $3 = name
  if [[ "$1" == "$2" ]]; then echo "ok   $3"; else echo "FAIL $3 (want $1, got $2)"; fails=$((fails+1)); fi
}

mkdir -p "$tmp/home"
expect allow "$(guard 'exponential tickets list')" "no agent token installed: does nothing"

mkdir -p "$tmp/agent/.config/exponential-cli-nodejs"; echo '{}' > "$tmp/agent/.config/exponential-cli-nodejs/config.json"
expect deny  "$(guard 'exponential tickets list')" "unprefixed call is blocked (Linux token path)"
expect allow "$(guard "HOME=$tmp/agent exponential tickets list")" "prefixed call passes"
expect deny  "$(guard 'cd x && exponential pages get 1')" "unprefixed after && is blocked"
expect allow "$(guard 'echo "see the exponential docs"')" "mention inside text passes"
expect allow "$(guard 'git commit -m "fix `exponential` guard"')" "mention in backticks passes"
expect deny  "$(guard 'exponential decisions confirm --id 1')" "confirm without consent is blocked"
expect deny  "$(guard 'CI=1 exponential tickets list')" "env assignment before the call is blocked"
expect deny  "$(guard 'HOME="$HOME" exponential tickets list')" "HOME set to the person's home is blocked"
expect deny  "$(guard 'env CI=1 exponential tickets list')" "env-prefixed call is blocked"
expect allow "$(guard "CI=1 HOME=$tmp/agent exponential tickets list")" "assignment plus agent HOME passes"
expect deny  "$(guard "HOME=$tmp/agent HOME=/x exponential tickets list")" "later HOME= overrides the agent home"

# Consent: a plain yes after the grilling question opens a 15-minute window.
transcript="$tmp/t.jsonl"
jq -cn '{type:"assistant",message:{content:[{type:"text",text:"Record these as your decisions in Exponential?"}]}}' > "$transcript"
consent() { jq -cn --arg p "$1" --arg t "$transcript" '{session_id:"s1",prompt:$p,transcript_path:$t}' |
  HOME="$tmp/home" EXPONENTIAL_AGENT_HOME="$tmp/agent" bash "$here/exponential-decision-consent.sh"; }
jq -cn '{type:"assistant",message:{content:[{type:"text",text:"Record these as your decisions in Exponential?\n\nOr shall I delete the branch?"}]}}' > "$transcript"
consent "yes"
expect deny  "$(guard 'exponential decisions confirm --id 1')" "question not last opens no window"
jq -cn '{type:"assistant",message:{content:[{type:"text",text:"Record these as your decisions in Exponential?"}]}}' > "$transcript"
consent "yes but change D-0028"
expect deny  "$(guard 'exponential decisions confirm --id 1')" "hedged yes opens no window"
consent "yes"
expect allow "$(guard 'exponential decisions confirm --id 1')" "plain yes allows confirm"
expect deny  "$(guard 'exponential decisions confirm --id 1' s2)" "window is for that session only"
expect deny  "$(guard 'exponential tickets update --id 1')" "window allows only decisions confirm"

[[ $fails -eq 0 ]] && echo "all passed" || { echo "$fails failed"; exit 1; }
