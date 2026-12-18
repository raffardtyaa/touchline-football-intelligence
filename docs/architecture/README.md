# Architecture and data boundaries

One Python application, local analytical artifacts, one relational store for editable state and one Next.js client. The default network path is browser → same-origin /v1 proxy → FastAPI → immutable archives or SQLAlchemy. No connection from the running product to TAQTIQ or a commercial provider.

| Component | Role | Invariant |
|---|---|---|
| research/evidence and data/raw | Dated public screenshots, request metadata and minimal fixture projection | No raw request headers, account data or downstream training use |
| lab/behavior | Guest state, conditional rates, aligned comparisons | Illustration remains separately identified. No guessed team-to-rate function |
| lab/score.py | PMFs, joint grids, exact event masks | Common mathematics, separate model objectives |
| lab/football | Input checks, lagged features, fitting, forecasts, outcomes and reporting | Fixture carries no result. Versioned JSONL snapshots are frozen before scoring. |
| lab/api | FastAPI, Pydantic and SQLAlchemy | Actuals join on read. Shortlist edits do not alter history. |
| migrations and compose.yaml | PostgreSQL 16, Alembic | Local loopback database with separate state. SQLite is an explicit convenience for a one-user preview. |
| web | Next App Router, React, TypeScript, Tailwind, local font, shared controls | No branded assets or proprietary application source. Outcome reveal is optional. |

Files are the canonical store for historical predictions so the same archive can be audited without running a database. The service rejects altered results and forecast shards on startup or first load. Trust is anchored in version control, not an external signature. The illustration, raw observations, code and reports should be kept together. PostgreSQL stores independent editable notes and keys. No application authentication is supplied. The Cloud preview is private to the owner. Do not offer this configuration as a public multi-user service.

### Environment choices

Python and npm versions are pinned with uv.lock and web/package-lock.json. Consulted official [Next installation](https://nextjs.org/docs/app/getting-started/installation), [Tailwind setup](https://tailwindcss.com/docs/installation/framework-guides/nextjs), [SQLAlchemy](https://docs.sqlalchemy.org/en/20/intro.html), [Alembic](https://alembic.sqlalchemy.org/en/latest/tutorial.html), [Playwright](https://playwright.dev/python/docs/intro), [scikit-learn](https://scikit-learn.org/stable/install.html), [SciPy](https://scipy.org/install/) and published package metadata for compatibility. Next requires Node ≥20.9 and TypeScript ≥5.1. Existing Python 3.12, Node 24 and the TypeScript 5 lock satisfy the checked constraints. Statsmodels and Pandas were unnecessary for these array and record operations. Compose runs the database. App services run directly in the locked workspace for simple testing. Chromium uses the installed executable. No upgrade of global tools is needed.
