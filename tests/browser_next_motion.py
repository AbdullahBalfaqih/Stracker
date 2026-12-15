"""Next.js deep links/client routing plus real GSAP/Framer transitions and reduced motion."""

import json
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parent.parent


def main():
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox"])
        context = browser.new_context(viewport={"width": 1440, "height": 1000}, reduced_motion="no-preference")
        page = context.new_page()
        page.on("pageerror", lambda error: errors.append(str(error)))
        response = page.goto("http://127.0.0.1:3000", wait_until="networkidle")
        assert response and response.status == 200
        expect(page.locator("tbody tr")).to_have_count(6)
        assert page.locator('script[src*="/_next/"]').count() > 0
        origin = page.evaluate("performance.timeOrigin")
        page.get_by_label("Builder threshold").fill("1.45")
        page.locator("nav").get_by_role("button", name="Alerts").click()
        page.wait_for_url("**/alerts")
        page.wait_for_function("document.querySelector('.alert-hero')?.style.opacity !== undefined && document.querySelector('.alert-hero')?.style.opacity !== ''")
        assert page.evaluate("performance.timeOrigin") == origin
        page.get_by_role("button", name="Create alert", exact=True).first.click()
        dialog = page.get_by_role("dialog", name="Create price alert")
        expect(dialog).to_be_visible()
        page.wait_for_function("document.querySelector('[aria-label=\"Create price alert\"]').style.transform !== ''")
        page.get_by_role("button", name="Close alert dialog").click()
        expect(dialog).to_have_count(0)
        expect(page.locator(".modal-backdrop")).to_have_count(0)
        page.locator("nav").get_by_role("button", name="Overview", exact=True).click()
        page.wait_for_url("http://127.0.0.1:3000/")
        expect(page.get_by_label("Builder threshold")).to_have_value("1.45")
        page.get_by_role("button", name="Show AAPLx chart").click()
        page.wait_for_function("document.querySelector('.chart-canvas > svg')?.style.opacity !== undefined && document.querySelector('.chart-canvas > svg')?.style.opacity !== ''")
        expect(page.get_by_label("Chart asset")).to_have_value("demo-aapl")
        assert page.evaluate("performance.timeOrigin") == origin
        for path, title in (("/watchlist", "Your watchlist"), ("/alerts", "Price alerts"), ("/sources", "Data & infrastructure")):
            response = page.goto("http://127.0.0.1:3000" + path, wait_until="networkidle")
            assert response and response.status == 200
            expect(page.locator("h1")).to_have_text(title)
        assert page.request.get("http://127.0.0.1:3000/v1/status").status == 200
        assert page.request.get("http://127.0.0.1:3000/docs").status == 200
        assert page.request.get("http://127.0.0.1:3000/unknown-page").status == 404
        reduced = browser.new_context(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
        small = reduced.new_page()
        small.on("pageerror", lambda error: errors.append(str(error)))
        small.goto("http://127.0.0.1:3000", wait_until="networkidle")
        expect(small.locator("tbody tr")).to_have_count(6)
        assert small.locator(".trade-grid").evaluate("e=>e.style.transform===''&&e.style.opacity===''")
        small.get_by_role("button", name="Create alert", exact=True).click()
        expect(small.get_by_role("dialog", name="Create price alert")).to_be_visible()
        small.wait_for_function("getComputedStyle(document.querySelector('[aria-label=\"Create price alert\"]')).opacity==='1'")
        small.get_by_role("button", name="Close alert dialog").click()
        expect(small.locator(".modal-backdrop")).to_have_count(0)
        assert small.evaluate("document.documentElement.scrollWidth<=innerWidth")
        assert errors == [], errors
        browser.close()
    path = ROOT / "docs/frontend-validation.json"
    result = json.loads(path.read_text())
    result.update({"framework": "Next.js App Router production standalone server", "next_routes": ["/", "/watchlist", "/alerts", "/sources"], "next_motion": "GSAP route/chart entry + Framer modal enter/exit verified; no document reload during navigation; state retained", "reduced_motion": "390px layout, instant overlays and no GSAP page entrance verified", "javascript_errors": errors})
    result.pop("fastapi_built_app", None)
    path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    print("Next.js routing, GSAP/Framer transitions and reduced-motion checks passed")


if __name__ == "__main__":
    main()
