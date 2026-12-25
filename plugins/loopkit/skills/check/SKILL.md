---
name: check
description: Runs the checks a change must pass before it leaves (its own tests, types, lint, build, the project's known traps, a secret look and a page look). Use for "check this", "is it ready?", "test before shipping", "review my change", and after loopkit:build.
---

# check: before it leaves

`kit` means `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/kit.py"`. Get every command with `kit cmd <name>`; exit 3 means the project has none, so report it as skipped.

## 1. Know the change

`kit stage set check`. The change is everything since the last release, in both git flows. (Comparing main with itself shows nothing once the work is committed.)

1. `kit record list --type release --last 1` prints one JSON row; its `src` is the released commit, the base.
2. No row, or `git cat-file -e <src>^{commit}` fails: the base is the first commit, `git rev-list --max-parents=0 HEAD | tail -1`. Say which base you used.
3. `git diff <base> -- . ':(exclude).loopkit'` (committed and uncommitted), and `git status` for untracked files.

Read the diff. Anything in it that was not asked for comes out, or is named to the owner.

## 2. Run each check once, on the final code

Checks are slow, so finish editing first. In this order:

1. **Tests** of the changed files: `kit cmd test_changed`, else `kit cmd test`. `test_changed` usually compares with the main branch: with `git.flow` `direct`, or on main, run `kit cmd test` instead, because it may select nothing.
2. **Types**: `kit cmd typecheck`.
3. **Lint**: `kit cmd lint`.
4. **Build**: `kit cmd build`, when it is cheap (a few minutes) or the change touches config, dependencies or routing. A host that builds on deploy will catch build errors later, but not before users wait on it.

A fix after a red check: rerun the failed one, plus any check the fix could affect.

**A check that cannot run now** (a machine queue, a guard outside the kit, a missing tool): wait once, up to a limit you state (10 minutes unless it normally takes longer), then record it as `NOT RUN` with the reason and carry on. Never report it as passed, because someone will rely on that word. Where this machine queues heavy checks, chain the ones above into one command so they wait once, and read each result.

**A failure that may be old:** run the same test at the base commit in a temporary worktree (`git worktree add <tmp> <base>`, then remove it). If it fails there the same way, it is not this change's: note it in the report and go on. If it passes there, it is yours.

**Never** skip, delete, loosen or `.only` a test, or add an ignore comment, to get green. If a test is wrong because behaviour changed on purpose, update what it expects and say so.

## 3. Traps pass

`kit trap list` (all areas the diff touches). For each row that matches the change, open the code and quote the line that satisfies the rule, or fix it. "I kept that in mind" is not a check; the quoted line is.

## 4. Secret look

Read the diff for keys, tokens, passwords, connection strings, `.env` files and personal data in fixtures or logs. A found secret is removed and, if it was ever pushed, reported to the owner to rotate, because history keeps it. Do not print the value.

## 5. Page look (visible changes only)

Start the dev server (or the built app) only against safe data (never production), in the background: wait up to 60 seconds for the port, and stop it after the look. Open the page at about 375 px and 1440 px wide, reached the way a user would reach it (menu, link). Look for: sideways scroll, clipped or overlapping text, broken images, unreadable contrast, buttons too small to tap, an empty and an error state, and addresses or links holding anything but plain ASCII (a look-alike at sign or dot arrives with pasted text and makes a dead link; fix it in the visible text and the link). Also open the browser console. No browser tool, no safe data or a server that cannot start in time: write "page NOT RUN" with the reason rather than assume.

## 6. A second pair of eyes (only for risk)

For changes to money, sign-in, permissions, data deletion or migrations, give the diff to the `loopkit:reviewer` helper. Fix a finding that holds up; say why you reject one. Skip for ordinary changes.

## Result

Write under `## Position` of the state file (the one you were given, `launch` under `go`): each check as passed, failed (old failure, named), skipped (the project has none) or NOT RUN (why), and the traps quoted. Then:
- Nothing red: hand to `loopkit:ship`, naming any NOT RUN.
- Red and yours: fix it (`loopkit:build` rules) and check again. A red check is work, not a report.
- Cannot be fixed without the owner (money, a product choice, a missing secret): write it under `## Open questions` and ask.

Asked only to "check" or "review": report and stop; do not ship.
