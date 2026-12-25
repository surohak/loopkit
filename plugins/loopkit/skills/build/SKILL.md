---
name: build
description: Builds one batch of a plan, or one small change, in small checked slices, copying the project's own patterns and splitting independent parts between helpers. Use for "build the next batch", "implement this", "add a button that...", "code this feature", and inside loopkit:go.
---

# build: one batch, small slices

`kit` means `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/kit.py"`.

## Before the first edit

1. `kit stage set build`. Read the state file (`kit state path <key>`, `launch` under `go`): Done means, this batch in `## Plan`, Decided, `## Decided - no`, Position. Never add or bring back anything on the "no" list. With no state file: a small change needs only Done means in your first reply; a medium one gets `kit state new <key> --title T`.
2. Read `.loopkit/notes/` (architecture, commands, troubleshooting) and `kit trap list --area <area>`. A trap is a mistake this project already paid for, so design around it now instead of finding it at review.
3. Map the area (a project of under about 20 source files: just read them). Otherwise ask the `loopkit:explorer` helper where the thing lives, which neighbour does something similar, and who calls what you will change. It reuses maps in `.loopkit/maps/`. A map says where to look; read the files you will edit yourself, whole.
4. With `git.flow` `pr`, make the batch's branch before the first commit.
5. Started from a brief (a session or helper building one batch)? It bounds you: its paths, its Done means, its checks, its budget. Its shape is `brief.md` beside this file.

## Slices

A slice is the smallest step you can prove works: one route, one screen, one job. After each, run the cheapest proof (the one test file, a type check of the package, one request), then commit by path: a session that dies then loses one step, not the batch. The full checks come later, once, in `loopkit:check`.

- **Copy the neighbour.** Find the closest existing feature and follow its structure, names, error handling and auth. A second way of doing the same thing is a cost every later change pays.
- **Back end before front end** when both change: data shape, then server, then screen. The screen is then built on something real.
- **A test where the logic is real**: money, limits, state machines, parsers, permissions. No test for copy, styling or layout; look at those instead.
- **Look up, do not guess** a library's current API (docs tool or official page), especially for anything version-sensitive. The repo's own pattern still wins.
- **Think about bad input, a failed database call and a slow network** before writing the happy path.
- Commands come from `kit cmd <name>` (`install`, `dev`, `test`, `typecheck`...). Exit 3 means the project has none: skip it and say so. Never type a command from memory.
- **A check is its exit status and its test counts.** Never judge it from piped or filtered text: a pipe returns the last command's status, so a red run can read as green. No tests matched is not a pass.
- **Every command that waits has a limit.** `dev` never returns: start it in the background, wait up to 60 seconds for the port, stop it when you are done.
- **New environment value:** add its name (no value) to `.env.example`. `ship` compares that file with the host.
- **A new package, font or binary** is followed by a deploy to the closed address (`loopkit:ship`; a builder tells the planning session): a host often lacks what your machine has.
- **An automated action that cannot be undone** (send, submit, pay, post) runs only through a script that first reads your own history and the outside service's record, refuses a repeat, and logs in full what was sent.
- **After-launch step** (first released batch): the events, error capture and support contact named in the plan. Events skip requests carrying the check marker (the stack profile's "After launch"), so the kit's own testing is not counted as use.

## Outside services and missing access

Every outside service gets a **stand-in**: a local fake behind the same client interface, with every failure case (the stack profile's "Stand-ins"). Build and test against it, and ship the feature closed until the real account exists, so nobody waits on a sign-up and no user meets a fake. A missing key or sign-in then blocks only the proof against the real service: name it with the exact step under `## Open questions`, and build the rest.

## A feature that uses a model

Run it once for real, with a capped spend and made-up data: read the output, check that the prompt carries every allowed value, and note the measured cost. Text a model writes about a person or the product draws only from one facts file, because a model fills gaps with inventions; a fact not in it goes to the owner.

## Stuck twice on the same error

Stop guessing; a third guess usually costs more than debugging. In order:
1. Reproduce it with the smallest command.
2. Isolate: cut the input or the code path until it disappears.
3. Write one hypothesis and what you would see if it were wrong. Test only that.
Then fix, and if the cause was not obvious, `kit trap add --area A --rule R --why W`.

## Parallel parts

Batches the plan marks parallel start together. Split other work only into parts that do not touch the same files or need each other's result; merging costs more than it saves otherwise.

1. Commit what you have first. A helper's worktree starts from the default branch, not from your current work.
2. Brief each `loopkit:builder` helper with `brief.md`, filled in: it knows nothing you leave out.
3. **The contract changes mid-run** (a type, an id, an address, a signature): change the contract first, then message each affected builder with the exact new shape. A change that belongs in another builder's files goes to that builder as a patch with a test; do not edit them.
4. **Where checks run:** a builder runs only its own tests locally and pushes its branch; CI is the full check. No remote or no CI: the builder's tests, then yours. Do not re-merge and re-run each time main moves.
5. When they return, review as `brief.md` says and merge one at a time. Until the product is public, every merge redeploys the closed address: where the host does not deploy on merge, run `kit cmd deploy` after each one. After the last merge run one full check on the merged result (`loopkit:check`). A helper's "tests pass" is a pointer, not proof.

## Database changes

Write the migration with the code. Say in `## Position` whether it only adds (new table, nullable column, index) or drops, renames or rewrites. `loopkit:ship` treats them very differently. Never run a migration or seed against production from here, and never point a dev server at production data.

## Choices while building

A choice the owner did not make: if it can be undone, take the option that fits the project, write `Decided: X, why` (and `Assumed:` if it rests on a guess about what they want). Ask only what the project rules allow. Never cut something they asked for without naming it first.

## Finish

- Update `## Position`: batch, slices done, what is left, migrations waiting, next step.
- A builder working from a brief: push its branch, read the CI result, and report in the brief's shape.
- Otherwise call `loopkit:check` in the same turn. A built batch that nothing has checked is not a finished one.
