# Local API 1.2

Run from repository root after Alembic upgrade. FastAPI exposes JSON Schema at /openapi.json and a browser explorer at /docs on its loopback port. Private research use only. Historical and research routes stay offline. Configured synchronization operations can contact API-Football and explicit market operations can contact The Odds API. A single user owns this database. Keep it on loopback or behind an authenticated private preview. No shared multi-tenant access controls.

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

Probabilities use [0,1]. Historical dates are ISO 8601 with explicit offsets. 404 means unknown resource. 422 means input validation failed. Model selectors exclude the frequency baseline because it has no goal distribution. Read its 1X2 scores under performance. API-specific timestamps may use either equivalent UTC representation. Individual and batch predictions serialize identically.

## Current API

All routes below are under /v1/current. GET requests read local cache only. No client accepts a provider key. A valid local HTTP 200 can report blocked, failed, partial or stale upstream state. Check meta and scope results before interpreting arrays. Current instants are UTC Unix seconds. Local calendar scope names refer to Asia/Jakarta.

| Method and path | Contract |
|---|---|
| GET /fixtures?view=upcoming&days=7 | view is upcoming, live or finished. days is 1–30 and defaults to the configured horizon. Returns meta, days and matches. Upcoming includes a separate schedule-change population. Read upcoming, confirmed, fresh and as_live before assigning labels. Status uses provider codes. Null scores are unknown. |
| GET /catalog?country=Indonesia&current=false | Exact country name, empty for all. current defaults true. Lists countries and seasons, coverage values, verification freshness and conditional model support. A season is identified by provider, league and year. |
| GET /log | Last 50 persisted attempts, newest first. Each includes at, provider, scope, result and row count. Reads, missing keys, locks and cache hits spend no provider calls. |
| POST /sync?view=upcoming&days=7 | Accepts upcoming, live, finished, catalog or all. Manual synchronous request. Returns safe scope-to-result codes. One date may succeed while another backs off. A missing key returns provider=missing_key without an outbound request. |
| POST /history/{league}/{season} | Manual FT import for one catalogued provider competition and year. No updates to OpenFootball. |
| POST /statistics/{key} | Manual final fixture statistics when the season explicitly enables them. Reload the matching fixture to read the stored per-team response. |
| POST /predict/{key} | Validate and save the first eligible independent snapshot or return a reason. Repeated requests reuse the immutable snapshot. There is no provider request. |

Current keys are 32 lowercase hex characters. Historical IDs remain 16 characters. Malformed paths or view parameters return 422. The server reports meta.state, blocker, last_success, latest event, applicable jobs, expected/fresh counts, quota use, blocked_until and worker heartbeat. Use each job's result and next_at for retry timing. See the [sync guide](../../research/data_synchronization.md) for interpretation.

## Market API

These private routes are under /v1/markets. The fixture key is the 32-character canonical identifier from /v1/current/fixtures. GET is local. POST initiates manual work within the appropriate budget. No request accepts a client credential. Unknown fixture IDs return 404, invalid paths or timestamp combinations return 422. A successful HTTP response can still report a blocked or failed provider action.

| Route | Behavior |
|---|---|
| GET /sports | Secondary discovery state, active and inactive soccer rows when verified, region, archive switch and local credit reservation count. |
| POST /sports | Refresh the authenticated sport list. No implicit odds call. |
| GET /{key} | Competition, season, kickoff, fixture coverage, endpoint states, team reports, latest quotes, archive_quotes, immutable history, frozen model and optional positive-EV candidate. Provider update and receipt times use UTC seconds. |
| POST /{key}/standings | Fetch the fixture league and season standings. |
| POST /{key}/home_stats or /{key}/away_stats | Fetch the selected provider team ID and season totals. |
| POST /{key}/lineups or /{key}/injuries | Fetch starting lineups or reported absences within the fixture. |
| POST /{key}/odds | API-Football pre-match bookmaker prices. |
| POST /{key}/bookmakers | The Odds API pre-match comparison, conditional on active discovery, identity and a fresh fixture. |
| POST /{key}/archive?at={unix_seconds} | Explicit archived odds request with backend entitlement switch enabled. Requested time must be in the past before kickoff. |
| GET /validation | Paired walk-forward evaluation per source. An insufficient cohort returns null metrics. |
| GET /log | Latest 50 attempts across both provider namespaces, with sanitized codes and counts. |

The existing current catalog now returns secondary status and verified sport key per season. The existing final-statistics operation exposes only values the source returned, including per-team expected_goals when present. Coverage flags and observed values have different meanings. The prices response retains raw implied shares for audit. Use fair for market comparisons. Model probabilities, market probabilities, expected value and decision time are separate response properties.
