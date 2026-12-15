# Free-tier backend deployment

The frontend runs as a Next.js project with root directory `frontend`. The API is a separate FastAPI Vercel project using the repository root, Python 3.13 and `app.main:app`. PostgreSQL is hosted in a separately authorized Supabase Free project. Limits, inactive-project pauses and provider entitlements still apply; this is not a production uptime guarantee.

## Database and credentials

Apply the Alembic schema before production traffic. Enable RLS on every application table and revoke direct `anon`/`authenticated` access: wallets use the FastAPI authorization layer, not Supabase's public table API. Do not use the database password or service-role credentials in the frontend.

Vercel requires a reachable PostgreSQL endpoint. Use the exact **Transaction pooler** connection string from the Supabase Connect dialog when direct IPv6 is unavailable. SQLAlchemy uses `NullPool` and disables prepared statements in Vercel functions. Do not guess or publish connection credentials.

Required server-only configuration: `ENVIRONMENT=production`, `DATABASE_URL`, unique `JWT_SECRET`, frontend HTTPS `PUBLIC_ORIGIN`, `AUTO_MIGRATE_DEV=false`, and `ALLOW_FIXTURE_DEMO=false`. Leave `REFERENCE_IS_REALTIME=false` until reference rights and coverage are verified.

## Scheduled collector

`POST /internal/collect` is disabled without `COLLECTOR_SECRET`. When enabled, it requires `Authorization: Bearer <COLLECTOR_SECRET>` and waits for one bounded collector invocation. It does not detach background work. Existing database lease, fencing and idempotency rules are preserved; a completed invocation releases only its own lease. The request has a 90-second collection time budget.

A scheduler must be explicitly provisioned after database connectivity, credentials, reviewed assets and the request's protection configuration have been verified. Vercel Hobby's daily cron allowance must not be represented as continuous minute-by-minute monitoring. No scheduler is enabled merely by deploying this endpoint.

## Live-data gates

An online API and database do not establish an eligible market comparison. Configure CoinGecko and an independent reference provider, confirm display/real-time entitlements, register reviewed exact mints and issuer ratios, and test the full pipeline. The synthetic frontend must remain clearly labeled. No synthetic asset or price is inserted into the live database to make it appear ready.
