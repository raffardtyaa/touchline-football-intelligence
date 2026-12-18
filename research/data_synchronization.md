# Current fixture synchronization

## Deployment state

On 18 December 2026 the backend had no API-Football credential. The scheduler was inactive and there had been no successful synchronization. The default empty database has no current records. An unauthenticated page visit never manufactures a score. The published OpenFootball archive remains usable.

## Start and verify

1. Obtain a direct key from the [official dashboard](https://dashboard.api-football.com/). Confirm available seasons, minute allowance and daily balance. The integration requires no purchase to configure. No subscription is assumed.
2. Configure FOOTBALL_DATA_PROVIDER=api-football and supply API_FOOTBALL_KEY through the backend process environment or an appropriate secret manager. Leave the example file blank. Keep the key out of frontend builds, browser inputs, repositories, command arguments, screenshots and logs. The launcher strips the key from the web subprocess. No built-in dotenv loader is used.
3. Apply Alembic head to PostgreSQL. The launcher handles SQLite migrations. For a controlled first run set FOOTBALL_AUTO_SYNC=false. Restart the backend, open Match explorer, refresh the catalog, inspect Indonesia and use Refresh in each current tab. Inspect each scope's result, timestamps and quota counter. GET /v1/current/log shows 50 recent attempts. Browser cache reads consume zero upstream calls.
4. After manual verification enable FOOTBALL_AUTO_SYNC=true and restart. Confirm Scheduler active and two advancing heartbeats. Check an actual successful job separately. A sleeping or stopped preview cannot continuously poll. Multiple processes sharing one database use the same request budget and lease. Use a single private backend for this deployment.

## Request policy

| Setting or scope | Default | Behavior |
|---|---|---|
| FOOTBALL_DAYS | 7 | Today and the following 7 Jakarta dates. Accepts 1–30. Browser choices include 14 and 30. A longer selection reads cache first. Press Refresh to fetch missing dates. |
| Today's date | Hourly | Reconciles scores, final statuses and changed schedules. A newly current date transitions to the shorter interval at Jakarta midnight. |
| Prior two dates | Every 6 hours | Rechecks recently completed matches by kickoff day. |
| Future dates and /leagues | Daily | Calendar windows roll forward. A larger persistent range consumes more calls. |
| FOOTBALL_LIVE_SECONDS | 1800 | Provider poll interval, minimum 60. Live data expires after 120 seconds even between successful polls. On default limits the display will often show a last-known score. |
| FOOTBALL_DAILY_LIMIT | 95 | Local limit per UTC day, including retries, manual requests and pages. Leaves margin under the advertised 100/day free plan. |
| FOOTBALL_MINUTE_LIMIT | 8 | Local UTC minute bucket. Zero remaining headers and provider cooldowns take precedence. |
| Historical imports and final statistics | Manual | Only for catalogued seasons or final fixtures with explicitly enabled match statistics. Results remain in provider storage. |

The nominal default day uses about 88 single-page calls (48 live, 24 today, 8 recent, 7 future and 1 catalog). Window rollover, manual calls, retries and pages change the actual count. The first sweep can span two or more minutes. With a larger window the cap may leave some dates unrefreshed. Use the freshness count, retry after the indicated pause and request only the dates needed. A faster interval requires a matching plan and explicitly configured budget.

## Guarantees and recovery

- FastAPI lifespan starts a single worker thread per running configured process. It checks due work every 30 seconds and stores a heartbeat. The API requires an active worker and heartbeat under three minutes old before reporting active. Browser polling reads only cached data every 30 seconds in Live or two minutes in other current views.
- A provider lease expires after 180 seconds and is renewed during work. Reserve a call before each HTTP attempt. A second worker cannot issue an overlapping request. Repeated manual refreshes within a minute use the cache. A partial manual window prioritizes unfinished dates. The worker catches up on the configured range.
- Retry failed jobs with exponential delays starting at one minute and capped at one hour, subject to longer quota or provider instructions. Authentication errors pause requests for at least an hour. Network and service failures also pause the provider. HTTP 429 honors numeric Retry-After up to one day. A reported exhausted daily budget pauses until the next UTC day. A requested one-off range beyond the configured horizon may need another manual refresh after cooldown.
- Every page must be valid. Envelopes, result count, requested scope, mandatory identity, timestamps, duplicate conflicts and page continuity are checked before commit. A 10-page ceiling prevents unexpected loops. Exact duplicates coalesce. One invalid row can make the entire scope stale. A failed scope retains the prior cache and last success. Logs store internal codes and counts only.
- The last success of a view is the latest successful component check. Partial means some dates lack fresh results. A successful empty date withdraws confirmation without destroying prior observations. Empty catalogs are inconclusive and treated as failed refreshes. Missing live records lose their live badge until confirmed again. Provider timestamps remain null when unavailable.
- NS plus confirmed future kickoff qualifies as scheduled. TBD, PST, CANC, ABD, AWD and WO appear as changes. Elapsed NS is unconfirmed. 1H, HT, 2H, ET, BT, P and LIVE are in play when fresh. INT and SUSP retain explicit interrupted or suspended labels. FT, AET and PEN are final. A prior terminal record cannot silently regress to a scheduled match. Missing scores display dashes. A final score correction never changes a stored forecast.

See [API](../docs/api/README.md), [storage](../docs/architecture/database.md), [provider review](data_provider_evaluation.md) and [forecast gate](prediction_data_requirements.md).

## Additional provider and market operations

The current fixture worker continues to use API-Football. Secondary discovery, team reports and bookmaker queries are manual. Merely opening an odds panel reads the local cache. A missing key disables only its provider. Both adapters use separate SQL leases, quota counters, sanitized job outcomes and cooldowns. API-Football extras share its existing daily allowance. The independent secondary budget defaults to 30 reserved credits per UTC day, one bookmaker region (eu), eight calls per minute and no archive requests. These are local ceilings. Actual entitlements and plan balances come from the provider.

1. Inject THE_ODDS_API_KEY into the Python runtime separately from API_FOOTBALL_KEY. Set ODDS_REGION to eu, uk, us, us2 or au. The daily cap is ODDS_DAILY_CREDITS. Restart the backend. The launcher drops both keys when starting Next.js. Never use public environment variable prefixes or enable URL-level request tracing for the secondary provider.
2. In Competition coverage refresh the primary catalog and select Verify sports. Alternatively run `.venv/bin/python -m scripts.check_providers` in an authorized, migrated environment. It skips absent keys, checks /leagues and /v4/sports/ independently and prints safe discovery results. This command may consume primary request quota. It never orders or upgrades a plan.
3. The authenticated sports response must be successful, younger than 24 hours, active and mapped to the exact competition. Recheck after an expiry or failed discovery. The API-Football schedule and catalog must be fresh. Verify both ordered participants and exact UTC kickoff before binding an external event. An ambiguous label, time offset or event collision fails closed. The provider's documented start-time offsets can reduce coverage.
4. Select a fixture and use individual Fetch controls for the desired sources. One region and three requested markets reserve up to 3 credits for a current odds call. The service charges its conservative local reservation even on an empty response. The provider may charge less. Low reported remaining balance pauses the secondary provider. A manual request within a minute can return cached. Review the job result and timestamps for actual success.
5. Only if an existing authorized plan permits history, set ODDS_HISTORICAL_ENABLED=true. A historical request reserves 30 credits. The selected instant must precede both now and kickoff. The response timestamp must be no later than requested. Snapshot time, bookmaker update time and receipt time are preserved separately. No paid product is purchased by the adapter.

An offer expires 900 seconds after its source update or receipt, whichever comes first. Failure, kickoff, schedule changes and expired verification remove current EV eligibility. Historical prices are isolated from current decisions. Injuries and lineup reports use 15-minute freshness, team and standing reports one day. xG is displayed only when supplied in an observed fixture-statistics response. A previous cached report may remain accessible with a stale label.
