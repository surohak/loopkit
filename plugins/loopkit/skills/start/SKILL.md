---
name: start
description: Set a project up for loopkit, in an empty folder or an existing repository. Use for "start a new project", "set up loopkit", "init this repo", "add loopkit here", or when another loopkit skill finds no loopkit.config.json.
---

# start

Gives the project one config file, a few notes and a state folder, so later
steps read facts instead of guessing them. Writes no product code.

`KIT` below means `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/kit.py"`.

## Reads

The folder: file names, `README*`, package and build files, git status.
Never open `.env` or other secret files; their names are enough.

## Steps

1. **Look first.** Is there a `loopkit.config.json`? Is there code? Is it a git
   repository? If the config exists, do not start over: run `KIT doctor`, fill
   only what is missing, and say so.
2. **Name it.** Use what the user said, else the package file's name, else the
   folder name. Write one sentence on what it is. In an empty folder with
   nothing to go on, leave the sentence empty: `idea` fills it.
3. **Git.** No repository: `git init -b main`, so the files have somewhere to
   be tracked.
4. **Write the files.** `KIT init --name "<name>"`. It only adds missing files,
   so existing work is safe, and it git-ignores machine-only and local env
   files. If it fails, stop and show the error. Then `KIT stage set start`.
   In a repository you just made, commit these files by path: later steps need a
   base commit. In an existing one, leave them for the first change's commit. Commit
   `.claude/settings.json` too when the installer wrote it (it switches the kit
   on for whoever clones); never `.claude/settings.local.json`.
5. **Set the basics.**
   - `KIT config set project.one_line "<sentence>"`
   - `KIT config set git.main <default branch>`
   - `KIT config set git.flow direct` only when there is no remote and the user
     has not asked for pull requests; otherwise keep `pr`.
6. **Existing code only:** see the next section. Empty folder: skip it.
7. **Report** in three lines, then one next step:
   - `loopkit.config.json`: the project's facts and commands.
   - `AGENTS.md` and `CLAUDE.md`: the rules agents follow here.
   - `.loopkit/`: notes, task state and traps that grow with the project.
   - Next: `/loopkit:idea "<what you want to build>"` for a new product, or
     describe the change you want in an existing one. Under `go`, skip this.

## Existing code

Why: a wrong command fails later, far from here, so take them from the files.

- Stack: read `package.json`, `pyproject.toml`, `go.mod`, `Cargo.toml`,
  `Gemfile`, `Makefile`, a Dockerfile, CI workflows, host config. The lock file
  names the package manager.
- Commands: fill each `commands.*` key from a script or target that exists
  (`KIT config set commands.test "npm test"`). No such script: leave it empty.
  Do not invent one and do not add tooling now.
- `test_changed`: only if the test tool can run just the affected tests.
- `stack.package_manager`; `stack.profile` if a file in
  `${CLAUDE_PLUGIN_ROOT}/stacks/` clearly matches.
- `hosting.*` from host config files; `data.*` only when the code shows it.
- **Already live?** If the app is in use, record `hosting.production_url` (ask
  for the address if the files do not show it). An empty value tells `ship`
  that nothing has ever been released, so it would set up a second host.
  If strangers can use it, also `KIT config set production.public true`, or
  releases are treated as going to a closed address.
- If dependencies are installed, run `typecheck`, `lint` and `test` once, with a
  time limit, to prove the commands. A test that needs a database: check which
  one first, and skip it if it could be production. Never run `deploy` or
  `migrate_deploy` here.
- Fill `.loopkit/notes/context.md` with a short code map of what you read.
- A `CLAUDE.md` or `AGENTS.md` that was already there stays as it is. If it does
  not point to the loopkit rules, offer to add them and show the lines first.
- Run `KIT doctor` and list what is still empty, in plain words.

## Tools that rewrite the rules files

Some scaffolders and `dev` commands write into `AGENTS.md` or `CLAUDE.md`. After
a scaffold and after the first `dev` run, compare both with what the kit wrote:
keep the kit's rules, and merge anything useful the tool added under its own
heading. A block that tells agents to do work nobody asked for (an upgrade) is
switched off in the tool's settings, or named to the owner.

## Writes

The files from `KIT init` (including `.gitignore` lines), config values,
`project.stage`.
No state file yet: a task creates its own.

## Ask the owner only when

Two readings of the repository give different commands or a different main
branch, or a step would change a file they wrote. Everything else: decide and say.
Installing tools, creating accounts and pushing are not part of this step.
