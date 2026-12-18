# Local API 1.0

Run from repository root after Alembic upgrade. FastAPI exposes JSON Schema at /openapi.json and a browser explorer at /docs on its loopback port. Private research use only. No external provider calls. A single user owns this database. Keep it on loopback or behind an authenticated private preview. No shared multi-tenant access controls.

| Method and path | Contract |
|---|---|
| GET /v1/history | Validation and test index, latest first. Includes observed outcomes under actual and regression forecast under p. |
| GET /v1/matches/{id}?model=Regression | Analysis schema 1.0. snapshot holds immutable forecasts. p is home, draw, away. xg stores expected home and away goal counts, btts is yes. actual holds observed goals separately. The top left 7 × 7 grid covers 0–6, rows home. outside is all omitted probability. Market values use the full distribution. Team form is oldest to newest, computed from prior history only. |
| POST /v1/batch | JSON ids array of 1–30 hexadecimal fixture IDs and optional model. Ordered output. Valid unknown IDs return per-item errors. Malformed envelopes fail with HTTP 422. |
| GET /v1/performance?group=overall | Held-out metrics, candidate breakdown and probability bins. available lists valid groups. |
| GET /v1/research?mode=Seimbang | Guest mode state, dated fixture-only sample, illustrative observation and separate conditional estimates. |
| POST /v1/conditional | Numeric home and away intensities 0–6. Independent scenario with no team-to-xG inference. |
| GET /v1/shortlist | Saved fixture references, version, private note and UTC save time. |
| PUT or DELETE /v1/shortlist/{id} | PUT requires a JSON object with optional note up to 280 characters. Re-saving edits note only. Deletion leaves forecasts untouched. |
| GET /v1/project | Optional prebuilt archive of committed source and evidence. No database or environment file. |

Probabilities use [0,1]. Dates are ISO 8601 with explicit offsets. 404 means unknown resource. 422 means input validation failed. Model selectors exclude the frequency baseline because it has no goal distribution. Read its 1X2 scores under performance. API-specific timestamps may use either equivalent UTC representation. Individual and batch predictions serialize identically.
