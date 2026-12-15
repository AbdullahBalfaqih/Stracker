"""User-provided Stracker identity and dark palette across live/offline, desktop/RTL."""

from pathlib import Path
import json
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parent.parent
(ROOT / "design-reference").mkdir(exist_ok=True)


def main():
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox"])
        for width, height, rtl in [(1440, 1000, False), (390, 844, True)]:
            context = browser.new_context(
                viewport={"width": width, "height": height}, reduced_motion="reduce"
            )
            page = context.new_page()
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto("http://127.0.0.1:3000", wait_until="networkidle")
            assert "Stracker" in page.title()
            expect(page.locator(".logo").first).to_contain_text("Stracker")
            image = page.locator(".logo-mark").first
            assert image.get_attribute("src").startswith("data:image/png;base64,")
            assert image.evaluate("e=>e.complete && e.naturalWidth>0")
            assert page.evaluate("getComputedStyle(document.body).backgroundColor") == "rgb(10, 8, 12)"
            assert (
                page.evaluate('getComputedStyle(document.documentElement).getPropertyValue("--mint").trim()')
                == "#9ef2b2"
            )
            if rtl:
                page.get_by_role("button", name="العربية", exact=True).click()
                assert page.locator("html").get_attribute("dir") == "rtl"
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1")
            page.screenshot(path=str(ROOT / "design-reference" / f"stracker-{width}.png"), full_page=True)
            context.close()
        context = browser.new_context(viewport={"width": 1440, "height": 1000}, offline=True)
        page = context.new_page()
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto((ROOT / "frontend/portable/index.html").as_uri(), wait_until="load")
        expect(page.locator("tbody tr")).to_have_count(6)
        expect(page.locator(".logo").first).to_contain_text("Stracker")
        assert page.locator(".logo-mark").first.evaluate("e=>e.complete && e.naturalWidth>0")
        assert not errors, errors
        browser.close()
    (ROOT / "design-reference/stracker-validation.json").write_text(
        json.dumps(
            {
                "brand": "Stracker",
                "palette": ["#0A080C", "#FFFFFF", "#9EF2B2"],
                "desktop": True,
                "mobile_rtl": True,
                "offline_logo": True,
                "page_errors": errors,
            },
            indent=2,
        )
    )
    print(
        "Stracker brand passed: desktop, mobile RTL, exact supplied logo, dark/mint tokens, offline preview, no JS errors."
    )


if __name__ == "__main__":
    main()
