# loopkit conventions

The contract every skill, helper, hook and script in this kit follows. Change it here first, then in the files.

## Layout

```
.claude-plugin/marketplace.json      the marketplace (one plugin)
plugins/loopkit/
  .claude-plugin/plugin.json         name, version
  skills/<name>/SKILL.md             one folder per skill, invoked as /loopkit:<name>
  agents/<name>.md                   helpers (subagents)
  hooks/hooks.json                   hook registration
  scripts/kit.py                     the one CLI every skill calls
  scripts/hooks/*.py                 hook programs
  stacks/<profile>.md                stack profiles
  templates/                         files written into a project by /loopkit:start
  CHANGELOG.md                       release notes; read by /loopkit:upgrade
install.sh                           one-command install for a project
tests/                               tests for scripts and hooks
docs/                                this file and the user guide
```

## The three layers

1. The kit (this plugin): updates from the repo. Never holds project facts.
2. Project files, written once by `start` and moved forward by `upgrade`:
   - `loopkit.config.json` at the project root (schema below)
   - `AGENTS.md` (rules for every agent) and `CLAUDE.md` (one line: `@AGENTS.md`, plus project notes)
   - `.loopkit/notes/` : `context.md`, `architecture.md`, `commands.md`, `troubleshooting.md` (written by `start`), `design.md` (written by `design`)
   - `.loopkit/stack.md` : only when the chosen stack has no profile in the kit
3. Project learnings, owned by the project and never overwritten by the kit:
   - `.loopkit/state/<key>.md` one file per task
   - `.loopkit/records.jsonl` decisions, releases, results
   - `.loopkit/traps.md` risks this project has already paid for
   - `.loopkit/maps/` cached code maps
   - `.loopkit/kit-feedback.md` proposals for the kit itself, written by `learn`
   - `.loopkit/local/` machine-only files, git-ignored: `hooks-off`, `health-last-run` (UTC time of the last health run), hook state

## Config: `loopkit.config.json`

```json
{
  "kit_version": "0.1.1",
  "project": { "name": "", "one_line": "", "stage": "start" },
  "stack": { "profile": "", "package_manager": "" },
  "commands": {
    "install": "", "dev": "", "test": "", "test_changed": "", "typecheck": "",
    "lint": "", "build": "", "deploy": "", "migrate_status": "", "migrate_deploy": ""
  },
  "git": { "main": "main", "flow": "pr" },
  "hosting": { "provider": "", "production_url": "" },
  "production": { "read_method": "", "writes_need_owner": true },
  "data": { "analytics": "", "errors": "", "support_inbox": "" },
  "limits": { "spend_per_batch_usd": 0, "spend_total_usd": 0 }
}
```

`project.stage` is one of: `start`, `idea`, `stack`, `design`, `plan`, `build`, `check`, `ship`, `live`.
`git.flow` is `pr` (branch, pull request, merge) or `direct` (commit to main).
Stages: each stage skill sets `project.stage` to its own name when it starts. `ship` sets `live` after the first live look passes. `go` reads the stage to resume.
An empty command means "this project has none": a skill skips that step and says so. A skill never hardcodes a command.
A placeholder or example address in `data.support_inbox` counts as empty: there is no contact yet.

## The CLI: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/kit.py" <command>`

Python 3 standard library only. Runs from any folder inside the project (it walks up to find `loopkit.config.json`). Exit 0 on success, 2 on wrong use, 3 when a value is empty or missing.

| Command | Does |
|---|---|
| `init [--name N]` | writes the project files from `templates/` when absent; never overwrites |
| `config get <dotted.key>` | prints the value |
| `config set <dotted.key> <value>` | writes it |
| `cmd <name>` | prints `commands.<name>`; exit 3 when empty |
| `stage` / `stage set <stage>` | prints or sets `project.stage` |
| `state new <key> --title T` | creates `.loopkit/state/<key>.md` from the template; prints its path |
| `state path <key>` / `state list` | prints the path, or all open state files |
| `state close <key>` | sets the file's `Status:` line to `done` |
| `record add <type> --title T [--src S] [--link ID]` | appends a row to `.loopkit/records.jsonl`; prints its id |
| `record find <text>` | prints rows where any field, the type included, contains the text |
| `record list [--type T] [--last N]` | prints the newest rows |
| `trap add --area A --rule R --why W` / `trap list [--area A]` | writes or reads `.loopkit/traps.md` |
| `doctor` | checks the config and the project files; lists what is missing, and a support contact or public address that is a placeholder or not plain ASCII |
| `version` | prints the kit version and the project's `kit_version` |

Record types: `decision`, `release`, `result`, `experiment`, `support`, `incident`.
A `release` record: `--src` is the released commit's id only, and the title carries the verdict of the live look (for example "batch 1 live, 3 of 3 lines pass"). `check` compares against the commit of the newest release record.

## State file sections (in this order)

A `Status: open` line under the title (`done` when closed), then:

`## Goal` · `## Done means` · `## Plan` · `## Assumed` · `## Decided` · `## Decided - no` · `## Review later` · `## Position` · `## Open questions`

`/loopkit:go` keeps one run state file with the key `launch`; `idea`, `stack`, `design` and `plan` write into the open state file they are given, or create their own when run alone. When a state file is closed, its open questions for the owner are copied to `.loopkit/notes/context.md` under "Waiting on the owner", so `status` still shows them. `idea` writes the success measure in `## Goal` and in `.loopkit/notes/context.md` under "Success measure". `plan` writes the batches in `## Plan`.

## Rules every skill carries

1. Done means first. Work whose result someone will rely on starts with 1-4 lines saying what a user does and sees. Before "done", an independent `checker` gets only those lines and the target.
2. Ask the owner only for: money, a step that goes out or cannot be undone, a real taste or strategy choice, a fact only they have. Everything else is decided, written as `Decided: X, why`, and can be reviewed later.
3. Seen it work before "done". Merged is not deployed; a URL that loads is not a working flow. If it was not checked, say "not verified".
4. A turn ends done, waiting with a bounded wait, or blocked on the owner's item. Never idle with an open step.
5. Mark what the owner did not say as `Assumed:`. Never cut something they gave without naming it first.
6. Size the work first: small (just do it), medium (short plan in the state file), large (full path).
7. Secrets are never printed, copied or committed. Production data is read-only unless the owner says otherwise (`production.writes_need_owner`). Database changes: additive ones (new tables, nullable columns, indexes) inside a release the owner approved are applied by the agent as status, deploy, proof by a read; anything that drops, renames or rewrites data stops for the owner with the exact plan.
8. Plain words. Result first. No internal ids in what the owner reads.
9. A check that cannot run now (a machine queue, a guard outside the kit, a missing tool) is waited for once, with a stated limit, then written in the state file as `NOT RUN` with the reason, and the work carries on. No stage claims a check it did not run, and a skeleton proof or commit is never skipped silently.
10. Addresses in briefs and state files can arrive with look-alike characters (a full-width at sign). Anything shown to users has its addresses and links checked for plain ASCII before release.
11. The kit's own visits to the live app carry the check marker the stack profile defines ("After launch"), so they are never counted as use.

## Commands a session runs

A machine can have guards of its own that refuse or queue commands. So: project commands are package scripts or the plain tool form, one command per call; `config set` takes one value per call. A call refused because of words inside a value is redone as an edit of the file with the edit tool. A guard that names a wrapper is obeyed, and the wrapped form is what gets saved in `commands.*`.

## Writing a skill

- Frontmatter: `name`, `description` (what it does and when to use it, with the words a user would type).
- Body under 150 lines. Steps a model can follow, with the reason for each rule. Longer material goes in a file beside `SKILL.md`, read only when needed.
- Refer to kit files with `${CLAUDE_PLUGIN_ROOT}`. Get commands with `kit.py cmd`. Keep project facts out.
- Say what the skill hands to the next one, and what it writes in the state file.

## Writing a hook

- Reads the event JSON on stdin; Python 3 standard library only; finishes in under 2 seconds; never crashes the session (any error exits 0 silently). The one exception is the check before a push, which may take up to 8 seconds and then asks instead of passing.
- Does nothing in a folder without `loopkit.config.json`, except the start text's one-line hint.
- A hook that stops something says why in one sentence and how to proceed. It refuses at most once for the same thing; after that the person at the keyboard is asked to confirm. A secret found in a push is the example: blocked with file and line, and only a person can let it through.
- A hook can be switched off per project by a line with its name in `.loopkit/local/hooks-off`.

## Privacy

Nothing in this repository names a person, a product, a customer, an employer, a price, a path on someone's machine or a key. Examples use made-up names such as `acme-notes`.
