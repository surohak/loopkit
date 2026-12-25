# Project file changes by version

Read by `/loopkit:upgrade`. Apply every row between the project's `kit_version` and the kit's version, oldest first.

| From | To | What to change in project files |
|---|---|---|
| 0.1.0 | 0.2.0 | **Worked example, not a real release.** Add `data.uptime` with the value `""` to `loopkit.config.json`. Create `.loopkit/notes/runbook.md` if absent. Leave all other values as they are. |

No release so far (0.1.0, 0.1.1) changes a project's files, so there is nothing to apply yet. Skip any row marked as an example.

## For maintainers

Add a row in the same change that bumps the version, whenever a release needs something different in a project's files: a new, renamed or removed config key, a new note file, a new state file section.

- Name exact keys and paths, and the empty value to use.
- A rename says where the old content moves. A removal says why it is safe.
- Rows must be safe to run twice.
- A release that only changes skills, hooks or scripts needs no row. Changed template wording needs none either: `upgrade` shows it as a diff.
- Delete the example row once a real row exists.
