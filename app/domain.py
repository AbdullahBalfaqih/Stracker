"""Pure pricing logic. USD only. Decimal strings across all persistence/API boundaries."""

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, localcontext
import hashlib
import json


def decimal_value(value, *, positive=False):
    try:
        d = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError("invalid decimal") from None
    if not d.is_finite() or abs(d) > Decimal("1e24") or (positive and d <= 0):
        raise ValueError("decimal outside allowed bounds")
    return d


def canonical(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def digest(data):
    return hashlib.sha256(canonical(data).encode()).hexdigest()


@dataclass(frozen=True)
class Quote:
    price: Decimal
    timestamp: int | None
    currency: str = "USD"


@dataclass(frozen=True)
class PricingResult:
    fair_value: str | None
    premium_pct: str | None
    eligible: bool
    reasons: list[str]


def evaluate(
    *,
    token,
    reference,
    ratio,
    liquidity,
    market_open,
    mapping_verified,
    mint_verified,
    ratio_reviewed_at,
    realtime,
    now,
    max_age=180,
    max_skew=90,
    min_liquidity=Decimal("25000"),
):
    reasons = []
    if not mapping_verified:
        reasons.append("unverified_rwa_mapping")
    if not mint_verified:
        reasons.append("unverified_solana_mint")
    if now - ratio_reviewed_at > 7 * 86400 or ratio_reviewed_at > now + 5:
        reasons.append("ratio_review_required")
    if market_open is not True:
        reasons.append("market_closed" if market_open is False else "market_status_unknown")
    if not realtime:
        reasons.append("reference_entitlement_unconfirmed")
    for name, quote in (("token", token), ("reference", reference)):
        if quote.currency != "USD":
            reasons.append(f"{name}_currency_mismatch")
        if not quote.price.is_finite() or quote.price <= 0:
            reasons.append(f"{name}_invalid_price")
        if quote.timestamp is None:
            reasons.append(f"{name}_timestamp_missing")
        elif quote.timestamp > now + 5:
            reasons.append(f"{name}_future_timestamp")
        elif now - quote.timestamp > max_age:
            reasons.append(f"{name}_stale")
    if token.timestamp is not None and reference.timestamp is not None:
        if abs(token.timestamp - reference.timestamp) > max_skew:
            reasons.append("quote_time_skew")
    if liquidity is None or not liquidity.is_finite() or liquidity < min_liquidity:
        reasons.append("insufficient_liquidity")
    if not ratio.is_finite() or ratio <= 0:
        reasons.append("invalid_units_per_token")
    fair = premium = None
    # Never publish a premium when any quality gate fails.
    if not reasons:
        with localcontext() as ctx:
            ctx.prec = 40
            fair = format(reference.price * ratio, "f")
            premium = format(
                ((token.price / (reference.price * ratio) - 1) * 100).quantize(Decimal("0.000001")), "f"
            )
    return PricingResult(fair, premium, not reasons, reasons)


def alert_transition(direction, premium, threshold, hysteresis, armed, last_fired, now, cooldown):
    metric = {"premium": premium, "discount": -premium, "absolute": abs(premium)}[direction]
    if metric <= threshold - hysteresis:
        return True, False
    if armed and metric >= threshold and now - last_fired >= cooldown:
        return False, True
    return armed, False
