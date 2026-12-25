---
name: status
description: One screen on where the project stands, what is running and what waits on the owner. Use when the user says "status", "where are we", "what is left", "are you done", "what is running", "what do you need from me", or returns after a break.
---

# status

Answer from what is there now, not from memory. This skill only reads.

## Reads

`kit.py` means `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/kit.py"`.

- `kit.py stage`, `kit.py config get project.name`, `kit.py version`
- `kit.py config get production.public` and `hosting.preview_url` (exit 3: not set, read as not public)
- `kit.py state list`, then each open file: `## Done means`, `## Plan`, `## Position`, `## Open questions`, `## Review later`, `## Decided`
- "Waiting on the owner" in `.loopkit/notes/context.md`: questions that outlived their state file
- `kit.py state path launch`: its `## Owner list` and `## Review later`, even when closed
- `kit.py record list --type release --last 1` (the title says whether it was checked live), and `kit.py record list --type result --last 5` for the last health run
- `.loopkit/local/health-last-run`
- `kit.py doctor` (it names a support contact or address that is a placeholder or not plain ASCII)
- `git status` and the current branch; open pull requests if `git.flow` is `pr` and the tool is available
- background tasks and helpers this session started

## Steps

1. Read the sources above. With no `loopkit.config.json`, say the project is not set up and offer `/loopkit:start`.
2. Check what a state file claims when one command settles it: is the pull request still open, is the task still running. Files go stale.
3. Sort each open item: done, left, running, or waiting on the owner. Everything under "Waiting on the owner" goes in "Your turn" until it is settled; whoever settles one deletes the line. So does each owner list item not `done`, with the batch that needs it; a `deferred` one says its stand-in.
4. The contact rule: no support contact once the app is deployed, or only a placeholder or example address, means put "users cannot reach you: give a contact address" under "Your turn", and never say support works.
5. Name stale things plainly: a state file untouched for weeks or finished but not closed, uncommitted changes, a release with no live check, a health run older than a week, project files behind the kit (`/loopkit:upgrade`).
6. Print one screen.

## Output

```
<project> · stage: <stage> · <open to the public | closed address: url | not deployed>
Last release: <date, what, checked live or not verified>
Last health run: <date, verdict, or never>

- Done: <since the last release, split: Seen working / Tests only / Not checked>
- Left: <next items in order>
- Running: <tasks and helpers, or nothing>

Your turn: <each thing only the owner can do, and what waits on it; or nothing>
Next: <the one command to run>
```

## Rules

- Under about 20 lines. Plain names for work, no internal ids.
- "Your turn" holds only what needs the owner: money, a sign-in, a step that goes out or cannot be undone, a taste or strategy choice, a fact only they have. Everything else is in "Left".
- Unchecked means "not verified", never "done". Keep the report split per Done means line, so tested and seen are not mixed.
- No clock times or estimates of when something will finish: say what it waits on and what happens next.
- Show `## Review later` items only as a count, unless asked.
- Writes nothing. To continue the work, hand to `/loopkit:go` or the stage's own skill.
