export const leagues: Record<string, string> = {
  "en.1": "Premier League",
  "de.1": "Bundesliga",
};
export type Fixture = {
  id: string;
  season: string;
  kickoff: string;
  as_of: string;
  league: string;
  home: string;
  away: string;
  actual: number[];
  p: number[];
  version: string;
};
export type Output = { p: number[]; xg?: number[]; btts?: number };
type Split = { played: number; gf: number; ga: number };
export type Analysis = {
  model: string;
  snapshot: Omit<Fixture, "actual" | "p"> & {
    forecasts: Record<string, Output>;
    latest_available: string;
    prior_n: number;
  };
  markets: Record<string, number>;
  teams: { name: string; form: string[]; home: Split; away: Split }[];
  matrix: number[][];
  outside: number;
  actual: number[];
};
export type Save = { fixture: string; saved_at: string; note: string };
export const pct = (x: number) => (100 * x).toFixed(1) + "%";
const zone = "Asia/Jakarta";
const dayFormat = new Intl.DateTimeFormat("en-GB", {
  day: "numeric",
  month: "short",
  year: "numeric",
  timeZone: zone,
});
const clockFormat = new Intl.DateTimeFormat("en-GB", {
  hour: "2-digit",
  minute: "2-digit",
  hourCycle: "h23",
  timeZone: zone,
});
const isoFormat = new Intl.DateTimeFormat("sv-SE", { timeZone: zone });
export const date = (x: string | number) => dayFormat.format(new Date(x));
export const time = (x: string | number) =>
  clockFormat.format(new Date(x)) + " WIB";
export const wibDay = (x: string | number) => isoFormat.format(new Date(x));
export const inRange = (x: string | number, from: string, to: string) => {
  if (!from && !to) return true;
  const d = wibDay(x);
  return (!from || d >= from) && (!to || d <= to);
};
export const countdown = (seconds: number) => {
  if (seconds <= 0) return "Awaiting status";
  const minutes = Math.ceil(seconds / 60),
    hours = Math.floor(minutes / 60);
  return (
    "In " +
    (hours >= 24 ? Math.floor(hours / 24) + "d " : "") +
    (hours ? (hours % 24) + "h " : "") +
    (minutes % 60) +
    "m"
  );
};
export const club = (x: string) => x.replace(/ FC$/, "");
export const code = (x: string) =>
  (
    ({
      "Manchester City": "MCI",
      "Manchester United": "MUN",
      "Tottenham Hotspur": "TOT",
      Liverpool: "LIV",
      Arsenal: "ARS",
      "Brighton & Hove Albion": "BHA",
      "FC Bayern München": "BAY",
      "Borussia Dortmund": "BVB",
      "RB Leipzig": "RBL",
      "Bayer 04 Leverkusen": "B04",
    }) as Record<string, string>
  )[club(x)] ||
  club(x)
    .replace(/^(FC |AFC |1\. )/, "")
    .slice(0, 3)
    .toUpperCase();
export function search(
  rows: Fixture[],
  league: string,
  season: string,
  query: string,
) {
  const q = query.trim().toLocaleLowerCase();
  return rows.filter(
    (r) =>
      (!league || r.league === league) &&
      (!season || r.season === season) &&
      (r.home + " " + r.away).toLocaleLowerCase().includes(q),
  );
}
export async function api<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const response = await fetch("/v1/" + path, {
    ...options,
    headers: { "Content-Type": "application/json" },
  });
  if (!response.ok)
    throw Error("Data unavailable (" + response.status + "). Try again.");
  return response.json();
}
