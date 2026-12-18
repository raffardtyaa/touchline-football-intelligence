# Phase zero · 18 December 2026 UTC

[OBSERVED] E00 · Cloud workspace /workspace had an empty read-only .git mount, no checkout, application, manifests or reusable code. The only user input was the brief. Created an isolated repository in taqtiq-research on main. Existing files untouched. Git author configured. No named TAQTIQ, API-Football, RapidAPI or Sportmonks variables present and no configured Cloud secrets. No credential values inspected.

| Resource | Observed before changes |
|---|---|
| Runtime | Python 3.12.14, uv 0.13.9, Node 24.22.3, npm 11.19.1, no usable global npm prefix |
| Browser | Chromium 156.0.8078.79 and Python Playwright 1.62.0. Fresh test profile needed the existing environment proxy CA in its local NSS trust database. TLS verification remained on. |
| Science | NumPy 2.3.5, SciPy 1.17.0, Pandas 2.2.3, sklearn 1.8.0. Statsmodels absent. |
| API | FastAPI 0.141.1, Pydantic 2.13.4, httpx 0.28.1. SQLAlchemy, Alembic, psycopg and pytest absent. |
| Storage | Python SQLite 3.53.1. No psql or local PostgreSQL installation found. |
| Deployment | Docker client and daemon 29.9.2, Compose 2.40.3, empty image store. Private HTTP preview port 3000. Two CPU quota, 8 GiB memory. |

Plan a modular Python service for observations, models, validation and immutable history, a separate Next.js app and PostgreSQL migrations. Keep observations independent of football results. Put evidence before code. No production deployment or vendor account required.
