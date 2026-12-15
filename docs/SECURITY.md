# Security and trust model

## Assets and boundaries

- Public: asset mappings, prices, rejection reasons and selected source evidence. No wallet identity in public snapshots.
- Private: wallet alert rules/events and short-lived session tokens.
- Secret: provider keys, RPC URL credentials, JWT signing secret. Stored in environment/secret manager only.
- No private keys, assets or transaction authority are held by the application.

## Implemented controls

- Ed25519 signature verification against an exact server-stored domain/URI/chain/nonce/expiry message.
- Atomic conditional challenge consumption; replay and expired challenges rejected.
- HS256 algorithm allowlist, issuer/audience/expiry/issued-at/subject requirements.
- Ownership enforced in every alert/event lookup; other-wallet objects return 404.
- Database-backed fixed-minute rate limits across API replicas; no trust of user-supplied forwarded IPs by default.
- Strict Pydantic payload schemas and finite Decimal validation; no client-supplied provider URLs.
- Credentials sent in request headers where supported. Exceptions log only type identifiers, not request URLs or raw upstream payloads.
- Provider requests have timeouts, finite retries, budgets, circuit cooldown, response size validation and no redirects.
- Fenced collector writes; idempotent snapshot/event constraints; transactions include alert state.
- No-store for private/auth responses. Browser tokens are memory-only. Provider values enter the UI through textContent, not HTML interpolation.
- Basic security response headers, explicit CORS, no public remote administration endpoint.

## Explicit limitations

- Not independently audited. No WAF, full DDoS mitigation, formal proof, enterprise RBAC or account recovery.
- Fixed-minute quotas allow a burst at the minute boundary. The 50-alert soft application cap is not a fully serialized hard quota under adversarial concurrent creates; use a DB quota row/constraint if monetizing limits.
- JWTs cannot be individually revoked before expiry. No refresh tokens; logout clears browser memory, not a server-side token denylist.
- Rate-bucket state is DB-backed; use edge rate limiting to prevent unauthenticated DB write pressure. Source IP depends on correct proxy configuration.
- Body size enforcement is application-level after bytes arrive; edge request-size and timeout limits are still required.
- `response.content` is size-checked after HTTPX reads it; the fixed upstream domains/RPC operator remain trusted against unbounded-response memory abuse. A fully streaming reader is future hardening.
- No distributed global upstream rate limiter across failover processes. A new leader can start with an empty local budget.
- Solana RPC can lie or be unavailable. Finalized commitment is not a light-client proof. Token-2022 extension interpretation and transaction transfer simulation are not implemented.
- A valid mint does not establish backing, redeemability, liquidity at size, issuer solvency or compliance.
- Operator config and source providers are trusted. Envelope hashes are mutable-server checksums, not externally anchored receipts.
- No automatic split, dividend, rebase or issuer-policy monitoring. Reviewed ratio expires after seven days.
- Finnhub quotes are assumed USD only for the deliberately restricted US stock/ETF registry; adding forex/commodity/non-US symbols without a currency-aware adapter is unsupported.
- The selected CoinGecko last-trade timestamp is only a freshness proxy for the token price; it does not guarantee a synchronized executable quote.
- In-app polling only; no guarantee of push delivery, third-party webhook delivery or trade execution.

## Reporting and operating safely

Do not publish sensitive findings or keys in a public issue. Define a private security contact before deployment. If a provider key leaks, revoke/rotate it immediately and review logs. If the JWT secret leaks, rotate it to invalidate all sessions. If a mapping or issuer ratio is uncertain, disable the asset; do not loosen freshness/quality gates to make the dashboard look populated.
