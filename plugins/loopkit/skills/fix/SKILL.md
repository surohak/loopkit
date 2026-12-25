---
name: fix
description: Takes a bug from report to shipped fix. Covers what was expected, reproduce it, find the broken rule, check related paths, then fix and release. Use for "this is broken", "why does X happen", "fix this bug", an error log, a user's complaint, or a wrong number on a screen.
---

# fix: from report to shipped fix

`kit` means `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/kit.py"`. Until the cause is known, only read: no edits, no production writes.

## 1. Understand the report

Open the original report, log or message, not a retelling. Note expected and actual result, the affected record, the time and how often. One question at most, and only when its answer would redirect the search.

Then write what the affected person will do and see once this is repaired (the Done means line). Anything bigger than a quick repair gets a state file: `kit state new bug-<short-name> --title T`.

## 2. Make it happen

Known causes first: `kit trap list` and `.loopkit/notes/troubleshooting.md`.

Trigger it as cheaply as possible: the screen at the user's width, a single request, a test, or a read of the record and logs (`kit config get production.read_method`; read only, copy no personal data). Where the logic can be tested, a test that fails now and passes after the repair is the best proof. If it will not happen for you, that is the first line of your report, and your confidence is not high. Requests you send to the live app carry the check marker (the stack profile's "After launch").

A test or look that cannot run now (a machine queue, a guard outside the kit, a missing tool): wait once, up to a stated limit, then write it as `NOT RUN` with the reason and carry on. Never report it as passed.

## 3. Explain it

Walk the value from screen to request, server, database and whatever follows (queue, storage, mail, payment). `loopkit:explorer` finds the places; read the decisive files yourself.

State the rule that stopped holding ("line items add up to the total", "a job runs once"), because patching the visible effect leaves the rule broken elsewhere. Name the responsible line and the input that reaches it. Then name one observation that would rule this cause out, and check it.

## 4. Look sideways

Search for the same shape: the same call, copied code, other writers of the same field. Mark each broken, fine or unchecked. Count with a read whether wrong data is already stored.

## 5. Report

```
Symptom     one line
Location    path:line, plus related paths
Cause       how it happens, with the line quoted
Broken rule what should always hold
Confidence  high / medium / low (and what would settle it)
Proposed    the shape of the change
Stored data needs repair? how much?
```

Below high confidence, have `loopkit:reviewer` argue for the best competing explanation, given the symptom, location, cause and file list.

## 6. Repair or stop

**Code only:** the request to fix covers it. Follow `loopkit:build` (failing test first where logic is real, related paths too), then `loopkit:check`, then `loopkit:ship`, in the same run without stopping to offer.

**Stop after the report** when repair needs a production data change, money or an account change, a message to a user, new settings or secrets at a paid service, or a product call (price, limits, who gets what). Give the exact step, your recommendation, and ask. Also stop when the owner only asked why.

If it is costing money or locking users out right now, release the smallest off switch by itself first.

## 7. Leave a trace

- A cause the code did not make obvious: `kit trap add --area A --rule "<what to do>" --why "<what happened>"`.
- Users were hit: `kit record add incident --title "<bug and cause>" --src "<PR or commit>"`.
- An intermittent problem is fixed only after watching it for a period you name.
- A person is waiting: draft a reply (`loopkit:support`) once the repair is seen working. The owner sends it.
- Report with the report split ("Seen working", "Tests only", "Not checked"), and name the stand-in if an outside service was faked.
- Seen working and nothing open: `kit state close bug-<short-name>`.
