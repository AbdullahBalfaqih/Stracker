"""Check embedded company marks, narrow layouts, and opaque-origin offline demo."""

from pathlib import Path
import json
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parent.parent
PREVIEW = ROOT / "frontend/portable/index.html"


def main():
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1512, "height": 1000})
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto("http://127.0.0.1:3000", wait_until="networkidle")
        # Right-rail composer: editable fields drive a real local rule.
        expect(page.locator(".candle")).to_have_count(40)
        page.get_by_label("Alert direction", exact=True).select_option("discount")
        page.get_by_label("Alert cooldown", exact=True).select_option("900")
        page.get_by_label("Builder threshold").fill("0.5")
        page.get_by_role("button", name="Show AAPLx chart").click()
        assert "AAPL" in page.get_by_label("Chart asset").input_value().upper()
        page.get_by_role("button", name="Save alert for AAPLx").click()
        page.locator("nav").get_by_role("button", name="Alerts").click()
        expect(page.locator(".rule-row")).to_have_count(1)
        row = page.locator(".rule-row").inner_text()
        assert "Discount" in row and "0.5" in row and "15 min" in row, row
        page.get_by_role("button", name="Delete alert").click()
        page.locator("nav").get_by_role("button", name="Overview", exact=True).click()
        marks = page.locator("tbody .asset-icon img")
        expect(marks).to_have_count(6)
        assert marks.evaluate_all("els=>els.every(i=>i.complete&&i.naturalWidth>0)")
        for width in (320, 390, 768, 1512):
            page.set_viewport_size({"width": width, "height": 1000})
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), width
            if width <= 390:
                for cell in page.locator("tbody td:nth-child(5)").all():
                    box = cell.bounding_box()
                    assert box and box["x"] >= 0 and box["x"] + box["width"] <= width + 1
        page.get_by_role("button", name="العربية", exact=True).click()
        for width in (320, 390, 768, 1512):
            page.set_viewport_size({"width": width, "height": 1000})
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), width
        page.close()
        offline = browser.new_page(viewport={"width": 1440, "height": 1000})
        offline.on("pageerror", lambda error: errors.append(str(error)))
        network = []
        offline.route("http://**/*", lambda route: (network.append(route.request.url), route.abort()))
        offline.route("https://**/*", lambda route: (network.append(route.request.url), route.abort()))
        offline.set_content(
            '<iframe title="preview" sandbox="allow-scripts" style="border:0;width:100%;height:950px"></iframe>'
        )
        offline.locator("iframe").evaluate("(frame,html)=>frame.srcdoc=html", PREVIEW.read_text())
        frame = offline.frame_locator("iframe")
        frame.get_by_role("heading", name="Tokenized stocks on Solana").wait_for()
        expect(frame.locator("tbody tr")).to_have_count(6)
        assert frame.locator("tbody .asset-icon img").evaluate_all(
            "els=>els.length===6&&els.every(i=>i.complete&&i.naturalWidth>0)"
        )
        frame.get_by_role("button", name="Create alert", exact=True).click()
        dialog = frame.get_by_role("dialog", name="Create price alert")
        dialog.get_by_role("button", name="Create alert", exact=True).click()
        frame.locator("nav").get_by_role("button", name="Alerts").click()
        expect(frame.locator(".rule-row")).to_have_count(1)
        assert network == [], network
        assert errors == [], errors
        browser.close()
    result_path = ROOT / "docs/frontend-validation.json"
    result = json.loads(result_path.read_text())
    result.update(
        {
            "embedded_company_marks": 6,
            "responsive_widths_en_ar": [320, 390, 768, 1512],
            "standalone_sandbox": "render + six embedded logos + create alert; zero network requests",
            "javascript_errors": errors,
        }
    )
    result_path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    print("Brand and offline preview checks passed: six logos, eight viewport/language pairs, sandbox alert")


if __name__ == "__main__":
    main()
