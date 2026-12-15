# Deployment runbook

## Required production environment

```dotenv
ENVIRONMENT=production
PUBLIC_ORIGIN=https://your-real-domain.example
JWT_SECRET=<unique-random-secret-at-least-48-characters>
AUTO_MIGRATE_DEV=false
ALLOW_FIXTURE_DEMO=false
POSTGRES_PASSWORD=<random-url-safe-password>
COINGECKO_API_KEY=<your-own-key>
COINGECKO_PLAN=pro
FINNHUB_API_KEY=<your-own-key>
SOLANA_RPC_URL=<reliable-mainnet-https-rpc>
REFERENCE_IS_REALTIME=false
```

Generate each secret independently with `python -c 'import secrets; print(secrets.token_urlsafe(48))'`. Never paste secrets into an issue or commit them. `POSTGRES_PASSWORD` is used in a URL in Compose; use URL-safe characters. Set `REFERENCE_IS_REALTIME=true` only after contractual/technical verification of subscription rights and venue coverage.

The Compose services override `DATABASE_URL`, `ENVIRONMENT`, `AUTO_MIGRATE_DEV` and `ALLOW_FIXTURE_DEMO`. Local SQLite development does not need `POSTGRES_PASSWORD`. A production validator rejects the default JWT secret, plain-HTTP public origins, automatic create-all and fixture mode.

```bash
docker compose up --build -d
docker compose logs migrate api worker
curl --fail https://your-real-domain.example/health/ready
curl --fail https://your-real-domain.example/v1/status
```

To add reviewed assets, put the reviewed JSON into a private container-readable path. `docker compose exec api python -m app.cli discover <rwa-id>` can discover candidate mint mappings. Run `add-asset` from a one-off container with a read-only bind mount of the reviewed JSON or copy it into the API container using your deployment tooling. No remote admin HTTP endpoint exists.

## Proxy and resource policy

- Terminate TLS at a managed gateway/reverse proxy. Bind internal services to `0.0.0.0`; the browser uses same-origin relative paths.
- API defaults to **not trusting forwarded headers**. Request IP rate limits may then apply to the proxy's shared IP. At a trusted ingress, set explicit `--proxy-headers --forwarded-allow-ips=<trusted-proxy-ip>` and ensure untrusted clients cannot connect directly to the API. Never trust arbitrary forwarded IPs.
- Add edge request/body limits and authentication endpoint abuse protection. App POST/PATCH/PUT bodies are capped at 16 KiB; edge limits should reject oversized uploads earlier.
- Strict-origin CORS by default (empty cross-origin allowlist). Add only your owned UI origin to `CORS_ORIGINS` if separating frontend/backend.
- API worker concurrency and provider quotas are different. Multiple API replicas do not increase the collector rate budget. Run one active collector with optional warm standby; database lease failover takes up to 180 seconds.
- Provider budget is per active worker/provider, defaults to 45 requests/minute, with up to three attempts and 60-second circuit cooldown. Warm caches reduce RWA/mint lookups. Retries and failover are not a contractual global vendor quota guarantee. Start with 3–5 assets and a ≥60-second poll; monitor your plan usage. Local limit exhaustion fails closed instead of exceeding the configured budget.
- All financial arithmetic is application Decimal, stored as strings; the database is not used to aggregate rounded currency floats.

## Database operations

- `alembic upgrade head` before starting services. Do not run `create_all` for production migrations.
- Back up PostgreSQL with automated PITR and test restores. Snapshots/evidence grow continuously; design an archive/retention policy for your deployment before sustained ingestion. Current worker cleans expired challenges and old rate buckets, not financial history.
- Protect DB network access; no public DB port in Compose. Encrypt backups and storage.
- JWT secret rotation invalidates every session; sessions last 30 minutes by default. Individual session revocation/refresh is not implemented.
- `/health/live` means process alive; `/health/ready` means DB readable. Neither implies market-data freshness. Alert on stale `/v1/status` collector heartbeat and repeated snapshot rejection reasons separately.
- If issuer splits/rebases/changes terms, disable the asset immediately, review the unit ratio, and run `python -m app.cli review-asset asset.json` after the issuer review. Old snapshot evidence retains its original ratio. Automated corporate actions are not supported.

## Go-live gates (not optional)

1. Confirm organizer eligibility and data licensing.
2. Run PostgreSQL-backed integration, race and failover tests in staging.
3. Test real CoinGecko/Finnhub schemas and plan entitlements, including 401/403/429 responses.
4. Test Phantom/Solflare signing on the actual HTTPS domain, signature rejection, replay, ownership and expiry.
5. Review every issuer/mint/ratio mapping and corporate-action policy manually.
6. Confirm closed-market behavior and live-feed latency during an actual market session.
7. Run security review, dependency audit and load tests; set edge throttling and observability.
8. Verify backups, restore process and rollback plan.

A temporary local PostgreSQL 17 instance was used successfully for integration and concurrency tests. No Docker runtime, TLS hosting or managed production database was configured. These are deployment instructions, not claims of completed production rollout.
