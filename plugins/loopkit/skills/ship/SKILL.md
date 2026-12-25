---
name: ship
description: Takes a finished, checked change to production and proves it works there. Covers commit, pull request or push, database change, deploy, live look, rollback if it broke, and the first release of a new app. Use for "ship", "ship it", "deploy", "push this live", "release", and after loopkit:check.
---

# ship: from finished to live

`kit` means `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/kit.py"`.

**Permission.** A go given to `loopkit:go` or to a plan, the owner asking to ship, or a request to fix a bug covers this release. Without one, ask once before anything leaves the machine. "Don't ship" or "show me first" from the owner always wins.

**Checked first.** If `loopkit:check` has not run on the current code, run it now; nothing red goes out. A check it recorded as `NOT RUN` is named in the report and the release record. After any later edit, rerun what the edit touches. Then `kit stage set ship`.

**First release?** If `kit config get hosting.production_url` exits 3 (empty), nothing is live: read `first-release.md` beside this file and follow it in place of sections 1 to 3.

## 1. Commit

- Read `git status`. Add files **by path**, never `git add -A` or `.`: that is how secrets, local files and someone else's half-done work get committed.
- One plain message saying what changed for the user.
- `kit config get git.flow`:
  - `pr`: a branch (never commit on the main branch), push, open a pull request with what changed, how it was checked and what was not.
  - `direct`: commit on main and push. No remote: commit only.

## 2. Database and environment (before the code that needs them goes live)

| Change | What to do |
|---|---|
| Adds only: new table, nullable column, index | `kit cmd migrate_status`. Pending migrations are expected here (some tools exit non-zero for them); stop on a diverged history or a failed migration. Then `kit cmd migrate_deploy` from the committed code. Then prove it: status now up to date, plus a read (the way in `kit config get production.read_method`) when one is set up. |
| Drops, renames, changes a type, rewrites rows, or a required column on a full table | STOP. Show the owner the exact commands, what data changes, how to back it up and how to undo it. Wait for their yes. |

New names in `.env.example`: compare with the names the host has (the stack profile gives the command; never one that prints values). A name the host lacks stops the deploy, not the build: list the missing names.

A hand-written write to production data is not a migration and follows `production.writes_need_owner`. Never seed, reset or "push" a schema to production. Merging can deploy at once on many hosts, so this comes first.

## 3. Merge and deploy

- `pr`: merge when the pull request's checks pass (no checks configured: after the local check) and any review the owner asked for. A conflict: merge main into the branch, fix, rerun the affected checks, push.
- `kit cmd deploy` prints the deploy command; run it, with a time limit. Exit 3: the host deploys on merge or push by itself.
- Not signed in to the host: say **NOT DEPLOYED**, give the owner the exact command, do not mark the batch done, and go on building what does not depend on it.
- Wait **once**, with a time limit and an exit for ready, failed and timed out. Ask the host about the deployment of *this commit* (the stack profile's "deploy status"). A URL answering 200 may still be the old version.

Deploy failed or timed out: read the build log, fix, ship again. Never report a release from a build that only started.

**Ready is not working.** Before the live look, request the production URL yourself, with the check marker of the stack profile's "After launch" part (so the look is not counted as use): the home page and one real flow of what you released. A deploy counts only when both answer correctly; "not found" or an error with a ready status is a failed deploy (check the host's framework setting first).

## 4. Live look

Required after every deploy, a first release included. Give the `loopkit:checker` helper **only** the Done means lines of what you are releasing and the production URL (`kit config get hosting.production_url`) with the marker's query on it (for example `?loopkit_check=1`), plus the test account if a line needs one. For a planned batch those are **that batch's** lines in `## Plan`; for a change without a plan, `## Done means`. Product-level lines are checked once, by `go`, after the last batch. Do not tell the checker what you built or expect; a checker that knows the answer finds it.

The checker also fails an address or link on the page that is not plain ASCII; that is yours to fix like any FAIL.

- Every line PASS: the release is done. `kit stage set live`.
- FAIL: it is yours. Fix and ship again.
- NOT CHECKED (sign-in, payment, no access): say "not verified" for that line and what the owner can do to check it.

## 5. Rollback

Roll back only when the release **broke something that worked before**: the main flow, sign-in or payment, data written wrongly, or errors on most requests, and the fix is not minutes away. A line of a later batch that is not met yet is not a reason.

- Fastest: point production at the previous deployment (the stack profile's rollback).
- Otherwise: `git revert <commit>`, ship that through the same steps. No force push.

A rollback does not undo a database change; added tables and columns are safe to leave. Look at the live site again after rolling back, and tell the owner plainly.

## 6. Record

- `kit record add release --title "<what users get>; live check: passed" --src <commit SHA that is live>` (or `live check: not verified`), plus `; not run: <checks>` when there were any. `--src` is the SHA only: the next `check` compares from it, and `status` reads the verdict. A deploy you rolled back gets no row.
- `## Position`: what is live, the SHA, any PR link, what was checked, what was not, `Spend:` so far.
- Not under `go`, and this finished the state file's last task with every line passed: copy anything from `## Open questions` that still waits on the owner into `.loopkit/notes/context.md` under "Waiting on the owner", then `kit state close <key>`.
- Commit what you just wrote (`.loopkit/` and `loopkit.config.json`, by path), so the tree is clean. `direct`: commit on main and push if there is a remote. `pr`: it goes in the next change's branch, or a small pull request if none follows.

Report: what is live and where, each Done means line with its verdict, anything left. Say "done" only if all lines passed; otherwise "not verified" or "not done" and why. Under `loopkit:go`, start the next batch in the same turn.
