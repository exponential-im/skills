---
name: blast-radius
description: Find what a small-looking change could break beyond its diff, and prove the one fact it is safe because of by running real code. Use when the user asks "what could this break" or "blast radius of X", hands over a small diff they don't trust, or when a review meets a change whose risk lives outside the diff.
---

# Blast radius

Find what a change breaks somewhere else, before it ships.

Listing the callers is not the job; a symbol search does that in a second. The job is the breakage a search won't show you.

## Don't trust your own writeup

A blast-radius writeup that sounds right is worthless: it reads as convincing whether or not it is true. So don't hand back the writeup. Find the one or two facts the whole thing depends on and prove them by running code.

### The certainty ladder

For each fact the change's safety depends on, climb as far as is cheap, and say which rung you stopped on.

1. **You said so.** Worthless on its own.
2. **You pointed at the line.** A real `file:line`, or the library's own source.
3. **You showed the bad case can't happen.** You walked the failure step by step and it doesn't reach.
4. **You ran it.** A script or test that calls the real code and fails loud if you are wrong.
5. **You reproduced it in the running app.**

Rung 4 is usually one small script that imports the same library the app ships and calls the exact function you are worried about.

## Steps

1. **Read the change.** The diff, the symbols it adds, changes and deletes, and what it now does differently, including the part the diff doesn't spell out. Pull the PR and its commits.
2. **Find the one fact it is safe because of.** Most changes that look risky are safe because of a single fact, like "this call only drops already-dead cache entries and does nothing else". If it holds, most risky cases clear at once. Spend your time here, not on a long list of maybes.
3. **Look where the search stops.** Read the source of the library you call, and check its pinned version and any local patch. Work out when things run: microtasks, unmount and teardown, one framework's lifecycle versus another's. Follow what a symbol search misses: the JSON an API returns, a database column, a wire format, another language reading the same bytes, a feature flag, code three hops downstream.
4. **Be honest about each risk.** Give it a real chance of happening and a real cost if it does. Keep the risks you confirmed. List the ones you checked and cleared separately. Cite a real `file:line`; a search that finds nothing is still an answer; never invent a caller or an API.
5. **Prove the one fact.** Write a script or test that runs the real code, run it, and paste what happened.
6. **For a wide change, ask more than once.** Spawn two or three `general-purpose` Agents with the same question and independent worktrees, then merge their answers. Independent readers catch different real bugs.

## What to hand back

- **What it does.** What changed, including the part that isn't obvious.
- **The one fact it is safe because of.** State it, name the rung you reached, and show the proof. If you couldn't prove it, write *unproven*.
- **Risks.** Each names how it breaks, the `file:line`, how likely and how bad, and how to check. Paste the proof for the ones that matter.
- **Cleared.** What you checked and why it is fine.
- **Before you merge.** The cheapest test or repro that catches the real bug, including the script you wrote. When the change belongs to a Ticket, this is a candidate action on it.

Cite real code, and strip anything private before the writeup goes anywhere public.
