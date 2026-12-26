# loopkit conventions

The contract every skill, helper, hook and script in this kit follows. Change it here first, then in the files.

## Layout

```
.claude-plugin/marketplace.json      the marketplace (one plugin)
plugins/loopkit/
  .claude-plugin/plugin.json         name, version
  skills/<name>/SKILL.md             one folder per skill, invoked as /loopkit:<name>
  skills/go/owner-list.md            the owner list
  skills/plan/money.md               the money model and paid-flow rules
  skills/build/brief.md              the brief and report shape for helpers
  skills/launch/checklist.md         the launch order, beside the launch skill ("open to the public")
  agents/<name>.md                   helpers (subagents)
  hooks/hooks.json                   hook registration
  scripts/kit.py                     the one CLI every skill calls
  scripts/hooks/*.py                 hook programs
  stacks/<profile>.md                stack profiles
  templates/                         files written into a project by /loopkit:start
  templates/notes/owner-said.md      the owner's words log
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
   - `.loopkit/notes/` : `context.md`, `architecture.md`, `commands.md`, `troubleshooting.md`, `owner-said.md` (written by `start`), `design.md` (written by `design`)
   - `.loopkit/stack.md` : only when the chosen stack has no profile in the kit
3. Project learnings, owned by the project and never overwritten by the kit:
   - `.loopkit/state/<key>.md` one file per task
   - `.loopkit/records.jsonl` decisions, releases, results
   - `.loopkit/traps.md` risks this project has already paid for
   - `.loopkit/maps/` cached code maps
   - `.loopkit/kit-feedback.md` proposals for the kit itself, written by `learn`
   - `.loopkit/START.md` the exact first message, written by `plan` when the build is handed to another session
   - `.loopkit/local/` machine-only files, git-ignored: `hooks-off`, `health-last-run` (UTC time of the last health run), `sent.log` (what was sent to people, in full), hook state

## Config: `loopkit.config.json`

```json
{
  "kit_version": "0.2.0",
  "project": { "name": "", "one_line": "", "stage": "start", "prior": "" },
  "stack": { "profile": "", "package_manager": "" },
  "commands": {
    "install": "", "dev": "", "test": "", "test_changed": "", "typecheck": "",
    "lint": "", "build": "", "deploy": "", "migrate_status": "", "migrate_deploy": ""
  },
  "git": { "main": "main", "flow": "pr" },
  "hosting": { "provider": "", "production_url": "", "preview_url": "" },
  "production": { "read_method": "", "writes_need_owner": true, "public": false },
  "data": { "analytics": "", "errors": "", "support_inbox": "" },
  "limits": { "spend_per_batch_usd": 0, "spend_total_usd": 0, "margin_floor": 0 }
}
```

`project.stage` is one of: `start`, `idea`, `stack`, `design`, `plan`, `build`, `check`, `ship`, `launch`, `live`.
`git.flow` is `pr` (branch, pull request, merge) or `direct` (commit to main).
Stages: each stage skill sets `project.stage` to its own name when it starts. `ship` sets stage `ship` and leaves it; `launch` sets `launch` while it runs and `live` at its end. `live` means "open to the public and checked". A project with no payments and no public opening step may still be set `live` by `ship` when `production.public` is already true, never while the `launch` state file is open. `go` reads the stage to resume.
Keys added in 0.2.0, all optional (a config without them is valid; `upgrade` adds them):
- `project.prior` : path or address of an earlier project of the same owner that this one should follow. Empty = none.
- `hosting.preview_url` : the closed address. Empty until the first deploy.
- `production.public` : `false` until `launch` opens the product; then `true`.
- `limits.margin_floor` : the owner's lowest acceptable margin as a share between 0 and 1 (`0` = not set yet).
An empty command means "this project has none": a skill skips that step and says so. A skill never hardcodes a command.
A placeholder or example address in `data.support_inbox` counts as empty: there is no contact yet (the contact rule, under "Shared rules").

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
| `doctor` | checks the config and the project files; lists what is missing, a support contact or public or closed address that is a placeholder or not plain ASCII, and a `production.public` or `limits.margin_floor` of the wrong kind |
| `version` | prints the kit version and the project's `kit_version` |

Record types: `decision`, `release`, `result`, `experiment`, `support`, `incident`.
A `release` record: `--src` is the released commit's id only, and the title carries the verdict of the live look (for example "batch 1 live, 3 of 3 lines pass"). `check` compares against the commit of the newest release record.

## State file sections (in this order)

A `Status: open` line under the title (`done` when closed), then:

`## Goal` · `## Done means` · `## Plan` · `## Owner list` · `## Assumed` · `## Decided` · `## Decided - no` · `## Review later` · `## Position` · `## Open questions`

`## Owner list` is filled in the `launch` state file only: one line per item with the item, the batch that needs it, the outside delay, and the status (`asked`, `done`, or `deferred with stand-in`). Lines in `## Position` use the report split. `launch` writes its dated first-week reads under `## Review later`; `health` picks them up.

`/loopkit:go` keeps one run state file with the key `launch`; `idea`, `stack`, `design` and `plan` write into the open state file they are given, or create their own when run alone. `launch` closes the `launch` state file (or `go`, for a project already open). Closing any state file follows the waiting-on-the-owner copy ("Shared rules"). `idea` writes the success measure in `## Goal` and in `.loopkit/notes/context.md` under "Success measure". `plan` writes the batches in `## Plan`.

## Rules every skill carries

1. Done means first. Work whose result someone will rely on starts with 1-4 lines saying what a user does and sees. Before "done", an independent `checker` gets only those lines and the target.
2. Ask the owner only for: money, a step that goes out or cannot be undone, a real taste or strategy choice, a fact only they have. Everything else is decided, written as `Decided: X, why`, told to the owner, and can be reviewed later.
3. Seen it work before "done". Merged is not deployed; a URL that loads is not a working flow. If it was not checked, say "not verified".
4. A turn ends done, waiting with a bounded wait, or blocked on the owner's item. Never idle with an open step.
5. Mark what the owner did not say as `Assumed:`. Never cut something they gave without naming it first.
6. Size the work first: small (just do it), medium (short plan in the state file), large (full path).
7. Secrets are never printed, copied or committed. Production data is read-only unless the owner says otherwise (`production.writes_need_owner`). Database changes: additive ones (new tables, nullable columns, indexes) inside a release the owner approved are applied by the agent as status, deploy, proof by a read; anything that drops, renames or rewrites data stops for the owner with the exact plan.
8. Plain words. Result first. No internal ids in what the owner reads.
9. A check that cannot run now (a machine queue, a guard outside the kit, a missing tool) is waited for once, with a stated limit, then written in the state file as `NOT RUN` with the reason, and the work carries on. No stage claims a check it did not run, and a skeleton proof or commit is never skipped silently.
10. Addresses in briefs and state files can arrive with look-alike characters (a full-width at sign). Anything shown to users has its addresses and links checked for plain ASCII before release.
11. The kit's own visits to the live app carry the check marker the stack profile defines ("After launch"), so they are never counted as use.
12. No clock-time promises. Say what is being waited on and what happens next, never when something that depends on a queue or another party will be ready.
13. Every report of work carries the report split.
14. Product points the owner states go into the owner's words log. Read it before planning or judging; the newest line wins.
15. An automated outward action that cannot be undone (send, submit, pay, post) runs behind a script that reads the history and the outside record first and logs in full what was sent, so nothing goes twice.

## Shared rules

Said once here; a skill names the rule instead of restating it.

- **The contact rule**: a placeholder or example address is no contact. With none, say users cannot reach the owner, keep it under "Waiting on the owner", and never say support works.
- **The cannot-run rule**: rule 9 above.
- **The waiting-on-the-owner copy**: before a state file is closed, copy what still waits on the owner into `.loopkit/notes/context.md` under "Waiting on the owner", so `status` still shows it. Whoever settles a line deletes it.

## Terms

- **owner list**: one ordered list of everything only the owner can do or decide, asked before the build starts.
- **stand-in**: a local fake of an outside service behind the same client interface, with every failure case.
- **closed address**: a deployed address that strangers cannot use (host protection, or no-index plus a server-side gate that refuses sign-up and payment). An allow-listed account (the owner's or the test account's; config, never hard-coded) passes the gate.
- **selling gate**: one server-side switch that refuses orders with a visible message until payments are verified; an allow-listed account passes it.
- **attack review**: the `reviewer` helper run with a threat list on money, sign-in, personal data, deletion, public pages and agent or API access; it reports every finding above its confidence bar, not three.
- **report split**: every report of work says, per Done means line: "Seen working", "Tests only" or "Not checked".
- **owner's words log**: `.loopkit/notes/owner-said.md`; each product point in the owner's words, the day, the file that now carries it, and whether a newer line replaced it. The newest line wins.

## Commands a session runs

A machine can have guards of its own that refuse or queue commands. So: project commands are package scripts or the plain tool form, one command per call; `config set` takes one value per call. A call refused because of words inside a value is redone as an edit of the file with the edit tool. A guard that names a wrapper is obeyed, and the wrapped form is what gets saved in `commands.*`.

## Skill routing

The owner never types a skill's name. `scripts/hooks/route_prompt.py` (on each prompt) matches plain words against a table of trigger phrases and adds one line naming the skill to load; a tie or an unclear message adds nothing, and so does a typed command. It is silent in projects that do not use the kit, except a fresh empty folder where the message reads like a product idea, which goes to `go`. A new skill gets phrases in the table, or a place in its not-routed list (a test checks this).

## Writing a skill

- Frontmatter: `name`, `description` (what it does and when to use it, with the words a user would type).
- Body under 150 lines. Steps a model can follow, with the reason for each rule. Longer material goes in a file beside `SKILL.md`, read only when needed.
- Refer to kit files with `${CLAUDE_PLUGIN_ROOT}`. Get commands with `kit.py cmd`. Keep project facts out.
- Say what the skill hands to the next one, and what it writes in the state file.

## Writing a hook

- Reads the event JSON on stdin; Python 3 standard library only; finishes in under 2 seconds; never crashes the session (any error exits 0 silently). The one exception is the check before a push, which may take up to 8 seconds and then asks instead of passing.
- Does nothing in a folder without `loopkit.config.json`, except the start text's one-line note and the router's route to `go` in a fresh empty folder.
- A hook that stops something says why in one sentence and how to proceed. It refuses at most once for the same thing; after that the person at the keyboard is asked to confirm. A secret found in a push is the example: blocked with file and line, and only a person can let it through.
- A hook can be switched off per project by a line with its name in `.loopkit/local/hooks-off`.

## Privacy

Nothing in this repository names a person, a product, a customer, an employer, a price, a path on someone's machine or a key. Examples use made-up names such as `acme-notes`.
