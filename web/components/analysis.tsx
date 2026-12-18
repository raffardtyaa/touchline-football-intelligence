import { useState } from "react";
import {
  Bookmark,
  CalendarDays,
  Eye,
  EyeOff,
  Clock3,
  ArrowLeftRight,
  Check,
} from "lucide-react";
import { type Analysis, club, code, date, time, leagues, pct } from "./domain";
import { Select, Badge, Form, Title } from "./atoms";
function Pitch() {
  return (
    <svg
      className="pitch"
      preserveAspectRatio="none"
      viewBox="0 0 1000 270"
      aria-hidden="true"
    >
      <defs>
        <pattern
          id="turf"
          width="142"
          height="270"
          patternUnits="userSpaceOnUse"
        >
          <rect width="71" height="270" fill="#fff" opacity=".032" />
        </pattern>
        <filter id="noise">
          <feTurbulence
            type="fractalNoise"
            baseFrequency=".67"
            numOctaves="3"
            stitchTiles="stitch"
          />
        </filter>
      </defs>
      <path fill="url(#turf)" d="M0 0H1000V270H0Z" />
      <rect width="100%" height="100%" filter="url(#noise)" opacity=".12" />
      <g stroke="white" strokeWidth="1.3" opacity=".18" fill="none">
        <path d="M500 0V270M0 39H119V231H0M0 89H46V181H0 M1000 39H881V231H1000M1000 89H954V181H1000 M119 86Q168 135 119 184 M881 86Q832 135 881 184" />
        <circle cx="500" cy="135" r="81" />
        <circle cx="88" cy="135" r="2" />
        <circle cx="912" cy="135" r="2" />
      </g>
    </svg>
  );
}
function Goals({ a }: { a: Analysis }) {
  const [h, v] = a.snapshot.forecasts[a.model].xg!;
  return (
    <article>
      <Title title="Expected goals" info="xG" />
      <div className="row">
        <strong className="big">{h.toFixed(2)}</strong>
        <small>Total · {(h + v).toFixed(2)}</small>
        <strong className="big">{v.toFixed(2)}</strong>
      </div>
      <div className="bar">
        <i style={{ width: pct(h / (h + v)) }} />
        <i className="away grow" />
      </div>
      <div className="row muted">
        <span>{club(a.snapshot.home)}</span>
        <span>{club(a.snapshot.away)}</span>
      </div>
    </article>
  );
}
export function Match({
  a,
  saved,
  save,
  explore,
  model,
  setModel,
}: {
  a: Analysis;
  saved: boolean;
  save: () => void;
  explore: () => void;
  model: string;
  setModel: (x: string) => void;
}) {
  const [reveal, setReveal] = useState(false),
    [line, setLine] = useState("25");
  const r = a.snapshot,
    p = r.forecasts[a.model].p,
    m = a.markets;
  const labels = [club(r.home), "Draw", club(r.away)];
  const max = Math.max(...a.matrix.flat());
  return (
    <>
      <div className="row wrap mb-5">
        <div>
          <p className="eyebrow">Independent predictor</p>
          <h1>Match analysis</h1>
        </div>
        <div className="flex gap-2 flex-wrap">
          <Select
            label="Forecast model"
            value={model}
            change={setModel}
            options={{
              Regression: "Poisson regression",
              Poisson: "Team Poisson",
              "Dixon-Coles": "Dixon-Coles",
              Elo: "Elo",
              Boosting: "Boosting",
              Venue: "Venue baseline",
              Neutral: "Neutral baseline",
            }}
          />
          <button className="primary" onClick={explore}>
            <ArrowLeftRight size={16} /> Change match
          </button>
        </div>
      </div>
      <section className="hero">
        <Pitch />
        <header className="row">
          <div className="flex items-center gap-2">
            <span className="flag" aria-hidden="true">
              {r.league === "en.1" ? "🏴󠁧󠁢󠁥󠁮󠁧󠁿" : "🇩🇪"}
            </span>
            {leagues[r.league]}{" "}
            <span className="season">/　{r.season.replace("-", "/")}</span>
          </div>
          <button className="glass" onClick={save} aria-pressed={saved}>
            {saved ? <Check size={16} /> : <Bookmark size={16} />}{" "}
            {saved ? "Saved" : "Shortlist"}
          </button>
        </header>
        <div className="clubs">
          {a.teams.map((t, i) => (
            <div key={i} className={"team side" + i}>
              <Badge name={t.name} away={i === 1} />
              <h2>{club(t.name)}</h2>
              <Form form={t.form} />
            </div>
          ))}
          <div className="fixture">
            <span className="vs">{reveal ? a.actual.join(" – ") : "VS"}</span>
            <span>{date(r.kickoff)}</span>
            <span>{reveal ? "Full time" : time(r.kickoff)}</span>
          </div>
        </div>
        <footer className="row">
          <span className="inline-flex items-center gap-2">
            <Clock3 size={14} /> Forecast · 24h before kickoff
          </span>
          <button onClick={() => setReveal(!reveal)}>
            {reveal ? <EyeOff size={15} /> : <Eye size={15} />}
            {reveal ? "Hide result" : "Show result"}
          </button>
        </footer>
      </section>
      <div className="grid2">
        <article>
          <Title title="Match probabilities" info="1X2" />
          <div className="row">
            {p.map((x, i) => (
              <strong key={i} className={"big color" + i}>
                {pct(x)}
              </strong>
            ))}
          </div>
          <div className="bar">
            {p.map((x, i) => (
              <i
                key={i}
                className={["", "draw", "away"][i]}
                style={{ flex: x }}
              />
            ))}
          </div>
          <div className="row muted">
            {labels.map((x, i) => (
              <span key={i}>{x}</span>
            ))}
          </div>
        </article>
        <Goals a={a} />
        <article className="scores">
          <Title title="Correct score" info="Probability per scoreline" />
          <div className="row muted mb-3">
            <span>{code(r.home)} ↓</span>
            <span>{code(r.away)} →</span>
          </div>
          <div className="matrix">
            <b />
            {a.matrix.map((_, i) => (
              <b key={i}>{i}</b>
            ))}
            {a.matrix.map((row, i) => (
              <div className="contents" key={i}>
                <b>{i}</b>
                {row.map((v, j) => (
                  <span
                    title={i + " – " + j + "  ·  " + (v * 100).toFixed(3) + "%"}
                    key={j}
                    style={{
                      background:
                        "color-mix(in srgb,#087756 " +
                        (v / max) * 100 +
                        "%,#eff5f2)",
                      color: v / max > 0.61 ? "white" : "#144638",
                    }}
                  >
                    {v < 0.0005 ? "<0.1" : (v * 100).toFixed(1)}
                  </span>
                ))}
              </div>
            ))}
          </div>
          <p className="caption">
            Values in % · {pct(a.outside)} outside the grid
          </p>
        </article>
        <div className="stack">
          <article>
            <div className="row">
              <h2>Total goals</h2>
              <Select
                label="Goals line"
                value={line}
                options={{
                  "05": "0.5 goals",
                  "15": "1.5 goals",
                  "25": "2.5 goals",
                  "35": "3.5 goals",
                }}
                change={setLine}
              />
            </div>
            <Binary yes="Over" no="Under" value={m["over" + line]} />
          </article>
          <article>
            <h2>Both teams to score</h2>
            <Binary yes="Yes" no="No" value={m.btts_yes} />
          </article>
        </div>
      </div>
      <article>
        <Title title="Team analysis" info="Prior 730 days" />
        <div className="scroll">
          <table>
            <thead>
              <tr>
                <th>Club</th>
                <th>Role</th>
                <th>Played</th>
                <th>Scored</th>
                <th>Conceded</th>
                <th>Per game</th>
              </tr>
            </thead>
            <tbody>
              {a.teams.flatMap((t) =>
                (["home", "away"] as const).map((side) => {
                  const s = t[side];
                  return (
                    <tr key={t.name + side}>
                      <td>{club(t.name)}</td>
                      <td>{side}</td>
                      <td>{s.played}</td>
                      <td>{s.gf}</td>
                      <td>{s.ga}</td>
                      <td>{s.played ? (s.gf / s.played).toFixed(2) : "—"}</td>
                    </tr>
                  );
                }),
              )}
            </tbody>
          </table>
        </div>
      </article>
      <article>
        <Title title="Model comparison" info="Same fixture and cutoff" />
        <div className="scroll">
          <table>
            <thead>
              <tr>
                <th>Model</th>
                <th>{code(r.home)}</th>
                <th>Draw</th>
                <th>{code(r.away)}</th>
                <th>xG pair</th>
                <th>BTTS</th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(r.forecasts).map(([name, out]) => (
                <tr key={name} className={name === a.model ? "accentRow" : ""}>
                  <td>{name}</td>
                  {out.p.map((v, i) => (
                    <td key={i}>{pct(v)}</td>
                  ))}
                  <td>{out.xg?.map((v) => v.toFixed(2)).join(" / ") || "—"}</td>
                  <td>{out.btts != null ? pct(out.btts) : "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </article>
      <p className="caption flex items-center gap-2">
        <CalendarDays size={14} />
        Simulated {date(r.as_of)} · {time(r.as_of)} · {r.prior_n} prior matches
        · OpenFootball · {r.version}
      </p>
    </>
  );
}
function Binary({
  yes,
  no,
  value,
}: {
  yes: string;
  no: string;
  value: number;
}) {
  return (
    <>
      <div className="row mt-5">
        <span>
          {yes} <b>{pct(value)}</b>
        </span>
        <span>
          {no} <b>{pct(1 - value)}</b>
        </span>
      </div>
      <div className="bar">
        <i style={{ flex: value }} />
        <i className="draw" style={{ flex: 1 - value }} />
      </div>
    </>
  );
}
