"""Exercise the real UI and both mock transports in a disposable database."""

import argparse
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright
from sqlalchemy import create_engine

from lab.api.storage import metadata
from lab.current.predict import generate
from tests.test_current import KEY, history, ready, reply
from tests.test_markets import ROSTER, SECRET, Pair, api_odds, event


def run(port):
    with TemporaryDirectory() as folder, sync_playwright() as playwright:
        db = create_engine("sqlite:///" + str(Path(folder) / "test.sqlite"))
        metadata.create_all(db)
        pair = Pair(db)
        fid = ready(pair.feed, history())
        assert generate(pair.feed.s, fid)["created"]
        with pair.client() as api:
            browser = playwright.chromium.launch(
                executable_path=shutil.which("chromium")
            )
            page = browser.new_page(viewport={"width": 1366, "height": 930})
            page.set_default_timeout(10000)
            errors = []
            page.on("pageerror", lambda err: errors.append(str(err)))

            def local(route):
                req = route.request
                url = urlsplit(req.url)
                assert not any(
                    k in str(req.headers) + req.url
                    for k in [KEY, SECRET, "apiKey=", "x-apisports-key"]
                )
                result = api.request(
                    req.method, url.path + ("?" + url.query if url.query else "")
                )
                assert result.status_code == 200, (url.path, result.status_code)
                assert KEY not in result.text and SECRET not in result.text
                route.fulfill(json=result.json())

            page.route("**/v1/current/**", local)
            page.route("**/v1/markets/**", local)
            page.goto(f"http://127.0.0.1:{port}/")

            def button(label):
                return page.get_by_role("button", name=label, exact=True)

            def check_widths():
                for width in [1366, 768, 390, 320, 1366]:
                    page.set_viewport_size({"width": width, "height": 900})
                    assert page.evaluate(
                        "document.documentElement.scrollWidth<=innerWidth"
                    ), width

            button("Markets & team data").click()
            expect(button("Fetch Aggregated odds")).to_be_disabled()
            button("Competition coverage").click()
            pair.transport.append(ROSTER)
            button("Verify sports").click()
            expect(page.get_by_text("1 active soccer competitions")).to_be_visible()
            expect(button("Fetch Aggregated odds")).to_be_enabled()
            button("Hide coverage").click()
            pair.transport.append([event(price=5)])
            button("Fetch Aggregated odds").click()
            table = page.locator(".quote-grid")
            expect(table).to_contain_text("Test A")
            expect(table).to_contain_text("Test B")
            expect(
                page.get_by_text("Highest estimated 1X2 EV", exact=False)
            ).to_be_visible()
            pair.feed.queue.append(reply([api_odds()]))
            button("Fetch Bookmaker prices").click()
            expect(table).to_contain_text("Test C")
            pair.feed.now += 61
            pair.transport.append([event(pair.feed.now, 4.5)])
            button("Fetch Aggregated odds").click()
            expect(table).to_contain_text("4.5")
            expect(table).to_contain_text("First ·")
            page.get_by_label("Market line").select_option(label="Over / Under · 2.5")
            expect(table).to_contain_text("over")
            expect(table).not_to_contain_text("handicap")
            check_widths()
            page.get_by_label("Market line").select_option(label="1X2")
            pair.feed.now += 901
            button("Reload cache").click()
            expect(table).to_contain_text("Stale")
            expect(
                page.get_by_text("Highest estimated 1X2 EV", exact=False)
            ).to_have_count(0)
            button("Backtest").click()
            expect(
                page.get_by_text("Do bookmaker prices improve the model?")
            ).to_be_visible()
            expect(
                page.get_by_text("Insufficient data · Requires", exact=False)
            ).to_have_count(2)
            check_widths()
            assert not errors, errors
            browser.close()
        db.dispose()
    print(
        "Market browser checks passed for discovery, dual-source pricing, line filtering, movement, EV expiry, validation and four widths."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=3100)
    run(parser.parse_args().port)
