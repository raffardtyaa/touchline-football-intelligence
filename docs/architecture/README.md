# Architecture and data boundaries

One Python application, local analytical artifacts, one relational store for editable state and one Next.js client. The default network path is browser → same-origin /v1 proxy → FastAPI → immutable archives or SQLAlchemy. The application never connects to TAQTIQ. Backend adapters connect to API-Football for current data and The Odds API for complementary prices.

| Component | Role | Invariant |
|---|---|---|
| research/evidence and data/raw | Dated public screenshots, request metadata and minimal fixture projection | No raw request headers, account data or downstream training use |
| lab/behavior | Guest state, conditional rates, aligned comparisons | Illustration remains separately identified. No guessed team-to-rate function |
| lab/score.py | PMFs, joint grids, exact event masks | Common mathematics, separate model objectives |
| lab/football | Input checks, lagged features, fitting, forecasts, outcomes and reporting | Fixture carries no result. Versioned JSONL snapshots are frozen before scoring. |
| lab/markets | Separate provider operations, event bindings, comparisons and evaluation | Fresh discovery and unique identities gate secondary prices. Odds never enter production training. |
| lab/current | Provider parsing, quota and lease control, scheduler, current views and prediction checks | No credentials in the frontend. Provider records and historical files have distinct identities. |
| lab/api | FastAPI, Pydantic and SQLAlchemy | Actuals join on read. Shortlist edits do not alter history. |
| migrations and compose.yaml | PostgreSQL 16, Alembic | Local loopback database with separate state. SQLite is an explicit convenience for a one-user preview. |
| web | Next App Router, React, TypeScript, Tailwind, local font, shared controls | No branded assets or proprietary application source. Outcome reveal is optional. |

Files are the canonical store for historical predictions so the same archive can be audited without running a database. The service rejects altered results and forecast shards on startup or first load. Trust is anchored in version control, not an external signature. The illustration, raw observations, code and reports should be kept together. PostgreSQL stores notes, provider observations, coverage, sync state and immutable current snapshots. No application authentication is supplied. The Cloud preview is private to the owner. Do not offer this configuration as a public multi-user service.

### Environment choices

Python and npm versions are pinned with uv.lock and web/package-lock.json. Consulted official [Next installation](https://nextjs.org/docs/app/getting-started/installation), [Tailwind setup](https://tailwindcss.com/docs/installation/framework-guides/nextjs), [SQLAlchemy](https://docs.sqlalchemy.org/en/20/intro.html), [Alembic](https://alembic.sqlalchemy.org/en/latest/tutorial.html), [Playwright](https://playwright.dev/python/docs/intro), [scikit-learn](https://scikit-learn.org/stable/install.html), [SciPy](https://scipy.org/install/) and published package metadata for compatibility. Next requires Node ≥20.9 and TypeScript ≥5.1. Existing Python 3.12, Node 24 and the TypeScript 5 lock satisfy the checked constraints. Statsmodels and Pandas were unnecessary for these array and record operations. Compose runs the database. App services run directly in the locked workspace for simple testing. Chromium uses the installed executable. No upgrade of global tools is needed.

## Current data path

The FastAPI lifespan creates a quota-controlled worker when enabled with a configured key. Manual sync shares the same lease and normalization code. Only Python adapters make authenticated provider requests to their fixed hosts. Database reservations commit before transport. Successful scopes replace observations by provider identity in a transaction. Date and live feeds reconcile the same fixture without touching historical state. Read endpoints compute freshness, eligibility and outcome evaluation from stored evidence. The Next.js process receives no provider credentials from lab.serve. Cookie-free local research endpoints remain independent.

See the [database reference](database.md), [API contract](../api/README.md), [sync policy](../../research/data_synchronization.md) and [current model checks](../../research/prediction_data_requirements.md).

## Multi-provider identity boundary

API-Football remains authoritative for current fixtures, kickoff revisions, scores, team IDs and season membership. The secondary service contributes only price evidence. Its event ID is an opaque provider-local string. The adapter checks an active sport from a successful authenticated list, exact country and competition mapping, season boundaries, ordered team identities, exact UTC kickoff and a single candidate in each direction. Team names use Unicode NFC, case folding and whitespace normalization. A known, reviewed alias can map to one provider team ID. Ambiguity or a schedule conflict stops the join. There is no approximate or cross-league fallback.

Primary extensions reuse the primary request budget. The secondary adapter has separate settings, credential, budget, discovery state and job namespace. The two sources use a shared normalized price representation. Every new reading retains its provider, event, immutable fixture identity, receipt time, snapshot time and all accepted book and line combinations. The comparison layer reads frozen predictions. The evaluator operates offline and never updates a serving model. See [market methods](../../research/market_comparison.md).
