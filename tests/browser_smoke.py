"""Manual smoke: run server with ALLOW_FIXTURE_DEMO=true, then python tests/browser_smoke.py."""

from pathlib import Path
from playwright.sync_api import sync_playwright


def main():
    root = Path(__file__).resolve().parent.parent
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 1100}, device_scale_factor=1)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto("http://127.0.0.1:8000/legacy", wait_until="networkidle")
        page.locator("#assetCount").get_by_text("0", exact=True).wait_for()
        assert page.locator("#empty").is_visible()
        page.screenshot(path=str(root / "screenshots/01-console-unconfigured.png"), full_page=True)
        page.locator("#runLab").click()
        page.get_by_text("Healthy premium", exact=True).wait_for()
        assert page.locator("#labResults").inner_text().count("market_closed") == 1
        assert "2.00%" in page.locator("#labResults").inner_text()
        page.screenshot(path=str(root / "screenshots/02-synthetic-quality-lab.png"), full_page=True)
        page.locator("#connect").click()
        assert "Install Phantom" in page.locator("#toast").inner_text()
        page.set_viewport_size({"width": 390, "height": 844})
        page.screenshot(path=str(root / "screenshots/03-mobile-unconfigured.png"), full_page=True)
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        assert errors == [], errors
        browser.close()
    print(
        "Browser smoke passed: empty live state, isolated fixtures, wallet guidance, mobile layout, zero JS errors."
    )


if __name__ == "__main__":
    main()
