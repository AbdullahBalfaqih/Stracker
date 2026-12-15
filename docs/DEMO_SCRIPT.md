# Three-minute demo plan

Do not claim synthetic quotes are live. Record the real-data section only after plan coverage and identity mappings have been verified. If markets are closed, demonstrate the honest closed-market suppression rather than forcing a premium.

## 0:00–0:25 — Problem

“Tokenized equities trade onchain beyond the underlying market's session. A five-percent gap can be real dislocation, stale reference data, a different token ratio or thin liquidity. A raw green percentage does not tell a trader which.”

Show the market monitor and explain that a valid comparison needs more than two prices.

## 0:25–1:05 — Actual workflow

With a real reviewed asset configured, show exact Solana mint, token/reference quotes, source times and quality reasons. Open an evidence receipt. Explain CoinGecko's role in underlying identity and onchain data; Finnhub supplies an independent underlying quote.

If no entitled live feed is available, say so. Use a separately labelled fixture demonstration, never a screenshot of invented “live” activity.

## 1:05–1:40 — Differentiator

Show one valid comparison if available. Then open the **synthetic quality lab** and demonstrate closed reference market, stale timestamp and thin liquidity. Explain why the result is suppressed rather than treated as guaranteed arbitrage. Explain units-per-token and reviewed issuer documentation.

## 1:40–2:10 — Solana & alerts

Sign a login message with a test wallet containing no funds. Show the domain and “no spending permission” text. Create an alert on a configured asset. Show hysteresis/cooldown and private event history if a real eligible event exists. Do not manufacture a real-market event for the video.

Show finalized RPC slot and mint owner in evidence; distinguish this from proof of issuer reserves.

## 2:10–2:40 — Engineering credibility

Show `/docs`, tests and architecture briefly. Collector leadership, fenced writes and uniqueness prevent duplicate observations; snapshot and alert commit together. Decimal precision and explicit source timestamps support reproducible calculations.

The envelope checksum is not an oracle attestation. Make this clear rather than overselling “Web3.”

## 2:40–3:00 — Close

“Stracker tells you not only where a gap appears, but when the comparison deserves your attention. Next: issuer corporate actions, additional reference markets, pool-specific depth and external notification delivery.”

## Submission checklist

- [ ] Written eligibility clarification where regional terms apply.
- [ ] Real CoinGecko API access; do not commit keys.
- [ ] Independent reference subscription/coverage/display rights verified.
- [ ] Three to five reviewed Solana asset mappings, ratios and issuer terms.
- [ ] Live deployment on HTTPS, actual domain in login message.
- [ ] Real-data and closed-market behavior tested.
- [ ] PostgreSQL staging/failover and wallet/browser smoke tests.
- [ ] Public source repository, README and `.env.example`.
- [ ] Two to four screenshots/GIFs: market, evidence, alerts, quality lab (label fixtures).
- [ ] Video no longer than three minutes, viewable without permission request.
- [ ] Attribution follows current CoinGecko requirements.
- [ ] Correct track only; no fabricated profits/results.
- [ ] Document actual work dates and any subsequent changes.

Local UI screenshots in this repository demonstrate an unconfigured environment or explicitly synthetic quality lab, not a running financial feed.
