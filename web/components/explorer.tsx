import { useState } from "react";
import { Search, Bookmark, Trash2 } from "lucide-react";
import {
  api,
  club,
  date,
  pct,
  search,
  leagues,
  type Analysis,
  type Fixture,
  type Save,
} from "./domain";
import { Select } from "./atoms";
type Props = {
  list: Fixture[];
  saved: Save[];
  open: (id: string) => void;
  short: boolean;
  save: (id: string, note?: string) => void;
};
export function Explorer({ list, saved, open, short, save }: Props) {
  const [query, q] = useState(""),
    [league, l] = useState(""),
    [season, s] = useState(""),
    [page, go] = useState(0);
  const [batch, setBatch] = useState<Analysis[]>([]),
    [error, setError] = useState("");
  const savedMap = new Map(saved.map((x) => [x.fixture, x]));
  const rows = search(
    short ? list.filter((x) => savedMap.has(x.id)) : list,
    league,
    season,
    query,
  );
  const start =
    Math.min(page, Math.max(0, Math.ceil(rows.length / 12) - 1)) * 12;
  const reset = () => {
    go(0);
    setBatch([]);
  };
  async function compare() {
    try {
      setBatch(
        await api<Analysis[]>("batch", {
          method: "POST",
          body: JSON.stringify({
            ids: rows.slice(start, start + 12).map((x) => x.id),
          }),
        }),
      );
      setError("");
    } catch {
      setError("Batch could not be loaded.");
    }
  }
  return (
    <>
      <p className="eyebrow">Historical forecasts</p>
      <h1>{short ? "Shortlist" : "Match explorer"}</h1>
      <div className="filters">
        <label className="search">
          <Search size={17} />
          <input
            aria-label="Find a team"
            placeholder="Find a team"
            value={query}
            onChange={(e) => {
              q(e.target.value);
              reset();
            }}
          />
        </label>
        <Select
          label="Competition"
          value={league}
          change={(x) => {
            l(x);
            reset();
          }}
          options={{ "": "All competitions", ...leagues }}
        />
        <Select
          label="Season"
          value={season}
          change={(x) => {
            s(x);
            reset();
          }}
          options={{
            "": "All seasons",
            "2024-25": "2024/25",
            "2023-24": "2023/24",
            "2022-23": "2022/23 · validation",
          }}
        />
      </div>
      <article>
        <div className="row mb-3">
          <h2>{rows.length.toLocaleString("en-US")} matches</h2>
          <button className="outline" disabled={!rows.length} onClick={compare}>
            Compare page
          </button>
        </div>
        {error && <p role="alert">{error}</p>}
        {batch.length > 0 && (
          <div className="notice">
            <div className="row">
              <b>Batch · Poisson regression</b>
              <button onClick={() => setBatch([])}>Close</button>
            </div>
            {batch.map((a) => (
              <div className="row py-2" key={a.snapshot.id}>
                <span>
                  {club(a.snapshot.home)} v {club(a.snapshot.away)}
                </span>
                <span>
                  Over 2.5　{pct(a.markets.over25)}　 BTTS　
                  {pct(a.markets.btts_yes)}
                </span>
              </div>
            ))}
          </div>
        )}
        {!rows.length ? (
          <p className="py-8 muted">
            {short && !saved.length
              ? "Save matches with the bookmark button to compare them here."
              : "No matching fixtures."}
          </p>
        ) : (
          <div className="scroll">
            <table>
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Home / Away</th>
                  <th>Home</th>
                  <th>Draw</th>
                  <th>Away</th>
                  <th>Save</th>
                </tr>
              </thead>
              <tbody>
                {rows.slice(start, start + 12).map((r) => (
                  <Row
                    key={r.id}
                    r={r}
                    item={savedMap.get(r.id)}
                    short={short}
                    open={open}
                    save={(id, note) => {
                      save(id, note);
                      setBatch([]);
                    }}
                  />
                ))}
              </tbody>
            </table>
          </div>
        )}
        <div className="row mt-4">
          <button
            className="outline"
            disabled={start === 0}
            onClick={() => {
              go(start / 12 - 1);
              setBatch([]);
            }}
          >
            Previous
          </button>
          <small>
            {rows.length ? start + 1 : 0}–{Math.min(rows.length, start + 12)} of{" "}
            {rows.length}
          </small>
          <button
            className="outline"
            disabled={start + 12 >= rows.length}
            onClick={() => {
              go(start / 12 + 1);
              setBatch([]);
            }}
          >
            Next
          </button>
        </div>
      </article>
      <p className="caption">
        1X2 · Regression forecasts at 24 hours before kickoff. The 2022/23
        season was used for validation.
      </p>
    </>
  );
}
function Row({
  r,
  item,
  short,
  save,
  open,
}: {
  r: Fixture;
  item?: Save;
  short: boolean;
  save: Props["save"];
  open: Props["open"];
}) {
  const [note, edit] = useState(item?.note || "");
  return (
    <>
      <tr>
        <td>
          {date(r.kickoff)}
          <small className="block">{leagues[r.league]}</small>
        </td>
        <td>
          <button className="link" onClick={() => open(r.id)}>
            {club(r.home)} <span className="muted">v</span> {club(r.away)}
          </button>
        </td>
        {r.p.map((x, i) => (
          <td key={i}>{pct(x)}</td>
        ))}
        <td>
          <button
            aria-label={(item ? "Remove " : "Save ") + r.home}
            onClick={() => save(r.id, item ? undefined : "")}
          >
            {short ? (
              <Trash2 size={18} />
            ) : (
              <Bookmark size={18} fill={item ? "currentColor" : "none"} />
            )}
          </button>
        </td>
      </tr>
      {short && item && (
        <tr>
          <td colSpan={6}>
            <div className="flex gap-2">
              <input
                className="note"
                aria-label={"Note for " + r.home}
                placeholder="Add a note"
                value={note}
                maxLength={280}
                onChange={(e) => edit(e.target.value)}
              />
              <button
                className="outline"
                disabled={item.note === note}
                onClick={() => save(r.id, note)}
              >
                Save note
              </button>
            </div>
          </td>
        </tr>
      )}
    </>
  );
}
