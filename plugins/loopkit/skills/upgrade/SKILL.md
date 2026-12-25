---
name: upgrade
description: Move this project's loopkit files to the current kit version without overwriting what the project wrote. Use when the user says "upgrade loopkit", "update the kit", "the kit says an upgrade is due", "new version", or "why did the kit not update".
---

# upgrade

The plugin updates separately. This skill brings the project's own files up to match it: it adds new config keys and new files, and applies the rows of `migrations.md`. Text the project has edited is never rewritten; a changed template is shown as a diff for the owner to take or leave.

## When to use

The project's `kit_version` is older than the installed kit, or the user asks about updates.

## Reads

- `kit.py version` (kit version and the project's `kit_version`); `kit.py` means `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/kit.py"`
- `loopkit.config.json`, `AGENTS.md`, `CLAUDE.md`, `.loopkit/notes/`
- what changed: `${CLAUDE_PLUGIN_ROOT}/CHANGELOG.md`, and `migrations.md` beside this skill

## Rules

- What the project wrote stays. Add what is missing; never replace a file or a filled value with a template.
- Show the diff before writing, so a bad change is caught while it is cheap.

## Steps

1. **Compare** the two versions. Equal: run `kit.py doctor`, report, and stop (see "How updates arrive"). Project newer than the kit: the kit on this machine is old; update it and change nothing here.
2. **Check the tree.** If project files have uncommitted edits, say which, so the upgrade's diff can be told apart from theirs.
3. **List the steps**: every row in `migrations.md` from the project's version up to the kit's, oldest first. A version with no row needs no file change.
4. **Prepare the changes**:
   - new config keys, added with an empty value (`""`, `0` or `false` as the row says), existing values untouched; a row may name a case where the empty value would be wrong, then ask
   - missing note and project files (`kit.py init` writes only absent ones)
   - anything a row says to rename or move, keeping the project's content
   - changed templates: compare `${CLAUDE_PLUGIN_ROOT}/templates/AGENTS.md` and `notes/` with the project's copies (ignore filled-in names), and `state.md` with the sections of open state files. Show what is new as a diff; apply only what the owner takes
5. **Show the diff**: keys added, files to be created, lines moved. Then write. If a step would change or remove something the project wrote, show before and after and wait for the owner's yes.
6. **Set the version last**: `kit.py config set kit_version <version>`. A run that stops halfway then repeats cleanly.
7. **Verify** with `kit.py doctor` and report what is still missing.
8. **Record**: `kit.py record add decision --title "kit upgraded <old> to <new>"`. Leave the changes for the normal release path; do not commit unasked.

New empty values are filled by `/loopkit:start` or when a skill first needs them.

## How updates arrive

1. The plugin updates from its repository when auto-update is on for its marketplace: `/plugin`, then Marketplaces, once per machine.
2. A new version loads at the next start, or with `/reload-plugins`.
3. Auto-update off, or in a hurry: `claude plugin marketplace update <marketplace>`, then `claude plugin update loopkit@<marketplace>`.
4. A private repository needs git access that never asks for a password (`gh auth login` then `gh auth setup-git`, or a loaded SSH key); a prompt makes the background update fail silently.
5. After the new version loads, run `/loopkit:upgrade` to move this project's files.

Switching auto-update on or changing git credentials is the owner's step.

## Ends with

Old version, new version, what changed in the project, what is still empty.
