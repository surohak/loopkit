---
name: analytics
description: Read whether the product is working and give one finding that changes what to do next. Use when the user says "analytics", "how are we doing", "how many sign-ups", "is anyone using it", "check the numbers", "conversion", "revenue this week", "retention", or "why did traffic drop".
---

# analytics

The point is a decision, not a dashboard. Report the one thing that should change what gets done next, and how far to trust it.

## When to use

A regular read, a launch result, or a question about users or money. Errors and outages belong to `/loopkit:health`.

## Reads

- `data.analytics`, `production.read_method`, `stack.profile`
- the success measure: "Success measure" in `.loopkit/notes/context.md`, else `## Goal` in an open state file. None found: propose one and mark it `Assumed:`.
- the real goal: what the owner said the product is for, in `.loopkit/notes/owner-said.md`
- outside records where there are any: the dashboard or export of the payment provider, the host, mail or search
- earlier reads (`kit.py record find analytics`) and releases in the window (`kit.py record list --type release --last 10`)
- `kit.py` below means `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/kit.py"`

## Rules

- Read-only queries. Output holds counts and ids, no personal data.
- A query tool that samples, caps rows or times out makes a partial answer. Say so.
- Leave out the team's own accounts, test data, obvious bots and the kit's own checks (requests with the check marker of the stack profile's "After launch"), and say what you removed. In a young product they can be most of the traffic. Events recorded before the app honoured the marker cannot be told apart: say so.

## Steps

1. **Window.** Default: the last 7 full days. Compare with the 7 before. For a shorter window, also compare with the same weekdays one to three weeks back, because weekends differ.
2. **Count**, each split by source where possible:
   - visitors
   - sign-ups
   - activation: the first real use of the product
   - paying users and revenue, if the project has payments
   - retention: how many of an earlier group came back
   Start from the success measure; the other numbers explain why it moved. Write down how each is defined so the next read matches.
3. **Check against outside records.** The product's own log misses what it failed to write, so compare payments, sign-ins, mails and visits with the provider's dashboard or export for the same window. A mismatch is a finding. No access: ask the owner for an export, or report "Not checked".
4. **Judge the change.** Always give the raw counts, not only percentages. As a rough test, a difference between counts `a` and `b` smaller than `2 × √(a + b)` is noise: say "too few to tell". Never call a difference real on a handful of events. Then say what the numbers mean for the real goal: a rising count that does not serve it is not success.
5. **Find where it breaks.** Visitor to sign-up to activation to payment: name the step that loses the most people, and check sources separately, since one source can hide another.
6. **Check what else changed**: a release, a price, a campaign, a broken tracker. A tracker that stopped looks exactly like users leaving.
7. **One finding**, then the action you recommend. A second only if it is urgent.
8. **Record**: `kit.py record add result --title "analytics <window>: <finding>"`. An action you expect to move a number: `record add experiment --title "<change> should move <number> from <now>, read on <date>" --link <result id>`.

## Missing tracking

`data.analytics` empty: first see whether the product's own database already holds the answer (accounts, an events table) through `production.read_method`; if so use it and save that place with `kit.py config set data.analytics "<place>"`. Otherwise say what cannot be answered, then list the smallest set of events and where each fires:

| Event | Fires when |
|---|---|
| page view with source | a visitor lands |
| signed up | the account exists |
| activated | the first real use succeeds |
| checkout started | only with payments |
| paid | the payment is confirmed by the provider, not by the browser |

Retention comes from the dates of activation events, no extra event needed. Hand the list to `/loopkit:build`. With no analytics tool named, offer the smallest option for the stack from `${CLAUDE_PLUGIN_ROOT}/stacks/<stack.profile>.md`; the product's own database is often enough for the first months. A new account or paid plan is the owner's step, and tracking that needs a consent notice is flagged to them.

`data.analytics` set but it is only log lines: say plainly what they cannot give (visitors, sources, returning users, own tests told apart from real users) and check the log retention against the window; a window longer than retention is "not readable". Name the smallest next step: the host's web analytics, or an events table. Adding tracking or a paid plan is the owner's call.

## Report

```
<the finding in one line>
How sure: <solid | weak | too few to tell> · based on <counts>
Numbers: <measure now vs before>, <biggest drop step>
Do next: <one action>
Not checked: <what and why>
```

## Ask the owner when

The recommended action spends money, changes a price or policy, sends messages to users, or changes what the success measure is.

## Hands to

`/loopkit:plan` or `/loopkit:build` for the action, `/loopkit:fix` for a broken step, `/loopkit:health` when a drop looks like a failure.
