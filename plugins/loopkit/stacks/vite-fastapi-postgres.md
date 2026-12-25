# vite-fastapi-postgres

React with Vite in `frontend/`, Python FastAPI in `backend/`, Postgres with
SQLAlchemy and Alembic, shipped as one container on Fly.io.

**Tool versions move.** Before scaffolding, read the official quick start of
Vite, uv, FastAPI, Alembic and flyctl and use their current commands. This
profile gives the shape, the official page wins, and the commands that worked are
saved in `loopkit.config.json`.

## When it fits
- The server work is Python: data processing, machine learning libraries.
- A signed-in app or internal tool where search engines matter little.
- Long requests, websockets or worker processes are needed.
- The owner wants to be able to move between hosts.

## When it does not
- Public pages must rank in search: this front end renders in the browser.
- One language across the codebase is preferred.
- Nobody wants to look after a container and a second toolchain.

## Scaffold command
Node 20.19+ or 22.12+, and uv. In `<dir>`:
1. `npm create vite@latest frontend -- --template react-ts --no-interactive`
2. `uv init --no-package backend`
3. in `backend/`: `uv add "fastapi[standard]" sqlalchemy alembic "psycopg[binary]"`,
   `uv add --dev pytest pytest-testmon ruff mypy`, `uv run alembic init migrations`.
   In `migrations/env.py` read the database URL from the environment and set
   `target_metadata` to the models' metadata, or autogenerate finds nothing. In
   `pyproject.toml` set `pythonpath = ["."]` under `[tool.pytest.ini_options]`.
4. in `frontend/`: `npm install`, `npm install --save-dev vitest`, add the
   scripts `"test": "vitest run --passWithNoTests"`,
   `"test:changed": "vitest run --changed main --passWithNoTests"` and
   `"typecheck": "tsc -b"`, then the component library:
   set up Tailwind and the path alias as shadcn's Vite page says, and run
   `npx shadcn@latest init -t vite -y`.
5. `backend/app/main.py` with a `/health` route, one first test (pytest fails
   when it finds none), and a root `Dockerfile` that builds the front end and
   serves it with the API.
6. `.gitignore`: `.env*` and `!.env.example`.

Then, before any feature work, run `install`, `typecheck`, `lint`, `test` and
`build` on the untouched skeleton and fix what fails. Compare `AGENTS.md` and
`CLAUDE.md` with what the kit wrote after scaffolding and after the first `dev`
run: keep the kit's rules, and anything useful a tool added under its own heading.

## No database, or no sign-in
Leave the part out: no SQLAlchemy or Alembic, empty `commands.migrate_status`,
`commands.migrate_deploy` and `production.read_method`, no `DATABASE_URL`, no
database steps at the first deploy. With no database, record one log line per
first real use; it gives counts only, for as long as the host keeps logs.

## Config values

| key | value |
|---|---|
| stack.package_manager | `npm in frontend/, uv in backend/` |
| hosting.provider | `fly` |
| production.read_method | `read-only database URL in backend/.env.readonly.local, SELECT only, run through uv run --env-file .env.readonly.local` |

## Commands

| key | value |
|---|---|
| install | `(cd backend && uv sync) && (cd frontend && npm install)` |
| dev | `(cd backend && uv run --env-file .env fastapi dev app/main.py) & (cd frontend && npm run dev); wait` |
| test | `(cd backend && uv run pytest) && (cd frontend && npm run test)` |
| test_changed | `(cd backend && uv run pytest --testmon) && (cd frontend && npm run test:changed)` |
| typecheck | `(cd backend && uv run mypy app) && (cd frontend && npm run typecheck)` |
| lint | `(cd backend && uv run ruff check .) && (cd frontend && npm run lint)` |
| build | `(cd frontend && npm run build)` |
| deploy | `fly deploy` |
| migrate_status | `(cd backend && uv run --env-file .env.production.local alembic current && uv run --env-file .env.production.local alembic heads)` |
| migrate_deploy | `(cd backend && uv run --env-file .env.production.local alembic upgrade head)` |

`dev` never returns: run it in the background with a time limit on the wait.
`migrate_status` exits 0 either way: read it, a `current` that differs from
`heads` means migrations are pending.

## Outside services
- Fly.io (hosting): the owner's account and `fly auth login`. Paid by use; check
  the current pricing page.
- Managed Postgres reachable from your machine (any provider): a development and
  a production database. Keys: `DATABASE_URL` in `backend/.env` and in
  `backend/.env.production.local`.
- Sign-in provider, Stripe, email, file storage, AI APIs: only if needed.

## Database and migrations
- Local Postgres (a container is simplest). Create a change with
  `uv run --env-file .env alembic revision --autogenerate -m "<change>"`, then
  read the file: autogenerate can turn a rename into a drop and an add.
- Production: status, preview with
  `uv run --env-file .env.production.local alembic upgrade <current>:head --sql`,
  then `upgrade head`, then status again and a read-only query. Apply before the
  code that needs it goes live.
- Additive changes are safe to apply first. Drops, renames, type changes and data
  rewrites need the owner's yes and a backup.

## Auth
A hosted auth service, or an established library with server-side sessions in
HTTP-only cookies. Do not write password handling from scratch.

## Payments
Stripe Checkout with a webhook. Verify the signature and make the handler safe
to run twice.

## Background jobs
A worker process with a queue (Redis and a task library), or a Postgres-backed
queue at small scale. FastAPI's in-request background tasks are lost on restart.

## File storage
S3-compatible object storage with signed upload URLs. A container's disk is not
permanent.

## Hosting and deploy
One image serves the API and the built front end. A deploy is live when the new
container answers `/health`, not when the build ends. Set the health check in
`fly.toml` as the provider's current page shows, and make its internal port match
the one the container listens on. Commit `fly.toml`.

### Sign-in check
`fly auth whoami`. The owner installs flyctl and runs `fly auth login`.

### First deploy
1. With the root `Dockerfile` in place:
   `fly launch --no-deploy --name <name> --region <code> --db=false --ha=false --yes`
   (creates the app and `fly.toml`; regions: `fly platform regions`).
2. Env values from the file, one `NAME=value` per line without quotes:
   `fly secrets import --stage < backend/.env.production.local`
   Names (never values): `fly secrets list`.
3. Migrations (above), then `fly deploy`, with a time limit.
4. Save the address `fly launch` printed (usually `https://<name>.fly.dev`).

### Deploy status
`fly deploy` follows the rollout until it succeeds or fails. Afterwards
`fly releases` lists releases and their status; open `/health` as well.

### Logs
`fly logs --no-tail` (recent lines only; without `--no-tail` it never returns).

### Rollback
`fly releases --image`, then `fly deploy --image <previous image reference>`.

## Environments and secrets
- Local values in `backend/.env`, production values for migrations in
  `backend/.env.production.local`, both git-ignored; commit `.env.example`.
- The host holds the production values.
- The local `.env` never points at production.
- Anything prefixed `VITE_` is public: no secrets there.

## Reading production safely
A read-only database role, its URL as `DATABASE_URL` in
`backend/.env.readonly.local`, SELECT only. Creating the role is the owner's step.

## After launch: the smallest set-up
- **Errors:** log exceptions to standard output with the route name; read them
  with `fly logs --no-tail`. That command is `data.errors`. It shows only recent
  lines, so check soon after a problem or add an error tool later.
- **Events:** a small table (name, user id or empty, source, time) written by the
  API on sign-up and first real use. `data.analytics` = "events table in the
  production database".
- **No database:** a log line `loopkit_event <name>` per first real use. The
  logs command shows only recent lines, so a measure over days cannot be read
  from them: add the events table.
- **Checks mark themselves**, so the kit's own testing is not counted as use: a
  request with the header `x-loopkit-check: 1`, the query `loopkit_check=1` or
  the cookie `loopkit_check=1` writes no product event; the front end keeps the
  query as that cookie. Anyone can send it, so nothing else may depend on it.
- **Users write to:** the address or form the owner names. That is
  `data.support_inbox`. Plain ASCII; an example address is no contact.

## CI
`.github/workflows/ci.yml`, for GitHub. Another code host: check the provider's
docs. Commit `backend/uv.lock` and `frontend/package-lock.json`. With no
database, drop `services`, `DATABASE_URL` and the migrate step.

```yaml
name: ci
on: [push, pull_request]
jobs:
  check:
    runs-on: ubuntu-latest
    env:
      DATABASE_URL: postgresql+psycopg://postgres:postgres@localhost:5432/postgres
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
      - uses: astral-sh/setup-uv@1db35dd8eee11c5894872e0b383ae6c406cf738d # v10.4.0
      - uses: actions/setup-node@v7
        with:
          node-version: 22
      - run: uv sync --locked
        working-directory: backend
      - run: uv run alembic upgrade head
        working-directory: backend
      - run: uv run mypy app
        working-directory: backend
      - run: uv run ruff check .
        working-directory: backend
      - run: uv run pytest
        working-directory: backend
      - run: npm ci
        working-directory: frontend
      - run: npm run typecheck
        working-directory: frontend
      - run: npm run lint
        working-directory: frontend
      - run: npm run test
        working-directory: frontend
      - run: npm run build
        working-directory: frontend
```

## Closed address
No sign-in wall from the host for a public app is assumed here (check the
provider's docs), so the app closes itself:
- The server adds `X-Robots-Tag: noindex, nofollow` to every response and refuses
  sign-up and payment, with a visible message, unless `SITE_PUBLIC` is exactly
  `true` or the account's verified address is on `GATE_ALLOW_LIST` ("Selling
  gate"). The test account is on that list.
- `hosting.preview_url` is the `https://<name>.fly.dev` address.
- Prove it: a sign-up and a checkout request from an account not on the list are
  refused, and the header is there.
- A page that must not be seen at all also needs a shared password in front of
  the whole app (a small middleware reading one secret).
- `launch` opens it with `SITE_PUBLIC=true` (a secret, then `fly deploy`) and
  adds the custom domain (check the provider's certificate docs).

## Selling gate
`SELLING_OPEN`. The API creates an order or checkout only when it is exactly
`true`; anything else, unset included, answers with a visible "not selling yet"
message. The one exception: a signed-in account whose verified address is in
`GATE_ALLOW_LIST` (comma-separated, the owner's and the test account's; set in
the environment, never in the code; unset means nobody). Checked in the API,
never only in the front end. On a closed address the payment keys are test-mode
ones.

## Stand-ins
Needed for payments, email, file storage, AI and other paid APIs, and any
service whose account is not there yet. The sign-in provider too, for tests.
- `backend/app/services/<name>/`: `__init__.py` (the interface and the choice),
  `real.py`, `fake.py`. Routes import only the package.
- The fake covers success, refusal, timeout, rate limit, credit ended, and for
  webhooks: twice, out of order, a bad signature.
- `real.py` when its key is set. The fake only when `USE_FAKES=true`, set locally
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
f=backend/.env.production.local
touch "$f"; grep -v "^$name=" "$f" > "$f.tmp" || true
printf '%s=%s\n' "$name" "$v" >> "$f.tmp"; mv "$f.tmp" "$f"
printf '%s=%s\n' "$name" "$v" | fly secrets import --stage >/dev/null
echo done
```

Create the host app first, or the host line fails. A key also used locally goes
into the local dev env file too. `--stage` keeps the running app as it is until the next `fly deploy`.
Dry-run first: `DRY_RUN=1` with a made-up value in the provider's key format.

## Component library
shadcn/ui on Tailwind CSS in the front end; tokens as CSS variables.

## Test tools
pytest (with testmon for changed tests), Vitest, Playwright for key flows.

## Typical monthly cost at small scale
Approximate: a few to a few tens of US dollars for a container and a managed
database, plus a domain. Check the providers' current pricing pages.

## Known traps
- Cross-origin errors in development: proxy `/api` in the Vite config instead of
  opening CORS to everything.
- Client-side routes return 404 on reload unless the server falls back to
  `index.html`.
- A blocking call inside an `async` route stalls every request.
- testmon's first run runs everything; keep its data file out of git.
- The `dev` command runs two processes; stopping it may leave one running.
- `mypy` complains about untyped libraries: add a targeted setting, do not switch
  the check off.
- The Vite and uv scaffolds may create their own ignore files or repository: keep
  one repository and merge the ignore lines.
