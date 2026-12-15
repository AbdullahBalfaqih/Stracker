# Engineering reference

**Price the gap. Understand the risk.**

A working backend and integration console for tracking premiums/discounts of Solana tokenized US equities and ETFs against independent USD reference quotes. CoinGecko data is central to both asset identity and onchain pricing. Solana is used for finalized mint verification and Ed25519 wallet sign-in.

> **Honest project status:** local API, worker, migrations and automated tests are implemented. An authenticated CoinGecko Pro ping has been verified; end-to-end live market collection and reference entitlement have not been validated, and no mainnet program has been deployed. The live database ships empty. The isolated quality lab is clearly synthetic. This is a hackathon-quality foundation, not an audited financial service or a guaranteed prize-winning entry.

## Interactive frontend

A Next.js App Router dashboard with Framer Motion and GSAP is in `frontend/`, with explicit synthetic/live modes, searchable asset table, chart controls, watchlist, receipts, wallet login and private alerts. It supports Arabic RTL and mobile layouts. See [frontend setup and validation](../frontend/README.md) and [Arabic test guide](FRONTEND_AR.md). Run `npm ci --prefix frontend && npm run web:dev`, or build with `npm run web:build` and serve with `npm run web:start`. The UI runs on port 3000 and proxies API calls to FastAPI on port 8000.

## Hackathon tools installed

Official CoinGecko Python/TypeScript SDKs, CoinGecko and Solana skills, local MCP package, MCP editor configs, Solana Kit, WebSocket clients and Builder Kit provenance are documented as reproducible tooling and reference resources. See [the installation, connectivity and security report](HACKATHON_TOOLS_AR.md). Large downloaded upstream reference trees are intentionally excluded from Git. Free CoinGecko/Docs/Solana MCP connectivity was verified; Pro still requires account authentication. Note the documented upstream dependency audit warnings before enabling the optional local MCP.

```bash
bash scripts/bootstrap-hackathon.sh
```

## Quick start — Python 3.11+

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.lock
# Or install flexible supported version ranges: pip install '.[dev]'
cp .env.example .env
python -m app.cli init-db
# Terminal 1
uvicorn app.main:app --host 0.0.0.0 --port 8000 --no-proxy-headers
# Terminal 2, same virtual environment and directory
python -m app.worker
```

Open http://localhost:8000 and http://localhost:8000/docs. API paths are relative, so the dashboard works through a reverse proxy without browser calls to localhost. To inspect fixtures locally, explicitly set `ALLOW_FIXTURE_DEMO=true` and restart. This enables only `/v1/demo/scenarios`; it never inserts market prices, mints or alerts.

### Enable real data

1. Put `COINGECKO_API_KEY` and `FINNHUB_API_KEY` in `.env`. Select `COINGECKO_PLAN=pro` or `demo` for the appropriate API hostname/header. Access to individual endpoints depends on the plan.
2. Confirm Finnhub's current market-status endpoint access, exchange coverage, real-time entitlement and public-display rights. Only then set `REFERENCE_IS_REALTIME=true`. It is **false by default**, intentionally suppressing comparisons and alerts.
3. Use a reliable **Solana mainnet** RPC. The product tracks mainnet assets; mint identity checks are not intended for devnet mints.
4. Discover an underlying's exact CoinGecko RWA ID via `/rwas/list` or its documentation. Run:

```bash
python -m app.cli discover <actual-rwa-id>
```

5. Review issuer documentation for backing, share class, **underlying units per token**, split/rebase policy and transfer restrictions. Create a local file `asset.json` matching this structure. The placeholder values below are deliberately not a live configuration:

```json
{
  "symbol": "YOUR_TOKEN_SYMBOL",
  "name": "Reviewed tokenized US equity",
  "mint": "REPLACE_WITH_REAL_SOLANA_MINT_FROM_DISCOVERY",
  "rwa_id": "replace-with-real-rwa-id",
  "reference_symbol": "AAPL",
  "units_per_token": "1",
  "ratio_review_url": "https://issuer.example/replace-with-real-terms"
}
```

6. `python -m app.cli add-asset asset.json` verifies CoinGecko membership, symbol consistency, an initialized SPL mint and a reference quote **before** adding the asset. It does not assume a 1:1 ratio. Adding it is the operator's explicit acknowledgement that issuer terms were reviewed. Review expires after seven days; run `python -m app.cli review-asset asset.json` after an explicit issuer review. The review command repeats upstream checks, preserves asset identity and can update the ratio/re-enable an existing asset. Do not silently reset review timestamps. Use `python -m app.cli disable-asset <asset-id>` when issuer terms change.
7. Restart API/worker after `.env` changes. Inspect `/v1/status`, asset reasons and evidence. History begins when the collector runs; it is not fabricated or backfilled by joining unrelated closing prices.

**MVP scope is US-listed, USD stock/ETF references only.** The RWA API can discover other classes, but this implementation rejects them. Commodities, FX conversion, non-US market calendars, issuer corporate-action automation and per-pool executable prices need dedicated adapters before support can be claimed.

## Architecture

```text
                        reviewed operator asset registry
                                      │
           ┌──────────────────────────┼─────────────────────────┐
           ▼                          ▼                         ▼
 CoinGecko RWA metadata       CoinGecko Onchain          Solana JSON-RPC
 underlying → token → mint    USD price + liquidity       finalized mint/slot
           └──────────────────────────┼─────────────────────────┘
                                      │  + Finnhub quote / US market-status
                                      ▼
                             Decimal quality engine
                      mapping · freshness · skew · ratio
                     entitlement · session · liquidity
                                      │
                          DB-leased/fenced collector
                                      │
                            PostgreSQL / SQLite
                     snapshot + alert state + event commit
                                      │
                               FastAPI REST
                     public observations / private alerts
                                      │
                         Web console + OpenAPI docs
```

The API process **does not run a background scheduler**. Run worker replicas separately; a database lease elects one collector. Every write rechecks/fences lease ownership in the snapshot transaction. A unique `(asset_id, bucket)` constraint prevents duplicate observations. Data acquisition is outside database transactions; no long-held DB lock during HTTP calls. Upstream independent reads run concurrently for each asset; assets are processed sequentially to bound rate usage.

## How CoinGecko API is used

- `GET /rwas/{id}?tokens=true&tokenized_market_data=false`: discover the underlying, token issuer and exact Solana mint relationship. Mappings cache for 15 minutes and are revalidated.
- `GET /onchain/networks/solana/tokens/{mint}`: USD token price, aggregate reserve liquidity, and `last_trade_timestamp`.
- **RWA aggregate prices are never passed off as independent underlying spot prices.** The reference source is Finnhub.
- Attribution is included in API observations and the UI footer. Review the official [attribution guide](https://brand.coingecko.com/resources/attribution-guide) before public launch, including any current branding/logo requirements.

Documentation: [RWA](https://docs.coingecko.com/reference/rwas-id), [onchain token](https://docs.coingecko.com/reference/token-data-contract-address), [Finnhub quote](https://finnhub.io/docs/api/quote), [Finnhub market status](https://finnhub.io/docs/api/market-status).

## How Solana is used

1. `getAccountInfo` with `jsonParsed` and `finalized` verifies an initialized mint owned by the SPL Token or Token-2022 program. Evidence includes finalized RPC slot, decimals, supply, authorities and exposed extensions. Cached for five minutes.
2. The registry uses mint addresses, not ticker matching alone.
3. A wallet signs a domain-bound, nonce-bearing login message. Backend verifies Ed25519 against the exact stored message. Challenges expire after five minutes and are atomically single-use. The session grants only access to that wallet's alerts/events.
4. No wallet secret is accepted. No transaction approval, token custody, automatic swap or balance access is required.

This is **not a deployed Solana program**, a trustless price oracle or proof of reserves. Mint verification does not prove issuer solvency, legal entitlement or redeemability. Token-2022 extension data is disclosed, not fully interpreted as a transfer simulation. The console supports injected Phantom/Solflare message signing; Wallet Standard/mobile deep links are future work. Session tokens stay in browser memory, not localStorage.

## Numerical and risk policy

For USD quotes and a reviewed ratio `r` (underlying units per token):

```text
fair_value_usd = reference_price_usd × r
premium_pct   = (token_price_usd / fair_value_usd − 1) × 100
```

Positive = premium; negative = discount. `Decimal`, with 40-digit calculation precision and six decimal places in premium output. Prices and ratios cross JSON/database boundaries as strings; no binary-float premium calculation.

**All** these must hold before publishing a premium or firing an alert:

- Correct CoinGecko underlying ↔ exact Solana mint and expected stock/ETF symbol.
- Finalized initialized SPL mint verification.
- Operator-reviewed units ratio no older than seven days.
- Confirmed reference real-time entitlement and provider-confirmed open US session.
- Positive finite USD prices.
- Both source timestamps present, not more than five seconds in the future, at most 180 seconds old by default.
- Timestamp skew ≤ 90 seconds by default.
- Aggregate token reserve liquidity ≥ $25,000 by default.

On failure: premium/fair value are `null`, specific reasons are recorded, and alerts are suppressed. `/v1/assets` also rechecks age at read time, so an idle worker cannot leave a valid-looking latest comparison. Historical observations preserve their validity **at collection time**, not their validity today.

**Important timestamp limitation:** CoinGecko's chosen endpoint exposes last-trade time, not an independently guaranteed timestamp for the aggregate price publication. The implementation uses that as a conservative freshness proxy and labels it explicitly. This does not establish perfectly synchronized executable quotes. Aggregate reserve is also not order-size-specific execution depth. These limitations belong in the demo.

## Alerts

Wallet-scoped `premium`, `discount` and `absolute` thresholds, nonnegative hysteresis smaller than the threshold, and configurable cooldown (60–86,400 seconds).

- Event fires at/above the threshold when armed and outside cooldown.
- It rearms only at/below `threshold - hysteresis`.
- Invalid comparisons cannot fire or rearm it.
- Snapshot, state transition and durable event are committed together.
- `(alert_id, snapshot_id)` uniqueness prevents duplicate events for the same observation.
- Events are delivered **inside the application by authenticated polling**. Telegram/email/webhook delivery is not implemented; no claim of external push delivery is made.

## API map

| Method | Path | Auth | Purpose |
|---|---|---|---|
| GET | `/health/live`, `/health/ready` | none | Process / database checks |
| GET | `/v1/status` | none | Provider configuration, worker heartbeat, policy |
| GET | `/v1/assets` | none | Registry + latest quality-gated observations |
| GET | `/v1/assets/{id}` | none | Asset detail |
| GET | `/v1/assets/{id}/history?limit=100&before=<epoch>` | none | Newest first, exclusive epoch cursor |
| GET | `/v1/snapshots/{id}/evidence` | none | Calculation inputs and checksum |
| POST | `/v1/auth/challenge` | none | `{wallet}` → exact UTF-8 message |
| POST | `/v1/auth/verify` | none | `{challenge_id, signature}` → JWT (signature base58) |
| GET | `/v1/me` | bearer | Wallet identity |
| POST / GET | `/v1/alerts` | bearer | Create/list own active alerts |
| DELETE | `/v1/alerts/{id}` | bearer | Disable own alert |
| GET | `/v1/events?limit=50&before_id=<event-id>` | bearer | Own events, stable tuple cursor |
| PATCH | `/v1/events/{id}/read` | bearer | Mark own event read |
| GET | `/v1/demo/scenarios` | none | Explicit development fixture mode only |

Interactive schemas: `/docs`; machine contract: `/openapi.json`. No remotely exposed asset-admin or key-setting route.

## Evidence receipts

Each observation stores normalized inputs, provider payload SHA-256 checksums, source identities, mint slot, policy and calculation decision. The envelope is hashed using canonical sorted compact UTF-8 JSON (`allow_nan=false`). `/evidence` lets a judge reproduce the calculation and verify the **stored-envelope checksum**.

This is not an external signature, immutable log, onchain anchoring or a guarantee that a provider's data was true. The server/database operator can modify and rehash an envelope. Raw upstream payloads are **not** retained, only selected fields and their digests; full raw payload audit storage and an independently timestamped anchor are future enhancements.

## Deployment

See [docs/DEPLOYMENT.md](DEPLOYMENT.md) and [docs/SECURITY.md](SECURITY.md).

```bash
# After completing .env production settings as documented:
docker compose up --build -d
```

PostgreSQL is private to the Compose network; no DB port is published. Migrations finish before the API/worker start. Use TLS at a reverse proxy, a strong JWT secret and managed/backup-enabled database before public deployment. PostgreSQL 17 integration/concurrency tests were executed locally. No Docker daemon was available, so Compose itself has not been executed here.

## Tests

```bash
ruff check .
pytest -q
alembic upgrade head
```

Tests cover precise premiums, units ratios, stale/future/skew/missing prices, closed sessions, liquidity, mapping verification, nonce replay, forged/expired signatures, wallet isolation, private alert lifecycle, rate budgets, payload limits, evidence checksums, lease failover, fencing, snapshot idempotency and no alerts on invalid observations. There are 61 passing tests on PostgreSQL (58 passing plus 3 PostgreSQL-only skips on SQLite). Network adapters are tested with mocked HTTP transports, not live financial feeds. See [docs/VALIDATION.md](VALIDATION.md) for actual executed checks and unverified areas.

## Hackathon material

[docs/DEMO_SCRIPT.md](DEMO_SCRIPT.md) contains a 3-minute narrative and submission checklist. Repository code was created for this build; no existing product was imported. Before submission, provide actual build dates, your public repository, hosted app, real-data screenshots and an unlisted/public video. Eligibility still depends on the organizers' regional terms; code delivery does not establish eligibility.
