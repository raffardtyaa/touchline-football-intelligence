"""Exercise the independent local UI against a fresh single-user database."""

import argparse
import gzip
import json
import shutil
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


def run(port):
    path = (
        Path(__file__).resolve().parents[1]
        / "research/experiments/results-v1.0/2024.jsonl.gz"
    )
    with gzip.open(path, "rt") as f:
        row = next(json.loads(s) for s in f if "16796996a48a21a3" in s)

    def home(name):
        return format(row["forecasts"][name]["p"][0], ".1%")

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=shutil.which("chromium"))
        page = browser.new_page(viewport={"width": 1366, "height": 960})
        page.set_default_timeout(12000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto("http://127.0.0.1:" + str(port))

        def button(name):
            return page.get_by_role("button", name=name, exact=True)

        def navigate(name):
            if page.viewport_size["width"] <= 940:
                button("Open navigation").click()
            page.locator("nav button").filter(has_text=name).click()

        def fit():
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")

        navigate("Match analysis")
        expect(page.locator(".color0")).to_have_text(home("Regression"), timeout=20000)
        expect(page.locator(".matrix span")).to_have_count(49)
        button("Show result").click()
        expect(page.locator(".vs")).to_have_text("2 – 2")
        button("Hide result").click()
        page.get_by_label("Forecast model").select_option("Elo")
        expect(page.locator(".color0")).to_have_text(home("Elo"))
        page.get_by_label("Goals line").select_option("35")
        expect(page.locator(".stack article").first).to_contain_text("3.5 goals")
        button("Shortlist").click()
        expect(button("Saved")).to_be_visible()
        navigate("Shortlist")
        page.get_by_placeholder("Add a note").fill("Regression check")
        button("Save note").click()
        expect(button("Save note")).to_be_disabled()
        page.reload()
        navigate("Match analysis")
        expect(button("Saved")).to_be_visible(timeout=15000)
        navigate("Shortlist")
        expect(page.get_by_placeholder("Add a note")).to_have_value("Regression check")
        button("Remove Arsenal FC").click()
        expect(page.get_by_text("0 matches", exact=True)).to_be_visible()
        navigate("Match explorer")
        button("History").click()
        page.get_by_label("Competition").select_option("de.1")
        page.get_by_label("Season").select_option("2024-25")
        page.get_by_label("Find a team").fill("Dortmund")
        expect(page.get_by_text("34 matches", exact=True)).to_be_visible()
        button("Compare page").click()
        expect(page.get_by_text("Batch · Poisson regression")).to_be_visible()
        page.locator(".link").first.click()
        expect(page.locator(".hero")).to_contain_text("Dortmund")
        for width in (1366, 1024, 768, 390, 320):
            page.set_viewport_size({"width": width, "height": 840})
            fit()
        navigate("Backtest")
        expect(page.get_by_text("0.9848", exact=True).first).to_be_visible()
        page.get_by_label("Test group").select_option("de.1")
        expect(page.locator(".stats")).to_contain_text("611")
        page.get_by_label("Calibration outcome").select_option("btts")
        fit()
        navigate("Research evidence")
        expect(page.get_by_text("21 / 21")).to_be_visible()
        page.get_by_label("Public mode").select_option("Berani")
        expect(
            page.get_by_text("E05 · Active panel Berani", exact=False)
        ).to_be_visible()
        button("Calculate").click()
        expect(page.get_by_role("status")).to_contain_text("65.7%")
        fit()
        navigate("Match explorer")
        fit()
        assert not errors, errors
        browser.close()
        print(
            "Browser checks passed: models, results, shortlist persistence, filters, batch, calibration, research and five widths."
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=3100)
    run(parser.parse_args().port)
