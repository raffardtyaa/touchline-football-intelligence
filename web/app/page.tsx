"use client";
import { useState, useEffect } from "react";
import {
  BookOpen,
  ChartNoAxesCombined,
  Bookmark,
  ScanLine,
  Rows3,
  Download,
  Database,
  Menu,
  X,
  Activity,
} from "lucide-react";
import {
  api,
  type Fixture,
  type Save,
  type Analysis,
} from "../components/domain";
import { Match } from "../components/analysis";
import { Explorer } from "../components/explorer";
import { Performance } from "../components/performance";
import { Research } from "../components/research";
const tabs = [
  ["Match analysis", ScanLine],
  ["Match explorer", Rows3],
  ["Shortlist", Bookmark],
  ["Backtest", ChartNoAxesCombined],
  ["Research evidence", BookOpen],
] as const;
export default function Dashboard() {
  const [tab, setTab] = useState(1),
    [nav, toggle] = useState(false),
    [id, setId] = useState("16796996a48a21a3"),
    [model, setModel] = useState("Regression");
  const [list, setList] = useState<Fixture[]>([]),
    [a, load] = useState<Analysis>(),
    [saved, keep] = useState<Save[]>([]),
    [error, warn] = useState("");
  useEffect(() => {
    api<{ matches: Fixture[] }>("history")
      .then((x) => setList(x.matches))
      .catch((e) => warn(e.message));
    api<Save[]>("shortlist")
      .then(keep)
      .catch((e) => warn(e.message));
  }, []);
  useEffect(() => {
    let active = true;
    api<Analysis>("matches/" + id + "?model=" + model)
      .then((x) => {
        if (active) load(x);
      })
      .catch((e) => {
        if (active) warn(e.message);
      });
    return () => {
      active = false;
    };
  }, [id, model]);
  function goto(i: number) {
    setTab(i);
    toggle(false);
    window.scrollTo(0, 0);
  }
  async function save(key: string, note?: string) {
    try {
      keep(
        await api<Save[]>(
          "shortlist/" + key,
          note == null
            ? { method: "DELETE" }
            : { method: "PUT", body: JSON.stringify({ note }) },
        ),
      );
      warn("");
    } catch {
      warn("Shortlist could not be saved.");
    }
  }
  const bookmarked = saved.some((x) => x.fixture === id);
  return (
    <>
      <div className="mobile">
        <Logo />
        <button aria-label="Open navigation" onClick={() => toggle(true)}>
          <Menu />
        </button>
      </div>
      {nav && (
        <button
          className="veil"
          aria-label="Close navigation"
          onClick={() => toggle(false)}
        />
      )}
      <aside className={nav ? "open" : ""}>
        <div className="row">
          <Logo />
          <button
            aria-label="Dismiss"
            className="dismiss"
            onClick={() => toggle(false)}
          >
            <X />
          </button>
        </div>
        <nav>
          {tabs.map(([label, Icon], i) => (
            <div key={label}>
              {[0, 3].includes(i) && (
                <p className="navlabel">
                  {i === 0 ? "Workspace" : "Evaluation"}
                </p>
              )}
              <button
                onClick={() => goto(i)}
                aria-current={tab === i ? "page" : undefined}
              >
                <Icon size={19} strokeWidth={1.8} />
                {label}
                {i === 2 && <span>{saved.length}</span>}
              </button>
            </div>
          ))}
        </nav>
        <div className="navbottom">
          <div className="source">
            <div className="flex items-center gap-2">
              <Database size={16} />
              OpenFootball
            </div>
            <p>Archive · 2 leagues · 5 seasons</p>
          </div>
          <a href="/v1/project" download>
            <Download size={16} /> Project files
          </a>
        </div>
      </aside>
      <main>
        <div className="sheet">
          <div className="crumb">
            <div className="flex gap-2 items-center">
              <Activity size={16} /> Football research <span>/</span>{" "}
              <b>{tabs[tab][0]}</b>
            </div>
            <div className="status">
              {tab === 1
                ? "Asia/Jakarta · WIB"
                : tab === 4
                  ? "Public evidence"
                  : "Historical data"}
            </div>
          </div>
          {error && (
            <div role="alert" className="notice">
              {error} <button onClick={() => location.reload()}>Reload</button>
            </div>
          )}
          {tab === 0 &&
            (a && a.snapshot.id === id ? (
              <Match
                key={id}
                a={a}
                model={model}
                setModel={setModel}
                saved={bookmarked}
                save={() => save(id, bookmarked ? undefined : "")}
                explore={() => goto(1)}
              />
            ) : (
              <p role="status">Loading forecast…</p>
            ))}
          {(tab === 1 || tab === 2) && (
            <Explorer
              key={tab}
              list={list}
              saved={saved}
              short={tab === 2}
              save={save}
              open={(key) => {
                setId(key);
                goto(0);
              }}
            />
          )}
          {tab === 3 && <Performance />}
          {tab === 4 && <Research />}
        </div>
      </main>
    </>
  );
}
function Logo() {
  return (
    <div className="logo">
      <svg
        width="31"
        height="32"
        viewBox="0 0 34 34"
        fill="currentColor"
        aria-hidden="true"
      >
        <path d="M1 4H33L30 11H18L10 30H3L11 11H1Z" />
        <path d="M21 14H29L22 30H14Z" />
      </svg>
      Touchline
    </div>
  );
}
