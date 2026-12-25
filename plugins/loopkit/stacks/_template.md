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

## Component library

## Test tools

## Typical monthly cost at small scale
Approximate. Check the providers' current pricing pages.

## Known traps
