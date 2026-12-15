"""Explicitly synthetic, non-persisted educational scenarios. Never reaches collector/alerts."""

import time
from decimal import Decimal
from .domain import Quote, evaluate


def scenarios():
    now = int(time.time())
    items = []
    for name, price, age, market, liquidity in [
        ("Healthy premium", "102", 0, True, "1000000"),
        ("Healthy discount", "98.5", 0, True, "1000000"),
        ("Closed reference market", "105", 0, False, "1000000"),
        ("Stale reference", "105", 1200, True, "1000000"),
        ("Thin liquidity", "105", 0, True, "500"),
    ]:
        result = evaluate(
            token=Quote(Decimal(price), now),
            reference=Quote(Decimal("100"), now - age),
            ratio=Decimal("1"),
            liquidity=Decimal(liquidity),
            market_open=market,
            mapping_verified=True,
            mint_verified=True,
            ratio_reviewed_at=now,
            realtime=True,
            now=now,
        )
        items.append(
            {
                "name": name,
                "token_price_usd": price,
                "reference_price_usd": "100",
                "premium_pct": result.premium_pct,
                "eligible": result.eligible,
                "reasons": result.reasons,
                "synthetic": True,
            }
        )
    return items
