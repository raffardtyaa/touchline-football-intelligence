import { useEffect, useState } from "react";
import { api, pct } from "./domain";
import { Select, Title } from "./atoms";
type Candidate = {
  metrics: { mae_pp: number; maximum: number; within_display: number };
  estimate: Record<string, number>;
};
type ResearchData = {
  observed: { output_fields: { probabilities: Record<string, number> } };
  reconstruction: Record<string, Candidate>;
  fixtures: {
    observation_id: string;
    competition: string;
    home_team: string;
    away_team: string;
  }[];
  guest: {
    active: string;
    locked_card_mode: string;
    bands: Record<string, number[]>;
  };
};
export function Research() {
  const [mode, choose] = useState("Seimbang"),
    [data, set] = useState<ResearchData>(),
    [failed, fail] = useState(false);
  const [h, home] = useState(3.1),
    [a, away] = useState(1),
    [scenario, show] = useState<Record<string, number>>();
  useEffect(() => {
    let live = true;
    api<ResearchData>("research?mode=" + mode)
      .then((x) => {
        if (live) set(x);
      })
      .catch(() => {
        if (live) fail(true);
      });
    return () => {
      live = false;
    };
  }, [mode]);
  async function calculate() {
    try {
      const value = await api<{ probabilities: Record<string, number> }>(
        "conditional",
        { method: "POST", body: JSON.stringify({ home: h, away: a }) },
      );
      show(value.probabilities);
    } catch {
      fail(true);
    }
  }
  if (failed) return <p role="alert">Could not load research data.</p>;
  if (!data) return <p>Loading evidence…</p>;
  return (
    <>
      <p className="eyebrow">Behavioral reconstruction</p>
      <h1>Research evidence</h1>
      <article className="mt-5">
        <Title title="Barcelona v Real Sociedad" info="E09 · Public example" />
        <p className="prose">
          The{" "}
          <a href="https://taqtiq.dev/harga" target="_blank" rel="noreferrer">
            public manual card
          </a>{" "}
          showed 3.10 and 1.00 expected goals. At those rates, independent
          Poisson reproduces 21 displayed fields within rounding. They describe
          one illustration. There are no verified live forecasts in this study.
        </p>
        <div className="scroll">
          <table>
            <thead>
              <tr>
                <th>Conditional model</th>
                <th>Within ±0.05 pp</th>
                <th>MAE (pp)</th>
                <th>Max (pp)</th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(data.reconstruction).map(([name, m]) => (
                <tr key={name}>
                  <td>{name}</td>
                  <td>{m.metrics.within_display} / 21</td>
                  <td>{m.metrics.mae_pp.toFixed(4)}</td>
                  <td>{(100 * m.metrics.maximum).toFixed(4)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <details>
          <summary>All observed probabilities and estimates</summary>
          <table>
            <thead>
              <tr>
                <th>Field</th>
                <th>Card</th>
                <th>Poisson</th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(data.observed.output_fields.probabilities).map(
                ([name, p]) => (
                  <tr key={name}>
                    <td>{name.replaceAll("_", " ")}</td>
                    <td>{pct(p)}</td>
                    <td>
                      {(
                        100 * data.reconstruction.Independent.estimate[name]
                      ).toFixed(3)}
                      %
                    </td>
                  </tr>
                ),
              )}
            </tbody>
          </table>
        </details>
      </article>
      <article>
        <Title title="Conditional experiment" info="Independent simulation" />
        <div className="filters">
          {[
            ["Home xG", h, home],
            ["Away xG", a, away],
          ].map((t, i) => (
            <label key={i}>
              {String(t[0])}{" "}
              <input
                type="range"
                min="0"
                max="6"
                step=".05"
                value={Number(t[1])}
                onChange={(e) => {
                  (i ? away : home)(+e.target.value);
                  show(undefined);
                }}
              />{" "}
              {Number(t[1]).toFixed(2)}
            </label>
          ))}
          <button className="primary" onClick={calculate}>
            Calculate
          </button>
        </div>
        {scenario && (
          <p className="notice" role="status">
            Home win {pct(scenario.home)} · Over 2.5 {pct(scenario.over25)} ·
            Both events {pct(scenario.home_over25)}
          </p>
        )}
        <p className="caption">
          Inputs are assumed scoring rates. The source of TAQTIQ’s xG and its
          ranking rules remain unknown.
        </p>
      </article>
      <article>
        <div className="row mb-4">
          <h2>Guest mode experiment</h2>
          <Select
            label="Public mode"
            value={mode}
            change={choose}
            options={{ Aman: "Aman", Seimbang: "Seimbang", Berani: "Berani" }}
          />
        </div>
        <p className="prose">
          E05 · Active panel {data.guest.active} (
          {data.guest.bands[data.guest.active]
            .map((x) => Math.round(x * 100) + "%")
            .join("–")}
          ). Locked cards stayed on {data.guest.locked_card_mode}. The same 24
          fixtures appeared in every state. The displayed ranges do not
          establish selection thresholds.
        </p>
        <details>
          <summary>Public fixture list · 18 Dec 2026</summary>
          {data.fixtures.map((f) => (
            <div className="row py-2" key={f.observation_id}>
              <span>
                {f.home_team} v {f.away_team}
              </span>
              <small>{f.competition}</small>
            </div>
          ))}
        </details>
      </article>
      <a className="primary inline-flex" href="/v1/project" download>
        Download source and evidence
      </a>
    </>
  );
}
