# Relational storage

Run .venv/bin/alembic upgrade head then .venv/bin/alembic check against the selected DATABASE_URL. A missing URL selects .local/demo.sqlite. Use PostgreSQL with the psycopg driver for a persistent deployment. Back up existing state before deploying migrations. No database reset is needed. Revision 0002 adds tables to 0001 and leaves existing shortlist rows and files in place. Downgrading 0002 drops the new state and should only be exercised on a disposable database.

| Table | Identity and meaning |
|---|---|
| shortlist | Original composite version and 16-character historical fixture reference. Save time and private note belong to the user. |
| current_fixtures | 32 hex characters from SHA-256 of the provider namespace and external fixture ID. A separate unique constraint protects that pair. Indexed by provider and kickoff. League ID plus season year, team IDs, latest names, country and competition are local to the source. |
| current_seasons | Provider, competition ID and season year. Holds type, country, name, start/end dates, current flag, nullable coverage map and sync time. |
| current_predictions | Fixture and version form the key. The immutable row captures kickoff, creation, cutoff, identity tuple, 1X2 prediction and input evidence. The production migration installs SQLite and PostgreSQL triggers rejecting ordinary updates and deletes. The application uses insert-on-conflict-do-nothing. |
| sync_jobs | Provider and scope. Latest result, attempt, last success, rows, failure count and next due time. |
| sync_events | Append-only attempt history with scope, event time, safe result code and count. No bodies, authentication headers or raw exception text. |
| sync_budget | Provider row with UTC day and minute counters, cooldown, request lease owner and expiry, worker heartbeat. |

Current instants use integer Unix seconds in UTC on both databases. Catalog boundaries are calendar dates. The stored display zone is Asia/Jakarta. Fixture original is first observed kickoff. kickoff is the latest accepted schedule. synced is receipt time. changed records the last modeled status, identity or score revision. completed and updated are nullable explicit source times. first_final is a separate local observation and is never displayed as exact completion. confirmed reflects recent membership of an applicable successful feed. Missing values, statistics and their receipt time are tracked separately.

OpenFootball files and historical prediction shards stay under versioned paths. No cross-provider name join, replay merge or score replacement occurs. Application data and secrets live outside the release ZIP. The private database has no automatic retention purge. Plan archival and storage limits for longer deployments.

## Revision 0003

This additive migration preserves the shortlist, fixture, season, job and prediction tables. It uses the same metadata and engine. Source-specific budget and job keys now distinguish api-football and the-odds-api. Alembic head installs immutable-price triggers on SQLite and PostgreSQL. Downgrading drops the new tables.

| Table | Meaning |
|---|---|
| odds_sports | Secondary soccer key, display title, active flag and authenticated discovery time. Only rows from the latest fresh successful response qualify. |
| market_links | Provider and opaque event form one key. A unique provider and canonical fixture pair prevents alternate bindings. The row preserves the sport, league, season and ordered team IDs at verification. |
| market_samples | Independent snapshot key and uniqueness by provider, fixture, external event, capture instant and archive flag. Foreign key to current_fixtures. JSON stores identity including kickoff and the normalized book, market, line, outcomes, decimal prices, source update, raw implied shares, overround and normalized shares. Receipt time is independent of archive timestamp. Ordinary UPDATE and DELETE are rejected. |
| fixture_reports | Current summary keyed by provider, fixture and endpoint. The identity tuple and receipt time prevent an earlier report from crossing a schedule or participant change. Forecast inputs do not include reports. |

No provider payload, request URL, API token, local credentials or database file is included in the downloadable project. Raw estimates and quoted values stay source-specific. Repeated reads of a stored observation cannot rewrite it. Price histories remain accessible for unchanged fixture identities.
