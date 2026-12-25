# next-postgres-vercel

Next.js (App Router, TypeScript), Postgres through Prisma 7, hosted on Vercel.

**Tool versions move.** Before scaffolding, read the official quick start of
Next.js, Prisma and the Vercel CLI and use their current commands. This profile
gives the shape, the official page wins, and the commands that worked are saved
in `loopkit.config.json`.

## When it fits
- A web product with pages and a server in one codebase.
- Public pages that search engines should find, plus a signed-in app.
- One person or a small team that wants no servers to manage.

## When it does not
- Long or CPU-heavy work in the request path (video, large batch jobs):
  serverless functions have time limits.
- Persistent connections such as a game server.
- The back end should be in Python, Go or another language.

## Scaffold command
Node 20.19+, 22.12+ or 24+.

`npx create-next-app@latest <dir> --ts --tailwind --eslint --app --src-dir --use-npm --disable-git --no-agents-md --no-agent-feedback --skip-install --yes`

Then, inside the project (steps 2-4 are for a product with a database):
1. `npm install`. If it fails on a version conflict, see "Known conflicts" below.
2. `npm install @prisma/client@7`
3. `npm install --save-dev @prisma/prisma7@7 dotenv-cli`
4. `npx prisma7 init`, then set the client up as the Prisma 7 quick start says
   (it connects through a driver adapter for Postgres), and add the script
   `"postinstall": "prisma7 generate"` (the host caches dependencies, so the
   client must be generated on every build).
5. Every product: `npm install --save-dev vitest`, and the scripts
   `"typecheck": "next typegen && tsc --noEmit"` (route types are generated, so
   plain `tsc` fails on a fresh clone), `"test": "vitest run --passWithNoTests"`
   and `"test:changed": "vitest run --changed main --passWithNoTests"`.
6. Component library: `npx shadcn@latest init -y -d` (seen December 2026: it
   also writes `components.json`, `src/lib/utils.ts` and adds a `cn` package)
7. `.gitignore` of this scaffold ignores `.env*`: add `!.env.example` below it.
8. `vercel.json` at the root: `{"framework": "nextjs"}`. A host project made by
   name has the preset "Other", and then a deploy says ready while every page
   answers "not found".
9. `.vercelignore` with the lines `.loopkit` and `.claude`, so task notes and
   agent settings are not uploaded.
10. Next writes blocks into `AGENTS.md` (again on each `dev` run). Compare
    `AGENTS.md` and `CLAUDE.md` with what the kit wrote after scaffolding and
    after the first `dev` run: keep the kit's text, and keep anything useful the
    tool added under its own heading. In `next.config.ts`,
    `experimental.agentUpgrade: false` removes the block that tells agents to
    follow upgrade reminders; `agentRules: false` stops the docs block too.

Prisma 7 is pinned on purpose: the unpinned `prisma` package is now Prisma 8,
whose commands and client differ. Moving to 8 is a decision of its own; read the
official upgrade page first.

### Known conflicts
Dated examples, not fixed truths: check the current versions first.
- Seen December 2026: `eslint` `^10` against plugins of `eslint-config-next` that
  accept up to 9 (`ERESOLVE`). Set `eslint` to `^9` in `package.json`, install.
- Seen December 2026: `@types/node` `^20` against a newer `vitest`. Set
  `@types/node` to your Node major (for example `^22`).
- Seen December 2026: after `shadcn init` the theme read `--font-sans` while the
  layout defined `--font-geist-sans`, so text silently fell back. Match the names.
- Seen December 2026: Cache Components is on by default for new App Router
  projects and changes how pages render. Follow its docs, or add
  `--no-cache-components` to the scaffold command.

## No database, or no sign-in
Use the same profile and leave the part out: skip steps 2-4, keep
`commands.migrate_status`, `commands.migrate_deploy` and `production.read_method`
empty, set no `DATABASE_URL`, and skip the database steps of the first deploy.
No sign-in: no auth library, no app secret, no sign-up event.

## Config values

| key | value |
|---|---|
| stack.package_manager | `npm` |
| hosting.provider | `vercel` |
| production.read_method | `read-only database URL in .env.readonly.local, SELECT only, run through npx dotenv -e .env.readonly.local -- <command>` |

## Commands

| key | value |
|---|---|
| install | `npm install` |
| dev | `npm run dev` |
| test | `npm run test` |
| test_changed | `npm run test:changed` |
| typecheck | `npm run typecheck` |
| lint | `npm run lint` |
| build | `npm run build` |
| deploy | `npx vercel deploy --prod --yes` |
| migrate_status | `npx dotenv -e .env.production.local -- npx prisma7 migrate status` |
| migrate_deploy | `npx dotenv -e .env.production.local -- npx prisma7 migrate deploy` |

`test_changed` compares with `main`, so it runs nothing once the work is committed
on main. Run `test` then.

Empty `deploy` only after the repository is connected to Vercel and one push to
main has been seen to deploy.

## Outside services
- Vercel (hosting): the owner's account and `npx vercel login`. Free and paid
  plans; the free one may not allow commercial use.
- Postgres (any provider, for example Neon or one from the Vercel Marketplace):
  a development and a production database. Keys: `DATABASE_URL` in `.env.local`
  and in `.env.production.local`. Often free to start, then a few to a few tens
  of US dollars a month (approximate).
- Sign-in provider, Stripe, email, file storage, AI APIs: only if the product
  needs them. Name each one's key and price basis from its current page.

## Database and migrations
- Development database: local Postgres (a container works) or a provider's dev
  branch. Change the schema, then
  `npx dotenv -e .env.local -- npx prisma7 migrate dev --name <change>`, then
  `npx prisma7 generate`, and commit the migration files.
- Production: only `migrate deploy`. Never `migrate dev`, `migrate reset` or
  `db push` against production: they are development tools and can lose data.
- Order: status (pending migrations make it exit non-zero, which is expected;
  stop on diverged or failed), deploy, status again. Do this before the code
  that needs the change goes live.
- `dotenv` does not overwrite a variable already set in the shell: check that
  `DATABASE_URL` is not exported there.
- Additive changes (new table, nullable column, index) are safe to apply first.
  Drops, renames, type changes and data rewrites need the owner's yes and a
  backup.

## Auth
Auth.js (NextAuth) or a hosted auth service. Pick one and keep the session check
in one helper used by every protected route. Follow its current docs.

## Payments
Stripe Checkout with a webhook. Verify the webhook signature, and make the
handler safe to run twice for the same event.

## Background jobs
Vercel Cron for scheduled work; a hosted queue or job service for retries. Each
job route checks a secret. Check the plan's cron limits.

## File storage
Vercel Blob or an S3-compatible object store. Upload large files straight from
the browser with a signed URL, not through a function.

## Hosting and deploy
The command line deploy is the default. Connecting the Git repository (previews
per branch, main is production) is an extra the owner can switch on later.

### Sign-in check
`npx vercel whoami` (exit 1 when signed out). The owner runs `npx vercel login`.
Then check which CLI answers: `npx vercel logs --help` must list a `requests`
data source (64 or later). An older `vercel` installed globally can be the one
that runs; then write `npx vercel@latest` wherever this profile has `npx vercel`,
in the commands saved to the config too.

### First deploy
Steps 2-4 only for what the product has.
1. Check that `vercel.json` with `"framework": "nextjs"` is committed. Then
   `npx vercel project create <name>` and
   `npx vercel link --yes --project <name>`. With more than one team add
   `--scope <team>`. Seen December 2026: `link` wrote a token into `.env.local`;
   keep that file git-ignored.
2. Env values, piped so nothing is printed (CLI 64.6+):
   `sed -n 's/^DATABASE_URL=//p' .env.production.local | tr -d '"\n' | npx vercel env add DATABASE_URL --environment production`
   A random app secret:
   `openssl rand -base64 32 | tr -d '\n' | npx vercel env add AUTH_SECRET --environment production`
3. Names only: `npx vercel env list --environment production`. Never add
   `--json`: it includes values.
4. Migrations (above).
5. `npx vercel deploy --prod --yes`.
6. The address to save is the project's production domain (see
   `npx vercel inspect <deployment url>` or the dashboard), not the one-off
   deployment address, which may ask visitors to sign in.

A preview without an account exists (`npx vercel deploy --temporary`, public,
expires unless claimed, still needs a database): only with the owner's yes.

### Deploy status
The deploy command prints the deployment address. To wait for it:
`npx vercel inspect <url> --wait --timeout 10m` (exit 1 when the time runs out,
which is not "ready"; read the status it prints). For Git deploys, ask GitHub for
the deployment of the commit SHA.

Ready means built, not working. A deploy counts only when the production address
answers for the home page and one real flow, for example
`curl -s -o /dev/null -w '%{http_code}' -H 'x-loopkit-check: 1' <production url>`
and the request behind that flow. Ready with "not found" on the home page: check
the framework preset. To tell later which commit a deployment is, add
`--meta gitSha=<commit>` when deploying; the release record holds it too.

### Logs
The options below were checked against the help of CLI 69.10 (December 2026).
Run a command once before saving it to the config. An old CLI reads `requests`
as a deployment name and fails with "The --follow flag does not support
filtering": see "Sign-in check".

| What | Command |
|---|---|
| errors (`data.errors`) | `npx vercel logs --environment production --query 'level:error' --since 1h` |
| every line, to prove the reading works | `npx vercel logs --environment production --since 1h` |
| product event lines | `npx vercel logs --environment production --query 'loopkit_event' --since 1h --limit 10000` |
| failed requests, static pages included | `npx vercel logs requests --environment production --query 'httpStatus >= 500' --since 1h` |
| rejected requests | `npx vercel logs requests --environment production --query 'httpStatus >= 400 AND httpStatus < 500' --since 1h` |
| build log | `npx vercel inspect <url> --logs` |

How far back: runtime logs are kept **1 hour on the free (Hobby) plan**, 1 day on
Pro, 3 days on Enterprise, 30 days with Observability Plus (vercel.com/docs/logs/runtime,
December 2026; check it again). Older lines cannot be read, by any command. How
long request records are kept was not confirmed: check the same page. One call
returns 100 records unless `--limit` says more (up to 10000).

### Rollback
`npx vercel rollback` returns to the previous production deployment;
`npx vercel promote <url>` undoes it. The free plan can only go back one
deployment.

## Environments and secrets
- Local values in `.env.local`, production values for migrations in
  `.env.production.local`, both git-ignored; commit `.env.example` with names.
- The host holds the production values.
- `.env.local` points at a development database, never production.
- Variables prefixed `NEXT_PUBLIC_` reach the browser: no secrets there.

## Reading production safely
A read-only database role, its URL as `DATABASE_URL` in `.env.readonly.local`,
SELECT queries only. Creating the role is the owner's step.

## After launch: the smallest set-up
- **Errors:** the server logs errors with the route name (`console.error`); read
  them with the errors command above. That command is `data.errors`.
- **Events:** a small table (name, user id or empty, source, time) written by the
  server on sign-up and first real use. `data.analytics` = "events table in the
  production database". The host's analytics can be added later.
- **No database:** write one log line per first real use, `loopkit_event <name>`
  (no personal data). `data.analytics` = "log lines in the host's runtime logs".
  It shows counts only, for as long as the plan keeps logs: no visitors, sources
  or returning users. On the free plan that is 1 hour, so a success measure over
  days cannot be read this way: the smallest addition is the events table, on a
  free database plan (the owner's account), or a measure read within the hour.
- **Checks mark themselves**, so the kit's own testing is not counted as use. A
  request is a check when it has the header `x-loopkit-check: 1`, the query
  `loopkit_check=1` or the cookie `loopkit_check=1`. The app keeps the query as
  that cookie, so the page's later calls carry it, and writes no product event
  for a check. Nothing else differs: anyone can send the marker, so no sign-in,
  limit or price may depend on it. Browser: `<url>/?loopkit_check=1`.
- **Users write to:** the address or form the owner names, linked in the footer.
  That is `data.support_inbox`. Plain ASCII; an example address is no contact.

## Look at it locally
Start `dev` in the background (your tool's background option, or `&` and keep the
process id), wait up to 60 seconds until the address answers, look at 375 and
1440 px wide, then stop it and its child processes and check that the address no
longer answers.

## CI
`.github/workflows/ci.yml`, for GitHub. Another code host: check the provider's
docs. With no database, drop `services`, `DATABASE_URL` and the migrate step.

```yaml
name: ci
on: [push, pull_request]
jobs:
  check:
    runs-on: ubuntu-latest
    env:
      DATABASE_URL: postgresql://postgres:postgres@localhost:5432/postgres
    services:
      postgres:
        image: postgres
        env:
          POSTGRES_PASSWORD: postgres
        ports:
          - 5432:5432
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
    steps:
      - uses: actions/checkout@v6
      - uses: actions/setup-node@v7
        with:
          node-version: 22
          cache: npm
      - run: npm ci
      - run: npx prisma7 migrate deploy
      - run: npm run typecheck
      - run: npm run lint
      - run: npm run test
      - run: npm run build
```

A build that needs other env values gets made-up ones here, never real ones.
Batch 0 adds at least one test: `--passWithNoTests` keeps CI green with none.

## Closed address
- Host protection (preferred): in the project's Deployment Protection settings,
  turn on Vercel Authentication with the scope **All Deployments**, which covers
  the production domain too and is offered on all plans
  (vercel.com/docs/deployment-protection, December 2026; check it). The default
  "Standard Protection" leaves the production domain public, so it is not enough.
- For the checker and for webhooks: "Protection Bypass for Automation" gives a
  secret, sent as the header `x-vercel-protection-bypass` (add
  `x-vercel-set-bypass-cookie: true` in a browser) or as the query parameter of
  the same name for a webhook. It is a secret: keep it in a git-ignored file.
- `hosting.preview_url` is the production domain while it is protected.
- Prove it: without the header, the home page is refused.
- Protection not available: send `X-Robots-Tag: noindex` on every response and
  have the server refuse sign-up and payment until `SITE_PUBLIC` is `true`,
  except for an account on `GATE_ALLOW_LIST` ("Selling gate").
- `launch` opens it by switching the scope back to Standard Protection (and, if
  the gate was used, setting `SITE_PUBLIC=true` and redeploying).

## Selling gate
`SELLING_OPEN`. The server creates an order or checkout only when it is exactly
`true`; anything else, unset included, answers with a visible "not selling yet"
message. The one exception: a signed-in account whose verified address is in
`GATE_ALLOW_LIST` (comma-separated, the owner's and the test account's; set in
the environment, never in the code; unset means nobody). Never a `NEXT_PUBLIC_`
variable, and checked in the route, not only in the page. On a closed address
the payment keys are test-mode ones.

## Stand-ins
Needed for payments, email, file storage, AI and other paid APIs, and any
service whose account is not there yet. The sign-in provider too, for tests.
- `src/lib/services/<name>/`: `index.ts` (the interface and the choice),
  `real.ts`, `fake.ts`. The app imports only `index.ts`.
- The fake covers success, refusal, timeout, rate limit, credit ended, and for
  webhooks: twice, out of order, a bad signature.
- `real.ts` when its key is set. The fake only when `USE_FAKES=true`, set locally
  and in CI, never on a deployed address. Neither: the feature is closed with a
  message until the real account exists.

## Secret script
`scripts/set-secret.sh`, run by the owner in their own terminal as
`bash scripts/set-secret.sh NAME PREFIX` (PREFIX: how the provider's keys start,
from its current page; empty when unknown).

```bash
#!/usr/bin/env bash
set -euo pipefail
name="$1"; prefix="${2:-}"
read -rsp "Value for $name (hidden): " v; echo
[[ -n "$v" && "$v" == "$prefix"* && "$v" != *[[:space:]]* ]] || { echo "wrong format"; exit 1; }
[[ "${DRY_RUN:-}" == 1 ]] && { echo "format ok (dry run)"; exit 0; }
f=.env.production.local
touch "$f"; grep -v "^$name=" "$f" > "$f.tmp" || true
printf '%s=%s\n' "$name" "$v" >> "$f.tmp"; mv "$f.tmp" "$f"
printf '%s=%s\n' "$name" "$v" | npx vercel env set --file - --environment production --force >/dev/null
echo done
```

Link the host project first, or the host line fails. A key also used locally
goes into the local dev env file too. `env set` needs CLI 69 or later. A new value takes effect at the next deploy.
Dry-run first: `DRY_RUN=1` with a made-up value in the provider's key format.

## Component library
shadcn/ui on Tailwind CSS. Theme tokens are CSS variables in the global stylesheet.

## Test tools
Vitest for logic; Playwright for the few flows that must never break.

## Typical monthly cost at small scale
Approximate: from nothing to a few tens of US dollars, plus a domain. Free tiers
have usage limits and may not allow commercial use. Check the providers' current
pricing pages.

## Known traps
- A local env file pointing at production turns a test or a seed into an incident.
- `next build` does not lint: run `typecheck` and `lint` yourself before a push.
- Server code imported into a client component can end up in the browser bundle.
- Many serverless instances can use up database connections: use a pooled URL.
- The scaffold command needs `<dir>` to be new or empty.
- A function refuses a request body over 4.5 MB (error 413) before your code
  runs: limit the size in the browser too, and send large files straight to
  storage.
