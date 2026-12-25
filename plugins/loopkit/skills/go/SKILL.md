---
name: go
description: Takes a one-line idea to a live app with one approval, running every loopkit stage and batch in order, and resumes an interrupted loopkit run. Use for "/loopkit:go <idea>", "take this idea to a live app", "make me an app that...", "resume the loopkit run".
---

# go: idea to live, one approval

The owner's words for this run: $ARGUMENTS

The owner says yes once, then the work runs to the end. Every extra question costs them hours of waiting, and every skipped check costs them a broken release.

`kit` below means `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/kit.py"`. Run each stage by calling its skill with the Skill tool (`loopkit:<name>`), and follow that skill. Each stage skill sets `project.stage` itself.

## 1. Where are we

No `loopkit.config.json` here or above: a new project, go to the start list and write nothing first, whatever `kit` suggests. Otherwise run `kit state list`. Only an open state file with the key `launch` means a run is in progress: go to "Resume". Other open files (a bug, a health follow-up) are separate tasks.

Size the ask first, because the full path is too heavy for a small change:

| Size | Looks like | Path |
|---|---|---|
| Small | a fix, a text or one component in a working project | Done means, then build, check, ship. The ask itself covers its release. No start list unless money or a data change is involved |
| Medium | one feature in a working project | short start list, plan in the state file, build, check, ship |
| Large | a new project, or a change across data, screens and payments | every stage below |

A bug report goes to `loopkit:fix` instead.

## 2. The start list (your FIRST reply)

Reply with this before any file change, then wait for the go. One exception: the first message already gives the go (or says not to ask) and answers what the list would ask, from the spend limit and the questions ("take the defaults" answers them) to where users write. Then print the list with their answers filled in and carry on in the same turn, because a wait there asks for a yes they already gave. What they did not cover and that costs money or cannot be undone still waits.

The list is the one moment the owner can steer for free. For a new project, read the profile in `${CLAUDE_PLUGIN_ROOT}/stacks/` you expect to use, whole. A product with no database or sign-in uses the same profile without that part.

1. **Done means**: 1-4 lines of what a user does and sees.
2. **Batches, in order**: each one something that can ship and be looked at. Provisional for a new project; `plan` may re-cut it.
3. **Spend limit**: dollars per batch and in total, for paid services and paid calls. 0 if nothing needs paying.
4. **Questions**: at most three you actually ask, each with the default you take if they say only "go". Every other choice (stack, look, sign-in, payments, hosting) is listed as a default.
5. **Only you can do this**: for each outside service (hosting, database, sign-in provider, payments, email, file storage, any AI or other paid API): the account or sign-in, the key and where it goes, a rough monthly cost marked approximate. Always ask where users should write (it goes on the page, and it is not one of the three questions; a placeholder or example address is no contact yet), and whether you may create a private remote repository and a test account.
6. `Assumed:` lines for anything they did not say that costs money or days.

End with: one go covers every batch, releases to production, additive database changes, and spend inside the limit.

## 3. After the go

1. Check sign-ins now (`gh auth status` if a remote is planned, and the stack profile's "Sign-in check"). For each missing one, give one line with the exact command the owner runs, then carry on with everything that does not need it.
2. `loopkit:start`. Then `kit state new launch --title "<idea>"` (skip if it exists). Write Done means, `## Decided` (answers and defaults) and `## Assumed`, and set `kit config set limits.spend_per_batch_usd N` and `limits.spend_total_usd N` to the approved numbers.
3. `loopkit:idea`, `loopkit:stack`, `loopkit:design`, `loopkit:plan`, all with the key `launch`. Under `go` they do not wait for an answer: they take the default, write `Decided:` and a row under `## Review later`. A re-cut of batches that keeps Done means and the limit needs no new go.
4. For each batch: `loopkit:build`, `loopkit:check`, `loopkit:ship` (the first release follows `skills/ship/first-release.md`). Then update `## Position` with "batch N of M", a `Spend:` line and the next step, and start the next batch in the same turn.
5. After the last batch, give the `loopkit:checker` helper the product lines from `## Done means` and the production URL. All pass: copy what still waits on the owner from `## Open questions` into `.loopkit/notes/context.md` under "Waiting on the owner" (add the heading if missing), `kit state close launch`, commit both, and write the final report. Otherwise fix what failed, or report what is left and leave the file open.

A question the start list settled is never asked a second time.

## 4. Keep going

Finishing a batch is not a reason to stop: the plan was approved as a whole. One step, and only that step, may be held for:

- spending above the limit;
- something that goes out to people or cannot be undone and was not in the start list;
- a real taste or strategy fork (two good directions with different results);
- a fact or a sign-in that only the owner has.

While `builder` helpers run, ask nothing: a question box freezes the session and their results pile up. A choice that can be reversed (a name, a colour, a default, unseen text): take your recommendation, write `Decided: X, why`, add it under `## Review later`. A step that cannot be reversed, or a missing sign-in: write it under `## Open questions` with the exact command or choice, and work around it. Hold open questions until no other work remains, then ask them in one go.

Every wait (a command, an install, a deploy, a helper, a sign-in) has a time limit and an exit for success, failure and time out. A pull request with no checks configured is merged after the local check passes. Never end a turn idle with a step open.

## Resume

Read the run file (`kit state path launch`): Done means, Plan, Decided, Decided - no, Position, Open questions. Check what really exists (git log, open pull requests, the live URL) before trusting Position, because a break can land between a step and its note. Continue from the first unfinished step; `kit stage` shows which stage was running. The earlier go still holds for work and limits inside it. If `launch` is closed, new words are new work: size them from step 1.

## How the owner stops it

They say "stop" (or press Esc). Finish or safely abandon the step in hand (never leave a half-applied database change or a half-done release), tell running helpers to stop, write `## Position` with what is done, what is half done and the next step, and say how to resume: `/loopkit:go`.

## The final report

- What is live, with the URL, and each Done means line as PASS, FAIL or NOT CHECKED.
- Spend against the limit.
- `## Review later` rows, shortly, and anything still waiting on the owner.
- After launch: `/loopkit:health` (errors since the last run), `/loopkit:support` (user cases, reply drafts), `/loopkit:analytics` (sign-ups and use against the last period). For each, one line on what it can see in this project and what it cannot.
- No contact on the page, or only a placeholder: say "users cannot reach you", ask for an address, and do not report support as working.

Say "done" only when every Done means line passed.
