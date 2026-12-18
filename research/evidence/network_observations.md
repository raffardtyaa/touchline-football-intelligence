# First-party network log · 2026-12-18 UTC

E02, E03, E04. See network_observations/start.json and root.json. Each timing is [path, duration in ms, transfer bytes] from browser performance records. Records list method, status, type and UTC response event time. No headers, cookies, signed links or query strings retained. Only the public fixture payload was projected to six football fields. Other API bodies were excluded. Additional page observations record document timing and selected status metadata. Requests arose through ordinary navigation only.

| GET path | Status and timing | Purpose, shape and variability |
|---|---|---|
| /mulai and / | 200, 1437 and 512 ms | Document entry, scripts and CSS in logs. Timings depend on cache and environment. |
| /api/public/popular-matches | 200, 1043 and 2067 ms at entry, 1007–5009 ms on board | generatedAt, matchdayEndsAt, count and 24 matches. Keys include id, home, away, league, venue, kickoff, kickoffTbd, logo fields, tone and img. Different body hashes, same count and sampled schema. Cannot attribute differences solely to fixtures. Visible board rows match projected data. |
| /api/admin/status and /api/member/me | Both 200, 533 and 551 ms at entry | Site-initiated status checks, purpose inferred from path. Payloads excluded. No entitlement implied. |
| /api/dashboard/top-scorers and /api/member/home-preferences | Two 401s, 540 and 535 ms timings | Guest board. Response events deliberately grouped as unclassified, names from performance timings. No protected content collected. Scorer failure and customization controls visible. |

Timings for individual feature preview images were not captured. Public paths are observation references only. Never replay or use as integration endpoints. No client-side numerical forecast request was initiated by the researcher.
