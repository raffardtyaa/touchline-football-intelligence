# Current football data provider review

Public documentation review on 18 December 2026. Direct API-Football v3 is the primary adapter. The Odds API v4 is the optional secondary adapter. The checked workspace had no backend key. No authenticated request, account creation, paid plan, or live verification took place. OpenFootball remains the only populated match source. Current coverage, quota grants and observed latency are unverified.

## Direct API-Football

Sources include the [official v3 documentation](https://www.api-football.com/documentation-v3), linked [OpenAPI 3.9.3 document](https://www.api-football.com/public/doc/openapi.yaml), [competition directory](https://www.api-football.com/coverage/) and [pricing](https://www.api-football.com/pricing). The direct REST host is https://v3.football.api-sports.io. GET requests use a server-side x-apisports-key header. This adapter uses the direct service. Marketplace credentials have different contracts.

| Question | Documented operation and Touchline decision |
|---|---|
| Competition and season | GET /leagues supplies provider ID, name, competition type, country and seasons, including year, boundaries, current flag and optional coverage. The adapter imports the full catalog daily and filters it locally. The provider updates it several times per day. |
| Date and range | GET /fixtures with date and timezone=Asia/Jakarta retrieves one local date. Touchline fans out over dates to avoid assuming a league or season. For a known league and year, the provider also documents from/to filters. |
| Upcoming and recent | League-specific next and last parameters are available subject to access. We use status and kickoff on the date feed. A known catalog season can request league, season and status=FT for earlier completed games. |
| In play | GET /fixtures with live=all. The reference reports 15-second updates, possible delays and a one-minute recommendation for active games. Some leagues receive only final results. The application's default pull interval is 30 minutes to conserve requests. |
| Identity | fixture.id and teams.home.id / teams.away.id are provider identifiers. League year identifies a season within one competition. Names are display values. A changed schedule preserves the original fixture key. |
| Statistics | /fixtures/statistics accepts fixture and returns team splits. The docs describe minute updates. Touchline requests a final report on demand when league-season coverage explicitly allows it. Only returned non-null values are shown. |
| Additional endpoints | /teams/statistics accepts league, season and team. /standings, /fixtures/lineups and /odds have distinct coverage and access conditions. The app requests these feeds and /injuries on demand for known fixtures. It retains selected standings, team season summaries, starting lineups, reported absences and complete price sets. A flag for fixture statistics offers no guarantee about xG or an aggregate team endpoint. |
| Quotas | Public free pricing lists 100 requests/day, restricted seasons and no card requirement. Inspect actual grants and response headers. Daily x-ratelimit-requests-remaining and minute X-RateLimit-Remaining take priority when exhausted. HTTP 200 may still contain an errors envelope. |

The official schema examples were checked offline. The league record normalized into two season records and the displayed fixture parsed. The published fixture example declares four results but embeds one, so it would fail the full page integrity check. A truncated documentation example cannot establish how a real server paginates or prove API access. Runtime validation remains strict. No example was loaded into the dashboard.

## Sportmonks v3 alternative

The [v3 documentation](https://docs.sportmonks.com/v3/), [authentication guide](https://docs.sportmonks.com/v3/welcome/authentication), [fixture tutorial](https://docs.sportmonks.com/v3/tutorials-and-guides/tutorials/livescores-and-fixtures/fixtures), [livescore tutorial](https://docs.sportmonks.com/v3/tutorials-and-guides/tutorials/livescores-and-fixtures/livescores) and [rate limits](https://docs.sportmonks.com/v3/api/rate-limit) document token access through Authorization, date and range endpoints, optional includes, in-play livescores and a latest-updates feed covering a brief ten-second window. The incremental feed alone would lose events at Touchline's default cadence. Plan allowances are per entity per hour. The reviewed free offering lists the Danish Superliga and Scottish Premiership. It provides no evidence of Indonesian entitlement.

API-Football offers relevant public Indonesia listings, straightforward date/live queries and an explicit season catalog. The free season restriction is the largest deployment uncertainty. Sportmonks remains an evaluated alternative. It would require a new adapter, source-specific participant, state and season mappings and separate authorization. There is no automatic failover or mixed-source score merge. Confirm display and redistribution rights before any public deployment.

## The Odds API v4

Reviewed the [official website](https://the-odds-api.com/), [v4 guide](https://the-odds-api.com/liveapi/guides/v4/) and [public sport keys](https://the-odds-api.com/sports-odds-data/sports-apis.html) on 18 December 2026. Neither key was present. These are documented interfaces and operating assumptions. No provider entitlement, live odds, Indonesian sport key or source latency was measured.

| Operation | Provider contract and implementation |
|---|---|
| GET /v4/sports/ | Query all=true, retain soccer keys with title and active state. Discovery is documented as quota-free. Check the authenticated result before requesting a sport. |
| GET /v4/sports/{sport}/odds | Request decimal h2h, spreads and totals for one configured region. A complete soccer h2h requires the draw. Some bookmakers may supply only a subset. Ignore lay and outright markets. |
| GET /v4/historical/sports/{sport}/odds | Optional existing paid-plan capability. Request a UTC instant. Accept only an envelope at or before that instant. Earlier historical coverage is coarser. Archive requests are disabled by default. |
| Price time | Prefer market last_update. Fall back to the deprecated bookmaker update only when no market timestamp is returned. A missing time excludes that market. A stopped update can signify suspension, so old prices lose current eligibility. |
| Quota | Documented cost is one credit per market per region for current requests and ten per market per region for historical requests. The provider reports x-requests-used, x-requests-remaining and x-requests-last. Local reservations are conservative. |
| Security | Authentication requires an upstream query parameter. Only the server constructs it over HTTPS. The adapter uses direct transport without HTTP client URL logging or redirects. Keep upstream URL tracing disabled. The browser sees only same-origin cache and action routes. |

API-Football provides canonical fixtures while The Odds API returns external event IDs and team labels. Their namespaces remain independent. Use the [competition matrix](league_coverage.md), [request policy](data_synchronization.md) and [market analysis protocol](market_comparison.md) together. No prices flow into the archived research model.
