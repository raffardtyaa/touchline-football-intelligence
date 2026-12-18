# Touchline · TAQTIQ reconstruction project

A public-evidence investigation and an independent football forecasting lab. **Start with the [research report](research/reverse_engineering_report.md)** or the [dashboard guide](docs/user_guide/README.md).

| Question | Measured result | Boundary |
|---|---|---|
| Can the public illustration be reproduced? | At the two printed xG values, independent Poisson matches 21/21 displayed probability fields within 0.05 percentage points. | One illustration, correlated fields, zero verified live pairs. The rate estimator and production algorithm are unknown. |
| Does the independent predictor beat a simple baseline? | On 1,371 held-out matches, validation-selected regression had 1X2 log loss 0.9848 versus 1.0774 for league venue averages. | Two leagues, two test seasons, retrospective data. Model choice used a separate validation season. |

## Run locally

Use Python 3.12, uv, Node 24, npm 11 and Chromium for browser checks. The data and computed reports are included. No TAQTIQ access or football API keys needed. All commands start at the root of this folder. Tested on Linux.

```sh
uv sync --frozen
npm --prefix web ci --no-audit --no-fund
npm --prefix web run build
.venv/bin/python -m lab.serve
```

Open http://127.0.0.1:3000. The launcher runs a loopback API on port 8765 and the production web client. The default SQLite preview automatically migrates its local shortlist. Open http://127.0.0.1:8765/docs for the API. The service is for one user. Keep it private. The interface's optional Project files action needs a release archive. In a Git checkout, create it with `.venv/bin/python -m scripts.package`. The downloaded ZIP already contains that project's source, tests and evidence. The button is unavailable inside a fresh extracted copy until an archive is prepared.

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

Run `.venv/bin/python scripts/browser_check.py --port 3000` against a running test instance with an empty, disposable shortlist. This browser test writes a bookmark, edits it, reloads and removes it. Run `.venv/bin/python -m scripts.check_postgres` only on a fresh migrated PostgreSQL test database. That check rolls back.

The backtest refuses to replace differing versioned artifacts. For a new experiment, use a new version in lab/football/data.py. Different math libraries or hardware may produce minute floating-point changes. The pinned environment and archived inputs are the reference. The demonstration replay is verified by tests/test_research.py. Recompute its derived reports with `.venv/bin/python -m lab.behavior.replay` in a working copy. No research command needs to request the target website.

See the [model card](docs/model_cards/independent_predictor.md), [architecture](docs/architecture/README.md), [API](docs/api/README.md), [public evidence](research/README.md) and [session log](research/PROGRESS.md).
