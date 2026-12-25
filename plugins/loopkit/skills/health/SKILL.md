---
name: health
description: Check the live app's health since the last run and act on every finding. Use when the user says "health check", "is the app ok", "check prod", "any errors", "what broke since yesterday", "users say something is broken", or after a release that felt wrong.
---

# health

Find what is broken or going wrong in the live app for a time window, and leave every finding with an action. A report alone fixes nothing.

## When to use

A regular check, a complaint, or a doubt after a release. For one known bug, use `/loopkit:fix` directly.

## Reads

- `loopkit.config.json`: `hosting.provider`, `hosting.production_url`, `data.errors`, `data.analytics`, `production.read_method`, `stack.profile`
- after a launch: the dated first-week lines `launch` wrote under `## Review later` in the `launch` state file (`kit.py state path launch`, even when closed)
- outside records: the dashboards or exports of the providers in use
- `.loopkit/local/health-last-run`, `.loopkit/traps.md`, `.loopkit/notes/troubleshooting.md`, open state files (`kit.py state list`)
- `kit.py` below means `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/kit.py"`

## Rules

- Production is read-only here. Queries read; they never write, retry a job or call an admin action. A data fix is the owner's step unless they allowed it.
- Never print secrets or personal data. Name a user by id.
- A cut-off result is "not checked", never "clean". An empty one is clean only when the same command for the same window, without the filter, returns lines (that proves the reading works) and the window is inside what the host keeps; otherwise it is "not checked". Log tools time out and cap rows: split the window, and filter the rows yourself when a tool's filter returns something odd.
- A page that answers 200 can still be broken. Compare requests with what the data says happened.
- Your own requests to the live app carry the check marker (the stack profile's "After launch"), so `analytics` does not count them as use.

## Steps

1. **Window.** Use what the user asked for. Else from the time in `.loopkit/local/health-last-run` to now. Else the last 24 hours. State the window in UTC.
2. **See what exists.** For each source in the config (`kit.py config get <key>`; exit 3 means empty), check that you can read it. Say which are missing now, not at the end.
3. **Deploys.** List releases in the window and confirm which commit is live. Judging code that is not live yet wastes the whole run.
4. **Collect**, each source on its own:
   - error clusters: count, affected users, first seen, sample
   - failed (5xx) and slow routes, unusual rises in rejected requests (the profile's "Logs" part may have a separate command for requests and status codes)
   - failed or stuck background jobs and scheduled jobs that did not run
   - sign-up and sign-in: started versus finished
   - payments, if the project has them: started, paid, failed, and paid but not delivered
   - if the product has payments, each paying user's path in the window: what they tried, what they got, where they stopped. Paying users are read one by one because one broken path there costs money and trust.
5. **Compare** with the previous window of the same length. A new cluster or a clear rise is a finding even when the total is small. Also compare with the real goal (are users getting what the product is for?) and with outside records: a payment, mail or job the provider shows and the product's log does not is a finding.
6. **First-week reads.** Do each dated line from `launch` that is due, and write its result beside it.
7. **Alerts.** For each alert the launch set up (failed paid work, spend thresholds, refunds, errors), check it can fire: the rule is on, it points at an address the owner reads, and it has fired or a harmless test reaches them. A test that needs a production write or would message users is asked first. Unproven is "Not checked".
8. **Root cause.** For an odd rise or a new error, trace it to the code or the change that started it. Send wide code reading to the `loopkit:explorer` helper. "Keep watching" is not a cause.
9. **Act.** Every finding gets exactly one of:
   - **Fixed**: a code-only fix, handed to `/loopkit:fix`, shipped and seen working on the real path
   - **Being fixed**: started, with what runs and when it will be read
   - **Asked**: the owner's decision (money, data writes, messages to users, policy)
   - **Dated check**: cannot be checked yet; write the date and what would show it
   - **Ignored**: known noise, with the reason
   Paying users' problems are fixed first, if there are any.
10. **Ask once**, at the end: all owner decisions in one question, each with your recommendation.
11. **Record.**
   - `kit.py record add result --title "health <start> to <end>: <verdict>"`
   - For a real outage or data problem, also `record add incident`.
   - Write the window's end time (UTC, ISO format) to `.loopkit/local/health-last-run`. Only after the run finished, so a cut run is redone.
   - A cause worth not repeating: `kit.py trap add --area A --rule R --why W`.
   - Open items go in a state file (`kit.py state new health-<date> --title "Health follow-ups"`) under `## Open questions` and `## Position`. Earlier health files whose items are all settled: `kit.py state close health-<date>`. Before closing any state file, do the waiting-on-the-owner copy: what still waits on them goes into `.loopkit/notes/context.md` under "Waiting on the owner".

## When little is set up

- `data.errors` empty, or its command fails with a usage error: read the host's logs with the command in the profile's "Logs" part and, once it has run, save it with `kit.py config set data.errors "<command>"`. No way to read logs: errors are "not checked".
- `data.analytics` empty: skip the sign-up and use comparison, say so, and offer the events in the profile's "After launch" part. If the user agrees, `/loopkit:build` adds them.
- `data.support_inbox` empty, or a placeholder or example address: there is no contact yet. Say users cannot reach the owner, ask where they should write, and save it.
- `production.read_method` empty: check logs and live pages only, and offer a read-only way (a read-only database user or a read script). Ask before creating access.
- `hosting.production_url` empty: there is no production to check. With a closed address (`hosting.preview_url`) check that and say the product is not open yet; with neither, say so and stop.
- A new account or paid plan is always the owner's step.

## What host logs cannot show

With only the host's logs, say in the report what stays unseen: errors in the user's browser, whether a user finished what they started, requests refused before your code ran (unless a request log shows them), and anything older than the log retention. Then name the smallest next step for the biggest gap, usually an error tracker or one events table, and leave a new account or paid plan to the owner.

## Report

```
<verdict in one line>
Window: <start> to <end> UTC
Findings
- <what> · <count, users> · since <time> → <action>
Not checked: <sources and why>
Your turn: <only if something needs the owner>
```

Lead with paying users' problems, if the product has payments. Say "not verified" for any fix not seen on the real path.

## Hands to

`/loopkit:fix` for bugs, `/loopkit:support` for users who need a reply, `/loopkit:analytics` when the finding is about behaviour and not errors, `/loopkit:learn` when the same cause appears again.
