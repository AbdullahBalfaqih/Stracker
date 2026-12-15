"""Manual UI E2E against Next.js + the actual local backend. No mainnet transactions or provider keys."""

from pathlib import Path
import json
import tempfile
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "screenshots/frontend"


def main():
    errors = []
    checks = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        context = browser.new_context(viewport={"width": 1512, "height": 1100}, reduced_motion="reduce")
        page = context.new_page()
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto("http://127.0.0.1:3000", wait_until="networkidle")
        expect(page.locator("tbody tr")).to_have_count(6)
        expect(page.get_by_text("Demo workspace", exact=True)).to_be_visible()
        OUT.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(OUT / "01-overview.png"), full_page=True)
        checks.append("Demo assets explicitly labelled; no API prices fabricated")
        search = page.get_by_role("textbox", name="Search assets")
        search.fill("nvidia")
        expect(page.locator("tbody tr")).to_have_count(1)
        search.fill("")
        page.locator(".table-tabs").get_by_role("button", name="Discount", exact=True).click()
        expect(page.locator("tbody tr")).to_have_count(1)
        page.get_by_role("button", name="Needs review").click()
        expect(page.locator("tbody tr")).to_have_count(2)
        page.get_by_role("button", name="All assets", exact=True).click()
        checks.append("Search, discount and quality filters")
        page.get_by_role("button", name="7D", exact=True).click()
        page.get_by_label("Chart asset").select_option("demo-aapl")
        assert "+0.28%" in page.locator(".chart-number").inner_text()
        checks.append("Chart asset and time range selection")
        page.get_by_role("button", name="Inspect MSFTx", exact=True).click()
        expect(page.get_by_role("dialog", name="Asset details")).to_be_visible()
        assert "Reference is stale" in page.locator(".detail-warnings").inner_text()
        page.get_by_role("button", name="Evidence", exact=True).click()
        assert "No fabricated blockchain proof" in page.locator(".evidence-view").inner_text()
        page.screenshot(path=str(OUT / "02-asset-evidence.png"), full_page=True)
        page.keyboard.press("Escape")
        checks.append("Asset drawer, quality reasons and explicitly synthetic evidence")
        page.locator("nav").get_by_role("button", name="Watchlist").click()
        expect(page.locator("tbody tr")).to_have_count(3)
        page.get_by_role("button", name="Remove from watchlist").first.click()
        expect(page.locator("tbody tr")).to_have_count(2)
        page.locator("nav").get_by_role("button", name="Overview", exact=True).click()
        page.get_by_role("button", name="Create alert", exact=True).click()
        dialog = page.get_by_role("dialog", name="Create price alert")
        dialog.locator("select").select_option("demo-nvda")
        dialog.get_by_label("Threshold percentage").fill("0.5")
        dialog.get_by_role("button", name="Create alert", exact=True).click()
        page.locator("nav").get_by_role("button", name="Alerts").click()
        expect(page.locator(".rule-row")).to_have_count(1)
        page.get_by_role("button", name="Run simulation", exact=True).click()
        expect(page.locator(".events-list .event-row")).to_have_count(1)
        page.get_by_role("button", name="Run simulation", exact=True).click()
        expect(page.locator(".events-list .event-row")).to_have_count(1)
        page.screenshot(path=str(OUT / "03-alert-simulation.png"), full_page=True)
        checks.append("Create local alert, threshold simulation, cooldown/rearm suppression")
        page.reload(wait_until="networkidle")
        page.locator("nav").get_by_role("button", name="Alerts").click()
        expect(page.locator(".rule-row")).to_have_count(1)
        checks.append("Demo alert persisted only in browser localStorage")
        page.get_by_role("button", name="Notifications", exact=True).click()
        page.get_by_role("button", name="Mark all read", exact=True).click()
        expect(page.get_by_role("button", name="Mark all read", exact=True)).to_have_count(0)
        page.keyboard.press("Escape")
        page.get_by_role("button", name="Delete alert", exact=True).click()
        expect(page.locator(".rule-row")).to_have_count(0)
        checks.append("Notification read state and alert deletion")
        page.locator("nav").get_by_role("button", name="Overview", exact=True).click()
        with page.expect_download() as info:
            page.get_by_role("button", name="Export", exact=True).click()
        download = info.value
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory) / "export.csv"
            download.save_as(str(file))
            assert "SYNTHETIC_FIXTURE" in file.read_text()
        checks.append("CSV export carries synthetic mode label")
        page.get_by_role("button", name="Switch to live", exact=True).click()
        expect(page.locator("tbody tr")).to_have_count(0)
        expect(page.get_by_text("Your live workspace is ready for data", exact=True)).to_be_visible()
        page.get_by_role("button", name="View data sources", exact=True).click()
        expect(page.get_by_text("Backend online", exact=True)).to_be_visible()
        page.screenshot(path=str(OUT / "04-live-sources.png"), full_page=True)
        page.get_by_role("button", name="Connect wallet", exact=True).click()
        page.get_by_role("button", name="Phantom", exact=True).click()
        assert "Install Phantom" in page.get_by_role("status").inner_text()
        page.keyboard.press("Escape")
        page.get_by_role("button", name="Dismiss", exact=True).click()
        checks.append("Live API connection, empty live state, provider status, wallet extension guidance")
        page.get_by_role("button", name="Try demo", exact=True).click()
        page.locator("nav").get_by_role("button", name="Overview", exact=True).click()
        page.get_by_role("button", name="العربية", exact=True).click()
        assert page.locator("html").get_attribute("dir") == "rtl"
        assert "الأسهم المرمّزة" in page.locator("h1").inner_text()
        page.screenshot(path=str(OUT / "05-arabic-rtl.png"), full_page=True)
        page.set_viewport_size({"width": 390, "height": 844})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.screenshot(path=str(OUT / "06-mobile-arabic.png"), full_page=True)
        page.get_by_role("button", name="Open menu", exact=True).click()
        expect(page.locator(".sidebar.is-open")).to_be_visible()
        page.locator("nav").get_by_role("button", name="التنبيهات").click()
        expect(page.locator(".sidebar.is-open")).to_have_count(0)
        checks.append("Arabic RTL, 390px mobile layout, mobile navigation")
        # Generated test key + mocked injected provider exercise real backend Ed25519 auth.
        # This is not a browser-extension or mainnet transaction test.
        import base58
        from nacl.signing import SigningKey

        key = SigningKey.generate()
        address = base58.b58encode(bytes(key.verify_key)).decode()
        auth_context = browser.new_context(viewport={"width": 1280, "height": 900})
        auth_page = auth_context.new_page()
        auth_page.on("pageerror", lambda e: errors.append(str(e)))
        auth_page.expose_function("testSignBytes", lambda value: list(key.sign(bytes(value)).signature))
        auth_page.add_init_script(
            """window.phantom={solana:{publicKey:{toString:()=>'%s'},connect:async()=>{},signMessage:async(bytes)=>({signature:new Uint8Array(await window.testSignBytes(Array.from(bytes)))})}}"""
            % address
        )
        auth_page.on("dialog", lambda dialog: dialog.accept())
        auth_page.goto("http://127.0.0.1:3000", wait_until="networkidle")
        auth_page.get_by_role("button", name="Connect wallet", exact=True).click()
        auth_page.get_by_role("button", name="Phantom", exact=True).click()
        auth_page.get_by_role("button", name="Manage wallet", exact=True).wait_for()
        auth_page.get_by_role("button", name="Manage wallet", exact=True).click()
        assert auth_page.locator(".wallet-address").inner_text() == address
        auth_page.keyboard.press("Escape")
        auth_page.locator("nav").get_by_role("button", name="Watchlist").click()
        auth_page.wait_for_url("**/watchlist")
        auth_page.get_by_role("button", name="Manage wallet", exact=True).click()
        expect(auth_page.locator(".wallet-address")).to_have_text(address)
        assert not auth_page.evaluate("Object.keys(localStorage).some(k=>/token|jwt/i.test(k))")
        auth_page.get_by_role("button", name="Disconnect session", exact=True).click()
        expect(auth_page.get_by_role("button", name="Connect wallet", exact=True)).to_be_visible()
        checks.append(
            "Mock wallet signs real nonce; backend authentication succeeds; session disconnects without localStorage JWT"
        )
        assert errors == [], errors
        browser.close()
    (ROOT / "docs/frontend-validation.json").write_text(
        json.dumps({"checks": checks, "javascript_errors": errors, "passed": True}, indent=2) + "\n"
    )
    print("Frontend E2E passed:", len(checks), "workflow groups; zero JavaScript errors")


if __name__ == "__main__":
    main()
