import { SportsCoverage } from "./markets";
import { useEffect, useState } from "react";
import { Globe2, RefreshCw } from "lucide-react";
import { Select } from "./atoms";
import { api } from "./domain";
import { type Catalog, options, instant, describe } from "./feed";

export function Coverage() {
  const [country, choose] = useState("Indonesia"),
    [current, setCurrent] = useState(true),
    [query, filter] = useState("");
  const [data, store] = useState<Catalog>(),
    [busy, setBusy] = useState(false),
    [message, setMessage] = useState(""),
    [revision, bump] = useState(0),
    [limit, more] = useState(10);
  useEffect(() => {
    let active = true;
    store(undefined);
    more(10);
    api<Catalog>(
      "current/catalog?country=" +
        encodeURIComponent(country) +
        "&current=" +
        current,
    )
      .then((r) => {
        if (active) store(r);
      })
      .catch(() => {
        if (active) setMessage("Catalog could not be loaded.");
      });
    return () => {
      active = false;
    };
  }, [country, current, revision]);
  async function run(path: string) {
    setBusy(true);
    setMessage("");
    try {
      const result = await api<Record<string, string>>("current/" + path, {
        method: "POST",
      });
      setMessage(describe(Object.values(result)[0]));
      bump((x) => x + 1);
    } catch {
      setMessage(
        "Catalog request failed. Retry when the service is available.",
      );
    } finally {
      setBusy(false);
    }
  }
  const rows = (data?.seasons || []).filter((r) =>
    r.competition.toLowerCase().includes(query.trim().toLowerCase()),
  );
  return (
    <article className="coverage">
      <div className="row wrap">
        <h2 className="flex items-center gap-2">
          <Globe2 size={19} />
          Competition coverage
        </h2>
        <button
          className="outline"
          disabled={busy || !!data?.meta.blocker}
          onClick={() => run("sync?view=catalog")}
        >
          <RefreshCw size={15} />
          Refresh catalog
        </button>
      </div>
      <SportsCoverage updated={() => bump((x) => x + 1)} />
      <div className="filters">
        <Select
          label="Catalog country"
          value={country}
          change={choose}
          options={options(
            ["Indonesia", ...(data?.countries || [])],
            "All countries",
          )}
        />
        <Select
          label="Catalog seasons"
          value={current ? "current" : "all"}
          change={(x) => setCurrent(x === "current")}
          options={{ current: "Current seasons", all: "All seasons" }}
        />
        <input
          className="note"
          placeholder="Find a competition"
          aria-label="Find a competition"
          value={query}
          onChange={(e) => filter(e.target.value)}
        />
      </div>
      {message && (
        <p className="notice" role="status">
          {message}
        </p>
      )}
      {!data && !message && <p role="status">Loading catalog…</p>}
      {data && (
        <>
          <p className="muted">
            API-Football · Last catalog sync {instant(data.meta.last_success)} ·{" "}
            {data.meta.blocker
              ? describe(data.meta.blocker)
              : describe(data.meta.jobs[0]?.result || "unverified")}
          </p>
          {!rows.length && (
            <p className="caption">
              No matching seasons in this cache. Check the season, filters and
              plan access before drawing conclusions about coverage.
            </p>
          )}
          {(!country || country === "Indonesia") && !data.meta.last_success && (
            <div className="notice">
              <b>Indonesia · Public directory only</b>
              <p className="mt-1">
                Liga 1, Liga 2, Liga Nusantara, League Cup Indonesia, Piala
                Indonesia and Piala Presiden appear in the{" "}
                <a
                  href="https://www.api-football.com/coverage/"
                  target="_blank"
                  rel="noreferrer"
                >
                  provider directory
                </a>
                . Current names, IDs, seasons and capabilities await
                verification.
              </p>
            </div>
          )}
          {rows.slice(0, limit).map((r) => (
            <details className="catalog-row" key={r.league + "-" + r.season}>
              <summary>
                {r.country} · {r.competition} · {r.season}{" "}
                {r.current ? " · Current" : ""}
                {!r.verified ? " · Cached / unverified" : ""}
              </summary>
              <p className="caption">
                Competition {r.league} · {r.start || "Start unknown"} –{" "}
                {r.end || "End unknown"}
              </p>
              <dl className="capabilities">
                {Object.entries(r.capabilities).map(([name, value]) => (
                  <div key={name}>
                    <dt>{name.replaceAll("_", " ")}</dt>
                    <dd>
                      {value === null
                        ? "Unknown"
                        : value === false
                          ? "Unavailable"
                          : [
                                "fixtures",
                                "historical_results",
                                "live_scores",
                                "team_statistics",
                                "expected_goals",
                              ].includes(name)
                            ? "Observed"
                            : "Provider lists"}
                    </dd>
                  </div>
                ))}
                <div>
                  <dt>The Odds API</dt>
                  <dd>
                    {describe(r.secondary?.status || "unverified")}
                    {r.secondary?.sport ? " · " + r.secondary.sport : ""}
                  </dd>
                </div>
                <div>
                  <dt>Prediction readiness</dt>
                  <dd>{r.prediction_readiness}</dd>
                </div>
              </dl>
              <button
                className="outline"
                disabled={!r.verified || busy}
                onClick={() => run("history/" + r.league + "/" + r.season)}
              >
                Sync season results
              </button>
            </details>
          ))}
          {rows.length > limit && (
            <button className="link mt-4" onClick={() => more((x) => x + 20)}>
              Show more seasons
            </button>
          )}
          <p className="caption">
            Observed capabilities require returned records. Team statistics and
            expected goals refer to individual match reports. Coverage flags
            describe the selected season. Results imports use provider quota.
          </p>
        </>
      )}
    </article>
  );
}
