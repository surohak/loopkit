# loopkit

One flow for a full-stack project in Claude Code: from a one-line idea to an app open to the public, then health, support and analytics for it.

You install it once per project. You type one prompt. It asks you only for choices, money and sign-ins, and lists them at the start, before the build.

The flow: idea, stack, design, plan, build, check, ship to a closed address, launch, then health, support and analytics.

## Install

```bash
LOOPKIT_SOURCE=<owner/repo> sh install.sh my-project
```

Then open Claude Code in `my-project` and type:

```
/loopkit:go "a notes app that turns voice memos into tidy lists"
```

Or, inside Claude Code 2.1.275 or later, in one step:

```
/plugin install loopkit --marketplace <owner>/<repo>
```

Needs: Claude Code, Python 3, git. For a private repository, git must reach it without a prompt (`gh auth login`, then `gh auth setup-git`).

For the bundled stacks: Node 20.19+ or 22.12+ (the Python stack also needs uv). A browser tool is needed to check anything visible; without one those lines are reported "not verified".

## The flow

| Stage | Command | What you get |
|---|---|---|
| Start | `/loopkit:start` | config, project notes, state folder |
| Idea | `/loopkit:idea` | your idea restated and confirmed, who it is for, a success measure |
| Stack | `/loopkit:stack` | a technology choice with reasons and costs |
| Design | `/loopkit:design` | the look, the tokens, the screens |
| Plan | `/loopkit:plan` | batches, each with its own "Done means" lines, and the owner list |
| Build | `/loopkit:build` | code in small checked slices |
| Check | `/loopkit:check` | tests, types, lint, known traps, a secret look, an attack review of risky areas |
| Ship | `/loopkit:ship` | commit, deploy to a closed address until launch, a live look by an independent checker |
| Launch | `/loopkit:launch` | what was planned checked against what is built, then, on your yes, open to the public |
| Fix | `/loopkit:fix` | a bug from report to shipped fix |
| Health | `/loopkit:health` | errors and broken paths since the last run, each with an action |
| Support | `/loopkit:support` | open user cases, fixes first, reply drafts for you to send |
| Analytics | `/loopkit:analytics` | one finding from the numbers that changes what to do next |
| Learn | `/loopkit:learn` | repeated mistakes turned into a rule or a fix |
| Status | `/loopkit:status` | done, left, running, and what waits on you |
| Upgrade | `/loopkit:upgrade` | adds new keys and files to the project; your edited text is never rewritten |

`/loopkit:go` runs the stages in order and does not wait between them. Each command also works alone. Small changes skip straight to build.

## No skill names to type

Say what you want in plain words. A small hook reads each message, and when it clearly fits one skill ("this is broken", "ship it", "where are we at", or "continue" while a run is open) it tells the session to load that skill first. Unclear messages are left alone. It is silent in projects that do not use the kit, with one exception: a product idea typed in a fresh, empty folder starts `go`. Switch it off per project with `route_prompt` in `.loopkit/local/hooks-off`.

## What is new in 0.2.0

- `/loopkit:launch`: opening to the public is its own step, with a checklist. Until then releases go to a closed address that strangers cannot use.
- An owner list: everything only you can do or decide, asked before the build, slow outside reviews first.
- A log of your own words (`.loopkit/notes/owner-said.md`), so a later choice does not drift from what you said.
- Every report says, per line, "Seen working", "Tests only" or "Not checked". No clock-time promises.
- Outside services get a local stand-in until the real account exists; payments stay behind a selling gate until verified (only your allow-listed accounts pass it, so checkout can be tried).
- A project made with 0.1.x keeps working; `/loopkit:upgrade` adds the new keys and note.

## The first release

From an empty folder the first release needs a few things only you can do. They are listed in the first reply, before any work, as the owner list. The usual ones:

- a private remote repository (a yes; it uses your `gh` sign-in)
- a sign-in to the host (`npx vercel login`, or `fly auth login` for the Python stack)
- a production database, with its connection value in a git-ignored file
- any other key your idea needs (sign-in provider, payments, email, an AI API), with a rough monthly cost
- where your users should write

Secret values are never printed or committed. A missing sign-in does not stop the rest of the work; the release is reported "not deployed" until you add it.

## After launch

The first released batch adds the smallest set-up: errors read from the host's logs, a small events table for sign-up and first use, and the support address you named. `health`, `support` and `analytics` read those, and say what they cannot see when one is missing.

## What it writes into your project

- `loopkit.config.json`: the stack, the commands, where your data lives. Skills read commands from here and never guess them.
- `AGENTS.md` and `CLAUDE.md`: short rules for any coding agent.
- `.loopkit/`: notes, one state file per task, records of decisions and releases, known traps, code maps. This part belongs to your project and is never overwritten.

## How it behaves

- "Done means" is written before the work, and an independent checker tests the result against it.
- It asks you only for money, steps that go out or cannot be undone, real taste choices, and facts only you have. Everything else it decides and lists for review.
- It says "done" only after seeing the change work the way a user reaches it. Otherwise it says "not verified".
- Guards run as hooks: a confirmation before commands that destroy data or history, a secret scan before a push, a check on question boxes, a nudge to keep the state file current. Each can be switched off per project in `.loopkit/local/hooks-off`.

### What the guards do not cover

The guards catch the common ways of pushing a secret or destroying work. They are a seat belt, not a wall. The push check answers "allow" only after a full clean scan; when git is slow, a file is over 1 MB or time runs out, it asks you instead.

Not covered: git called through a variable or another program (`$(which git)`, `ssh`, `find -exec`, `parallel`, another shell's `-c`), pushes that are not `git push` (`send-pack`, `subtree` or `lfs push`, a package script that pushes, `gh pr create`), secrets written by the same command that pushes them, lock files and binary files, text past 2,000 characters on a line, and the everyday destructive commands `git reset --hard`, `git checkout -- .` and `find -delete`. The off switch does not reach git worktrees.

After launch, a product with no database and no analytics gives `health` and `analytics` only the host's log lines; both say what they cannot see and name the smallest next step.

## Stacks

The stack is chosen in every project. Profiles live in `plugins/loopkit/stacks/`. A stack without a profile gets one written into the project from the template.

## Updates

The plugin updates from this repository. Auto-update is off by default for marketplaces you add yourself: switch it on once per machine in `/plugin` > Marketplaces > loopkit. A new version loads at the next start. By hand: `claude plugin update loopkit@loopkit`.

When the kit is newer than your project files, the session start text says so. `/loopkit:upgrade` shows the changes before writing them: it adds new keys and files and applies the version's migration rows, never rewrites text you edited, and shows a changed template as a diff for you to take or leave. Release notes: `plugins/loopkit/CHANGELOG.md`.

Each new clone of a project runs the install command once. Cloud and headless sessions only see a plugin that is already installed.

## Works well with

These are optional. loopkit has its own short version of each step and does not need them.

- A brainstorming and planning skill set, for deeper design sessions.
- Your host's own plugin, for deploys and logs.
- A browser automation tool, for page checks at phone and desktop width.

## Develop the kit

```bash
python3 tests/run.py                          # scripts and hooks, in parallel
python3 -m unittest discover -s tests -v      # the same, one by one
claude plugin validate plugins/loopkit --strict
claude --plugin-dir plugins/loopkit           # try it in one session without installing
```

Conventions for skills, helpers, hooks and the CLI: `docs/conventions.md`.

## Limits of version 0.2

Web apps only. One project per repository. No paid monitoring built in. Sending messages to users, moving money and destructive database changes always stay with you.
