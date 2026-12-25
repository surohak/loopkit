---
name: plan
description: Turn a defined product or large feature into shippable batches with their own done lines, a shared first batch, spend limit, questions and owner tasks, so one go covers the whole build. Use for "plan this", "make a plan", "break it into steps", "roadmap for version 1", "what do we build first".
---

# plan

Orders the work into pieces that can each be shipped, and collects everything the
owner must answer or do up front, so the build does not stop between pieces.

`KIT` below means `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/kit.py"`.

## Reads

The state file (key given, `launch` under `go`), including `## Decided - no`;
`.loopkit/notes/` (context with its "Outside services", architecture, design,
owner-said), traps (`KIT trap list`), the config, and the code areas involved.

## Steps

1. `KIT stage set plan`. **Size it.** Small: no plan, go build. Medium: a short
   bullet list with its done lines under `## Plan`, no question round. Large: all
   the steps below.
2. **Batch 0, done by the planning session alone** (on an existing project, only
   what is missing): the repository, CI on every branch (stack profile, "CI"),
   the schema, the shared contract (types, ids, addresses, tokens, shared screen
   parts, stubs), a stand-in for every outside service, sign-in with every
   provider, and the first deploy to a closed address. Make the test account, put
   it on the gate's allow-list and note where its sign-in is kept. Builders start after it,
   because anything two builders would each invent is settled here.
3. **Cut into batches.** Each ships on its own, and a user can see or use
   something after it. Batch 1 is the thinnest path through the whole product.
   After batch 0, a batch that only "sets up" something is folded into the one
   that uses it. A later batch may be parked: its builder writes its steps and
   questions with defaults, commits and waits; the go to it lists what changed
   since.
4. **For each batch write:**
   - `Done means`: numbered lines, what a user does and sees, unhappy paths
     included (wrong input, refused payment, lost connection, back button).
     `ship` checks the batch against these, not against the product lines.
      A public page's lines name its hero and pictures.
   - The areas or files it touches.
   - `Parallel: yes, with batch N` only when they share no files, schema or
     config; else `no`. Batches marked yes are started together.
   - The traps that apply.
   - Its spend limit in US dollars (0 by default: no paid calls or services).
5. **Ownership.** One folder, worktree, port and state file per builder. Only the
   planning session changes the schema, merges, deploys and talks to the owner.
   For every menu link, timer, wiring line and dependency entry, name who adds
   it: an unnamed one is added twice or never.
6. **Releases.** Until the product is public, every merge redeploys the closed address, so what is looked at
   is what is merged.
7. **After-launch step, in the first batch that is released:** an event on the
   first real use (and on sign-up, if there is one), error capture, and a support
   contact on the page. The profile's "After launch" part says where each goes;
   with nothing to store events in, a log line per use. Events skip requests
   carrying the profile's check marker. No contact given, or only a placeholder
   or example address: write it under `## Open questions` and say users cannot
   reach the owner.
8. **Money.** When the product takes or spends money, read `money.md` beside this
   file and put its items into batches.
9. **Spend limit.** Compare the batch sums with `limits.spend_per_batch_usd` and
   `limits.spend_total_usd`. A limit the owner approved is never changed by you:
   if the plan needs more, say so and ask. Both still 0 and nothing approved:
   show the numbers and set them (`KIT config set ...`) after the yes.
10. **Foresee questions.** For each batch ask what would stop a builder: a
    behaviour, a text, a limit, a provider. Give each a default. Ask at most
    three; the rest are defaults listed for review.
11. **Owner list:** follow `${CLAUDE_PLUGIN_ROOT}/skills/go/owner-list.md` (order,
    what each item says), naming the batch that needs each item. Never write a
    secret value into the plan.
12. **Check the plan against the request.** Every item the owner asked for,
    each line of the words log included, is in a batch, or listed as left out
    with the reason. Items they did not ask for are marked `Assumed:`.
13. **Review before any builder.** Give the plan and the contract to the
    `reviewer` helper in its "plan" mode (fresh context, the strongest model
    available). Fix each finding or answer it in the plan.
14. **Handing over?** When another session will build, write `.loopkit/START.md`
    with the exact first message for it to receive.
15. **Show it once:** the batches as a small table, limits, questions with
    defaults, owner list. Ask for one go that covers every batch.

## The go

One yes covers all batches inside the limits: releases (to the closed address
until the product is public), additive database changes, and a first release if
nothing is live yet (the remote repository and host project are in the owner
list). Builders then run batch after batch, and a question answered here is not
asked again. Spend above a limit, anything sent or published in the owner's
name, and steps that cannot be undone still ask at the time, and only that step
waits.

Under `go`, do not ask and do not wait: the start list was the go. Write the
defaults under `## Decided` and `## Review later`.

## Writes

State file:
- `## Plan`: the batches (number, what a user gets, Done means, areas, owner,
  parallel, traps, limit).
- `## Owner list`, in the `launch` state file; with another key, list the owner's
  tasks in `## Plan`.
- `## Done means`: the product lines only.
- `## Assumed`, `## Decided`, `## Open questions` (each with its default).

A record: `KIT record add decision --title "Plan: <n> batches, limit <total>"
--src <state file>`.

## Next

After the go: `/loopkit:build` with the state file, starting at batch 1 (batch 0
you do yourself). If the owner said "plan only", stop here and say so. Otherwise
the plan is not the deliverable: start building. When every batch is on the closed
address: `/loopkit:launch`.

## Ask the owner

The one go, and questions whose answer changes what is built and has no safe
default. Ordering, tooling and code structure are yours.
