# Executed validation — 5 December 2026

These results describe this workspace build, not a deployed financial service.

| Check | Actual result |
|---|---|
| Python / lint | Python 3.13.18; `ruff check .` passed |
| SQLite automated suite | **58 passed, 3 skipped** (the skips require real PostgreSQL) |
| Real PostgreSQL 17 automated suite | **61 passed** |
| PostgreSQL race: challenge reuse | Two concurrent consumers → exactly one success, one rejection |
| PostgreSQL race: collector election | Eight concurrent candidates → exactly one leader |
| PostgreSQL race: rate budget | Ten concurrent calls to budget five → exactly five successes |
| Full mocked-feed integration | Real HTTP adapters → quality engine → snapshot transaction → alert event passed |
| In-flight config changes | Disabled assets / changed unit ratio reject an already-fetched observation |
| SQLite migrations | Fresh upgrade, downgrade to base, re-upgrade passed |
| PostgreSQL migrations | Initial Alembic upgrade on a real UTF-8 PostgreSQL 17 database passed |
| PostgreSQL SQL generation | Offline DDL generated in `postgresql-initial-schema.sql` |
| HTTP smoke | `/health/ready`, `/v1/status`, OpenAPI and console responded successfully |
| Chromium browser smoke | Desktop + 390px mobile passed; no JavaScript page errors |
| Synthetic lab | Healthy premium/discount calculated; closed/stale/thin states suppressed |
| Browser wallet without extension | Clear installation/full-tab guidance displayed |
| Screenshots | Three actual Chromium captures, explicitly unconfigured or synthetic |

The pytest run emitted one upstream Starlette deprecation warning about its HTTPX test-client compatibility. It did not cause a test failure. Browser smoke uses an optional Playwright installation, not a required runtime dependency.

## Reproduce tests

```bash
pip install -r requirements.lock
ruff check .
pytest -q
```

For real PostgreSQL tests, create a **disposable UTF-8 database ending in `_test`**, then:

```bash
TEST_POSTGRES_URL=postgresql+psycopg://user:password@localhost:5432/paritylens_test pytest -q
```

**Warning:** the test fixture creates and drops application tables in that disposable database. Never use a production URL. The `_test` suffix check is a guard, not a complete safety boundary.

For the optional browser smoke:

```bash
pip install playwright
playwright install --with-deps chromium
# Start the local API on port 8000 with ALLOW_FIXTURE_DEMO=true, no configured assets.
python tests/browser_smoke.py
```

The CI workflow contains both SQLite and PostgreSQL test commands; CI execution on a remote host has not happened yet.

## Not validated / not claimed

- Paid/live CoinGecko or Finnhub credentials, plan access, display rights, feed latency or current exchange session responses.
- Real mainnet issuer asset configuration and reviewed units ratios; no invented mint addresses are seeded.
- A wallet browser extension signing against a public HTTPS deployment (the Ed25519 backend flow is tested with generated test keys).
- Docker image build or Compose execution, load/soak testing, external security audit, public hosting, TLS or production backups.
- Telegram, email or external webhook push delivery; only durable in-app events are implemented.
- A deployed onchain program, oracle, immutable receipt anchoring, proof of backing or transfer simulation.
- Organizer eligibility, prize outcomes or a completed hackathon submission.

## Environment note

The first temporary PostgreSQL database used the cluster's SQL_ASCII default; the driver returned raw bytes for text metadata. It was recreated as UTF-8, matching normal PostgreSQL production setups, after which migration and all tests passed. Provision production databases as UTF-8.
