# {{PROJECT_NAME}}

Rules for every coding agent working in this repository. What the product is:
`project.one_line` in `loopkit.config.json`.

## Where things live

- `loopkit.config.json` : stage, stack, commands, git flow, hosting, spend limits.
- `.loopkit/notes/context.md` : what the product is and where the code is.
- `.loopkit/notes/architecture.md` : how the parts fit and what must stay true.
- `.loopkit/notes/commands.md` : commands with their gotchas.
- `.loopkit/notes/troubleshooting.md` : causes of problems already solved.
- `.loopkit/state/<key>.md` : one file per task. Read it before resuming a task.
- `.loopkit/traps.md` : risks this project has already paid for. Read before editing.
- `.loopkit/records.jsonl` : decisions, releases, results.
- `.loopkit/notes/owner-said.md` : the owner's words log. Add each product point they state; the newest line wins.
- `.loopkit/local/` : this machine only, not committed.

## Skill map

Load the skill before that kind of work; a brief to a helper names it. At the start, add a row for each design, writing or marketing skill found installed. A state file records only skills that really loaded.

| Kind of work | Skill |
|---|---|
| Idea, stack, design, plan | `loopkit:idea`, `loopkit:stack`, `loopkit:design`, `loopkit:plan` |
| Build, check, release | `loopkit:build`, `loopkit:check`, `loopkit:ship` |
| Open to the public | `loopkit:launch` |
| A bug | `loopkit:fix` |
| After launch | `loopkit:health`, `loopkit:support`, `loopkit:analytics`, `loopkit:learn` |

## Commands

Take every command from `commands` in `loopkit.config.json`. Do not guess or
hardcode one. An empty value means the project has no such step: skip it and say so.

## Rules

1. Done means first. Before work someone will rely on, write 1-4 lines saying
   what a user does and sees. An independent check gets only those lines.
2. Ask the owner only about money, a step that goes out or cannot be undone, a
   real taste or strategy choice, or a fact only they have. Decide the rest and
   write `Decided: X, why`.
3. See it work before saying "done". Merged is not deployed, and a page that
   loads is not a working flow. If you did not check, say "not verified".
4. End a turn done, waiting with a time limit, or blocked on the owner. Never
   idle with a step open.
5. Mark what the owner did not say as `Assumed:`. Name anything you drop.
6. Size the work first: small (do it), medium (short plan in the state file),
   large (full path).
7. Never print, copy or commit secrets. Production data is read-only unless the
   owner says otherwise. Database changes that only add (new table, nullable
   column, index) go out with an approved release: status, apply, proof by a
   read. Anything that drops, renames or rewrites data waits for the owner with
   the exact plan.
8. Plain words, result first, no internal ids in what the owner reads.
9. Report split: every report of work says, per Done means line, "Seen working",
   "Tests only" or "Not checked".

## Stages

`start` > `idea` > `stack` > `design` > `plan` > `build` > `check` > `ship` > `launch` > `live`.
The current one is `project.stage`; each stage sets its own name. Small changes
skip the early stages.
