import asyncio
import time
from sqlalchemy import select, func
from app.models import Alert, AlertEvent, Snapshot, uid
from app.worker import acquire_lease, persist, collect
from app.domain import digest
from app.config import Settings
from app.providers import ProviderError


def snapshot(asset, when, eligible=True):
    proof = {"test": True, "observed_at": when}
    return Snapshot(
        id=uid(),
        asset_id=asset.id,
        bucket=when // 60,
        observed_at=when,
        token_price="103",
        reference_price="100",
        fair_value="100" if eligible else None,
        premium_pct="3" if eligible else None,
        eligible=eligible,
        reasons=[] if eligible else ["market_closed"],
        evidence=proof,
        evidence_sha256=digest(proof),
        market_open=eligible,
    )


def test_lease_failover_and_fencing(db, asset):
    assert acquire_lease(db, "a", 1000)
    assert not acquire_lease(db, "b", 1001)
    assert acquire_lease(db, "b", 1200)
    assert not persist(db, snapshot(asset, 1200), "a", 1200)
    assert persist(db, snapshot(asset, 1200), "b", 1200)


def test_atomic_alerts_and_idempotency(db, asset):
    now = int(time.time())
    db.add(
        Alert(
            wallet="test",
            asset_id=asset.id,
            direction="premium",
            threshold_pct="2",
            hysteresis_pct="0.2",
            cooldown_seconds=60,
        )
    )
    db.commit()
    acquire_lease(db, "leader", now)
    assert persist(db, snapshot(asset, now), "leader", now)
    assert not persist(db, snapshot(asset, now), "leader", now)
    assert db.scalar(select(func.count()).select_from(Snapshot)) == 1
    assert db.scalar(select(func.count()).select_from(AlertEvent)) == 1


def test_invalid_snapshots_do_not_alert(db, asset):
    now = int(time.time())
    db.add(
        Alert(
            wallet="test",
            asset_id=asset.id,
            direction="premium",
            threshold_pct="2",
            hysteresis_pct="0.2",
            cooldown_seconds=60,
        )
    )
    db.commit()
    acquire_lease(db, "leader", now)
    assert persist(db, snapshot(asset, now, False), "leader", now)
    assert db.scalar(select(func.count()).select_from(AlertEvent)) == 0


def test_collection_upstream_failure_is_not_fake_price(asset):
    class Down:
        async def token(self, *a):
            raise ProviderError("coingecko", "not_configured")

        reference = market = rwa_mapping = mint = token

    s = asyncio.run(collect(asset, Down(), Settings(environment="test"), int(time.time())))
    assert not s.eligible and s.premium_pct is None and s.token_price is None
    assert "coingecko:not_configured" in s.reasons[0]


def test_full_pipeline_with_mocked_upstreams(db, asset):
    """Real adapters, calculation, DB transaction and alert; external prices explicitly mocked."""
    import httpx
    from app.providers import Providers

    now = int(time.time())

    def upstream(request):
        if request.method == "POST":
            return httpx.Response(
                200,
                json={
                    "result": {
                        "context": {"slot": 42},
                        "value": {
                            "owner": "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA",
                            "data": {
                                "parsed": {
                                    "type": "mint",
                                    "info": {"isInitialized": True, "decimals": 6, "supply": "1000000"},
                                }
                            },
                        },
                    }
                },
            )
        path = request.url.path
        if path.endswith("/rwas/test"):
            return httpx.Response(
                200,
                json={
                    "id": "test",
                    "symbol": "TEST",
                    "asset_type": "stock",
                    "tokens": [{"platforms": {"solana": asset.mint}}],
                },
            )
        if "/onchain/" in path:
            return httpx.Response(
                200,
                json={
                    "data": {
                        "attributes": {
                            "address": asset.mint,
                            "price_usd": "103",
                            "total_reserve_in_usd": "100000",
                            "last_trade_timestamp": str(now),
                        }
                    }
                },
            )
        if path.endswith("/market-status"):
            return httpx.Response(200, json={"isOpen": True, "session": "regular"})
        return httpx.Response(200, json={"c": 100, "t": now})

    settings = Settings(
        environment="test", coingecko_api_key="mock", finnhub_api_key="mock", reference_is_realtime=True
    )

    async def run():
        provider = Providers(settings, transport=httpx.MockTransport(upstream))
        try:
            return await collect(asset, provider, settings, now)
        finally:
            await provider.close()

    s = asyncio.run(run())
    assert s.eligible and s.premium_pct == "3.000000"
    assert s.evidence["solana"]["slot"] == 42
    assert digest(s.evidence) == s.evidence_sha256
    db.add(
        Alert(
            wallet="test",
            asset_id=asset.id,
            direction="premium",
            threshold_pct="2",
            hysteresis_pct="0.1",
            cooldown_seconds=60,
        )
    )
    db.commit()
    assert acquire_lease(db, "leader", now)
    assert persist(db, s, "leader", now)
    assert db.scalar(select(func.count()).select_from(AlertEvent)) == 1


def test_disabled_asset_fences_inflight_snapshot(db, asset):
    now = int(time.time())
    acquire_lease(db, "leader", now)
    s = snapshot(asset, now)
    asset.enabled = False
    db.commit()
    assert not persist(db, s, "leader", now)


def test_ratio_change_fences_inflight_snapshot(db, asset):
    now = int(time.time())
    acquire_lease(db, "leader", now)
    s = snapshot(asset, now)
    s.evidence["asset"] = {"units_per_token": "1"}
    asset.units_per_token = "0.5"
    db.commit()
    assert not persist(db, s, "leader", now)
