import { test } from "node:test";
import assert from "node:assert/strict";
import {
  type Fixture,
  search,
  code,
  pct,
  time,
  date,
  wibDay,
  inRange,
  countdown,
} from "../components/domain.ts";
test("filter by competition season and either team", () => {
  const rows = [
    {
      league: "en.1",
      season: "2024-25",
      home: "Fulham FC",
      away: "Arsenal FC",
    } as Fixture,
  ];
  assert.equal(search(rows, "en.1", "2024-25", "ARSENAL").length, 1);
  assert.equal(search(rows, "de.1", "", "").length, 0);
  assert.equal(search(rows, "", "2023-24", "").length, 0);
});
test("Jakarta and percentage labels", () => {
  assert.equal(pct(0.657), "65.7%");
  assert.equal(code("Arsenal FC"), "ARS");
  assert.equal(time("2024-08-20T13:00:00+02:00"), "18:00 WIB");
});

test("Jakarta midnight and inclusive match ranges", () => {
  const kick = "2025-12-31T17:00:00Z";
  assert.equal(date(kick), "1 Jan 2026");
  assert.equal(time(kick), "00:00 WIB");
  assert.equal(wibDay(kick), "2026-01-01");
  assert.equal(inRange(kick, "2026-01-01", "2026-01-01"), true);
  assert.equal(inRange(kick, "", "2025-12-31"), false);
});
test("kickoff countdown never counts past kickoff", () => {
  assert.equal(countdown(0), "Awaiting status");
  assert.equal(countdown(1), "In 1m");
  assert.equal(countdown(90300), "In 1d 1h 5m");
});
