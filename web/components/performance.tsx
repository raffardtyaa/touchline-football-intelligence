import { MarketValidation } from "./markets";
import { useEffect, useState } from "react";
import { api, pct } from "./domain";
import { Select, Title } from "./atoms";
type Bin = {
  predicted: number;
  observed: number;
  n: number;
  wilson95: number[];
};
type Metrics = {
  accuracy: number;
  brier: number;
  log_loss: number;
  goal_mae?: number;
  btts_brier?: number;
  calibration: Record<string, Bin[]>;
};
type Report = {
  available: string[];
  n: number;
  models: Record<string, Metrics>;
  selected: string;
};
export function Performance() {
  const [group, choose] = useState("overall"),
    [report, setReport] = useState<Report>(),
    [key, setKey] = useState("home"),
    [failed, fail] = useState(false);
  useEffect(() => {
    let active = true;
    api<Report>("performance?group=" + encodeURIComponent(group))
      .then((x) => {
        if (active) {
          setReport(x);
          fail(false);
        }
      })
      .catch(() => {
        if (active) fail(true);
      });
    return () => {
      active = false;
    };
  }, [group]);
  const selected = report?.models[report.selected],
    bins = selected?.calibration[key] || [];
  return (
    <>
      <p className="eyebrow">Independent predictor · Held-out results</p>
      <div className="row mb-5 wrap">
        <h1>Backtest</h1>
        {report && (
          <Select
            label="Test group"
            value={group}
            change={choose}
            options={Object.fromEntries(
              report.available.map((v) => [
                v,
                v
                  .replace("overall", "All test matches")
                  .replace("en.1", "Premier League")
                  .replace("de.1", "Bundesliga"),
              ]),
            )}
          />
        )}
      </div>
      {failed ? (
        <p role="alert">Could not load the test group.</p>
      ) : report && selected ? (
        <>
          <div className="stats">
            {[
              ["Matches", report.n.toLocaleString("en-US")],
              ["Log loss", selected.log_loss.toFixed(4)],
              ["Brier score", selected.brier.toFixed(4)],
              ["Top class correct", pct(selected.accuracy)],
            ].map(([label, val]) => (
              <article key={label}>
                <small>{label}</small>
                <div className="big">{val}</div>
              </article>
            ))}
          </div>
          <article>
            <Title title="Candidate comparison" info="Lower loss is better" />
            <div className="scroll">
              <table>
                <thead>
                  <tr>
                    <th>Candidate</th>
                    <th>Log loss</th>
                    <th>Brier</th>
                    <th>Accuracy</th>
                    <th>Goal MAE</th>
                    <th>BTTS Brier</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(report.models)
                    .sort((a, b) => a[1].log_loss - b[1].log_loss)
                    .map(([name, m]) => (
                      <tr
                        key={name}
                        className={name === report.selected ? "accentRow" : ""}
                      >
                        <td>
                          {name}
                          {name === report.selected ? " · selected" : ""}
                        </td>
                        <td>{m.log_loss.toFixed(4)}</td>
                        <td>{m.brier.toFixed(4)}</td>
                        <td>{pct(m.accuracy)}</td>
                        <td>{m.goal_mae?.toFixed(3) ?? "—"}</td>
                        <td>{m.btts_brier?.toFixed(4) ?? "—"}</td>
                      </tr>
                    ))}
                </tbody>
              </table>
            </div>
            <p className="caption">
              Selection used 686 validation matches from 2022/23. The two test
              seasons were scored in chronological order.
            </p>
          </article>
          <article>
            <div className="row">
              <h2>Regression calibration</h2>
              <Select
                label="Calibration outcome"
                value={key}
                change={setKey}
                options={{
                  home: "Home win",
                  draw: "Draw",
                  away: "Away win",
                  btts: "Both score",
                }}
              />
            </div>
            <div className="grid2">
              <svg
                role="img"
                aria-label="Forecast probability horizontally versus observed frequency vertically"
                viewBox="-27 -10 245 242"
                className="w-full max-w-96 mx-auto"
              >
                <path d="M0 0V200H200" stroke="#849c91" fill="none" />
                <path d="M0 200L200 0" stroke="#849c91" strokeDasharray="4 4" />
                {[0, 50, 100, 150, 200].map((x) => (
                  <g key={x} fontSize={8} textAnchor="middle">
                    <text x={x} y={214}>
                      {x / 2}%
                    </text>
                    <text x={-14} y={203 - x}>
                      {x / 2}%
                    </text>
                  </g>
                ))}
                {bins.map((b) => (
                  <g key={b.predicted}>
                    <path
                      stroke="#63c29c"
                      d={
                        "M" +
                        200 * b.predicted +
                        " " +
                        200 * (1 - b.wilson95[1]) +
                        "V" +
                        200 * (1 - b.wilson95[0])
                      }
                    />
                    <circle
                      cx={b.predicted * 200}
                      cy={(1 - b.observed) * 200}
                      r="3"
                      fill="#076753"
                    />
                  </g>
                ))}
              </svg>
              <div>
                <table>
                  <thead>
                    <tr>
                      <th>Predicted</th>
                      <th>Observed</th>
                      <th>Matches</th>
                    </tr>
                  </thead>
                  <tbody>
                    {bins.map((b) => (
                      <tr key={b.predicted}>
                        <td>{pct(b.predicted)}</td>
                        <td>{pct(b.observed)}</td>
                        <td>{b.n}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
            <p className="caption">
              The diagonal marks perfect calibration. Vertical bars show 95%
              Wilson intervals. Archive publication times were unavailable, so
              prior results enter after an assumed 48-hour delay.
            </p>
          </article>
          <MarketValidation />
        </>
      ) : (
        <p>Loading results…</p>
      )}
    </>
  );
}
