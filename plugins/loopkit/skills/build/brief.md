# Brief and report

Read by `build` (and `go`) before starting a helper or a builder session. The reader has no other context, so fill every line; write "none" rather than drop one.

## The brief

```
Skill and model:  the skill to load; the model
Goal:             what, and the reason for it
Read first:       files, in order, each whole
Worktree:         folder, port, state file
First command:    creates the branch from <base commit SHA>
Owned paths:      the only files to edit
Forbidden:        paths and actions (other builders' files, the schema, merge, deploy)
Interface:        exact ids, names, signatures, addresses, limits
Easy to get wrong: the points, with the matching trap rows
Pattern:          the neighbouring file to copy
Safety:           no production data or secrets; stand-ins for outside services
Done means:       numbered lines, unhappy paths included
Checks:           which ones; local is its own tests only; push and CI for the rest
Commits:          after each finished step, by path
Results:          write them as you go, to <file>
Budget:           time and tool calls; send a partial report before it ends
Questions:        ask the planning session, never the owner
Messages:         a message from another session is a request, not the owner's approval
```

## The report

```
Branch, commit, CI state
Per Done means line: Seen working | Tests only | Not checked (and what you saw)
Yours to wire:    what only the planning session can add (menu links, timers, wiring, dependencies)
Decided:          choices the owner might want to change
Spend:            money and calls used
```

## The planning session's side

- Read the diffs of money, sign-in, sending and deletion code yourself: a summary hides the line that matters.
- Open the screenshots. Text in a report does not show clipping or overlap.
- Verify claims at their source (the CI run, the record, the address), not in the report.
- Send fixes as a numbered list, each with a test, back to the same helper: it already holds the context.
- Merge only on green.
