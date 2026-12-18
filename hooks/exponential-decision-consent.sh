#!/usr/bin/env bash
# UserPromptSubmit: when the person answers a plain yes to the grilling
# question "Record these as your decisions in Exponential?", allow their own
# `exponential decisions confirm` in this session for 15 minutes (see
# exponential-identity-guard.sh).
#
# Does nothing until an agent token is installed (see lib.sh).
set -uo pipefail
. "$(dirname "$0")/lib.sh"

agent_token_installed || exit 0

input=$(cat)
session=$(jq -r '.session_id // empty' <<<"$input")
prompt=$(jq -r '.prompt // empty' <<<"$input")
transcript=$(jq -r '.transcript_path // empty' <<<"$input")
[[ -n "$session" && -n "$prompt" && -f "$transcript" ]] || exit 0
reply=$(tr '[:upper:]' '[:lower:]' <<<"$prompt" | sed -E 's/^[[:space:]]+|[[:space:]]+$//g')
# A yes opens with a yes-word and has no hedge or amendment. "yes record
# these decisions" passes; "yes but change D-0028" does not: that is a change
# to apply first, and then the question is asked again.
[[ "$reply" =~ ^(y|yes|yep|yeah|yup|sure|ok|okay|confirmed|record them|go ahead|do it)([[:space:][:punct:]]|$) ]] || exit 0
[[ "$reply" =~ (^|[[:space:][:punct:]])(but|except|change|changes|not|don\'?t|dont|remove|drop|without|only|unless|hold|wait|instead)([[:space:][:punct:]]|$) ]] && exit 0
last=$(python3 -c '
import json,sys
t=""
for l in open(sys.argv[1]):
    try: e=json.loads(l)
    except ValueError: continue
    if e.get("type")=="assistant":
        p=[c.get("text","") for c in (e.get("message") or {}).get("content") or [] if isinstance(c,dict) and c.get("type")=="text"]
        if p: t="\n".join(p)
print(t)' "$transcript")
# The question must be the message's last line, so a yes to some other
# question that merely mentions it opens no window.
last_line=$(sed -E '/^[[:space:]]*$/d' <<<"$last" | tail -n 1)
grep -q "Record these as your decisions in Exponential?" <<<"$last_line" || exit 0
mkdir -p "$(dirname "$CONSENT_FILE")"
printf '%s %s\n' "$session" "$(date +%s)" > "$CONSENT_FILE"
