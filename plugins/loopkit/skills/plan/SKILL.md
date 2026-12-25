---
name: plan
description: Turn a defined product or large feature into shippable batches with their own done lines, spend limit, questions and owner tasks, so one go covers the whole build. Use for "plan this", "make a plan", "break it into steps", "roadmap for version 1", "what do we build first".
---

# plan

Orders the work into pieces that can each be shipped, and collects everything the
owner must answer or do up front, so the build does not stop between pieces.

`KIT` below means `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/kit.py"`.

## Reads

The state file (key given, `launch` under `go`), including `## Decided - no`;
`.loopkit/notes/` (context with its "Outside services", architecture, design),
traps (`KIT trap list`), the config, and the code areas involved.

## Steps

1. `KIT stage set plan`. **Size it.** Small: no plan, go build. Medium: a short
   bullet list with its done lines under `## Plan`, no question round. Large: all
   the steps below.
2. **Cut into batches.** Each ships on its own, and a user can see or use
   something after it. Batch 1 is the thinnest path through the whole product
   (screen, data, deploy), because deploy problems are cheapest to meet first.
   A batch that only "sets up" something is folded into the one that uses it.
3. **For each batch write:**
   - `Done means`: 1-3 lines, what a user does and sees. `ship` checks the
     batch against these, not against the product lines.
   - The areas or files it touches.
   - `Parallel: yes, with batch N` only when they share no files, schema or
     config; else `no`.
   - The traps that apply.
   - Its spend limit in US dollars (0 by default: no paid calls or services).
4. **Put the after-launch step in the first batch that is released:** an event on
   the first real use (and on sign-up, if there is one), error capture, and a
   support contact on the page. The profile's "After launch" part says where each
   goes; with nothing to store events in, a log line per use. Events skip requests
   carrying the profile's check marker. The contact is the
   address the start list asked for (not asked yet: ask now, once). None given, or
   only a placeholder or example address:
   write it under `## Open questions` and say users cannot reach the owner.
5. **Spend limit.** Compare the batch sums with `limits.spend_per_batch_usd` and
   `limits.spend_total_usd`. A limit the owner approved is never changed by you:
   if the plan needs more, say so and ask. Both still 0 and nothing approved:
   show the numbers and set them (`KIT config set ...`) after the yes.
6. **Foresee questions.** For each batch ask what would stop a builder: a
   behaviour, a text, a limit, a provider. Give each a default. Ask at most
   three; the rest are defaults listed for review.
7. **Owner tasks** ("Only you can do"): for each outside service the account or
   sign-in, the key and where it goes, the rough monthly cost (approximate), and
   the batch that needs it; plus the remote repository, the support address and a
   test account for the live check (the owner makes it, or says yes to you
   making one with a made-up address). Never write a secret value into the plan.
8. **Check the plan against the request.** Every item the owner asked for is in a
   batch, or listed as left out with the reason. Items they did not ask for are
   marked `Assumed:`.
9. **Show it once:** the batches as a small table, limits, questions with
   defaults, owner tasks. Ask for one go that covers every batch.

## The go

One yes covers all batches inside the limits: releases, additive database
changes, and a first release if nothing is live yet (the remote repository and
host project are in the owner task list). Builders then run batch after batch,
and a question answered here is not asked again. Spend above a limit, anything
sent or published in the owner's name, and steps that cannot be undone still ask
at the time, and only that step waits.

Under `go`, do not ask and do not wait: the start list was the go. Write the
defaults under `## Decided` and `## Review later`.

## Writes

State file:
- `## Plan`: the batches (number, what a user gets, Done means, areas, parallel,
  traps, limit) and the "Only you can do" list.
- `## Done means`: the product lines only.
- `## Assumed`, `## Decided`, `## Open questions` (each with its default).

A record: `KIT record add decision --title "Plan: <n> batches, limit <total>"
--src <state file>`.

## Next

After the go: `/loopkit:build` with the state file, starting at batch 1. If the
owner said "plan only", stop here and say so. Otherwise the plan is not the
deliverable: start building.

## Ask the owner

The one go, and questions whose answer changes what is built and has no safe
default. Ordering, tooling and code structure are yours.
