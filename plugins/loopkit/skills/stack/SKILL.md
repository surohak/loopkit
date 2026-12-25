---
name: stack
description: Choose the technology for a project, record why, fill the project commands and create the code skeleton. Use for "what stack", "which framework", "which database", "where to host", "scaffold the project", or after the idea is defined.
---

# stack

Picks the technology once, from what the product needs, and writes the commands
down so no later step guesses them.

`KIT` below means `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/kit.py"`.

## Reads

The state file (key given, `launch` under `go`; else `KIT state list`): `## Goal`,
`## Done means`, `## Decided - no`. Also `loopkit.config.json`, with
`project.prior` set that project's stack and settings, and the profiles
in `${CLAUDE_PLUGIN_ROOT}/stacks/`. No goal written: run `/loopkit:idea` first,
or ask for two sentences.

## Steps

1. `KIT stage set stack`. **Code already exists?** Then the stack is chosen. Do
   not scaffold or suggest a rewrite; record what is there, fill empty config
   values, stop.
   **Earlier project** (`project.prior`): its stack and settings are the default.
   This product still gets its own projects, keys and accounts under the same
   owner, so spend shows per product; env files, ids and texts are never copied.
2. **List what the product needs**, one line each, yes or no: stored data,
   sign-in, payments, email, background jobs, realtime, file uploads, AI or
   other paid APIs, mobile app, public pages that search engines should find,
   and always CI on every branch and a closed address (the profile's "CI" and
   "Closed address"): without them the first release is the first test.
   Also what the owner already knows and already pays for.
3. **Compare** the profiles against that list. Read "When it fits" and "When it
   does not" first. Prefer the plainest option that covers the needs: each extra
   service is something to sign up for, pay for and debug.
4. **Recommend one** with three reasons, its main drawback, and the likely
   monthly cost at small scale, marked approximate. Name the runner-up in one
   line. A profile still fits a product with no database or no sign-in: follow
   its "No database, or no sign-in" part. For every outside service (hosting, database, sign-in, payments, email,
   files, AI) say: the account or sign-in, the key and where it goes, the rough
   cost. Update "Outside services" in `.loopkit/notes/context.md`.
   **Confirm the success measure can be read at $0** on this choice, for its
   whole window: the profile's "After launch" part says where events go and how
   long they are kept. If it cannot, name the smallest addition (usually one
   events table) as a default or one of the questions, or restate the measure,
   and write the result under "Success measure" in the context note. A measure
   nobody can read is found out too late, after the launch it was meant to judge.
5. **Ask the owner once** (a taste and cost choice), recommended option first.
   Under `go`, do not wait: take the recommendation, write `Decided:` and a row
   under `## Review later`.
6. **Record it:** `KIT record add decision --title "Stack: <name>, because
   <reason>" --src <state file>`, and the same under `## Decided`.
7. **No profile fits** (or the owner names another stack): copy the shape of
   `${CLAUDE_PLUGIN_ROOT}/stacks/_template.md` into `.loopkit/stack.md`, fill
   every field from current official docs, and set `stack.profile` to a short
   name. Unsure values are marked "check". `.loopkit/stack.md`, when present,
   wins over the kit's profiles from then on.
8. **Read the official quick start** of each main tool before you run anything.
   Tool commands change between versions: the profile gives the shape, the
   official page wins, and what worked is what goes into the config.
9. **Write config** with `KIT config set <key> "<value>"`, one value per call
   (if a guard on this machine refuses a call because of words in the value, make
   the same change in `loopkit.config.json` with the edit tool): the profile's key
   table (`stack.package_manager`, `hosting.provider`,
   `production.read_method`), `stack.profile`, and every `commands.*`. Leave a
   command empty when the project has no such step.
10. **Scaffold** with the profile's steps, component library included.
    Scaffolders refuse a folder that is not empty, or overwrite files, so:
    - scaffold into `.loopkit/local/scaffold/app`, then move the result to the
      project root without overwriting (`loopkit.config.json`, `AGENTS.md`,
      `CLAUDE.md` and `.loopkit/` stay);
    - to move it, hidden files included:
      `rsync -a --ignore-existing --exclude node_modules --exclude .git
      .loopkit/local/scaffold/app/ ./`, then append the scaffold's `.gitignore` to
      yours, end it with `!.env.example`, and run `install` again;
    - keep one git repository, set the package name to the project's name, and
      compare `AGENTS.md` and `CLAUDE.md` with what the kit wrote: the kit's
      rules stay, anything useful a tool added goes under its own heading.
11. **Prove the untouched skeleton, before any feature work.** Run `install`,
    `typecheck`, `lint`, `build` and `test` as `KIT cmd <name>` prints them. Fix
    what fails (a fresh scaffold can conflict with itself), then save the commands
    that really worked with `KIT config set`. Give each a time limit: your command
    tool's, or for longer ones run it in the background into a log and wait with a
    counted loop (there is no `timeout` command on every system). After the first
    `dev` run, compare `AGENTS.md` again.
    **A check that cannot run now** (a machine queue, a guard outside the kit, a
    missing tool): wait once, up to a limit you state (10 minutes unless it
    normally takes longer), then write `NOT RUN: <check>, <reason>` under
    `## Position` and carry on. Never report it as passed; `check` runs it later.
12. **Commit it** (local only): add by path, check that no env file is staged,
    message "skeleton", or "skeleton (not proven: <checks>)" when some were NOT
    RUN. Later steps need a base commit, so this step is never skipped silently.
13. Fill `.loopkit/notes/architecture.md` (parts, data) and `commands.md`
    (gotchas from the profile).

## Writes

Config values, the decision record, the state file (`## Decided`, `## Position`),
the notes, the code skeleton and its first commit, sometimes `.loopkit/stack.md`.

## Next

`/loopkit:design` for anything with screens, else `/loopkit:plan`.

## Ask the owner

The stack itself, once (not under `go`), and anything that costs money or
creates an account: list those, do not attempt them. The owner puts keys into the
local env file; they are never printed or committed.

Everything inside the chosen stack (library, folder layout, test tool) is yours
to decide: take the profile's choice.
