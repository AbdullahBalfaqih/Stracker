<div align="center">
  <img src="docs/brand/stracker-mark.png" width="76" alt="Stracker mark" />
  <h1>Stracker</h1>
  <p><strong>See the gap. Understand the evidence.</strong></p>
  <p>A quality-gated premium and discount tracker for tokenized stocks on Solana.</p>
  <p>
    <a href="#the-product">Product</a> ·
    <a href="#quick-start">Quick start</a> ·
    <a href="#how-coingecko-api-is-used">CoinGecko API</a> ·
    <a href="#how-solana-is-used">Solana</a> ·
    <a href="#hackathon">Hackathon</a> ·
    <a href="docs/ENGINEERING.md">Engineering</a>
  </p>
  <p><a href="https://nextjs.org"><code>Next.js</code></a> <a href="https://fastapi.tiangolo.com"><code>FastAPI</code></a> <a href="https://solana.com"><code>Solana</code></a> <a href="https://www.coingecko.com/en/api"><code>CoinGecko API</code></a></p>
  <p>
    <a href="https://x.com/coingecko_api"><img src="docs/brand/coingecko-card.png" width="220" height="72" alt="CoinGecko API — @coingecko_api" /></a>
    &nbsp;
    <a href="https://x.com/superteam"><img src="docs/brand/superteam-card.png" width="220" height="72" alt="Superteam — @superteam" /></a>
    &nbsp;
    <a href="https://x.com/solana"><img src="docs/brand/solana-card.png" width="220" height="72" alt="Solana — @solana" /></a>
  </p>
  <p>
    Built for <strong>Long Tail</strong>, organized by
    <a href="https://x.com/coingecko_api">CoinGecko API (@coingecko_api)</a> and
    <a href="https://x.com/superteam">Superteam (@superteam)</a>.<br />
    Built on <a href="https://x.com/solana">Solana (@solana)</a>.
  </p>
</div>

![Stracker market workspace with token/reference comparisons, premium history and an alert composer](docs/images/01-overview.png)

> **Demo disclosure:** prices, chart histories and alert events in the screenshots and video are synthetic. The live backend starts with an empty asset registry. CoinGecko Pro authentication has been verified with `/ping`; independent-reference setup, live asset registration and end-to-end collection are not yet complete. Stracker does not execute trades or hold assets.

## The problem

A tokenized stock and its underlying equity trade in different environments. A visible price gap can be meaningful—or simply reflect a stale quote, thin liquidity, mismatched timestamps, a closed reference market or an incorrect token-to-share ratio.

A percentage without that context can create false confidence. A useful comparison must answer three questions:

1. Are these actually the same underlying asset?
2. Are the prices fresh, comparable and supported by enough liquidity context?
3. Can the user inspect the inputs behind the result?

## The solution

Stracker brings the token price, an independent USD reference and explicit quality checks into one decision workflow: **compare, inspect, monitor**.

It calculates a premium or discount only when the comparison passes its policy. When it fails, Stracker suppresses the percentage, explains the reason and prevents the observation from triggering an alert. Missing evidence is not replaced with an invented signal.

### Why now

As traditional assets become accessible onchain, users need to understand the boundary between continuous token markets and the sessions, pricing entitlements and issuer terms of the underlying asset. Stracker focuses on that comparison layer—not custody, execution or guaranteed arbitrage.

### Who it is for

- **Tokenized-equity users** evaluating whether a displayed price difference deserves further investigation.
- **Market analysts** reviewing freshness, liquidity context and token/reference relationships.
- **Risk-conscious builders** who need inspectable inputs rather than an unexplained premium number.

## The product

| Capability | What the user gets |
| --- | --- |
| Market comparison | Token price, independent USD reference, premium/discount and aggregate reserve liquidity in one view. |
| Interactive history | Asset and time-range controls, OHLC premium charts, and miniature histories with pointer, keyboard and touch inspection. Live history comes from collected observations, not invented backfills. |
| Quality-first discovery | Search, watchlist and premium/discount filters, with a separate review path for suppressed comparisons. |
| Inspectable evidence | Quality reasons, calculation inputs, mint-check context and stored-envelope checksums. |
| Controlled monitoring | Premium, discount and absolute thresholds with cooldown and hysteresis. Live alerts are wallet-scoped; demo alerts remain local to the browser. |
| Clear data boundaries | Explicit demo/live modes, a provider-setup screen and no fabricated wallet signatures or blockchain receipts. |
| Accessible workspace | Responsive layouts, English and Arabic RTL, reduced-motion support and locally bundled fonts. |

### Product walkthrough

| Inspect the comparison | Monitor a threshold |
| --- | --- |
| ![Asset detail showing a suppressed comparison and quality reasons](docs/images/02-quality-gates.png) | ![Locally saved demo alert and a simulated in-app event](docs/images/03-alerts.png) |
| Invalid observations explain what failed instead of displaying a confident percentage. | Cooldown and rearm rules reduce repeat noise. This screenshot shows a local simulation, not a live notification. |

![Stracker integrations screen explaining CoinGecko, independent references and Solana mint validation](docs/images/04-integrations.png)

**Demo film:** [watch or download the 2:30 English walkthrough](docs/media/Stracker-demo-150s.mp4) · [English subtitles](docs/media/Stracker-demo-en.srt). GitHub may offer the MP4 as a download. A public YouTube, Loom or X link is still needed for the hackathon submission.

## What makes Stracker different

- **A suppressed result is a useful result.** Invalid observations produce specific reasons and cannot fire alerts.
- **The reference remains independent.** CoinGecko powers asset identity and the token side; it is not misrepresented as an independent stock quote.
- **Ratios are reviewed, not assumed.** A token is not automatically treated as one share. Operator-reviewed issuer terms determine the units-per-token ratio.
- **Evidence is inspectable, not overstated.** A receipt checksum supports reproducibility; it is not an immutable proof or external attestation.
- **The demo is separated from live state.** Synthetic prices and local events never seed the live market database.

## How CoinGecko API is used

CoinGecko data is part of the comparison pipeline, not a decorative integration.

| API surface | Role in Stracker |
| --- | --- |
| `GET /rwas/{id}?tokens=true&tokenized_market_data=false` | Resolve the underlying asset, token identity and exact Solana mint relationship. |
| `GET /onchain/networks/solana/tokens/{mint}` | Read the token USD price, aggregate reserve liquidity and last-trade timestamp. |

The backend validates mappings, applies request budgets and caching, and stores selected source fields and payload digests with each observation. Provider credentials stay on the server.

**An independent equity quote is required separately.** The current reference adapter uses Finnhub. CoinGecko RWA aggregate prices are not reused as the underlying stock's independent spot price.

Two important boundaries:

- The last-trade timestamp is a conservative freshness proxy, not a guaranteed timestamp for aggregate-price publication.
- Aggregate reserve liquidity is not executable depth for a particular order size.

See the [RWA endpoint documentation](https://docs.coingecko.com/reference/rwas-id), [onchain token endpoint](https://docs.coingecko.com/reference/token-data-contract-address) and [integration details](docs/ENGINEERING.md#how-coingecko-api-is-used).

## How Solana is used

1. **Asset identity:** the registry keys assets by exact Solana mint address, not ticker matching alone.
2. **Finalized mint checks:** `getAccountInfo` with `jsonParsed` at `finalized` commitment verifies an initialized mint owned by the SPL Token or Token-2022 program. Selected account fields and the returned slot are included in evidence.
3. **Wallet identity:** an injected Phantom or Solflare wallet signs a domain-bound challenge. The backend verifies Ed25519 signatures, enforces expiry and single use, then scopes private alerts and events to that wallet.
4. **No spending authority:** sign-in is a message signature, not a transaction approval. No private key, custody permission or automatic swap is requested.

Stracker is **not a deployed Solana trading program**, a trustless oracle or proof of reserves. A valid mint does not establish issuer solvency, redeemability or legal rights. Wallet signing is implemented but was not performed in the demo recording.

## Architecture

```mermaid
flowchart TD
    Registry[Operator-reviewed asset registry]
    RWA[CoinGecko RWA identity]
    Market[CoinGecko onchain market data]
    Reference[Independent USD reference: Finnhub]
    RPC[Solana RPC: finalized mint checks]
    Engine[Decimal calculation and quality policy]
    Worker[Leased and fenced collector]
    Store[(PostgreSQL / SQLite)]
    API[FastAPI REST API]
    UI[Next.js product workspace]
    Wallet[Solana wallet: signed login challenge]

    Registry --> Engine
    RWA --> Engine
    Market --> Engine
    Reference --> Engine
    RPC --> Engine
    Engine --> Worker
    Worker --> Store
    Store --> API
    API --> UI
    Wallet --> API
```

The API and collector run as separate processes. A database lease elects a collector, fenced writes reject expired ownership, and unique observation/event constraints prevent duplicate work. Snapshot persistence, alert-state transitions and durable events commit together.

| Layer | Implementation |
| --- | --- |
| Web | Next.js App Router, React, TypeScript, Inter, Framer Motion and GSAP |
| API and policy | FastAPI, Pydantic, Python `Decimal`, HTTPX |
| Persistence | SQLAlchemy, Alembic, SQLite for local development, PostgreSQL for deployment |
| Identity | Solana JSON-RPC, Ed25519 verification, short-lived JWT sessions |
| Developer tooling | CoinGecko SDKs and MCP configuration, Solana Kit and reproducible dependency locks |
| Checks | Pytest, Ruff, chart-geometry checks and Playwright browser suites |

## Comparison and risk policy

For a reviewed ratio `r`, expressed as underlying units per token:

```text
fair_value_usd = reference_price_usd × r
premium_pct   = (token_price_usd / fair_value_usd − 1) × 100
```

A positive value is a premium; a negative value is a discount. Financial calculations use `Decimal` with 40-digit precision, and premium output has six decimal places. Prices and ratios cross JSON and database boundaries as strings.

Default eligibility gates include:

| Gate | Default requirement |
| --- | --- |
| Identity | CoinGecko mapping, expected reference symbol and exact Solana mint agree. |
| Mint | Initialized SPL mint verified at finalized commitment. |
| Ratio review | Issuer ratio reviewed within seven days. |
| Reference context | Confirmed real-time entitlement and provider-confirmed open US session. |
| Price integrity | Positive, finite USD prices with both source timestamps present. |
| Freshness | Source ages no greater than 180 seconds; no more than five seconds in the future. |
| Synchronization | Source timestamp skew no greater than 90 seconds. |
| Liquidity context | Aggregate reserve liquidity of at least USD 25,000. |

On failure, the premium and fair value are `null`, reasons are retained and alerts are suppressed. Read-time freshness checks also prevent a stopped collector from leaving a valid-looking latest result.

**Current live scope:** reviewed Solana tokenized assets with US-listed, USD stock/ETF references. Commodities, FX, non-US calendars and automated corporate-action handling require additional adapters.

## Quick start

### Prerequisites

- Python 3.11 or newer.
- Node.js 22 and npm.
- No wallet, API key or funded account is needed to explore the synthetic frontend.

```bash
git clone https://github.com/AbdullahBalfaqih/Stracker.git
cd Stracker

python -m venv .venv
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.lock
cp .env.example .env
python -m app.cli init-db

npm ci --prefix frontend
```

Start the backend and frontend in separate terminals, from the repository root:

```bash
# Terminal 1, virtual environment activated
uvicorn app.main:app --host 0.0.0.0 --port 8000 --no-proxy-headers
```

```bash
# Terminal 2
npm run web:dev
```

Open **http://localhost:3000** for the product and **http://localhost:8000/docs** for the API. The Next.js server proxies `/v1/*`, `/health/*`, `/docs/*` and `/openapi.json` requests to FastAPI; browser-facing code does not need to know the API host.

For a production frontend build:

```bash
npm run web:build
npm run web:start
```

For a single-file, synthetic demo without running services:

```bash
npm run web:portable
# Open frontend/portable/index.html in a browser.
```

### Enable live collection

1. Add `COINGECKO_API_KEY`, the appropriate `COINGECKO_PLAN`, and `FINNHUB_API_KEY` to your local `.env`. Check endpoint entitlements and market-data display rights.
2. Configure a reliable Solana mainnet RPC and confirm the reference subscription's real-time coverage before setting `REFERENCE_IS_REALTIME=true`. It is intentionally false by default.
3. Discover and review exact underlying-to-mint mappings and issuer units-per-token terms.
4. Register reviewed assets with the operator CLI. Start the worker separately:

```bash
python -m app.worker
```

5. Inspect `/v1/status`, quality reasons and evidence before relying on any comparison. History begins with actual collection; it is not fabricated.

See the [complete live setup and asset-registration guide](docs/ENGINEERING.md#enable-real-data), [environment template](.env.example) and [deployment guide](docs/DEPLOYMENT.md). Never place provider keys in `NEXT_PUBLIC_*` variables or commit `.env`.

## Validation

```bash
ruff check .
pytest -q
npm run test:charts --prefix frontend
npm run web:build

# Optional PostgreSQL integration checks:
TEST_POSTGRES_URL=postgresql+psycopg://USER:PASSWORD@localhost/stracker_test pytest -q
```

The latest local SQLite run completed with **62 passing tests and three PostgreSQL-only skips**. Earlier local PostgreSQL validation completed with 61 passing tests. Adapter unit tests use mocked upstream transports; those results do not establish live-feed accuracy or entitlements.

Browser checks cover alert validation and local saves, route-state persistence, distinct interactive chart histories, touch/keyboard controls, reduced motion, desktop/mobile layouts, Arabic RTL and the exact user-supplied Stracker identity. To run browser checks, install Playwright and Chromium, start both services, generate `frontend/portable/index.html` with `npm run web:portable`, then run the relevant script in `tests/browser_*.py`.

GitHub Actions is configured for Python checks, database migrations, PostgreSQL integration tests, frontend builds and chart tests. No remote CI result is claimed before the first successful push.

## Hackathon

Stracker is prepared for **Long Tail: Trading & Financial Markets with CoinGecko Data**, the trading and financial-markets track of the Long Tail Solana hackathon by **CoinGecko API and Superteam**.

The official track includes a tokenized-asset premium tracker as an example: compare tokenized assets against an independent reference and provide alerts. Stracker's implementation focuses on reviewed asset ratios, quality-gated calculations, inspectable evidence, wallet-scoped monitoring and a clear demo/live boundary.

| Requirement | Repository material |
| --- | --- |
| Working product | Next.js frontend, FastAPI backend, collector, migrations and operator CLI. |
| CoinGecko at the core | RWA asset identity and onchain price/liquidity integration. |
| Meaningful Solana use | Exact mint identity, finalized account checks and signed wallet challenges. |
| Reproducible setup | Locked dependencies, `.env.example`, CLI and deployment notes. |
| Product screenshots | Four real application captures in [docs/images](docs/images/README.md). |
| Demo, under three minutes | [2:30 English product film](docs/media/Stracker-demo-150s.mp4), with [subtitles](docs/media/Stracker-demo-en.srt). |
| Clear limitations | Synthetic walkthrough disclosure, live setup requirements and [security model](docs/SECURITY.md). |

**Before submission:** publish the application/demo URL and a publicly viewable video on a supported host; confirm build-period evidence, regional eligibility and all current organizer terms. This repository does not claim an accepted submission, an award or organizer endorsement.

Official references: [track and submission requirements](https://superteam.fun/earn/listing/long-tail-trading-and-financial-markets-with-coingecko-data) · [Long Tail hackathon](https://superteam.fun/earn/hackathon/long-tail) · [builder resources](https://faint-thicket-5vqq.here.now/).

## Organizers, data and acknowledgments

<p>
  <a href="https://www.coingecko.com/en/api"><img src="docs/brand/coingecko.svg" height="28" alt="CoinGecko" /></a>
  &nbsp;&nbsp;&nbsp;
  <a href="https://superteam.fun/earn"><img src="docs/brand/superteam.svg" height="28" alt="Superteam" /></a>
  &nbsp;&nbsp;&nbsp;
  <a href="https://solana.com"><img src="docs/brand/solana.png" height="28" alt="Solana" /></a>
</p>

- **[CoinGecko API (@coingecko_api)](https://x.com/coingecko_api):** hackathon co-organizer and core RWA/onchain market-data provider.
- **[Superteam (@superteam)](https://x.com/superteam):** hackathon co-organizer and Earn submission platform.
- **[Solana (@solana)](https://x.com/solana):** asset network and wallet-identity infrastructure used by the project; not represented here as a sponsor of Stracker.
- **Finnhub:** independent equity-reference adapter; not a project sponsor.
- **Open-source tooling:** Next.js, React, FastAPI, SQLAlchemy, Alembic, PyNaCl, Framer Motion, GSAP and the other dependencies retain their respective licenses.
- **Builder resources:** CoinGecko/Solana documentation, skills and the Long Tail Builder Kit were used as development references. The product is not presented as an official CoinGecko or Superteam application.

Company, issuer and provider marks are used for identification only. No affiliation, endorsement, data-redistribution right or trademark license is implied. See [asset attribution](docs/ATTRIBUTION.md) and the [CoinGecko attribution guide](https://brand.coingecko.com/resources/attribution-guide).

## Roadmap

- Complete reference-feed entitlement checks, reviewed live registrations and sustained live collection.
- Add externally delivered notifications with explicit delivery guarantees and failure handling.
- Add pool-level execution context, fees and order-size-aware liquidity analysis.
- Automate issuer-policy, split, dividend and rebase review workflows.
- Extend wallet connectivity beyond injected desktop providers.
- Introduce independently timestamped receipt anchoring after the offchain evidence model is hardened.

These are planned improvements, not existing production capabilities.

## Documentation and contribution

| Document | Purpose |
| --- | --- |
| [Engineering reference](docs/ENGINEERING.md) | Detailed live setup, architecture, precision policy, API map and evidence semantics. |
| [Frontend guide](frontend/README.md) | Application structure, motion, portable demo and UI checks. |
| [Free-tier deployment](docs/FREE_DEPLOYMENT.md) | Serverless API, Supabase database and scheduling constraints. |
| [Deployment](docs/DEPLOYMENT.md) | Processes, containers, database and reverse-proxy requirements. |
| [Security model](docs/SECURITY.md) | Trust boundaries, implemented controls, limitations and reporting guidance. |
| [Validation](docs/VALIDATION.md) | Executed checks and explicitly unverified areas. |
| [Contributing](CONTRIBUTING.md) | Development expectations and change-review checklist. |
| [Arabic overview](README_AR.md) | Arabic product and setup summary. |

Issues and pull requests are welcome. Do not publish credentials, sensitive wallet information or exploitable security details in public issues. See the [security reporting policy](SECURITY.md).

**Licensing:** no blanket open-source license is granted for original project code in this repository at this stage. Third-party dependencies and attributed resources retain their own licenses. Contact the repository owner before reuse beyond applicable legal rights.

---

Stracker is a research and monitoring prototype. It is not investment advice, a broker, a custody service or a guarantee of executable arbitrage. Market data and tokenized-asset rights require independent verification.
