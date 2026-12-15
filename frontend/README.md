# Stracker Frontend — Next.js + motion

Next.js 16 App Router + React 19 + TypeScript + Framer Motion + GSAP. Self-contained visual language: no CDN, external fonts or image dependencies. English/Arabic switching with RTL support.

## Run

From the repository root:

```bash
# Backend, terminal 1
uvicorn app.main:app --host 0.0.0.0 --port 8000 --no-proxy-headers

# Frontend, terminal 2 (Node 22 recommended)
npm ci --prefix frontend
npm run web:dev
```

Open port **3000**. Next.js rewrites proxy `/v1`, `/health`, `/docs` and `/openapi.json` to the backend. Browser code uses relative URLs, never localhost to reach services from the user's device. If the root toolchain is installed, `export PATH="$PWD/node_modules/.bin:$PATH"` uses its local Node 22 binary.

## Test immediately without credentials

The initial **Demo workspace** contains six **explicitly synthetic** assets and synthetic histories. No demo observation, alert or event is sent to the backend.

1. Search `NVIDIA`; try Premium, Discount and Needs review filters.
2. Star/unstar assets and open Watchlist.
3. Change chart asset/time window; hover over a point.
4. Open an asset and inspect Overview/Evidence. Demo receipts do not fabricate mints, slots, hashes or attestations.
5. Create an **NVDAx** alert at **0.5%**, then open Alerts → Run simulation. Repeated simulation respects the stored cooldown/armed state. A fresh rule is initially armed.
6. Open Notifications and mark events read.
7. Export CSV. Each demo row is labelled `SYNTHETIC_FIXTURE`.
8. Click **العربية** for Arabic/RTL; test mobile navigation.
9. Switch to Live. With no registered backend assets, the table stays empty instead of inventing prices.

Demo rules/events/watchlist/language use browser localStorage when available, with safe in-memory fallback when storage is blocked. These are not wallet-authenticated production preferences. Live JWT sessions remain in memory only.

## Live integrations

- `/v1/status` and `/v1/assets`, refreshed every 30 seconds.
- `/v1/assets/{id}/history?limit=500` for eligible observations in the selected time range. The chart contains up to 500 collected points, not a fabricated continuous backfill.
- `/v1/snapshots/{id}/evidence` for receipts.
- `/v1/auth/challenge` + `/v1/auth/verify` for Phantom/Solflare injected-wallet message signing. The exact sign-in message is shown for review; no spend approvals or transactions are requested. Open the live preview in a full browser tab for extension injection.
- Wallet-scoped alerts/events/read state use the authenticated backend endpoints.

Actual asset feeds require server-side keys, rights to the reference data and reviewed asset registrations. `PUBLIC_ORIGIN` must be set to the actual public app origin before production sign-in. The app exposes the exact server-provided sign-in message for review; do not sign an unexpected domain.

## Production / routes / motion

```bash
npm run web:build
npm run web:start
```

The production app runs as a Next.js standalone Node server at port **3000**, with real `/`, `/watchlist`, `/alerts`, `/sources` routes, direct-link/refresh and browser history support. The persistent layout keeps wallet sessions, chart selection and unsaved builder state in memory during client navigation. Dashboard content mounts client-side because it uses injected wallets and browser-local preferences; the App Router owns routing and the server shell. This is not a claim of server-rendered market data.

FastAPI now serves **API only** at port **8000**, plus the old console at `/legacy`; `/` identifies the API. It no longer serves a Vite build. `API_INTERNAL_URL` is a server-only proxy target (default `http://127.0.0.1:8000`). Set it **before building**, since Next rewrites are baked into the standalone build. The browser always uses same-origin relative URLs. Use the public Next.js origin as `PUBLIC_ORIGIN` for wallet signing; production requires HTTPS.

- **GSAP + @gsap/react:** scoped route-entry stagger and asset/range chart transitions; reverted on dependency changes/unmount.
- **Framer Motion:** AnimatePresence-backed modal, evidence drawer, notification drawer and toast enter/exit transitions.
- Small 4–12px movement, 160–360ms easing, no animated prices, no colored selection highlights. No autoplay/parallax loop.
- OS reduced-motion preference disables GSAP entrances and makes overlays immediate, including preference changes while mounted.
- Existing keyboard focus, escape dismissal and focus trapping are retained. CSS entrance animations were removed to prevent competing transforms.

`Dockerfile` has separate `web` (Next standalone) and `api` targets. `compose.yaml` adds the web service on 3000, proxying internally to `http://api:8000`. Docker/Compose execution has not been tested here.

## Portable demo

```bash
python scripts/build_frontend_preview.py --output /home/user/Stracker-frontend-preview.html
```

This creates a separate, offline single-file **demo** with esbuild, embedding local logos/fonts and the same motion code. It uses a memory-only navigation adapter for the sandboxed preview, not a Next.js server. Production remains Next.js; Vite has been removed. Live APIs and wallet extensions require the actual server/browser origin, not the offline file.

## Validation executed

- TypeScript production build passed.
- Chromium E2E passed **11 workflow groups**, with no JavaScript page errors.
- Verified search/filtering, chart controls, asset evidence, watchlist, local alert creation/persistence/deletion, cooldown simulation, notifications/read state, labelled CSV export, live API empty state, extension guidance, Arabic RTL and 390px mobile navigation without page overflow.
- A **mock injected wallet with a generated test key** signed a real backend nonce; login and session logout succeeded. This is not a real extension/mainnet transaction test.
- Self-contained HTML also tested inside an opaque-origin `sandbox="allow-scripts"` iframe: demo renders and local test alerts work without localStorage.
- Frontend dependency install reported zero known npm audit vulnerabilities at installation time. This is separate from the existing optional MCP toolchain's documented audit warnings.

See `docs/frontend-validation.json` and `screenshots/frontend/`.

## Limits

No trading, onchain program, Wallet Standard discovery, mobile wallet deep links, external push channels or issuer corporate-action automation. The UI's data-quality badge is a backend policy outcome, not a guarantee of backing or executable arbitrage. Live source failures are shown rather than replaced by demo data. Chart data is capped at 500 observations per selected asset/range.

Extra validation: `python tests/browser_next_motion.py` checks production Next routing, direct links, GSAP/Framer transitions, state retention, same-origin API/docs rewrites and reduced motion.

## Asset mini charts

Asset cards now contain interactive premium/discount charts (not token-price/volume charts). Demo mini charts and main OHLC candles share the same 240 seeded synthetic observations per asset/range. The range follows the main chart controls. Hover/touch or keyboard arrows/Home/End inspect a specific observation; Escape dismisses inspection. Live charts use only returned observations for the selected asset/range, never demo backfill.

Validation: `npm run test:charts --prefix frontend` and `python tests/browser_mini_charts.py`.

## Alert composer

`src/AlertComposer.tsx` is a single flat form: direction select, directly editable threshold, minimum alert interval, and advanced rearm margin. No nested cards, decorative ruler slider or repeated chips. Values are validated before authentication/save and decimal precision is preserved. Context and field labels stay readable in Arabic/RTL. Run `python tests/browser_alert_composer.py` for the form regression test.
