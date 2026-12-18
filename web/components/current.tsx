import { MarketPanel } from "./markets";
import {
  useEffect,
  useState,
  useCallback,
  useRef,
  type ReactNode,
} from "react";
import {
  CalendarDays,
  Radio,
  Flag,
  History,
  RefreshCw,
  Globe2,
  Search,
  Database,
  KeyRound,
  ArrowRight,
  Clock3,
  TriangleAlert,
} from "lucide-react";
import { api, countdown, inRange, pct, date, time } from "./domain";
import { Select } from "./atoms";
import {
  type Board,
  type Match,
  type Meta,
  type View,
  instant,
  options,
  states,
  describe,
} from "./feed";
import { Coverage } from "./coverage";

const tabs = [
  ["upcoming", "Upcoming", CalendarDays],
  ["live", "Live", Radio],
  ["finished", "Finished", Flag],
  ["history", "History", History],
] as const;
export function MatchExplorer({ history }: { history: ReactNode }) {
  const [view, show] = useState<View | "history">("upcoming"),
    [coverage, toggle] = useState(false);
  return (
    <>
      <div className="row wrap">
        <div>
          <p className="eyebrow">Fixtures & results</p>
          <h1>Match explorer</h1>
        </div>
        <button
          className="outline"
          aria-expanded={coverage}
          onClick={() => toggle((x) => !x)}
        >
          <Globe2 size={16} />
          {coverage ? "Hide coverage" : "Competition coverage"}
        </button>
      </div>
      {coverage && <Coverage />}
      <div className="match-tabs" role="group" aria-label="Fixture views">
        {tabs.map(([key, label, Icon]) => (
          <button
            key={key}
            aria-pressed={view === key}
            onClick={() => show(key)}
          >
            <Icon size={17} />
            {label}
          </button>
        ))}
      </div>
      {view === "history" ? (
        history
      ) : (
        <Current key={view} view={view} history={() => show("history")} />
      )}
    </>
  );
}
type RangeProps = {
  from: string;
  to: string;
  setFrom: (x: string) => void;
  setTo: (x: string) => void;
};
export function Dates({ from, to, setFrom, setTo }: RangeProps) {
  return (
    <>
      <label className="range">
        From
        <input
          type="date"
          aria-label="From date"
          max={to}
          value={from}
          onChange={(e) => setFrom(e.target.value)}
        />
      </label>
      <label className="range">
        To
        <input
          type="date"
          aria-label="To date"
          min={from}
          value={to}
          onChange={(e) => setTo(e.target.value)}
        />
      </label>
    </>
  );
}
function Current({ view, history }: { view: View; history: () => void }) {
  const [data, setData] = useState<Board>(),
    [error, warn] = useState(""),
    [feedback, notify] = useState(""),
    [busy, work] = useState(false);
  const [days, extend] = useState(""),
    [country, choose] = useState(""),
    [league, competition] = useState(""),
    [year, season] = useState(""),
    [status, filter] = useState(""),
    [team, find] = useState(""),
    [from, setFrom] = useState(""),
    [to, setTo] = useState(""),
    [limit, more] = useState(20);
  const [now, tick] = useState(0),
    serial = useRef(0),
    offset = useRef(0);
  const params = "?view=" + view + (days ? "&days=" + days : "");
  const load = useCallback(async () => {
    const request = ++serial.current;
    try {
      const updated = await api<Board>("current/fixtures" + params, {
        cache: "no-store",
      });
      if (request !== serial.current) return;
      setData(updated);
      offset.current = updated.meta.now * 1000 - Date.now();
      tick(Math.floor((Date.now() + offset.current) / 1000));
      warn("");
    } catch {
      if (request === serial.current)
        warn("Could not reach Touchline. Cached results may be stale.");
    }
  }, [params]);
  useEffect(() => {
    setData(undefined);
    warn("");
    notify("");
    load();
    const timer = setInterval(
      () => {
        if (!document.hidden) load();
      },
      view === "live" ? 30000 : 120000,
    );
    const clock = setInterval(
      () => tick(Math.floor((Date.now() + offset.current) / 1000)),
      1000,
    );
    const refresh = () => {
      tick(Math.floor((Date.now() + offset.current) / 1000));
      if (!document.hidden) load();
    };
    document.addEventListener("visibilitychange", refresh);
    return () => {
      serial.current++;
      clearInterval(timer);
      clearInterval(clock);
      document.removeEventListener("visibilitychange", refresh);
    };
  }, [load, view]);
  async function sync() {
    work(true);
    notify("");
    try {
      const result = await api<Record<string, string>>(
        "current/sync" + params,
        { method: "POST" },
      );
      notify([...new Set(Object.values(result))].map(describe).join(" · "));
      await load();
    } catch {
      warn("Refresh failed. Displaying the last available data.");
    } finally {
      work(false);
    }
  }
  const rows = data?.matches || [],
    meta = data?.meta;
  const candidates = rows.filter((x) => !country || x.country === country);
  const filtered = candidates.filter(
    (x) =>
      (!league || String(x.league) === league) &&
      (!year || String(x.season) === year) &&
      (!status || x.status === status) &&
      inRange(x.kickoff * 1000, from, to) &&
      (x.home + " " + x.away).toLowerCase().includes(team.trim().toLowerCase()),
  );
  const expired =
    view === "live" && !!meta?.last_success && now - meta.last_success >= 120;
  const stale = !!error || expired;
  const blocked = !!meta?.blocker;
  const disabled =
    busy || blocked || (!!meta?.blocked_until && meta.blocked_until > now);
  const reasons = meta?.jobs.filter((j) => j.result !== "ok") || [];
  const clear = () => {
    find("");
    choose("");
    competition("");
    season("");
    setFrom("");
    setTo("");
    filter("");
    more(20);
  };
  const scheduled = (x: Match) => x.upcoming && x.kickoff > now;
  const visible =
    view === "upcoming"
      ? filtered.filter((x) => (status && status !== "NS") || scheduled(x))
      : filtered;
  const changes = filtered.filter((x) => !scheduled(x));
  return (
    <section>
      <div className="feed-tools row wrap">
        <div className="flex items-center gap-3 flex-wrap">
          <Database size={17} />
          <strong>API-Football</strong>
          {meta && (
            <span
              className={
                "feed-pill " + (!stale && meta.state === "fresh" ? "good" : "")
              }
            >
              {stale
                ? "Stale"
                : meta.blocker
                  ? describe(meta.blocker)
                  : {
                      fresh: "Fresh",
                      partial: "Partial coverage",
                      stale: "Stale",
                      unverified: "No successful sync",
                      blocked: "Blocked",
                    }[meta.state]}
            </span>
          )}
        </div>
        <div className="flex items-center gap-2 flex-wrap">
          {view === "upcoming" && (
            <Select
              label="Sync window"
              value={days || String(data?.days || 7)}
              change={extend}
              options={{
                "7": "Next 7 days",
                "14": "Next 14 days",
                "30": "Next 30 days",
                ...(data ? { [data.days]: "Next " + data.days + " days" } : {}),
              }}
            />
          )}
          <button
            className="outline"
            onClick={error ? load : sync}
            disabled={!error && disabled}
          >
            <RefreshCw size={15} className={busy ? "animate-spin" : ""} />
            {busy ? "Refreshing…" : error ? "Retry" : "Refresh"}
          </button>
        </div>
      </div>
      {meta && <SyncDetails meta={meta} view={view} />}
      {feedback && (
        <p role="status" className="notice">
          {feedback}
        </p>
      )}
      {error && (
        <p role="alert" className="alert-feed">
          {error}
        </p>
      )}
      {reasons.length > 0 && (
        <p role="alert" className="alert-feed">
          Sync failed · {describe(reasons[0].result)} · Retry after{" "}
          {instant(reasons[0].next_at)}
        </p>
      )}
      {meta?.blocked_until && (
        <p className="caption">
          {meta.last_event && meta.last_event.result !== "ok"
            ? describe(meta.last_event.result) + " · "
            : ""}
          Provider requests paused until {instant(meta.blocked_until)}
        </p>
      )}
      <div className="filters live-filters">
        <label className="search">
          <Search size={17} />
          <input
            aria-label="Find a team"
            placeholder="Find a team"
            value={team}
            onChange={(e) => find(e.target.value)}
          />
        </label>
        <Select
          label="Country"
          value={country}
          change={(x) => {
            choose(x);
            competition("");
          }}
          options={options(
            rows.map((x) => x.country),
            "All countries",
          )}
        />
        <Select
          label="Competition"
          value={league}
          change={competition}
          options={{
            "": "All competitions",
            ...Object.fromEntries(
              candidates.map((r) => [
                r.league,
                r.competition + " · " + r.country,
              ]),
            ),
          }}
        />
        <Select
          label="Season"
          value={year}
          change={season}
          options={options(
            rows.map((x) => String(x.season)),
            "All seasons",
          )}
        />
        <Select
          label="Match status"
          value={status}
          change={filter}
          options={{
            "": "All statuses",
            ...Object.fromEntries(
              rows.map((x) => [x.status, states[x.status]]),
            ),
          }}
        />
        <div className="date-pair">
          <Dates from={from} to={to} setFrom={setFrom} setTo={setTo} />
        </div>
        <button className="link" onClick={clear}>
          Clear filters
        </button>
      </div>
      {!data && !error && <article role="status">Loading fixtures…</article>}
      {data && blocked && !rows.length && (
        <article className="empty-feed">
          <div className="key-icon">
            <KeyRound size={24} />
          </div>
          <h2>
            {meta?.blocker === "missing_key"
              ? "Connect API-Football"
              : "Check provider settings"}
          </h2>
          <p>
            Current fixtures and scores need an API key on the backend.{" "}
            {meta?.last_success
              ? "No cached matches for this view."
              : "No successful sync for this view yet."}{" "}
            The OpenFootball archive is available.
          </p>
          <button className="primary" onClick={history}>
            Explore history <ArrowRight size={16} />
          </button>
          <details>
            <summary>How to connect</summary>
            <p>
              Get a direct key from the{" "}
              <a
                href="https://dashboard.api-football.com/"
                rel="noreferrer"
                target="_blank"
              >
                API-Football dashboard
              </a>
              . Set the provider and key in the private backend environment.
              Restart Touchline, then refresh coverage and fixtures. Keep the
              key out of this page.
            </p>
          </details>
        </article>
      )}
      {data && (!blocked || rows.length > 0) && (
        <article>
          <div className="row wrap mb-4">
            <h2>
              {view === "live"
                ? stale || meta?.state !== "fresh"
                  ? "Last reported scores"
                  : "Match updates"
                : view === "finished"
                  ? "Recent results"
                  : status
                    ? states[status]
                    : "Scheduled matches"}
            </h2>
            <small>Asia/Jakarta · WIB</small>
          </div>
          {!visible.length && (
            <p className="muted">
              {rows.length
                ? "No matches for this selection."
                : stale || meta?.state !== "fresh"
                  ? "Coverage is incomplete. Refresh to check for fixtures."
                  : "The provider returned no matching fixtures for this window. Check access, dates and coverage."}
            </p>
          )}
          {visible.slice(0, limit).map((x) => (
            <FixtureCard
              key={x.id}
              match={x}
              view={view}
              now={now}
              stale={stale}
              reload={load}
            />
          ))}
          {visible.length > limit && (
            <button className="link mt-4" onClick={() => more((x) => x + 20)}>
              Show more matches
            </button>
          )}
          {view === "upcoming" && !status && changes.length > 0 && (
            <details>
              <summary>
                Schedule changes & unconfirmed fixtures ({changes.length})
              </summary>
              {changes.map((x) => (
                <FixtureCard
                  key={x.id}
                  match={x}
                  view={view}
                  now={now}
                  stale={stale}
                  reload={load}
                />
              ))}
            </details>
          )}
        </article>
      )}
      <p className="caption flex items-center gap-2">
        <Clock3 size={15} />
        {view === "live"
          ? "Scores expire after 2 minutes. Provider updates may be delayed."
          : view === "upcoming"
            ? "Today and the selected number of days ahead, in Jakarta time. Refresh to fetch missing dates."
            : "Today and the previous two days by kickoff, in Jakarta time."}
      </p>
    </section>
  );
}

function SyncDetails({ meta, view }: { meta: Meta; view: View }) {
  const job = [...meta.jobs].sort((a, b) => b.attempt - a.attempt)[0];
  return (
    <details className="feed-log">
      <summary>
        Last successful sync · {instant(meta.last_success)}　·　
        {meta.worker ? "Scheduler active" : "Scheduler inactive"}
      </summary>
      <div className="notice">
        <p>
          {meta.fresh} of {meta.expected} checks fresh · {meta.requests_today}{" "}
          of {meta.limit} requests used in this quota day
        </p>
        <p>
          Last check ·{" "}
          {job ? instant(job.attempt) + " · " + describe(job.result) : "Never"}{" "}
          · Worker heartbeat · {instant(meta.heartbeat)}
        </p>
        {meta.last_event && (
          <p>
            Latest provider job · {meta.last_event.scope} ·{" "}
            {describe(meta.last_event.result)} · {instant(meta.last_event.at)}
          </p>
        )}
        {view === "live" && (
          <p>Polling interval · {Math.round(meta.live_interval / 60)} min</p>
        )}
        {meta.jobs.map((j) => (
          <p key={j.scope}>
            {j.scope} · {describe(j.result)} · {instant(j.attempt)} · {j.rows}{" "}
            records
          </p>
        ))}
      </div>
    </details>
  );
}

function FixtureCard({
  match: m,
  view,
  now,
  stale,
  reload,
}: {
  match: Match;
  view: View;
  now: number;
  stale: boolean;
  reload: () => Promise<void>;
}) {
  const [notice, say] = useState(""),
    [processing, set] = useState(false);
  const isStale =
    stale || !m.fresh || (view === "live" && now - m.synced >= 120);
  const live = !isStale && m.as_live;
  const scheduled = m.upcoming && m.kickoff > now;
  const snapshot = m.snapshot;
  async function action(task: string) {
    set(true);
    say("");
    try {
      const r = await api<{ reason?: string; result?: string }>(
        "current/" + task + "/" + m.id,
        { method: "POST" },
      );
      if (r.reason || r.result) say(describe(r.reason || r.result || ""));
      await reload();
    } catch {
      say("Could not complete this request. Please retry.");
    } finally {
      set(false);
    }
  }
  return (
    <div className="fixture-card">
      <div className="row wrap">
        <p className="eyebrow">
          {m.country} · {m.competition} · {m.season}
        </p>
        {isStale ? (
          <small className="flex items-center gap-1">
            <TriangleAlert size={14} />
            Stale · Last reported
          </small>
        ) : (
          <small>Updated {instant(m.synced)}</small>
        )}
      </div>
      <div className="fixture-grid">
        <div>
          {date(m.kickoff * 1000)}
          <small className="block">{time(m.kickoff * 1000)}</small>
        </div>
        <div>
          <strong>{m.home}</strong>
          <span className="muted"> v </span>
          <strong>{m.away}</strong>
        </div>
        <div>
          {view === "upcoming" ? (
            scheduled && !isStale ? (
              countdown(m.kickoff - now)
            ) : (
              "—"
            )
          ) : (
            <strong>
              {m.home_score ?? "–"} : {m.away_score ?? "–"}
            </strong>
          )}
        </div>
        <div>
          <span className={"feed-pill " + (live ? "good" : "neutral")}>
            {live ? "Live · " : ""}
            {states[m.status]}
            {view === "live" && m.elapsed != null
              ? " · " + m.elapsed + "′"
              : ""}
          </span>
        </div>
      </div>
      {isStale && <small>Last update {instant(m.synced)}</small>}
      {view === "upcoming" && !snapshot && (
        <div className="caption">
          {scheduled && m.availability === "Check eligibility" && !isStale ? (
            <button
              disabled={processing}
              className="outline"
              onClick={() => action("predict")}
            >
              Check & save forecast
            </button>
          ) : (
            <span>
              Analysis ·{" "}
              {isStale
                ? "Refresh required"
                : !scheduled
                  ? "Schedule unconfirmed"
                  : m.availability}
            </span>
          )}
        </div>
      )}
      {snapshot && (
        <div className="notice">
          <strong>Independent · {snapshot.prediction.model}</strong> ·{" "}
          {snapshot.version}
          <p>
            Home {pct(snapshot.prediction.p[0])}　Draw{" "}
            {pct(snapshot.prediction.p[1])}　Away{" "}
            {pct(snapshot.prediction.p[2])}
          </p>
          <p>
            Saved {instant(snapshot.created)} · {snapshot.prediction.prior}{" "}
            earlier results · Excludes {snapshot.prediction.excluded.join(", ")}
          </p>
          {snapshot.evaluation && (
            <p>
              Outcome · {snapshot.evaluation.outcome} · Log loss{" "}
              {snapshot.evaluation.log_loss.toFixed(3)}
            </p>
          )}
        </div>
      )}
      {view === "finished" && !snapshot?.evaluation && (
        <p className="caption">Prediction evaluation unavailable</p>
      )}
      {view === "finished" && m.stats_available && !m.statistics && (
        <button
          className="outline mt-3"
          disabled={processing || isStale}
          onClick={() => action("statistics")}
        >
          Load match statistics
        </button>
      )}
      {m.statistics && (
        <details>
          <summary>Match statistics · {instant(m.stats_at)}</summary>
          {[m.home_id, m.away_id].map((key, index) => (
            <div key={key} className="caption">
              <b>{index === 0 ? m.home : m.away}</b> ·{" "}
              {Object.entries(m.statistics?.[key] || {})
                .map(([k, v]) => k + " " + v)
                .join(" · ") || "No data"}
            </div>
          ))}
        </details>
      )}
      {notice && (
        <p className="notice" role="status">
          {notice}
        </p>
      )}
      <MarketPanel
        key={[m.id, m.home_id, m.away_id, m.kickoff].join("-")}
        match={m}
        now={now}
        stale={isStale}
      />
      <details>
        <summary>Fixture details</summary>
        <p className="caption">
          API-Football #{m.external_id} · {m.status} · Synced{" "}
          {instant(m.synced)} · Source update{" "}
          {m.updated ? instant(m.updated) : "unknown"}
        </p>
        {m.original !== m.kickoff && (
          <p className="caption">Original kickoff · {instant(m.original)}</p>
        )}
        {view === "finished" && (
          <p className="caption">
            Completed ·{" "}
            {m.completed ? instant(m.completed) : "time unavailable"}
          </p>
        )}
        {m.missing.length > 0 && (
          <p className="caption">
            Missing · {m.missing.map(describe).join(", ")}
          </p>
        )}
      </details>
    </div>
  );
}
