# Stracker interface revision

## Revision 8 — purpose-built alert composer (current)

Rebuilt the right rail as `AlertComposer.tsx`, a single flat financial settings form instead of a trading-terminal imitation. Removed nested cards, oversized percentage/duration readouts, the ruler slider, repeated quick-choice chips, and decorative distance/risk labels. Direction and notification interval are ordinary labelled selects; threshold is directly editable with a percent suffix. Rearm margin is available under a native advanced-settings disclosure with an explanation. A single save button and honest local/live notice complete the form; a small definition list provides price/reference context.

The rail has a single white surface, 1px neutral border, 6px outer corners, 4px control corners, no shadow, and 39px inputs. Header wallet/language/notification controls no longer float as raised white cards; the demo/live strip is plain text with a link-style action. Inter, company marks, reduced-motion handling, chart tools and previous data safeguards are retained.

Saving now validates editable threshold/band values (finite ranges, band smaller than threshold, up to six decimal places) before opening wallet authentication. Exact decimal input is preserved rather than silently rounded to two places. Existing API rules/cooldown policy are unchanged. Browser validation checks real local-rule persistence, errors, context drawer and responsive RTL.

## Revision 7 — analytical asset mini charts 

Replaced the shared decorative downsampled wave with a dedicated `MiniPremiumChart` and pure `chart-geometry.ts` utilities. Eligible demo assets have distinct seeded 240-observation premium series for each range; these exact observations also produce the main chart's OHLC candles. Final mini values match the latest displayed premium. Shapes remain explicitly synthetic, with no invented volume or order flow.

Charts have monotone interpolation bounded by actual point extrema, subdued area fill and a starting-value baseline, high/low percentage scale, current-range label and timestamp context. Pointer, keyboard (arrows/Home/End/Escape), and touch inspection show the historical premium and time without changing the latest token price. Axis/chart direction stays chronological left-to-right in the Arabic interface. No glow, pulsing endpoint, card-selection paint or new decorative icon was added.

Asset selection is now a separate header button, not a button nesting an interactive chart. Responsive SVGs use ResizeObserver; each gradient/clip identifier is unique. Framer path reveals respect reduced motion. The chart range follows the main chart controls.

In live mode, only received observations for the selected asset/range are plotted. Non-selected/unloaded series show a load hint; suppressed assets show the reason and no invented chart. A history key prevents temporarily showing a previous asset/range's series while a new request is pending.

Validation includes `npm run test:charts --prefix frontend` (16 distinct paths, OHLC consistency, bounds and empty/flat data) and `python tests/browser_mini_charts.py` (pointer, keyboard, touch, ranges, RTL, real-observation-only live rendering).

## Revision 6 — Next.js and restrained motion 

The application now uses Next.js App Router with persistent client workspace state and actual URL routes. Framer Motion manages presence/exit of dialogs, drawers and toast messages; GSAP/@gsap/react manage scoped page-entry and chart-switch transitions. No selection painting, new decorative color or price-number animation was introduced. System reduced-motion preference bypasses GSAP and uses zero-duration overlay transitions. Existing CSS entrance animations were removed so transforms have one owner. The separate esbuild single-file preview is an offline demo, not a substitute for the production Next.js server.

## Revision 5 — Inter and natural-case labels 

The user superseded the Outline request with **Inter** as the system-wide family. Bundled Inter is first in the common font stack, including the Arabic interface, inputs, numeric displays, code and evidence text. IBM Plex Sans Arabic remains only a glyph fallback because Inter does not contain Arabic characters. Removed all-uppercase prose labels from direction controls, alert dialogs and asset details; kept actual ticker symbols, currency codes and machine-readable data unchanged. Removed wide tracking on the formerly uppercase labels.

## Revision 4 — restrained surfaces

Following the user's review of the selected design:

- Removed decorative navigation icons, Solana mark from the language control, status dots, colored quality pills, footer brand/provider imagery and redundant action icons. Company marks, useful icon-only controls and data-chart legends remain.
- Removed the black selected-card border, selected-row gradient, raised-card hover effect, and colored backgrounds on premium/quality badges. Price direction keeps mint/red text; candle directions remain mint/yellow as in the reference.
- Selection in tabs and chips uses a quiet text underline, not a highlighted surface. Selecting a ticker no longer changes its border, background, or shadow. Keyboard-only focus remains visible; pointer selection creates no persistent ring.
- Reduced outer-frame corners from 34 to 20 px, panel/ticker corners from 24 to 14 px, and builder-card corners from 18 to 10 px. Small controls use 6 px corners.
- At intermediate desktop/tablet widths, the table fits its container without horizontal scrolling; full asset details remain reachable by selecting the company name.
- Earlier font request (superseded by revision 5): the user confirmed **a typeface named Outline**, not outline icons. Its exact file/link has not been provided. No unrelated font has been substituted or represented as Outline. Existing bundled Inter and Plex Arabic remain temporarily, centralized through `--font-latin` / `--font-arabic` for replacement once the user provides the intended font. Arabic coverage must be checked before promising a single family for all scripts.

## Revision 3 — soft-glass trading workspace

The current interface takes the visual language of the trading dashboard the user supplied (`design-reference/voltrex-reference.png`). It does not copy that dashboard's branding. Its trading controls are mapped onto what Stracker actually does: monitoring and alerts, not order execution.

| Reference element | Stracker equivalent |
| --- | --- |
| Centered pill navigation, wallet pill, round icon buttons | Overview / Watchlist / Alerts / Sources pills; wallet, language and notifications |
| Large pair price + change badge, timeframe pills, tool icons | Selected token price + premium badge; 1H/24H/7D/30D; watchlist, evidence and refresh tools |
| Mint/yellow candlestick chart, dashed price tag, tooltip bubble | Premium/discount candles (widened vs. narrowed), dashed current-value tag, hover OHLC tooltip, parity line |
| BUY/SELL segmented control | PREMIUM / DISCOUNT / BOTH alert direction |
| Amount, leverage slider, stop-loss / take-profit chip cards | Threshold slider with live-gap marker, cooldown chips, rearm-band chips |
| “Place Buy” button and execution details | “Set alert” (saves a real local/backend rule) plus token/reference price, units, liquidity, quality and observation time |
| Pair cards with sparklines | Clickable asset cards with real company logos and synthetic trend lines |

Further changes:
- Inter (Latin) and IBM Plex Sans Arabic are bundled under the OFL (`frontend/src/fonts`), so the standalone preview needs no network connection.
- Demo candles are aggregated from a single deterministic synthetic series, so every candle's open, high, low and close are consistent and the last close equals the displayed premium. Live candles bucket real eligible observations only. Suppressed assets draw no history.
- Responsive layouts: two-column builder on tablet; stacked layout, an off-canvas drawer (correct in RTL) and a reduced-column table on phones. No horizontal overflow at 320, 390, 768 or 1512 px in English or Arabic.

## Earlier revision


## Direction

The interface takes data-first patterns from CoinGecko and the compact navigation, neutral surfaces, restrained purple active states, and fine separators of Superteam Earn. It is an independent product, not an official sponsor interface or a pixel-for-pixel clone.

References reviewed:
- https://www.coingecko.com/
- https://www.coingecko.com/en/stocks/apple
- https://superteam.fun/earn

Superteam was visually reviewed in a browser screenshot. CoinGecko content was fetched; its browser screenshot was blocked by a challenge and was not used as a visual reference.

## Changes

- Replaced the dark sidebar and fictional workspace selector with horizontal navigation.
- Removed slogans, the ornamental quality gauge, decorative metric cards, and letter-based asset icons.
- Prioritized the asset table; moved the supporting history chart below it.
- Added actual NVIDIA, Apple, Tesla, Microsoft, SPDR S&P 500 ETF and SPDR Gold Shares marks. Tickers remain visible to distinguish the token from the reference asset.
- Used flat white surfaces, slate text, thin separators, and purple for navigation/actions. Green and red indicate comparison direction; amber indicates data issues.
- On small screens the table retains asset, token price and premium/discount, with invalid-quality reasons under the asset. Tap an asset for reference price, liquidity and full evidence details.
- Preserved explicit synthetic demo labels and suppressed invalid comparisons. Provider attribution does not assert that live feeds are configured or that synthetic values come from providers.
- Company and provider logos are embedded in the compiled app. The portable HTML makes no network requests in demo mode.

## Asset provenance

`frontend/src/brand-assets/sources.json` records public download URLs and SHA-256 checksums. `scripts/fetch_brand_assets.py` can refresh them. Trademarks belong to their respective owners; use is for identification and attribution, not an assertion of sponsorship or endorsement. Public availability does not constitute a trademark/content license. Review provider display and redistribution terms before public release.

## Validation

```bash
npm run web:build
python scripts/build_frontend_preview.py --output /home/user/Stracker-frontend-preview.html
# With Next.js on port 3000 and the backend on port 8000:
python tests/browser_frontend.py
python tests/browser_brand_preview.py
```

Eleven functional workflow groups passed, plus six rendered company marks, eight width/language pairs (320, 390, 768 and 1512 pixels in English and Arabic), and opaque-origin `sandbox="allow-scripts"` testing for offline render, embedded logos and local alert creation. No JavaScript errors were reported. The wallet authentication workflow uses a mocked wallet with real signed messages against the local backend, not a real wallet extension or mainnet transaction.
