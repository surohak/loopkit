---
name: ship
description: Takes a finished, checked change to production (the closed address until launch) and proves it works there. Covers commit, pull request or push, database change, deploy, live look, rollback if it broke, and the first release of a new app. Use for "ship", "ship it", "deploy", "push this live", "release", and after loopkit:check.
---

# ship: from finished to live

`kit` means `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/kit.py"`.

**Permission.** A go given to `loopkit:go` or to a plan, the owner asking to ship, a request to fix a bug, or a request for a small change covers this release. Without one, ask once before anything leaves the machine. "Don't ship" or "show me first" from the owner always wins.

**Where it goes.** `kit config get production.public`: `false` means the release goes to the **closed address** (`hosting.preview_url`, which strangers cannot use); `true` means `hosting.production_url`. The custom domain and the public opening belong to `loopkit:launch`, never to a release. "The address" below is that one. A project released before this split (`preview_url` empty, `production_url` set) is already live: `kit config set production.public true`, use `production_url` and say so.

**A new paid flow** on a product already open: read `${CLAUDE_PLUGIN_ROOT}/skills/plan/money.md` and keep that flow shut to all but the allow-list until it is proven.

**Checked first.** If `loopkit:check` has not run on the current code, run it now; nothing red goes out. A check it recorded as `NOT RUN` is named in the report and the release record. After any later edit, rerun what the edit touches. Then `kit stage set ship`.

**First release?** If `kit config get hosting.preview_url` and `hosting.production_url` both exit 3 (empty), nothing is deployed: read `first-release.md` beside this file and follow it in place of sections 1 to 3.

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

New names in `.env.example`: compare with the names the host has (the stack profile gives the command; never one that prints values). A name the host lacks stops the deploy, not the build: list the missing names. Never send `USE_FAKES` to the host. `SITE_PUBLIC`, `SELLING_OPEN`, `GATE_ALLOW_LIST` and `USE_FAKES` may be absent there; absent means closed.

A hand-written write to production data is not a migration and follows `production.writes_need_owner`. Never seed, reset or "push" a schema to production. Merging can deploy at once on many hosts, so this comes first.

## 3. Merge and deploy

- `pr`: merge when the pull request's checks pass (no checks configured: after the local check) and any review the owner asked for. A conflict: merge main into the branch, fix, rerun the affected checks, push.
- A risky change (`loopkit:check`, "Attack review"): after the merge, run that review on the merged diff before deploying.
- `kit cmd deploy` prints the deploy command; run it, with a time limit. Exit 3: the host deploys on merge or push by itself.
- Not signed in to the host: say **NOT DEPLOYED**, give the owner the exact command, do not mark the batch done, and go on building what does not depend on it.
- Wait **once**, with a time limit and an exit for ready, failed and timed out, so the wait also sees the failure case. Ask the host about the deployment of *this commit* (the stack profile's "deploy status"). A URL answering 200 may still be the old version. Promise no clock time: a host queue is not yours to predict.

Deploy failed or timed out: read the build log, fix, ship again. Never report a release from a build that only started.

**Ready is not working.** Before the live look, request the address yourself (a protected one needs the profile's "Closed address" header), with the check marker of the stack profile's "After launch" part (so the look is not counted as use): the home page and one real flow of what you released. A deploy counts only when both answer correctly; "not found" or an error with a ready status is a failed deploy (check the host's framework setting first).

## 4. Live look

Required after every deploy, a first release included, and started only once the deploy has finished: earlier, the checker judges the old version.

First walk it yourself as a user: from the home menu, at phone and desktop width, in every language, using the back button. On a new or empty database also check that seed data is there, migrations are applied, timers are set, env values are present and a first user sees results; an empty page can be correct code with nothing in it.

Then give the `loopkit:checker` helper **only** the numbered Done means lines of what you are releasing, the address with the marker's query on it (for example `?loopkit_check=1`), how to get past its protection, and the test account to sign in with. For a planned batch those are **that batch's** lines in `## Plan`; for a change without a plan, `## Done means`. Product-level lines are checked once, by `loopkit:launch`, at the public address. Do not tell the checker what you built or expect; a checker that knows the answer finds it.

On the closed address the payment provider runs in test mode and the test account is on the gate's allow-list, so sign-up and checkout lines are checked there; tell the checker it may make a test-mode payment. Where the closed address cannot let anyone through (or already holds live payment keys, for a payment), such a line is **Tests only** (proved locally against the stand-in), never FAIL, and `loopkit:launch` step 9 proves it at the public address. Never open the gate to make a check pass.

A batch with the picked design: also compare the live page with the pick yourself (phone and desktop width, both themes, icons) and fix the drift.

The checker also fails an address or link on the page that is not plain ASCII; that is yours to fix like any FAIL.

- Every line PASS: the release is done. The stage stays `ship`; only when `production.public` is already `true`, `kit stage set live`, but never while the `launch` state file is open: `launch` sets it.
- FAIL: it is yours. Fix and ship again.
- NOT CHECKED (sign-in, payment, no access): say "not verified" for that line and what the owner can do to check it.

## 5. Rollback

Roll back only when the release **broke something that worked before**: the main flow, sign-in or payment, data written wrongly, or errors on most requests, and the fix is not minutes away. A line of a later batch that is not met yet is not a reason.

- Fastest: point the host's production at the previous deployment (the stack profile's rollback).
- Otherwise: `git revert <commit>`, ship that through the same steps. No force push.

A rollback does not undo a database change; added tables and columns are safe to leave. Look at the address again after rolling back, and tell the owner plainly.

## 6. Record

- `kit record add release --title "<what users get>; live check: passed" --src <commit SHA that is deployed>` (or `live check: not verified`), plus `; not run: <checks>` when there were any. `--src` is the SHA only: the next `check` compares from it, and `status` reads the verdict. A deploy you rolled back gets no row.
- `## Position`: what is deployed and where (closed or public), the SHA, any PR link, what was checked, what was not, `Spend:` so far.
- Not under `go`, and this finished the state file's last task with every line passed: copy anything from `## Open questions` that still waits on the owner into `.loopkit/notes/context.md` under "Waiting on the owner", then `kit state close <key>`. Never close the `launch` state file here; `launch` does.
- Commit what you just wrote (`.loopkit/` and `loopkit.config.json`, by path), so the tree is clean. `direct`: commit on main and push if there is a remote. `pr`: it goes in the next change's branch, or a small pull request if none follows.

Report: what is deployed and at which address, each Done means line as **Seen working**, **Tests only** or **Not checked**, and anything left. Say "done" only if all lines were seen working; otherwise "not verified" or "not done" and why. Under `loopkit:go`, start the next batch in the same turn; after the last one, `go` hands to `loopkit:launch`.
