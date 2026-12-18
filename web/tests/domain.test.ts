import { test } from "node:test";
import assert from "node:assert/strict";
import { type Fixture, search, code, pct, time } from "../components/domain.ts";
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
test("UTC and percentage labels", () => {
  assert.equal(pct(0.657), "65.7%");
  assert.equal(code("Arsenal FC"), "ARS");
  assert.equal(time("2024-08-20T13:00:00+02:00"), "11:00 UTC");
});
