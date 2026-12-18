"""Headless private UI checks. Only the test browser intercepts provider cache routes."""

import argparse
import shutil
import time
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import parse_qs, urlparse
from zoneinfo import ZoneInfo

from playwright.sync_api import expect, sync_playwright


def run(port, captures):
    now = int(time.time())
    tomorrow = str(
        datetime.fromtimestamp(now, ZoneInfo("Asia/Jakarta")).date() + timedelta(days=1)
    )
    state = {"error": False, "stale": False, "sync": 0}

    def intercept(route):
        parsed = urlparse(route.request.url)
        assert "x-apisports-key" not in route.request.headers
        if parsed.path.endswith("/sync"):
            state["sync"] += 1
            route.fulfill(json={"live": "ok"})
            return
        if state["error"]:
            route.fulfill(status=503, body="offline")
            return
        view = parse_qs(parsed.query)["view"][0]
        stale = state["stale"]
        meta = {
            "state": "stale" if stale else "fresh",
            "provider": "api-football",
            "blocker": None,
            "now": now,
            "last_success": now - (240 if stale else 0),
            "expected": 1,
            "fresh": 0 if stale else 1,
            "jobs": [],
            "worker": False,
            "heartbeat": None,
            "blocked_until": None,
            "limit": 95,
            "requests_today": 1,
            "live_interval": 1800,
        }
        if stale:
            meta["jobs"] = [
                {
                    "scope": "live",
                    "attempt": now,
                    "result": "provider_error",
                    "rows": 0,
                    "next_at": now + 100,
                }
            ]
        kick = now + 86400 if view == "upcoming" else now - 9000
        m = {
            "id": "f" * 32,
            "external_id": 123456,
            "competition": "Test Cup",
            "country": "Indonesia",
            "season": 2025,
            "league": 42,
            "home": "Sample A",
            "away": "Sample B",
            "kickoff": kick,
            "original": kick,
            "status": {"upcoming": "NS", "live": "1H", "finished": "FT"}[view],
            "home_score": 2,
            "away_score": 1,
            "elapsed": 30,
            "confirmed": True,
            "missing": ["source_update"],
            "synced": meta["last_success"],
            "updated": None,
            "fresh": not stale,
            "as_live": view == "live" and not stale,
            "upcoming": view == "upcoming",
            "availability": "INSUFFICIENT HISTORICAL DATA — PREDICTION UNAVAILABLE",
            "snapshot": None,
        }
        matches = [m]
        if view == "upcoming":
            matches.extend(
                [
                    dict(
                        m,
                        id="b" * 32,
                        league=88,
                        competition="Test League",
                        home="Sample C",
                        kickoff=kick + 86400,
                    ),
                    dict(m, id="a" * 32, home="Sample D", status="PST", upcoming=False),
                ]
            )
        route.fulfill(json={"meta": meta, "days": 7, "matches": matches})

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=shutil.which("chromium"))
        page = browser.new_page(
            viewport={"width": 1366, "height": 950}, timezone_id="America/New_York"
        )
        page.set_default_timeout(10000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))

        def button(name):
            return page.get_by_role("button", name=name, exact=True)

        def text(x):
            return page.get_by_text(x, exact=False).first

        def fit():
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (
                page.viewport_size
            )

        url = "http://127.0.0.1:" + str(port)
        page.goto(url)
        expect(text("Connect API-Football")).to_be_visible()
        expect(button("Refresh")).to_be_disabled()
        for width in [1366, 1024, 768, 390, 320]:
            page.set_viewport_size({"width": width, "height": 950})
            fit()
            if captures and width in [1366, 390]:
                page.screenshot(path=captures / f"feed-{width}.png", full_page=True)
        button("Competition coverage").click()
        expect(text("Public directory only")).to_be_visible()
        fit()
        button("Hide coverage").click()
        button("Explore history").click()
        expect(text("2,057 matches")).to_be_visible()
        page.get_by_label("Country", exact=True).select_option("Germany")
        page.get_by_label("To date").fill("2020-01-01")
        expect(text("No matching fixtures.")).to_be_visible()
        button("Live").click()
        expect(text("API key required")).to_be_visible()
        button("Finished").click()
        expect(text("Connect API-Football")).to_be_visible()
        page.set_viewport_size({"width": 1366, "height": 930})
        page.route("**/v1/current/**", intercept)
        button("Upcoming").click()
        expect(text("Sample A")).to_be_visible()
        expect(text("INSUFFICIENT HISTORICAL DATA")).to_be_visible()
        page.get_by_label("Competition", exact=True).select_option("42")
        expect(text("Sample C")).to_have_count(0)
        button("Clear filters").click()
        page.get_by_label("To date").fill(tomorrow)
        expect(text("Sample A")).to_be_visible()
        expect(text("Sample C")).to_have_count(0)
        page.get_by_label("Match status").select_option("PST")
        expect(text("Sample D")).to_be_visible()
        expect(text("Sample A")).to_have_count(0)
        button("Live").click()
        expect(text("Live · First half")).to_be_visible()
        expect(text("2 : 1")).to_be_visible()
        state["stale"] = True
        button("Refresh").click()
        expect(text("Stale · Last reported")).to_be_visible()
        expect(text("Live · First half")).to_have_count(0)
        expect(text("Sync failed")).to_be_visible()
        assert state["sync"] == 1
        state["stale"] = False
        state["error"] = True
        button("Finished").click()
        expect(text("Could not reach Touchline")).to_be_visible()
        state["error"] = False
        button("Retry").click()
        expect(text("Prediction evaluation unavailable")).to_be_visible()
        expect(page.locator(".fixture-grid .feed-pill")).to_have_text("Full time")
        for width in [320, 390, 768, 1024, 1366]:
            page.set_viewport_size({"width": width, "height": 900})
            fit()
        waiting = []
        page.route(
            "**/v1/current/fixtures?view=live", lambda route: waiting.append(route)
        )
        button("Live").click()
        expect(text("Loading fixtures")).to_be_visible()
        until = time.monotonic() + 5
        while not waiting and time.monotonic() < until:
            page.wait_for_timeout(10)
        intercept(waiting.pop())
        expect(text("Live · First half")).to_be_visible()
        assert not errors, errors
        browser.close()
    print(
        "Explorer OK: blocked, loading, error, retry, catalog, four tabs, filters, freshness and five widths."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=3100)
    parser.add_argument("--captures", type=Path)
    args = parser.parse_args()
    run(args.port, args.captures)
