"""Regression checks for quiet selection, monochrome status and sharper corners."""

import json
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "design-reference/v4"


def style(locator, prop):
    return locator.evaluate("(e,p)=>getComputedStyle(e).getPropertyValue(p)", prop)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1512, "height": 1050}, reduced_motion="reduce")
        page.goto("http://127.0.0.1:3000", wait_until="networkidle")
        expect(page.locator(".mode-dot,.status-dot,.mini-dot,.quality-badge i,.gap-badge i,.now-marker")).to_have_count(0)
        expect(page.locator(".nav-item svg")).to_have_count(0)
        assert "Inter" in style(page.locator("body"), "font-family")
        expect(page.get_by_label("Alert direction", exact=True)).to_have_value("absolute")
        expect(page.locator(".builder-card,.segmented,.chips,.range-wrap")).to_have_count(0)
        cards = page.locator(".ticker-card")
        before = [style(cards.nth(1), prop) for prop in ("border-color", "box-shadow", "background-color")]
        cards.nth(1).click()
        after = [style(cards.nth(1), prop) for prop in ("border-color", "box-shadow", "background-color")]
        assert before == after, (before, after)
        assert style(cards.nth(1), "outline-style") == "none"
        assert style(page.locator("tbody tr.is-selected"), "background-image") == "none"
        assert style(page.locator("tbody tr.is-selected"), "background-color") == "rgba(0, 0, 0, 0)"
        for badge in page.locator(".quality-badge,.gap-badge").all():
            assert style(badge, "background-color") == "rgba(0, 0, 0, 0)"
        assert style(page.locator(".frame"), "border-top-left-radius") == "20px"
        assert style(cards.nth(1), "border-top-left-radius") == "14px"
        assert style(page.locator(".builder"), "border-top-left-radius") == "6px"
        assert style(page.locator(".builder"), "box-shadow") == "none"
        page.keyboard.press("Tab")
        assert page.evaluate("!!document.activeElement.matches(':focus-visible')")
        assert page.evaluate("getComputedStyle(document.activeElement).outlineStyle") != "none"
        page.mouse.click(5, 5)
        page.screenshot(path=str(OUT / "desktop.png"), full_page=True)
        for width in (768, 1024, 1200):
            page.set_viewport_size({"width": width, "height": 950})
            assert page.locator(".table-scroll").evaluate("e=>e.scrollWidth<=e.clientWidth+1"), width
        page.screenshot(path=str(OUT / "tablet.png"), full_page=True)
        page.get_by_role("button", name="العربية", exact=True).click()
        page.set_viewport_size({"width": 390, "height": 844})
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        assert not page.locator(".sidebar").is_visible()
        page.screenshot(path=str(OUT / "mobile-arabic.png"), full_page=True)
        browser.close()
    path = ROOT / "docs/frontend-validation.json"
    results = json.loads(path.read_text())
    results["quiet_selection"] = "unchanged ticker border/shadow/background; no selected-row paint; keyboard focus retained"
    results["neutral_status"] = "no decorative status dots or colored quality pills"
    results["intermediate_table_widths"] = [768, 1024, 1200]
    results.pop("font_outline", None)
    results["system_font"] = "Bundled Inter; Plex Arabic is a missing-glyph fallback only"
    path.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n")
    print("Visual refinement passed: no selection paint, neutral status, sharper corners and fitting tables")


if __name__ == "__main__":
    main()
