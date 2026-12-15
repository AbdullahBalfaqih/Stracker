"""Single active collector with DB lease, fenced writes and atomic alerts per snapshot."""

import asyncio
from decimal import Decimal
import logging
import signal
import time
from sqlalchemy import delete, select, update
from sqlalchemy.exc import IntegrityError
from .config import get_settings
from .db import SessionLocal, engine, Base
from .domain import Quote, alert_transition, decimal_value, digest, evaluate
from .models import Asset, Snapshot, Alert, AlertEvent, Lease, Challenge, RateBucket, uid
from .providers import Providers, ProviderError

log = logging.getLogger("paritylens.worker")
LEASE_SECONDS = 180


def acquire_lease(db, owner, now):
    try:
        with db.begin_nested():
            db.add(Lease(name="collector", owner=owner, expires_at=now + LEASE_SECONDS, heartbeat_at=now))
            db.flush()
        db.commit()
        return True
    except IntegrityError:
        pass
    claimed = db.execute(
        update(Lease)
        .where(Lease.name == "collector", (Lease.expires_at <= now) | (Lease.owner == owner))
        .values(owner=owner, expires_at=now + LEASE_SECONDS, heartbeat_at=now)
    )
    db.commit()
    return claimed.rowcount == 1


def evaluate_alerts(db, snapshot):
    if not snapshot.eligible or snapshot.premium_pct is None:
        return
    rows = db.scalars(
        select(Alert).where(Alert.asset_id == snapshot.asset_id, Alert.enabled.is_(True)).with_for_update()
    ).all()
    for alert in rows:
        if snapshot.observed_at <= alert.last_evaluated_at:
            continue
        armed, fire = alert_transition(
            alert.direction,
            Decimal(snapshot.premium_pct),
            Decimal(alert.threshold_pct),
            Decimal(alert.hysteresis_pct),
            alert.armed,
            alert.last_fired_at,
            snapshot.observed_at,
            alert.cooldown_seconds,
        )
        alert.armed, alert.last_evaluated_at = armed, snapshot.observed_at
        if fire:
            alert.last_fired_at = snapshot.observed_at
            db.add(
                AlertEvent(
                    wallet=alert.wallet,
                    alert_id=alert.id,
                    snapshot_id=snapshot.id,
                    premium_pct=snapshot.premium_pct,
                    created_at=snapshot.observed_at,
                )
            )


async def collect(asset, providers, settings, now):
    methods = [
        providers.token(asset.mint),
        providers.reference(asset.reference_symbol),
        providers.market(),
        providers.rwa_mapping(asset.rwa_id, asset.mint),
        providers.mint(asset.mint),
    ]
    results = await asyncio.gather(*methods, return_exceptions=True)
    now = max(
        now, int(time.time())
    )  # Evaluate after upstream I/O, never against an earlier fetch-start clock.
    names = ["token", "reference", "market", "rwa", "solana"]
    evidence = {
        "schema": "paritylens.observation.v1",
        "observed_at": now,
        "asset": {
            "id": asset.id,
            "mint": asset.mint,
            "reference_symbol": asset.reference_symbol,
            "rwa_id": asset.rwa_id,
            "units_per_token": asset.units_per_token,
            "ratio_review_url": asset.ratio_review_url,
            "ratio_reviewed_at": asset.ratio_reviewed_at,
        },
        "policy": {
            "max_age_seconds": settings.max_quote_age_seconds,
            "max_skew_seconds": settings.max_clock_skew_seconds,
            "minimum_liquidity_usd": settings.minimum_liquidity_usd,
            "reference_entitlement_confirmed": settings.reference_is_realtime,
        },
    }
    errors = []
    for name, value in zip(names, results):
        if isinstance(value, BaseException):
            code = (
                f"{value.provider}:{value.code}"
                if isinstance(value, ProviderError)
                else "invalid_provider_payload"
            )
            evidence[name] = {"error": code}
            errors.append(f"{name}:{code}")
        else:
            evidence[name] = value
    token, ref, market, rwa, mint = (evidence[n] for n in names)
    values = dict(
        token_price=token.get("price"),
        reference_price=ref.get("price"),
        token_at=token.get("timestamp"),
        reference_at=ref.get("timestamp"),
        liquidity_usd=token.get("liquidity"),
        market_open=market.get("open"),
    )
    fair = premium = None
    if not errors:
        result = evaluate(
            token=Quote(decimal_value(token["price"]), token["timestamp"]),
            reference=Quote(decimal_value(ref["price"]), ref["timestamp"]),
            ratio=decimal_value(asset.units_per_token),
            liquidity=decimal_value(token["liquidity"]) if token["liquidity"] is not None else None,
            market_open=market["open"],
            mapping_verified=(
                rwa["rwa_symbol"].upper() == asset.reference_symbol and rwa["asset_type"] in ("stock", "etf")
            ),
            mint_verified=(mint["mint"] == asset.mint),
            ratio_reviewed_at=asset.ratio_reviewed_at,
            realtime=settings.reference_is_realtime,
            now=now,
            max_age=settings.max_quote_age_seconds,
            max_skew=settings.max_clock_skew_seconds,
            min_liquidity=decimal_value(settings.minimum_liquidity_usd, positive=True),
        )
        fair, premium, errors = result.fair_value, result.premium_pct, result.reasons
    evidence["calculation"] = {
        "fair_value_usd": fair,
        "premium_pct": premium,
        "eligible": not errors,
        "reasons": errors,
    }
    return Snapshot(
        id=uid(),
        asset_id=asset.id,
        bucket=now // settings.poll_seconds,
        observed_at=now,
        **values,
        fair_value=fair,
        premium_pct=premium,
        eligible=not errors,
        reasons=errors,
        evidence=evidence,
        evidence_sha256=digest(evidence),
    )


def persist(db, snapshot, owner, now):
    # Locks lease row until snapshot + state transition + event commit. A stale leader cannot write.
    fence = db.execute(
        update(Lease)
        .where(Lease.name == "collector", Lease.owner == owner, Lease.expires_at > now)
        .values(heartbeat_at=now, expires_at=now + LEASE_SECONDS)
    )
    if fence.rowcount != 1:
        db.rollback()
        return False
    if db.scalar(
        select(Snapshot.id).where(Snapshot.asset_id == snapshot.asset_id, Snapshot.bucket == snapshot.bucket)
    ):
        db.rollback()
        return False
    current = db.scalar(select(Asset).where(Asset.id == snapshot.asset_id).with_for_update())
    expected = snapshot.evidence.get("asset", {})
    if (
        not current
        or not current.enabled
        or any(
            getattr(current, key) != expected[key]
            for key in ("mint", "rwa_id", "reference_symbol", "units_per_token", "ratio_reviewed_at")
            if key in expected
        )
    ):
        db.rollback()
        return False
    db.add(snapshot)
    db.flush()
    evaluate_alerts(db, snapshot)
    db.commit()
    return True


async def run_once(providers, settings, owner):
    now = int(time.time())
    with SessionLocal() as db:
        if not acquire_lease(db, owner, now):
            return {"status": "standby"}
        assets = db.scalars(
            select(Asset).where(Asset.enabled.is_(True)).order_by(Asset.symbol).limit(settings.max_assets)
        ).all()
    count = 0
    # Sequential assets bound vendor load; each asset's five independent reads run concurrently.
    for asset in assets:
        with SessionLocal() as db:
            if not acquire_lease(db, owner, int(time.time())):
                break
        try:
            snapshot = await collect(asset, providers, settings, int(time.time()))
            with SessionLocal() as db:
                count += int(persist(db, snapshot, owner, int(time.time())))
        except Exception as exc:
            # Never log raw request URLs or exception strings: RPC URLs may contain credentials.
            log.error("collection_failed asset=%s type=%s", asset.id, type(exc).__name__)
    with SessionLocal() as db:
        db.execute(delete(Challenge).where(Challenge.expires_at < now - 86400))
        db.execute(delete(RateBucket).where(RateBucket.window < now // 60 - 60))
        db.commit()
    return {"status": "leader", "snapshots_written": count}


async def main():
    settings = get_settings()
    if settings.environment != "production" and settings.auto_migrate_dev:
        Base.metadata.create_all(engine)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    owner, stop = uid(), asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(sig, stop.set)
    providers = Providers(settings)
    try:
        while not stop.is_set():
            start = time.monotonic()
            try:
                result = await run_once(providers, settings, owner)
                log.info("tick %s", result)
            except Exception as exc:
                log.error("tick_failed type=%s", type(exc).__name__)
            delay = max(1, settings.poll_seconds - (time.monotonic() - start))
            try:
                await asyncio.wait_for(stop.wait(), timeout=delay)
            except asyncio.TimeoutError:
                pass
    finally:
        await providers.close()
        with SessionLocal() as db:
            db.execute(
                update(Lease).where(Lease.name == "collector", Lease.owner == owner).values(expires_at=0)
            )
            db.commit()


if __name__ == "__main__":
    asyncio.run(main())
