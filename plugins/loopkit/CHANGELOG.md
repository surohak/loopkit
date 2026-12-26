# Changelog

Each release lists what changed in the kit and, under "Project files", what `/loopkit:upgrade` changes in a project written by an older version.

## 0.2.1

- The owner no longer types skill names: a hook reads each message and, when it clearly fits one skill, tells the session to load it first. "continue" resumes an open run. It is silent in projects that do not use the kit, except a product idea in a fresh empty folder, which starts `go`.

Project files: no changes.

## 0.2.0

Closes the places where the owner still had to step in between an idea and a product open to the public.

- New skill `/loopkit:launch` with a launch checklist: plan against built, claims against code, then opening on the owner's yes. New stage `launch`; `live` now means "open to the public and checked". `ship` releases to a closed address until then.
- The owner list: what only the owner can do or decide, asked before the build, slow outside reviews first. Sign-ins and keys are tested with a free call.
- The front of the flow restates the idea first, marks unstated product choices as proposals, plans the full product by default, keeps a log of the owner's words and can follow an earlier project.
- Plan and build: a shared first batch, stand-ins for outside services, a brief and report shape for helpers, a review of the plan before builders start, money rules for products that take or spend money.
- Checks: attack review, screenshots opened, a real-input walk, claims traced to code, real exit status and counts.
- Reports say per Done means line "Seen working", "Tests only" or "Not checked", with no clock-time promises.
- After launch: `health` and `analytics` compare with outside records and the real goal, `health` checks that alerts can fire, `support` reads what was sent before sending, `learn` turns a stated standing rule into a tested one.
- Stack profiles gain CI, closed address, selling gate, stand-ins and secret script. An allow-listed account (`GATE_ALLOW_LIST`, config) passes the gates, so sign-up, checkout and the one real order are tried before anyone else can.
- In a folder the kit is not set up in, the session start text is one line that says so and does not invite setting it up.

Project files: new config keys `project.prior`, `hosting.preview_url`, `production.public`, `limits.margin_floor`; new note `.loopkit/notes/owner-said.md`; a Skill map section in `AGENTS.md` and an Owner list section in the `launch` state file, offered as diffs.

## 0.1.1

Fixes from the first real run, from one prompt to a live site.

- The host log commands in the Next.js profile are checked against the current CLI's help. The profile now notices an older CLI that answers instead, and says how long the free plan keeps logs.
- A log command is run once before it is saved. An empty error list counts as clean only when the same reading returns other lines.
- A success measure must be readable where it is recorded, for its whole window.
- The kit's own checks of the live app carry a marker, and the app leaves them out of its numbers. An app built with 0.1.0 does not do this yet: ask for it to be added.
- The reminder to update a task's position now also works in the session that sets the project up.
- A placeholder or example address is no longer treated as a support contact. `doctor` names it, and it also names a look-alike character in an address.
- A check that cannot run is waited for once, then reported as not run. The first commit of a new project is made either way.
- `go` carries on without waiting when the first message already answers everything it would ask.
- The independent checker writes no files into the project.
- Smaller: commands that survive stricter machines, `.claude` kept out of uploads, and a note to commit the plugin switch.

Project files: none.

## 0.1.0

First version.

- Skills: start, idea, stack, design, plan, go, build, check, ship, fix, health, support, analytics, learn, status, upgrade.
- Helpers: explorer, builder, checker, reviewer.
- Hooks: session start text, confirmation before destructive commands, secret scan before a push, question gate, state file nudge.
- Stack profiles: next-postgres-vercel, vite-fastapi-postgres, and a template.
- CLI: `kit.py` (config, commands, stage, state files, records, traps, doctor).

Project files: none (first version).
