import { date, time } from "./domain";
export type View = "upcoming" | "live" | "finished";
export type Job = {
  scope: string;
  result: string;
  attempt: number;
  next_at: number;
  success: number | null;
  rows: number;
};
export type Meta = {
  state: "blocked" | "fresh" | "stale" | "partial" | "unverified";
  blocker: string | null;
  provider: string;
  last_success: number | null;
  last_event?: { scope: string; result: string; at: number } | null;
  now: number;
  jobs: Job[];
  expected: number;
  fresh: number;
  worker: boolean;
  heartbeat: number | null;
  blocked_until: number | null;
  requests_today: number;
  limit: number;
  live_interval: number;
};
type Snapshot = {
  created: number;
  version: string;
  prediction: { model: string; p: number[]; prior: number; excluded: string[] };
  evaluation?: { outcome: string; log_loss: number };
};
export type Match = {
  id: string;
  external_id: number;
  competition: string;
  country: string;
  league: number;
  season: number;
  home: string;
  away: string;
  home_id: number;
  away_id: number;
  home_score: number | null;
  away_score: number | null;
  kickoff: number;
  original: number;
  status: string;
  elapsed: number | null;
  completed: number | null;
  synced: number;
  updated: number | null;
  missing: string[];
  fresh: boolean;
  as_live: boolean;
  upcoming: boolean;
  availability: string;
  snapshot: Snapshot | null;
  stats_available: boolean;
  statistics: Record<string, Record<string, string | number>> | null;
  stats_at: number | null;
};
export type Board = { meta: Meta; days: number; matches: Match[] };
export type Season = {
  country: string;
  league: number;
  competition: string;
  season: number;
  current: boolean;
  start: string | null;
  end: string | null;
  capabilities: Record<string, boolean | null>;
  verified: boolean;
  prediction_readiness: string;
  secondary?: { status: string; sport: string | null };
};
export type Catalog = { meta: Meta; countries: string[]; seasons: Season[] };
export const instant = (x: number | null) =>
  x ? date(x * 1000) + " · " + time(x * 1000) : "Never";
export const options = (values: string[], label: string) => ({
  "": label,
  ...Object.fromEntries([...new Set(values)].sort().map((x) => [x, x])),
});
export const states: Record<string, string> = {
  NS: "Scheduled",
  TBD: "Time pending",
  PST: "Postponed",
  CANC: "Cancelled",
  ABD: "Abandoned",
  WO: "Walkover",
  AWD: "Awarded",
  "1H": "First half",
  HT: "Half-time",
  "2H": "Second half",
  ET: "Extra time",
  P: "Penalties",
  BT: "Break",
  LIVE: "In play",
  INT: "Interrupted",
  SUSP: "Suspended",
  FT: "Full time",
  AET: "After extra time",
  PEN: "After penalties",
};
export const describe = (x: string) =>
  (
    ({
      missing_key: "API key required",
      verified_active: "Active sport verified",
      sports_check_required: "Verify sports first",
      no_verified_mapping: "No verified competition mapping",
      sport_inactive_or_absent: "Sport inactive or unlisted",
      no_verified_event: "No verified fixture match",
      ambiguous_event: "Multiple matching events",
      catalog_required: "Refresh the competition catalog",
      prematch_only: "Pre-match only",
      no_records: "No records returned",
      stale_fixture: "Refresh the fixture first",
      invalid_key: "Invalid key format",
      provider_disabled: "Provider disabled",
      authentication: "Authentication failed",
      network_error: "Provider unreachable",
      provider_error: "Provider unavailable",
      rate_limit: "Provider rate limit",
      cooldown: "Waiting for quota or retry",
      daily_limit: "Daily budget reached",
      minute_limit: "Minute budget reached",
      access_or_parameters: "Check plan, season access and filters",
      invalid_response: "Invalid provider response",
      backoff: "Retry scheduled",
      empty_catalog: "Empty catalog response",
      busy: "Sync already running",
      cached: "Recently checked",
      ok: "Sync complete",
      statistics_unavailable: "No statistics returned",
      outside_forecast_window: "Outside the forecast window",
      stale_or_unverified: "Refresh the catalog and fixture first",
      schedule_or_identity_changed:
        "Previous snapshot belongs to an earlier schedule",
    }) as Record<string, string>
  )[x] || x.replaceAll("_", " ");
