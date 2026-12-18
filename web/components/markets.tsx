import { useCallback, useEffect, useState } from "react";
import { ChartNoAxesColumn, RefreshCw } from "lucide-react";
import { api, pct } from "./domain";
import { instant, describe, type Job, type Match } from "./feed";
import { Select } from "./atoms";

type Sports = {
  blocker: string | null;
  job: Job | null;
  sports: { title: string; active: boolean; sport: string }[];
  reserved: number;
  limit: number;
  blocked_until: number | null;
  region: string;
  historical_enabled: boolean;
};
type Metric = {
  model_probability: number;
  market_probability: number;
  ev: number;
};
type Quote = {
  book: string;
  title: string;
  market: string;
  line: number | null;
  labels: string[];
  decimal: number[];
  fair: number[];
  implied: number[];
  updated: number;
  overround: number;
};
type Offer = Quote & {
  provider: string;
  fresh: boolean;
  captured: number;
  opening: { at: number; decimal: number[] } | null;
  comparison: Metric[] | null;
};
type RecordSet = {
  provider: string;
  endpoint: string;
  blocked: string | null;
  coverage: boolean | null;
  job: Job | null;
  fresh?: boolean;
  report?: {
    received: number;
    data: Record<string, string | number | null>[];
  } | null;
};
type Report = {
  coverage: Record<string, string>;
  now: number;
  endpoints: RecordSet[];
  quotes: Offer[];
  archive_quotes: Offer[];
  history: {
    provider: string;
    captured: number;
    received: number;
    archive: boolean;
    quotes: Quote[];
  }[];
  historical_enabled: boolean;
  candidate:
    | (Metric & {
        book: string;
        price: number;
        label: string;
        provider: string;
        quote_at: number;
        model_at: number;
        decision_at: number;
      })
    | null;
};
const source = (code: string) =>
  code === "api-football" ? "API-Football" : "The Odds API";
const labels: Record<string, string> = {
  standings: "Standings",
  home_stats: "Home team stats",
  away_stats: "Away team stats",
  injuries: "Injuries",
  lineups: "Starting lineups",
  odds: "Bookmaker prices",
  bookmakers: "Aggregated odds",
  h2h: "1X2",
  spreads: "Handicap",
  totals: "Over / Under",
};
const lineLabel = (q: Quote) =>
  labels[q.market] +
  (q.line === null
    ? ""
    : q.market === "spreads"
      ? " · Home " + (q.line > 0 ? "+" : "") + q.line
      : " · " + q.line);
const signed = (v: number) => (v > 0 ? "+" : "") + pct(v);

export function SportsCoverage({ updated }: { updated: () => void }) {
  const [data, set] = useState<Sports>(),
    [message, say] = useState(""),
    [busy, work] = useState(false);
  async function check(refresh = false) {
    work(true);
    say("");
    try {
      if (refresh) {
        const r = await api<{ result: string }>("markets/sports", {
          method: "POST",
        });
        say(describe(r.result));
        updated();
        window.dispatchEvent(new Event("sports-update"));
      }
      set(await api<Sports>("markets/sports"));
    } catch {
      say("Sports list unavailable. Try again.");
    } finally {
      work(false);
    }
  }
  useEffect(() => {
    check();
  }, []);
  return (
    <section className="provider-strip">
      <div className="row wrap">
        <div>
          <p className="eyebrow">Bookmaker coverage</p>
          <b>The Odds API</b>　
          <span className={"feed-pill " + (data?.sports.length ? "good" : "")}>
            {data?.blocker
              ? describe(data.blocker)
              : data?.sports.length
                ? data.sports.filter((r) => r.active).length +
                  " active soccer competitions"
                : "Unverified"}
          </span>
        </div>
        <button
          className="outline"
          disabled={busy || !!data?.blocker}
          onClick={() => check(!!data)}
        >
          <RefreshCw size={14} />
          {data ? "Verify sports" : "Retry"}
        </button>
      </div>
      <p className="caption">
        Last check · {instant(data?.job?.attempt ?? null)}{" "}
        {data?.job ? " · " + describe(data.job.result) : ""}{" "}
        {data
          ? " · " +
            data.region.toUpperCase() +
            " · " +
            data.reserved +
            " / " +
            data.limit +
            " credits reserved today"
          : ""}
      </p>
      <p className="caption">
        Indonesian odds remain disabled unless the authenticated sports list and
        competition mapping both confirm coverage.
      </p>
      {message && (
        <p role="status" className="caption">
          {message}
        </p>
      )}
      {data?.blocked_until && (
        <p className="caption">
          Requests paused until {instant(data.blocked_until)}
        </p>
      )}
      {!!data?.sports.length && (
        <details>
          <summary>Soccer competitions</summary>
          <div className="catalog-list">
            {data.sports.map((s) => (
              <p key={s.sport}>
                {s.title} · {s.sport} · {s.active ? "Active" : "Inactive"}
              </p>
            ))}
          </div>
        </details>
      )}
    </section>
  );
}

function ReportTable({
  data,
}: {
  data: Record<string, string | number | null>[];
}) {
  const cols = Object.keys(data[0] || {}).filter((k) => k !== "id");
  return (
    <div className="scroll">
      <table>
        <thead>
          <tr>
            {cols.map((k) => (
              <th key={k}>{k === "loses" ? "Losses" : k}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {data.map((row, i) => (
            <tr key={i}>
              {cols.map((k) => (
                <td key={k}>{row[k] ?? "—"}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
function Prices({
  data,
  now,
  stale,
}: {
  data: Report;
  now: number;
  stale: boolean;
}) {
  const [market, choose] = useState("");
  const names = [...new Set(data.quotes.map(lineLabel))];
  const valid = (q: Offer) => !stale && q.fresh && now - q.updated < 900;
  const rows = data.quotes
    .filter((q) => !market || lineLabel(q) === market)
    .sort(
      (a, b) =>
        lineLabel(a).localeCompare(lineLabel(b)) ||
        a.title.localeCompare(b.title),
    );
  const pick = data.candidate;
  return (
    <>
      <div className="row wrap mt-4">
        <h2>Bookmaker comparison</h2>
        {!!names.length && (
          <Select
            label="Market line"
            value={market}
            change={choose}
            options={{
              "": "All market lines",
              ...Object.fromEntries(names.map((k) => [k, k])),
            }}
          />
        )}
      </div>
      {!rows.length ? (
        <p className="caption">
          No complete prices for this selection. Check the provider status or
          try another market.
        </p>
      ) : (
        <>
          <div className="scroll">
            <table className="quote-grid">
              <thead>
                <tr>
                  <th>Bookmaker</th>
                  <th>Outcome</th>
                  <th>First seen</th>
                  <th>Latest</th>
                  <th>Overround</th>
                  <th>Fair market</th>
                  <th>Model</th>
                  <th>EV / unit</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((q) =>
                  q.labels.map((side, i) => (
                    <tr
                      key={[q.provider, q.book, lineLabel(q), side].join("|")}
                    >
                      {i === 0 && (
                        <td rowSpan={q.labels.length}>
                          <b>{q.title}</b>
                          <small className="block">
                            {source(q.provider)} · {lineLabel(q)}
                          </small>
                          <small className="block">
                            {valid(q) ? "Updated" : "Stale"} ·{" "}
                            {instant(q.updated)}
                          </small>
                          {q.opening && (
                            <small className="block">
                              First · {instant(q.opening.at)}
                            </small>
                          )}
                        </td>
                      )}
                      <td>{side}</td>
                      <td>{q.opening?.decimal[i] ?? "—"}</td>
                      <td>
                        <b>{q.decimal[i]}</b>
                      </td>
                      <td>{signed(q.overround)}</td>
                      <td>{pct(q.fair[i])}</td>
                      <td>
                        {valid(q) && q.comparison
                          ? pct(q.comparison[i].model_probability)
                          : "—"}
                      </td>
                      <td>
                        {valid(q) && q.comparison
                          ? signed(q.comparison[i].ev)
                          : "—"}
                      </td>
                    </tr>
                  )),
                )}
              </tbody>
            </table>
          </div>
          <p className="caption">
            Decimal prices · First seen is the earliest recorded price for this
            bookmaker and line. Fair market removes the margin within each
            complete set. For lines with refunds, these shares describe relative
            prices. EV uses the frozen 1X2 model and the latest price.
          </p>
          {pick && !stale && now - pick.quote_at < 900 ? (
            <div className="notice">
              <b>
                Highest estimated 1X2 EV · {pick.label} at {pick.price}
              </b>
              <p>
                {pick.book} · {source(pick.provider)} · Model{" "}
                {pct(pick.model_probability)} · Fair market{" "}
                {pct(pick.market_probability)} · EV {signed(pick.ev)}
              </p>
              <small>
                Forecast {instant(pick.model_at)} · Compared{" "}
                {instant(pick.decision_at)} · Estimates can be wrong.
              </small>
            </div>
          ) : (
            <p className="caption">
              No current positive-EV candidate with an eligible model and fresh
              price.
            </p>
          )}
        </>
      )}
      {!!data.history.length && (
        <details>
          <summary>Price snapshots ({data.history.length})</summary>
          {data.archive_quotes.some((q) => q.opening) && (
            <div className="notice">
              <b>Historical movement · First to last observed</b>
              {data.archive_quotes
                .filter((q) => q.opening)
                .map((q, i) => (
                  <p key={i}>
                    {q.title} · {lineLabel(q)} ·{" "}
                    {q.labels
                      .map(
                        (label, j) =>
                          label +
                          " " +
                          q.opening!.decimal[j] +
                          " → " +
                          q.decimal[j],
                      )
                      .join(" / ")}
                  </p>
                ))}
            </div>
          )}
          <div className="catalog-list">
            {data.history.map((s, i) => (
              <div key={i} className="my-3">
                <b>
                  {source(s.provider)} · {instant(s.captured)}
                  {s.archive ? " · Historical" : ""}
                </b>
                <small className="block">Received {instant(s.received)}</small>
                {s.quotes.map((q, j) => (
                  <p key={j}>
                    {q.title} · {lineLabel(q)} ·{" "}
                    {q.labels
                      .map((side, k) => side + " " + q.decimal[k])
                      .join(" / ")}
                  </p>
                ))}
                {!s.quotes.length && <p>No complete market</p>}
              </div>
            ))}
          </div>
        </details>
      )}
    </>
  );
}
export function MarketPanel({
  match: m,
  now,
  stale,
}: {
  match: Match;
  now: number;
  stale: boolean;
}) {
  const [open, toggle] = useState(false),
    [data, store] = useState<Report>(),
    [pending, work] = useState(""),
    [error, fail] = useState(""),
    [notice, say] = useState(""),
    [date, setDate] = useState("");
  const path = "markets/" + m.id;
  const read = useCallback(async () => {
    try {
      const r = await api<Report>(path, { cache: "no-store" });
      store(r);
      fail("");
    } catch {
      fail(
        "Provider details could not be refreshed. Cached prices may be stale.",
      );
    }
  }, [path]);
  useEffect(() => {
    if (!open) return;
    read();
    const timer = setInterval(() => {
      if (!document.hidden) read();
    }, 60000);
    window.addEventListener("sports-update", read);
    return () => {
      clearInterval(timer);
      window.removeEventListener("sports-update", read);
    };
  }, [open, read, m.snapshot?.created, m.synced]);
  async function request(kind: string) {
    work(kind);
    say("");
    try {
      const result = await api<{ result: string }>(path + "/" + kind, {
        method: "POST",
      });
      say(describe(result.result));
      await read();
    } catch {
      fail("Provider request failed. Reload the cache to try again.");
    } finally {
      work("");
    }
  }
  const at = date ? Math.floor(Date.parse(date + ":00+07:00") / 1000) : 0;
  const old = stale || !!error || now >= m.kickoff || !m.upcoming;
  return (
    <div className="market-area">
      <button
        className="link"
        aria-expanded={open}
        onClick={() => toggle((x) => !x)}
      >
        <ChartNoAxesColumn size={16} />
        {open ? "Hide markets & team data" : "Markets & team data"}
      </button>
      {open && (
        <section className="market-panel">
          <div className="row wrap">
            <div>
              <p className="eyebrow">Provider coverage</p>
              <b>
                {m.competition} · {m.season} · #{m.external_id}
              </b>
            </div>
            <button className="outline" onClick={read}>
              Reload cache
            </button>
          </div>
          {error && (
            <p role="alert" className="alert-feed">
              {error}
            </p>
          )}
          {!data && !error && <p role="status">Loading provider coverage…</p>}
          {data && (
            <>
              <p className="caption">
                Fetch uses the named provider’s quota. Aggregated odds reserve 3
                credits. Verify sports in Competition coverage first.
              </p>
              <dl className="capabilities">
                {Object.entries(data.coverage).map(([k, v]) => (
                  <div key={k}>
                    <dt>{k.replaceAll("_", " ")}</dt>
                    <dd>{describe(v)}</dd>
                  </div>
                ))}
              </dl>
              <div className="endpoint-grid">
                {data.endpoints.map((e) => (
                  <div key={e.endpoint}>
                    <div className="row">
                      <b>{labels[e.endpoint]}</b>
                      <button
                        className="link"
                        aria-label={"Fetch " + labels[e.endpoint]}
                        disabled={!!pending || !!e.blocked}
                        onClick={() => request(e.endpoint)}
                      >
                        {pending === e.endpoint ? "Fetching…" : "Fetch"}
                      </button>
                    </div>
                    <small>
                      {source(e.provider)} ·{" "}
                      {e.blocked
                        ? describe(e.blocked)
                        : e.job
                          ? describe(e.job.result)
                          : e.coverage
                            ? "Listed"
                            : "Unchecked"}
                    </small>
                    {e.job && (
                      <small className="block">
                        Last check · {instant(e.job.attempt)}
                      </small>
                    )}
                    {e.report && (
                      <details>
                        <summary>
                          {e.fresh && !error ? "View report" : "Stale report"} ·{" "}
                          {instant(e.report.received)}
                        </summary>
                        <ReportTable data={e.report.data} />
                      </details>
                    )}
                  </div>
                ))}
              </div>
              {notice && (
                <p role="status" className="notice">
                  {notice}
                </p>
              )}
              <Prices data={data} now={now} stale={old} />
              {data.historical_enabled && (
                <details>
                  <summary>Historical odds · The Odds API</summary>
                  <div className="filters">
                    <label>
                      Snapshot time (WIB){" "}
                      <input
                        className="note"
                        type="datetime-local"
                        value={date}
                        onChange={(e) => setDate(e.target.value)}
                      />
                    </label>
                    <button
                      className="outline"
                      disabled={
                        !!pending || !at || at >= Math.min(now, m.kickoff)
                      }
                      onClick={() => request("archive?at=" + at)}
                    >
                      Fetch archive · 30 credits
                    </button>
                  </div>
                </details>
              )}
            </>
          )}
        </section>
      )}
    </div>
  );
}

type Trial = {
  pairs: number;
  scored: number;
  min_past: number;
  min_test: number;
  metrics: Record<string, { log_loss: number; brier: number }> | null;
  blend_minus_model_log_loss: number | null;
};
export function MarketValidation() {
  const [data, set] = useState<{ sources: Record<string, Trial> }>(),
    [error, fail] = useState(false);
  useEffect(() => {
    api<{ sources: Record<string, Trial> }>("markets/validation")
      .then(set)
      .catch(() => fail(true));
  }, []);
  return (
    <article className="mt-5">
      <p className="eyebrow">Current forecasts · Separate evaluation</p>
      <h2>Do bookmaker prices improve the model?</h2>
      <p className="caption">
        The walk-forward test compares the frozen model, margin-adjusted 1X2
        prices and a blend. Only prices recorded by the forecast cutoff qualify.
        The blend weight uses previously completed fixtures.
      </p>
      {error && <p role="alert">Market evaluation unavailable.</p>}
      {data && (
        <div className="endpoint-grid">
          {Object.entries(data.sources).map(([name, r]) => (
            <div key={name}>
              <b>{source(name)}</b>
              <p className="caption">
                {r.pairs} paired forecasts · {r.scored} held out
              </p>
              {r.metrics ? (
                <>
                  <ReportTable
                    data={Object.entries(r.metrics).map(([method, score]) => ({
                      method,
                      "log loss": score.log_loss.toFixed(4),
                      Brier: score.brier.toFixed(4),
                    }))}
                  />
                  <p className="caption">
                    Blend minus model log loss ·{" "}
                    {r.blend_minus_model_log_loss?.toFixed(4)}. Lower is better.
                  </p>
                </>
              ) : (
                <p className="caption">
                  Insufficient data · Requires {r.min_past} earlier results and{" "}
                  {r.min_test} subsequent test cases.
                </p>
              )}
            </div>
          ))}
        </div>
      )}
    </article>
  );
}
