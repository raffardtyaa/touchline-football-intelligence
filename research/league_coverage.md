# Competition inventory · F27

[DOCUMENTED] E07. The administrator lists 53 leagues. [OBSERVED] E01 E03 E04, 99%. The dated public board lists these 14 competition names. A featured list includes a cup and does not establish the size of a subscription catalog. The preview season 2026/27 is screen-level text only. Countries are inferred from labels and context. IDs below are local, with target identifiers unknown.

|Local ID|Public label|Country inferred|Fixture rows|Seasons|Historical results|Team stats|xG|Forecast|Evaluation|
|---|---|---|---:|---|---|---|---|---|---|
|C01|Liga 1 Indonesia|Indonesia|3|?|?|?|?|Locked|?|
|C02|Liga 2|Indonesia?|1|?|?|?|?|Locked|?|
|C03|Premier League (Suriah)|Syria|1|?|?|?|?|Locked|?|
|C04|Saudi Pro League|Saudi Arabia|2|?|?|?|?|Locked|?|
|C05|Premier League (Libya)|Libya|2|?|?|?|?|Locked|?|
|C06|Premier League (Sudan)|Sudan|1|?|?|?|?|Locked|?|
|C07|Coupe De France|France|3|?|?|?|?|Locked|?|
|C08|Süper Lig|Türkiye|1|?|?|?|?|Locked|?|
|C09|Serie A|Italy|3|?|?|?|?|Locked|?|
|C10|Eerste Divisie|Netherlands|1|?|?|?|?|Locked|?|
|C11|Bundesliga|Germany|2|?|?|?|?|Locked|?|
|C12|Belgian Pro League|Belgium|1|?|?|?|?|Locked|?|
|C13|Premier League|England|2|?|?|?|?|Locked|?|
|C14|La Liga|Spain|1|?|?|?|?|Locked|?|

? = [UNKNOWN] for this specific competition. Locked means a public visitor did not receive a numerical reading. Liga 2 country is especially ambiguous. Ligue 1 also appears as a marketing logo. Cup and domestic league evidence cannot be interchanged.

[DERIVED] 24 fixture records, all with home, away, kickoff and venue fields. No inference about total feature completeness or coverage ratio. OpenFootball English and German history belongs to Engine B alone. [HYPOTHESIS] A featured slate is a subset of the catalog, 60%. A promotional feed could also use a separate source. Require an official league list, per-season availability and examples for each advertised output to verify coverage.

## Touchline provider inventory · 18 December 2026

This section is independent of the TAQTIQ observations above. [DOCUMENTED] The [API-Football directory](https://www.api-football.com/coverage/) was read publicly. Its Indonesia country section included the following labels. A directory listing is insufficient to establish a current season, an entitlement or a live match.

| Country | Public labels checked | API ID, current season and sample status |
|---|---|---|
| Indonesia | Liga 1, Liga 2, Liga Nusantara | Unknown. The current top-division name and possible renames need catalog and season evidence. |
| Indonesia | League Cup Indonesia, Piala Indonesia, Piala Presiden | Unknown. No cup edition or capability inferred. |
| England | Premier League | Unknown on the current service. OpenFootball historical results verified separately. |
| Germany | Bundesliga | Unknown on the current service. OpenFootball historical results verified separately. |

[BLOCKED] No backend credential. Zero API-verified competition IDs or current seasons. No real upcoming, live or finished records retrieved. Counts in the outside world remain unknown. No identifiers from logos, third-party directories or the TAQTIQ inventory are used.

### Reproducible verification

1. After backend setup use **Competition coverage → Refresh catalog**. Inspect Indonesia with both Current seasons and All seasons. Review exact name, type, provider league ID, season year, dates, coverage and catalog sync time. Query the cached catalog with /v1/current/catalog?country=Indonesia&current=false. Compare the active season against official competition naming before mapping any rename.
2. Repeat for England and Germany. Select a season returned by the provider. Use **Sync season results** and verify a completed fixture, team IDs and status. Check date windows and a real in-play period separately. Record returned identifiers and sync time without headers or secrets.
3. Review standings, lineups, odds and match-statistics flags individually. Unknown means absent evidence. False means the provider explicitly disabled that capability for this season. Observed fixture, historical, score, team and expected-goals fields require matching records. Team figures here mean per-team fixture reports. A score or xG sample establishes only the returned observation. Prediction readiness always depends on fixture checks.
4. For an empty result check scope, time zone, season dates, current filter, official name, plan restrictions, errors and rate limits before making a negative claim. Older catalog rows remain marked as cached if a later successful catalog omits them.

OpenFootball includes 3,429 eligible results and one excluded awarded game from ten files covering two leagues and five seasons. The History view exposes 2,057 frozen validation and test forecasts. Training-only results remain in the preserved archive.

## Two-provider coverage matrix · 18 December 2026

The [published sports list](https://the-odds-api.com/sports-odds-data/sports-apis.html) contained 68 distinct soccer-prefixed keys in the inspected page, including futures categories. There was no Indonesia label. The number of active competitions is unknown. Public names are candidates only. Live authentication was unavailable for both providers.

| Competition | API-Football public evidence | The Odds API public evidence | Active season, fixture and market verification |
|---|---|---|---|
| Indonesia Liga 1 | Listed | No Indonesian listing found | Unverified. No secondary mapping enabled. |
| Indonesia Liga 2 | Listed | No Indonesian listing found | Unverified. No secondary mapping enabled. |
| Indonesian cups and Liga Nusantara | See directory labels above | No Indonesian listing found | Unverified. No secondary mapping enabled. |
| England Premier League | Listed | soccer_epl candidate | Unverified, requires active sports response and unique event |
| Germany Bundesliga | Listed | soccer_germany_bundesliga candidate | Unverified, requires active sports response and unique event |

The runtime matrix has two levels. Competition coverage lists API-Football season flags and observed capabilities alongside independent secondary discovery. Markets & team data expands a fixture to show source, league, season, canonical context, per-endpoint availability, attempts, records and actual returned price sets. A verified sport alone establishes neither market availability nor a fixture match. Inactive, missing, unmapped, expired or unsuccessfully refreshed sports cannot trigger a secondary prices request. A provider failure leaves the other provider's cache and quota independent.

### Adding a verified mapping

The built-in candidates are England / Premier League, Germany / Bundesliga, Spain / La Liga, Italy / Serie A and France / Ligue 1. Other competitions require an explicit reviewed mapping. Use the backend-only ODDS_MAPPING_FILE path to a private JSON array. Each element has country and competition as exact API-Football labels, sport as the soccer key seen in authenticated discovery, evidence as a nonempty review reference, and an optional teams object mapping exact secondary labels to verified positive API-Football team IDs. Do not store credentials in this file. The service still requires a fresh, active sport and matching fixture after the mapping loads. An invalid file disables the secondary adapter. Never substitute another country's sport key to enable Indonesia.
