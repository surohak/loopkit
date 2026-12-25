# <profile name>

Copy this shape for a new stack and fill every field. Write "check the
provider's current page" beside anything not confirmed in current official docs;
never invent a command, price or version.

**Tool versions move.** Before scaffolding, read the official quick start of each
main tool and use its current commands. This file gives the shape, the official
page wins, and the commands that worked are saved in `loopkit.config.json`.

## When it fits

## When it does not

## Scaffold command
`<command that creates the project in <dir>>`, then libraries, scripts and the
component library. Name the minimum runtime versions.

Then run `install`, `typecheck`, `lint` and `build` on the untouched skeleton and
fix what fails. Compare `AGENTS.md` and `CLAUDE.md` with what the kit wrote after
scaffolding and after the first `dev` run.

### Known conflicts
Dated ("seen on <month year>"), each with its fix; check current versions.

## No database, or no sign-in
Which steps and config values to leave out.

## Config values
| key | value |
|---|---|
| stack.package_manager | |
| hosting.provider | |
| production.read_method | |

## Commands
Values for `commands.*` in `loopkit.config.json`. Empty means "none".
Commands that touch the production database load its env file explicitly.

| key | value |
|---|---|
| install | |
| dev | |
| test | |
| test_changed | |
| typecheck | |
| lint | |
| build | |
| deploy | |
| migrate_status | |
| migrate_deploy | |

## Outside services
Per service: account or sign-in, key and where it goes, rough monthly cost
(approximate). Include any AI or other paid API.

## Database and migrations
How to make a change locally, and how to apply it to production safely.

## Auth

## Payments

## Background jobs

## File storage

## Hosting and deploy

### Sign-in check
### First deploy
Create or link the project, production database, env values (piped, never
printed), migrations, deploy.
### Deploy status
How to wait for one deployment, with a time limit.
### Logs
### Rollback

## Environments and secrets

## Reading production safely

## After launch: the smallest set-up
Where errors are read, how product events are recorded, where users write.
How long logs are kept on each plan, so a success measure can be read for its
whole window. Which log commands were run once or checked against the tool's help.
**Checks mark themselves:** the header `x-loopkit-check: 1`, the query or cookie
`loopkit_check=1`; a marked request writes no product event, and nothing else may
depend on the marker.

## CI
A workflow file, ready to commit, that on every push and pull request runs
install, typecheck, lint, the tests against a real database service (leave the
service out with no database) and the build. It holds test values only, never a
real secret, and uses the commands above.

## Closed address
How a deployed address is made that strangers cannot use: host protection, or
no-index plus a server-side gate that refuses sign-up and payment. Which plan it
needs, how the checker gets past it (a gate lets an allow-listed account through), how to prove it is closed, and how
`launch` opens it.

## Selling gate
The env name of the one server-side switch that refuses orders with a visible
message until payments are verified, its default (closed), and the env name of
the allow-list of accounts that pass it (config, never hard-coded).

## Stand-ins
Which outside services need a local fake, where the fake sits (same client
interface as the real one), its failure cases, and what selects it.

## Secret script
One hidden-input script that checks the format, sets every place (local env
file, host) and prints "done", never the value. Dry-run it with made-up values.

## Component library

## Test tools

## Typical monthly cost at small scale
Approximate. Check the providers' current pricing pages.

## Known traps
