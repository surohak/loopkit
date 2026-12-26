---
name: go
description: Takes a one-line idea to a live app with one approval to build and one yes to open it to the public, running every loopkit stage and batch in order, and resumes an interrupted loopkit run. Use for "/loopkit:go <idea>", "take this idea to a live app", "make me an app that...", "resume the loopkit run".
---

# go: idea to live

The owner's words for this run: $ARGUMENTS

The owner says yes once, then the work runs to the end; opening to the public is the one later yes. Every extra question costs them hours of waiting, and every skipped check costs them a broken release.

`kit` below means `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/kit.py"`. Run each stage by calling its skill with the Skill tool (`loopkit:<name>`), and follow that skill. Each stage skill sets `project.stage` itself.

## 1. Where are we

No `loopkit.config.json` here or above: a new project, go to the start list and write nothing first, whatever `kit` suggests. Otherwise run `kit state list`. Only an open state file with the key `launch` means a run is in progress: go to "Resume". Other open files (a bug, a health follow-up) are separate tasks.

Size the ask first, because the full path is too heavy for a small change:

| Size | Looks like | Path |
|---|---|---|
| Small | a fix, a text or one component in a working project | Done means, then build, check, ship. The ask itself covers its release, so no second yes. No start list unless money or a data change is involved |
| Medium | one feature in a working project | short start list, plan in the state file, build, check, ship |
| Large | a new project, or a change across data, screens and payments | every stage below |

A bug report goes to `loopkit:fix` instead.

## 2. The start list (your FIRST reply)

**An earlier project to follow.** When the owner's words or the machine's notes point to one and do not name it, ask "same as which project?" once, alone. When it is known, read its notes, state files, owner's words log (`.loopkit/notes/owner-said.md`) and Decided - no before you ask anything else, and ask nothing they already answer. Reading only.

Reply with the start list before any file change, then wait for the go. One exception: the first message already gives the go (or says not to ask) and answers what the list would ask, from the spend limit and the questions ("take the defaults" answers them) to where users write. Then print the list with their answers filled in and carry on in the same turn, because a wait there asks for a yes they already gave. What they did not cover and that costs money or cannot be undone still waits.

The list is the one moment the owner can steer for free. For a new project, read the profile in `${CLAUDE_PLUGIN_ROOT}/stacks/` you expect to use, whole, and `owner-list.md` beside this file. A product with no database or sign-in uses the same profile without that part.

1. **Restated idea**: the whole flow in the owner's own words, 3-6 lines, so a misreading shows before it is built.
2. **Proposals**: every product choice they did not state (form: site, app or extension; platform; accounts; payments; a waiting list or staged release; price), each marked "proposal" with its default. The go covers the ones shown; none becomes a decision silently. One that changes the product's form is a question.
3. **Done means**: 1-4 lines of what a user does and sees.
4. **Batches, in order**: each can be shipped and looked at. Plan the full product they described, in parallel batches at agent pace. No waiting list, tester phase or cut-down first version unless they ask; you may name a cheaper test in one line. Provisional for a new project; `plan` may re-cut.
5. **Spend limit**: dollars per batch and in total, for paid services and paid calls. 0 if nothing needs paying.
6. **Questions**: at most three you actually ask, each with the default you take if they say only "go".
7. **Only you can do this**: the owner list, in `owner-list.md` order and form. A question it asks (such as where users write) is not one of the three. If helpers or new sessions need the owner's own typed words, a trusted folder or a click, give the exact line or step here.
8. `Assumed:` lines for anything else they did not say that costs money or days.

End with: one go covers every batch, releases to a closed address, additive database changes, spend inside the limit and the proposals shown. Opening to the public is asked separately.

## 3. After the go

1. Test every sign-in and every key with a free call, as `owner-list.md` says (and the stack profile's "Sign-in check"). For each that fails, give one line with the exact command the owner runs, then carry on with everything that does not need it.
2. `loopkit:start`. Then `kit state new launch --title "<idea>"` (skip if it exists). Write Done means, `## Decided` (answers, proposals, defaults), `## Assumed` and `## Owner list`. Set `kit config set limits.spend_per_batch_usd N` and `limits.spend_total_usd N` to the approved numbers, and `project.prior` if there is an earlier project. Add a Skill map row in `AGENTS.md` for each design, writing or marketing skill found installed.
3. `loopkit:idea`, `loopkit:stack`, `loopkit:design`, `loopkit:plan`, all with the key `launch`. Under `go` they do not wait for an answer: they take the default, write `Decided:` and a row under `## Review later`. A re-cut of batches that keeps Done means and the limit needs no new go.
4. Batch 0 is yours alone (see `plan`). For each batch: `loopkit:build`, `loopkit:check`, `loopkit:ship` (the first release follows `skills/ship/first-release.md`). Batches the plan marks parallel are started together. Then update `## Position` with "batch N of M", the report split, a `Spend:` line and the next step, and go on in the same turn.
5. Not open yet: after the last batch is shipped to the closed address, hand to `loopkit:launch`. It audits, opens the product and closes the `launch` state file.
6. A project already open (`production.public` true) has nothing to launch: give the `loopkit:checker` helper the lines from `## Done means` and the production URL. All pass: copy what still waits on the owner into `.loopkit/notes/context.md` under "Waiting on the owner" (add the heading if missing), `kit state close launch`, commit both, and report. Otherwise fix, or report what is left and leave the file open.

A question the start list settled is never asked a second time.

## 4. Keep going

Finishing a batch is not a reason to stop: the plan was approved as a whole. One step, and only that step, may be held for:

- spending above the limit;
- something that goes out to people or cannot be undone and was not in the start list;
- a real taste or strategy fork (two good directions with different results);
- a fact or a sign-in that only the owner has.

While `builder` helpers run, ask nothing: a question box freezes the session and their results pile up. A choice that can be reversed (a name, a colour, a default, unseen text): take your recommendation, write `Decided: X, why`, add it under `## Review later`. A step that cannot be reversed, or a missing sign-in: write it under `## Open questions` with the exact command or choice, and work around it. Hold open questions until no other work remains, then ask them in one go.

Every wait (a command, an install, a deploy, a helper, a sign-in) has a time limit and an exit for success, failure and time out. A pull request with no checks configured is merged after the local check passes. Never end a turn idle with a step open.

**Before many helpers**, read usage or limits if the harness shows them, and write the state file first, so a cut-off loses nothing. If in-harness helpers are the only ones allowed (the line from item 7 is missing), use those.

**Reporting while running.** When a wait passes about five minutes, one short line: the cause and the new plan. Never promise a clock time for anything that depends on a queue or another party. Send one notification, if the harness can, when the work is finished or the owner's step is ready. Do not relay helper chatter.

## Resume

Read the run file (`kit state path launch`): Done means, Plan, Owner list, Decided, Decided - no, Position, Open questions, and the owner's words log (the newest line wins). Check what really exists (git log, open pull requests, the live URL) before trusting Position, because a break can land between a step and its note. Continue from the first unfinished step; `kit stage` shows which stage was running. A `Launch:` line in Position means continue in `loopkit:launch`. The earlier go still holds for work and limits inside it. If `launch` is closed, new words are new work: size them from step 1.

## How the owner stops it

They say "stop" (or press Esc). Finish or safely abandon the step in hand (never leave a half-applied database change or a half-done release), tell running helpers to stop, write `## Position` with what is done, what is half done and the next step, and say how to resume: just "continue" (or `/loopkit:go`).

## The final report

`loopkit:launch` writes it when it runs. Otherwise:

- What is deployed, with the URL, and the report split per Done means line.
- Spend against the limit.
- `## Review later` rows, shortly, and anything still waiting on the owner.
- After launch: `/loopkit:health` (errors since the last run), `/loopkit:support` (user cases, reply drafts), `/loopkit:analytics` (sign-ups and use against the last period). For each, one line on what it can see in this project and what it cannot.
- No contact on the page, or only a placeholder: say "users cannot reach you", ask for an address, and do not report support as working.

Say "done" only when every Done means line was seen working.
