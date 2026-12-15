"""Flat alert-composer controls, validation, real local save and responsive RTL."""

import json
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
        builder = page.get_by_role("complementary", name="Alert builder")
        expect(builder).to_be_visible()
        expect(builder.locator('.builder-card,.chips,.segmented,input[type="range"],.ticks')).to_have_count(0)
        assert builder.evaluate("e=>getComputedStyle(e).boxShadow") == "none"
        assert page.locator(".mode-banner").evaluate("e=>getComputedStyle(e).backgroundColor") == "rgba(0, 0, 0, 0)"
        threshold = page.get_by_label("Builder threshold")
        save = page.get_by_role("button", name="Save alert for NVDAx")
        threshold.fill("")
        save.click()
        expect(page.locator(".composer-error")).to_contain_text("above 0.1%")
        threshold.fill("1.25")
        page.get_by_label("Alert direction", exact=True).select_option("discount")
        page.get_by_label("Alert cooldown", exact=True).select_option("900")
        page.get_by_text("Advanced settings", exact=True).click()
        band = page.get_by_label("Rearm margin", exact=True)
        band.fill("1.50")
        save.click()
        expect(page.locator(".composer-error")).to_contain_text("smaller than the threshold")
        band.fill("0.20")
        expect(page.locator(".composer-error")).to_have_count(0)
        save.click()
        expect(page.get_by_role("status")).to_contain_text("saved locally")
        page.locator("nav").get_by_role("button", name="Alerts").click()
        expect(page.locator(".rule-row")).to_have_count(1)
        expect(page.locator(".rule-row")).to_contain_text("Discount ≥ 1.25%")
        expect(page.locator(".rule-row")).to_contain_text("15 min cooldown · 0.2% rearm band")
        page.locator("nav").get_by_role("button", name="Overview", exact=True).click()
        expect(threshold).to_have_value("1.25")
        page.locator(".composer-asset").get_by_role("button", name="Details", exact=True).click()
        expect(page.get_by_role("dialog", name="Asset details")).to_be_visible()
        page.keyboard.press("Escape")
        for width in (320, 390, 768):
            page.set_viewport_size({"width": width, "height": 844})
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), width
        page.get_by_role("button", name="العربية", exact=True).click()
        expect(page.locator("html")).to_have_attribute("dir", "rtl")
        expect(page.locator(".composer-heading h2")).to_have_text("تنبيه جديد")
        for width in (320, 390, 768):
            page.set_viewport_size({"width": width, "height": 844})
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), width
        assert errors == [], errors
        browser.close()
    path = ROOT / "docs/frontend-validation.json"
    result = json.loads(path.read_text())
    result["flat_alert_composer"] = "no nested cards/chips/ruler slider; editable threshold, direction/cooldown selects, advanced rearm control; invalid values rejected; local save and Next route state verified"
    result["composer_responsive"] = "320, 390, 768 px in English and Arabic; no horizontal overflow"
    path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    print("Alert composer passed: flat controls, validation, save, context drawer, navigation state and RTL")


if __name__ == "__main__":
    main()
