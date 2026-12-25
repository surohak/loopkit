# Changelog

Each release lists what changed in the kit and, under "Project files", what `/loopkit:upgrade` changes in a project written by an older version.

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
