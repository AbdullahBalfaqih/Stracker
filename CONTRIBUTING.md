# Contributing to Stracker

Stracker values correct comparisons, visible uncertainty and reproducible behavior. Improvements to data quality, usability, reliability and documentation are welcome.

## Before opening a change

- Search existing issues and describe the user problem, not only an implementation preference.
- Keep a change focused. Explain behavior changes and any new provider entitlement or data-display requirements.
- Never include API keys, private RPC credentials, wallet seeds, database dumps or real user records.
- Do not loosen quality gates simply to make an empty live view look populated.

## Local development

Follow [the quick start](README.md#quick-start). Provider credentials are not required for the synthetic frontend or mocked backend unit tests. Keep `.env` local and use `.env.example` for documented configuration names.

```bash
ruff check .
pytest -q
npm run test:charts --prefix frontend
npm run web:build
```

For UI changes, check desktop and narrow layouts, English and Arabic RTL, keyboard access, focus states and reduced motion. Start both services and run relevant `tests/browser_*.py` scripts with Playwright and Chromium installed. Generate the portable demo with `npm run web:portable` before offline-preview checks.

## Financial and provider changes

- Keep prices and ratios as decimal strings at JSON/database boundaries.
- Add tests for valid and invalid observations, missing/future/stale timestamps and conflicting asset identity.
- Preserve independent reference pricing; do not substitute the token market's own aggregate price.
- Disclose any new timestamp proxy or liquidity limitation.
- Use mocked transports for routine tests. Do not spend paid API quota or submit blockchain transactions through CI.

## Pull-request checklist

- State the problem, proposed behavior and relevant issue.
- Include executed test commands and distinguish them from untested assumptions.
- Add screenshots for visible changes; label synthetic data explicitly.
- Update setup, environment and API documentation when behavior changes.
- Confirm that no secrets, local databases, generated dependencies or build caches are included.

## Security and licensing

Follow [SECURITY.md](SECURITY.md) for sensitive findings. No public security disclosure is required before a private reporting channel is established.

The repository does not currently grant a blanket open-source license for original code. Before a substantial contribution intended for redistribution, agree on contribution and licensing terms with the repository owner. Third-party dependencies retain their existing licenses.
