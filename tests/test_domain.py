from decimal import Decimal
import pytest
from app.domain import Quote, evaluate, alert_transition, decimal_value, digest


def valid(**overrides):
    args = dict(
        token=Quote(Decimal("102"), 1000),
        reference=Quote(Decimal("100"), 1000),
        ratio=Decimal("1"),
        liquidity=Decimal("100000"),
        market_open=True,
        mapping_verified=True,
        mint_verified=True,
        ratio_reviewed_at=1000,
        realtime=True,
        now=1000,
    )
    args.update(overrides)
    return evaluate(**args)


@pytest.mark.parametrize(
    "price,ratio,expected",
    [
        ("102", "1", "2.000000"),
        ("99", "1", "-1.000000"),
        ("50.5", "0.5", "1.000000"),
        ("200", "2", "0.000000"),
    ],
)
def test_exact_premiums(price, ratio, expected):
    r = valid(token=Quote(Decimal(price), 1000), ratio=Decimal(ratio))
    assert r.eligible and r.premium_pct == expected


@pytest.mark.parametrize(
    "overrides,reason",
    [
        ({"market_open": False}, "market_closed"),
        ({"market_open": None}, "market_status_unknown"),
        ({"mapping_verified": False}, "unverified_rwa_mapping"),
        ({"mint_verified": False}, "unverified_solana_mint"),
        ({"realtime": False}, "reference_entitlement_unconfirmed"),
        ({"liquidity": None}, "insufficient_liquidity"),
        ({"liquidity": Decimal("1")}, "insufficient_liquidity"),
        ({"ratio": Decimal("0")}, "invalid_units_per_token"),
        ({"now": 700000}, "ratio_review_required"),
        ({"token": Quote(Decimal("102"), None)}, "token_timestamp_missing"),
        ({"token": Quote(Decimal("102"), 1010)}, "token_future_timestamp"),
        ({"reference": Quote(Decimal("100"), 800)}, "reference_stale"),
        ({"reference": Quote(Decimal("100"), 900)}, "quote_time_skew"),
        ({"reference": Quote(Decimal("100"), 1000, "EUR")}, "reference_currency_mismatch"),
        ({"reference": Quote(Decimal("0"), 1000)}, "reference_invalid_price"),
    ],
)
def test_quality_gates(overrides, reason):
    result = valid(**overrides)
    assert not result.eligible and result.premium_pct is None
    assert reason in result.reasons


@pytest.mark.parametrize("value", ["NaN", "Infinity", "-Infinity", "1e99", None, "abc"])
def test_bad_decimals(value):
    with pytest.raises(ValueError):
        decimal_value(value)


def test_hysteresis_and_cooldown():
    def step(value, armed=True, last=0, now=1000):
        return alert_transition(
            "premium", Decimal(value), Decimal("2"), Decimal("0.5"), armed, last, now, 300
        )

    assert step("2.1") == (False, True)
    assert step("2.2", False, 1000, 1100) == (False, False)
    assert step("1.7", False, 1000, 1200) == (False, False)
    assert step("1.5", False, 1000, 1200) == (True, False)
    assert step("2.1", True, 1000, 1250) == (True, False)
    assert step("2.1", True, 1000, 1300) == (False, True)


@pytest.mark.parametrize("direction,value", [("discount", "-3"), ("absolute", "-3"), ("absolute", "3")])
def test_alert_directions(direction, value):
    assert alert_transition(direction, Decimal(value), Decimal("2"), Decimal("0.1"), True, 0, 1000, 300) == (
        False,
        True,
    )


def test_hash_order_invariant():
    assert digest({"a": 1, "b": 2}) == digest({"b": 2, "a": 1})
