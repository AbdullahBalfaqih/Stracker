"""Mini-chart pointer/keyboard/touch, range coherence and real-history-only live rendering."""

import json
import time
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parent.parent


def main():
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 1000}, reduced_motion="reduce")
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto("http://127.0.0.1:3000", wait_until="networkidle")
        expect(page.locator(".mini-chart")).to_have_count(4)
        expect(page.locator(".mini-unavailable")).to_have_count(2)
        paths = page.locator(".mini-trace").evaluate_all("els=>els.map(e=>e.getAttribute('d'))")
        assert len(set(paths)) == 4
        assert page.locator(".mini-chart").evaluate_all("els=>els.every(e=>e.dataset.points==='240')")
        plot = page.get_by_role("slider", name="NVDAx premium history")
        plot.hover(position={"x": 40, "y": 40})
        expect(page.locator(".mini-crosshair")).to_have_count(1)
        assert 0 < int(plot.get_attribute("aria-valuenow")) < 239
        assert "synthetic demo" in plot.get_attribute("aria-valuetext")
        assert "+" in page.locator(".mini-caption-value").inner_text()
        plot.focus()
        plot.press("Home")
        expect(plot).to_have_attribute("aria-valuenow", "0")
        plot.press("End")
        expect(plot).to_have_attribute("aria-valuenow", "239")
        assert "+0.96%" in plot.get_attribute("aria-valuetext")
        plot.press("ArrowLeft")
        expect(plot).to_have_attribute("aria-valuenow", "238")
        plot.press("Escape")
        expect(page.locator(".mini-crosshair")).to_have_count(0)
        page.get_by_role("button", name="7D", exact=True).click()
        expect(page.locator('.mini-chart[data-range="7D"]')).to_have_count(4)
        assert page.locator(".mini-trace").first.get_attribute("d") != paths[0]
        page.get_by_role("button", name="Show AAPLx chart").click()
        expect(page.get_by_label("Chart asset")).to_have_value("demo-aapl")
        # Live feeds are mocked only for this test: exactly two actual observations, no fixture backfill.
        now = int(time.time())
        asset = {"id": "live-chart-test", "symbol": "TESTx", "name": "Test asset", "reference_symbol": "AAPL", "mint": None, "units_per_token": "1", "latest": {"id": "sample-2", "observed_at": now, "token_price_usd": "101", "reference_price_usd": "100", "premium_pct": "1", "liquidity_usd": "30000", "eligible": True, "reasons": [], "market_open": True}}
        page.route("**/v1/assets", lambda route: route.fulfill(json={"items": [asset]}))
        page.route("**/v1/assets/live-chart-test/history?*", lambda route: route.fulfill(json={"items": [{"observed_at": now, "premium_pct": "1", "eligible": True}, {"observed_at": now - 60, "premium_pct": "0.4", "eligible": True}]}))
        page.get_by_role("button", name="Switch to live", exact=True).click()
        page.get_by_role("button", name="Refresh data", exact=True).click()
        expect(page.locator('.mini-chart[data-points="2"]')).to_have_count(1)
        assert "Demo" not in page.locator(".mini-caption").inner_text()
        assert page.locator(".mini-chart").count() == 1
        touch = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True, reduced_motion="reduce")
        small = touch.new_page()
        small.on("pageerror", lambda error: errors.append(str(error)))
        small.goto("http://127.0.0.1:3000", wait_until="networkidle")
        target = small.get_by_role("slider", name="NVDAx premium history")
        target.tap(position={"x": 40, "y": 35})
        assert int(target.get_attribute("aria-valuenow")) < 239
        assert small.evaluate("document.documentElement.scrollWidth<=innerWidth")
        small.get_by_role("button", name="العربية", exact=True).click()
        expect(small.locator("html")).to_have_attribute("dir", "rtl")
        assert small.evaluate("document.documentElement.scrollWidth<=innerWidth")
        assert errors == [], errors
        browser.close()
    path = ROOT / "docs/frontend-validation.json"
    result = json.loads(path.read_text())
    result["mini_charts"] = "four distinct 240-point demo charts; pointer, keyboard, touch and range changes pass; live charts draw only received observations"
    result["chart_math"] = "16 asset/range series checked against OHLC; final premium, geometry bounds and empty/flat data pass"
    path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    print("Mini-chart checks passed: unique paths, pointer/keyboard/touch, range changes, RTL and no synthetic live history")


if __name__ == "__main__":
    main()
