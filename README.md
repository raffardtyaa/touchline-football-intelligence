# Touchline · TAQTIQ reconstruction project

A public-evidence investigation and an independent football forecasting lab. **Start with the [research report](research/reverse_engineering_report.md)** or the [dashboard guide](docs/user_guide/README.md).

| Question | Measured result | Boundary |
|---|---|---|
| Can the public illustration be reproduced? | At the two printed xG values, independent Poisson matches 21/21 displayed probability fields within 0.05 percentage points. | One illustration, correlated fields, zero verified live pairs. The rate estimator and production algorithm are unknown. |
| Does the independent predictor beat a simple baseline? | On 1,371 held-out matches, validation-selected regression had 1X2 log loss 0.9848 versus 1.0774 for league venue averages. | Two leagues, two test seasons, retrospective data. Model choice used a separate validation season. |

## Match explorer and current data

Touchline opens on **Upcoming** with separate **Live**, **Finished** and **History** views. The shipped dashboard contains verified OpenFootball history. Current API-Football access remains unverified because no key was configured. A blocked feed means unknown match counts. No synthetic fixture is displayed.

1. Build the application below. For current coverage obtain a direct key at the [API-Football dashboard](https://dashboard.api-football.com/). Confirm that your plan covers the needed seasons. The free tier limits season access. No purchase has been made.
2. Set FOOTBALL_DATA_PROVIDER=api-football and inject API_FOOTBALL_KEY privately into the backend runtime using a secret manager. The included .env.example is a list of names and safe defaults. The launcher reads exported variables. Keep secrets out of web builds, URLs, source files, shell history and messages.
3. Start or restart the service. Use **Competition coverage → Refresh catalog** and inspect Indonesia with current and all seasons. Check **Refresh** in each view. The default active worker uses a conservative 95 requests per UTC day and polls scores every 30 minutes. Scores expire after two minutes, so many reads show last-known information. Set FOOTBALL_AUTO_SYNC=false for manual-only checks. A running preview is required for automatic updates.

See [provider comparison](research/data_provider_evaluation.md), [competition evidence](research/league_coverage.md), [sync and quota guide](research/data_synchronization.md), [prediction requirements](research/prediction_data_requirements.md) and [database](docs/architecture/database.md).

## Optional bookmaker and team data

API-Football supplies canonical current fixtures and optional team reports. [The Odds API](https://the-odds-api.com/) supplies independent bookmaker prices. Configure THE_ODDS_API_KEY only in the backend environment. No keys ship with this release. The two providers can fail independently. OpenFootball history remains available without either key.

1. Use **Competition coverage → Verify sports**. The authenticated list and verified fixture identity gate secondary requests. Indonesian prices from this provider remain disabled. Public directory labels alone cannot enable an event.
2. In a current fixture open **Markets & team data**. Fetch the desired reports or bookmaker sources individually. Price requests are manual. A single secondary market bundle reserves 3 credits. Archives are disabled by default and require existing entitlement. No purchases are automatic.
3. To test forecasts prospectively, collect prices before saving a model snapshot, then capture the final score. See **Backtest → Do bookmaker prices improve the model?** or run `.venv/bin/python -m lab.markets.validation`. The shipped database contains no eligible pairs. The [market protocol](research/market_comparison.md) explains timing, margin removal, expected value and the evidence needed for a conclusion.

Read the [provider setup and request limits](research/data_synchronization.md) before using an authorized key. The optional `.venv/bin/python -m scripts.check_providers` command uses the two discovery endpoints only. Without configured keys it skips those calls.

## Run locally

Use Python 3.12, uv, Node 24, npm 11 and Chromium for browser checks. The data and computed reports are included. The historical and research features require no credentials. The optional current feed needs a backend key. All commands start at the root of this folder. Tested on Linux.

```sh
uv sync --frozen
npm --prefix web ci --no-audit --no-fund
npm --prefix web run build
.venv/bin/python -m lab.serve
```

Open http://127.0.0.1:3000. The launcher runs a loopback API on port 8765 and the production web client. The default SQLite preview automatically applies all pending migrations. Open http://127.0.0.1:8765/docs for the API. The service is for one user. Keep it private. The interface's optional Project files action needs a release archive. In a Git checkout, create it with `.venv/bin/python -m scripts.package`. The downloaded ZIP already contains that project's source, tests and evidence. The button is unavailable inside a fresh extracted copy until an archive is prepared.

### PostgreSQL

For a persistent deployment use Compose and a local secret manager or an untracked environment file. Set POSTGRES_PASSWORD to a random URL-safe value in the environment, then run the following before launching. Never commit credentials.

```sh
docker compose up -d --wait db
export DATABASE_URL="postgresql+psycopg://touchline:${POSTGRES_PASSWORD}@127.0.0.1:55432/touchline"
.venv/bin/alembic upgrade head
.venv/bin/alembic check
.venv/bin/python -m lab.serve
```

### Verify the release

```sh
.venv/bin/pytest -q
npm --prefix web test
.venv/bin/python -m lab.football.backtest
.venv/bin/python -m lab.football.report
```

Run `.venv/bin/python scripts/browser_check.py --port 3000` against a running test instance with an empty, disposable shortlist. This browser test writes a bookmark, edits it, reloads and removes it. On a clean, keyless test instance also run `.venv/bin/python scripts/current_browser.py --port 3000` for the blocked state and isolated mocked browser scenarios. Run `.venv/bin/python -m scripts.market_browser --port 3000` to check both adapters through a temporary mocked backend. Automated provider tests use isolated mock transports. Run `.venv/bin/python -m scripts.check_postgres` only on a fresh migrated PostgreSQL test database. That check rolls back.

The backtest refuses to replace differing versioned artifacts. For a new experiment, use a new version in lab/football/data.py. Different math libraries or hardware may produce minute floating-point changes. The pinned environment and archived inputs are the reference. The demonstration replay is verified by tests/test_research.py. Recompute its derived reports with `.venv/bin/python -m lab.behavior.replay` in a working copy. No research command needs to request the target website.

See the [model card](docs/model_cards/independent_predictor.md), [architecture](docs/architecture/README.md), [API](docs/api/README.md), [public evidence](research/README.md) and [session log](research/PROGRESS.md).

### Windows PowerShell

From the project root with uv, Git and Node.js 24 on PATH, run the following. UTF-8 mode also applies to the backend processes launched by Python.

```powershell
$env:PYTHONUTF8 = "1"
uv python install 3.12
uv sync --frozen --python 3.12
npm.cmd --prefix web ci --no-audit --no-fund
npm.cmd --prefix web run build
.\.venv\Scripts\python.exe -m lab.serve
```

Open http://127.0.0.1:3000 in your browser. Keep PowerShell open while Touchline runs. Press Ctrl+C to stop. The local SQLite database is created on first launch. The Git checkout preserves the original byte sequences for the historical files. Avoid bulk line-ending conversions in the data directory. For the optional Project files button, run `.\.venv\Scripts\python.exe -m scripts.package` from a Git checkout before starting the service.
