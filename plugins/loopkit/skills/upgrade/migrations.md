# Project file changes by version

Read by `/loopkit:upgrade`. Apply every row between the project's `kit_version` and the kit's version, oldest first.

| From | To | What to change in project files |
|---|---|---|
| 0.1.1 | 0.2.0 | Add to `loopkit.config.json`, only where absent: `project.prior` `""`, `hosting.preview_url` `""`, `production.public` `false`, `limits.margin_floor` `0`. If strangers can already use the product at `hosting.production_url`, ask the owner and set `production.public` `true`, so releases are not sent to a closed address. Create `.loopkit/notes/owner-said.md` if absent (`kit.py init` does it). Offer as template diffs: the **Skill map** section of `AGENTS.md`, and the `## Owner list` section of the `launch` state file if one is open. Leave all other values as they are. |
| 0.2.0 | 0.2.1 | No project files change. |

A project on 0.1.0 takes the same row: 0.1.1 changed no project files.

## For maintainers

Add a row in the same change that bumps the version, whenever a release needs something different in a project's files: a new, renamed or removed config key, a new note file, a new state file section.

- Name exact keys and paths, and the empty value to use.
- A rename says where the old content moves. A removal says why it is safe.
- Rows must be safe to run twice.
- A release that only changes skills, hooks or scripts needs no row. Changed template wording needs none either: `upgrade` shows it as a diff.
