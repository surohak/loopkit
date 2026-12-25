---
name: learn
description: Turn repeated corrections and escaped bugs into one change each, and check that earlier changes worked. Use when the user says "learn from this", "what did we learn", "retro", "why does this keep happening", "I already told you", says "always do this", "for all future projects" or "do it the same way as", or after a painful release or bug.
---

# learn

A lesson is a change that makes the next run behave differently. A summary of what went wrong is not one.

## When to use

After a release or a bug that reached users, when the owner corrects the same thing twice, or on request.

## A rule the owner states: at that moment

"Always", "for all future" or "the same way as" is a standing rule, even said once. Do not wait for a repeat or a retro, because a rule kept only in the chat is gone in the next session.

1. Write it in a tracked agent file: `AGENTS.md`, or a note it points to. For "the same way as", read that source first and write what it does.
2. Add a test or script that fails when the rule is broken.
3. Prove that test runs in the release check: find it in the release check's or CI's output, or break the rule once and see it fail. A check nobody runs protects nothing.
4. Add the line to the owner's words log (`.loopkit/notes/owner-said.md`): their words, the day, the file that now carries it. Mark an older line it replaces.

No check can express it (a matter of taste): say so, and keep steps 1 and 4.

## Reads

- this session: the owner's corrections, repeated asks, steps done twice
- `.loopkit/state/` files, `.loopkit/records.jsonl`, `.loopkit/traps.md`, `.loopkit/notes/` (the owner's words log included)
- recent history (`git log`) for fixes and reverts
- `kit.py` below means `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/kit.py"`

## Steps

1. **Check the old lessons first** (`kit.py record find lesson`). Count each one the way it said it would be counted. Fallen: keep it. Not fallen: the change did not work, so rework it (a sharper rule, an automatic check instead of prose), do not add a second copy.
2. **Gather signals**: the owner had to say something again; work was redone; a bug reached users; a step was skipped; a note turned out wrong.
3. **Keep only what repeated** or cost a lot once (lost data, lost money, an outage). A one-off taste remark is not a rule (a stated standing rule is, see above).
4. **Pick one change per lesson**, the strongest that fits:

   | The problem is | Change |
   |---|---|
   | a risk tied to an area of code | `kit.py trap add --area A --rule R --why W` |
   | a fact every session needed | a line in `.loopkit/notes/` or `AGENTS.md` |
   | a wrong or missing command or place | `kit.py config set <key> <value>` |
   | something a test or lint rule can catch | add the check through `/loopkit:build` |
   | a flaw in the kit's own skills or hooks | a proposal in `.loopkit/kit-feedback.md` |

   A check that runs beats a sentence that must be read and remembered.
5. **Clean as you go.** Fix or delete the stale line; never add a second one beside it. Two lines that disagree are worse than none.
6. **Record** each lesson:
   `kit.py record add experiment --title "lesson: <change> | should reduce: <what> | count by: <how> | now: <number>"`
   The count must be something the next run can actually do, such as reverts in this area, or times the owner repeated the instruction.

## Kit proposals

Never edit the installed plugin: the next update overwrites it and other projects never get the fix. Append to `.loopkit/kit-feedback.md`:

```
## <date> <skill or hook>
Happened: <what, in general words>
Cost: <what it caused>
Proposal: <the change>
```

This file may leave the project, so no names, user data, secrets or product details.

## Ask the owner when

A change would alter a rule they set, loosen a safety step, or depends on what they prefer. Otherwise make it and write `Decided: <change>, <why>` in the task's state file under `## Decided`.

## Report

At most ten lines: earlier lessons kept or reworked with their counts, new changes and where they live, and what you saw but did not record. Nothing learned is a valid result.

## Hands to

`/loopkit:build` for checks in code, `/loopkit:upgrade` if a kit change already solves the problem.
