# First release of a new app

Read by `ship` only when nothing is deployed (`hosting.preview_url` and `hosting.production_url` both empty). If the app is in fact public already, ask for its address, run `kit config set hosting.production_url <url>` and `kit config set production.public true`, and go back to `ship`.

The first deploy goes to a **closed address** that strangers cannot use. No custom domain and no public opening here: those are `loopkit:launch`.

Exact commands come from the stack profile (`.loopkit/stack.md`, else `${CLAUDE_PLUGIN_ROOT}/stacks/<stack.profile>.md`), after you have read the tool's official quick start: versions move, and the official page wins. `kit` means `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/kit.py"`.

Creating a repository, a host project, a database or a deployment goes out to the world. A go that listed them covers them. Otherwise ask once, for all of them together.

Anything only the owner can do (a sign-in, an account, a key) gets one clear line with the exact command or place. Carry on with every step that does not need it. Never print a secret value and never commit one.

**Do only what the product has.** A step for something it does not have (no database, no sign-in, no env values, no migrations, no remote agreed) is skipped with one line saying so, never a stop. Only something the product needs and is missing stops a deploy.

## 1. First commit

Check that `.gitignore` covers local env files (`.env`, `.env.local`, `.env.*.local`) and lets `.env.example` through. Add files by path. `git status` must show no env file staged. Skip if the code is already committed.

## 2. Remote repository

`git remote -v`. If empty: `gh auth status`, then `gh repo create <name> --private --source=. --remote=origin --push`. Visibility and name are what the owner agreed to. No yes, or no `gh`: carry on without a remote (`kit config set git.flow direct`) and deploy from the command line.

## 3. Host command and sign-in

Run the profile's sign-in check (exit code or output says who is signed in). Missing: the owner runs the login command in their own terminal (in Claude Code they can type it after `!`). Until then: **NOT DEPLOYED**.

## 4. Host project

Create it, or link the folder to an existing one, with the profile's commands. Name the account or team if there is more than one. The host must know the framework before the first deploy (the profile says how, for example a committed `vercel.json`): without it the host can report ready and serve "not found".

## 5. Production database

No database: skip.

Who: the owner creates it, or says yes to you doing it through a connected tool. The connection value goes into `.env.production.local` (git-ignored), typed by the owner; you never ask them to paste it in chat. From there it is piped to the host by the profile's command, so it is never printed. Check only that the file has the variable name. A read-only user for later reads is a second value in `.env.readonly.local`; optional now, and without it say reads are not set up.

## 6. Other environment values

No names in `.env.example`: skip. For each name in it: the value comes from the owner's local file, or, for a random app secret, is generated and piped straight to the host. List what the host has by name only and compare. A missing value stops the deploy, not the build. Never send `USE_FAKES` to the host. `SITE_PUBLIC`, `SELLING_OPEN` and `USE_FAKES` may be absent there; absent means closed. Set `GATE_ALLOW_LIST` (the owner's and the test account's addresses) so they pass the gates, and use test-mode payment keys on a closed address. A key only the owner can get goes in through the profile's "Secret script"; payments start closed ("Selling gate").

## 7. Migrations, first time

`commands.migrate_deploy` empty: skip.

`kit cmd migrate_status`, `kit cmd migrate_deploy`, status again. The database is new, so a diverged or failed state means something is wrong: stop and look.

## 8. CI and the closed address

Both exist before the first builder starts, so each branch gets a full check and nothing unfinished is exposed.

- CI: write the workflow from the profile's "CI", commit, push and see one run pass. No remote: say CI is `NOT RUN` and why.
- Closed address: set it up as the profile's "Closed address" says (host protection, or no-index plus a server-side gate that refuses sign-up and payment to everyone not on the allow-list), before the deploy. Set the selling gate to closed (the profile's "Selling gate").

## 9. Contact, then deploy

Users will need a way to write. Put the address or form the owner named on the page (footer or menu). Not asked yet: ask once. None given, or only a placeholder or example address: that is no contact yet. Deploy, say users cannot reach the owner, and note it under "Waiting on the owner" in `.loopkit/notes/context.md`. A placeholder the owner wants on the page may show, but it is never reported as support that works. Type the address in plain ASCII.

`kit cmd deploy`, with a time limit, then the profile's deploy status check. A failed build: read the build log, fix, deploy again.

Then the required look: request the address yourself, with the profile's check marker, the home page and one real flow ("ready" means built, not working). Then prove it is closed: the same request without the owner's access is refused, or sign-up and payment are refused to an account not on the allow-list and the page says no-index.

## 10. Save the address and the after-launch places

- `kit config set hosting.preview_url <the closed address, not a one-off deployment link>`. Leave `hosting.production_url` empty and `production.public` `false`; `loopkit:launch` sets them.
- `kit config set data.errors "<where errors are read>"` (at least the host's log command). Run that command once first, and save it only if it ran: an empty answer is fine, a usage or unknown-flag error is not, because `health` will trust what is saved. If it cannot run now, save nothing and write it under `## Open questions`. If a guard refuses the `config set` for the words in it, edit the file instead.
- `kit config set data.analytics "<where events are recorded>"`.
- `kit config set data.support_inbox "<address or form the owner named>"`; none named, or only a placeholder: leave it empty and say so.

Then go on to `ship` section 4, the live look. Only if the host sign-in, or a database or value the product needs, is missing: report NOT DEPLOYED with the owner's steps.
