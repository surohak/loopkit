---
name: idea
description: Turn a rough idea into a product definition in one message - who it is for, the problem, the smallest first version, what is left out, how success is measured, which outside services it needs. Use for "I have an idea", "I want to build", "new app", "new product", "help me define this", "what should version 1 be".
---

# idea

One prompt in, one definition out, so building starts from something the owner
has seen and can correct. No code.

`KIT` below means `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/kit.py"`.

## Reads

The owner's words, `loopkit.config.json`, `.loopkit/notes/context.md`, open
state files (`KIT state list`), `KIT record find "<topic>"` for earlier calls.
No config yet: run `/loopkit:start` first.

## Steps

1. **Size it.** A small change to an existing product does not need this: say so
   and do it. Continue for a new product or a large feature.
2. **State file.** Use the key you were given (under `go` it is `launch`), else
   the open file for this idea, else `KIT state new <short-key> --title "<title>"`.
   Read `## Decided - no`. `KIT stage set idea`.
3. **Look at similar products** if web search is available: three to five, what
   each does and what people complain about. Say what you read and what is a
   guess. No web access: write "not checked", and do not present memory as fact.
4. **Open prompt** (a theme, not a product): give three directions that differ in
   the idea itself (a different user or a different job, not three looks), mark
   your pick, and define the pick. The others are one line each.
5. **Write one message** with these parts, short (under `go` send nothing: write
   them into the state file):

   | Part | What it says |
   |---|---|
   | For whom | one kind of person, in a real situation |
   | Problem | what they do today and why it hurts |
   | Version 1 | the smallest thing a real user would notice: what they can do |
   | Not in version 1 | the tempting things left out |
   | Success | one number or event, with a date or a count, and how it will be read: what records it, where, and for how long that stays readable (a 7-day number needs a place that keeps 7 days; with nothing stored there are only the host's logs). The kit's own checks are left out of it. `stack` confirms this |
   | Similar, and what differs | from step 3 |
   | Riskiest assumption | the belief that sinks it if false, and the cheapest test |
   | Outside services | see below |
   | Done means | see below |
   | Questions | at most three, each with the default you will take |

   Ask a question only when the answer changes what gets built. No questions is
   fine. They go in this message together: one round trip costs less than three.
6. **Mark guesses.** Anything the owner did not say (an account system, a
   payment, a platform) is `Assumed:`. If a guess costs money or days, make it
   one of the questions and quote the owner's sentence it comes from.
7. **Say the honest thing.** If a much smaller test would answer the riskiest
   assumption, or the idea looks weak, say that first, then define what was asked.

## Outside services

Ask of the idea: does it need hosting, a database, a sign-in provider, payments,
email, file storage, an AI or any other paid API? For each one that applies,
list the account or sign-in needed, the key needed and where it goes (the local
env file and the host's settings), and a rough monthly cost marked
"approximate". These are the owner's steps, so naming them now stops the build
from meeting them one at a time. Never sign up for or call a paid service
without their yes.

## Done means

Write 1-4 lines, each what a user does and sees from their own entry point:
"A visitor opens the home page, adds a note, reloads and still sees it."
Why: an independent check is later given only these lines, so "it compiles" or
"the API works" does not count. Only the owner changes them after they are shown:
if the state file already has lines the owner approved, keep them.

## Writes

- State file: `## Goal` (for whom, problem, version 1, not in version 1, success
  measure, riskiest assumption), `## Done means`, `## Assumed`,
  `## Open questions`. Directions the owner turns down go under
  `## Decided - no` in their words, so they are not offered again.
- `.loopkit/notes/context.md`: "Product", "Users", "Success measure" (the number
  and how it is counted; `analytics` reads it) and "Outside services".
- `KIT config set project.one_line "<sentence>"` if empty.
- When a direction is chosen: `KIT record add decision --title "<choice and why>"
  --src <state file path>`.

## Next

Run alone: the owner corrects or says go, then `/loopkit:stack`. Under `go`: do
not wait. A question takes its default; write it under `## Decided` and
`## Review later`.

## Ask the owner

Only what the project rules allow: here that means money, a taste or strategy
choice between real options, or a fact only they have (who the users are, a
deadline).
