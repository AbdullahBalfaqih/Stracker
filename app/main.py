from contextlib import asynccontextmanager
import logging
import hmac
from pathlib import Path
import time
import uuid
from fastapi import FastAPI, Depends, HTTPException, Query, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy import select, func, text
from .config import get_settings
from .db import Base, engine, get_db
from .domain import digest
from .models import Asset, Snapshot, Alert, AlertEvent, Lease
from .schemas import AlertIn, ChallengeIn, VerifyIn
from .security import current_wallet, new_challenge, verify_challenge, rate_limit

log = logging.getLogger("paritylens.api")
ROOT = Path(__file__).resolve().parent.parent


@asynccontextmanager
async def lifespan(app):
    settings = get_settings()
    if settings.environment != "production" and settings.auto_migrate_dev:
        Base.metadata.create_all(engine)
    yield


app = FastAPI(
    title="Stracker API",
    version="0.1.0",
    lifespan=lifespan,
    description="Quality-gated tokenized equity premiums on Solana. No trading, custody or oracle claims.",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE", "PATCH"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    request_id = str(uuid.uuid4())
    if request.method in ("POST", "PATCH", "PUT"):
        body = bytearray()
        async for chunk in request.stream():
            body.extend(chunk)
            if len(body) > 16384:
                return JSONResponse({"detail": "Request body too large"}, status_code=413)
        request._body = bytes(body)
    response = await call_next(request)
    response.headers.update(
        {
            "X-Request-ID": request_id,
            "X-Content-Type-Options": "nosniff",
            "Referrer-Policy": "no-referrer",
            "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
        }
    )
    if request.url.path.startswith(("/v1/auth", "/v1/alerts", "/v1/events", "/v1/me", "/internal/")):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.exception_handler(Exception)
async def unhandled(request, exc):
    log.error("request_failed type=%s", type(exc).__name__)
    return JSONResponse({"detail": "Internal server error"}, status_code=500)


def public_read_limit(request: Request, db=Depends(get_db)):
    rate_limit(db, request.client.host if request.client else "unknown", "public-read", 120)


def asset_dict(a):
    return {
        "id": a.id,
        "symbol": a.symbol,
        "name": a.name,
        "mint": a.mint,
        "network": "solana",
        "rwa_id": a.rwa_id,
        "reference_symbol": a.reference_symbol,
        "units_per_token": a.units_per_token,
        "ratio_review_url": a.ratio_review_url,
        "ratio_reviewed_at": a.ratio_reviewed_at,
        "enabled": a.enabled,
    }


def snapshot_dict(s):
    if not s:
        return None
    settings = get_settings()
    reasons = list(s.reasons)
    if int(time.time()) - s.observed_at > settings.max_quote_age_seconds and "collector_stale" not in reasons:
        reasons.append("collector_stale")
    for name, stamp in (("token", s.token_at), ("reference", s.reference_at)):
        if stamp and int(time.time()) - stamp > settings.max_quote_age_seconds:
            reason = f"{name}_stale"
            if reason not in reasons:
                reasons.append(reason)
    eligible = s.eligible and not reasons
    return {
        "id": s.id,
        "observed_at": s.observed_at,
        "asset_id": s.asset_id,
        "token_price_usd": s.token_price,
        "reference_price_usd": s.reference_price,
        "fair_value_usd": s.fair_value if eligible else None,
        "premium_pct": s.premium_pct if eligible else None,
        "liquidity_usd": s.liquidity_usd,
        "token_at": s.token_at,
        "reference_at": s.reference_at,
        "market_open": s.market_open,
        "eligible": eligible,
        "reasons": reasons,
        "evidence_sha256": s.evidence_sha256,
        "attribution": "Data provided by CoinGecko and Finnhub",
        "timestamp_note": "Token freshness uses last trade time, not guaranteed price publication time.",
    }


def require_asset(db, asset_id):
    row = db.get(Asset, asset_id)
    if not row:
        raise HTTPException(404, "Asset not found")
    return row


@app.get("/", include_in_schema=False)
def index():
    return {
        "service": "stracker-api",
        "frontend": "Next.js application",
        "docs": "/docs",
        "legacy_console": "/legacy",
    }


@app.get("/legacy", include_in_schema=False)
def legacy_console():
    return FileResponse(ROOT / "web/index.html")


@app.get("/health/live")
def live():
    return {"status": "ok", "service": "stracker", "version": "0.1.0"}


@app.get("/health/ready")
def ready(db=Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ready", "database": "connected"}


@app.get("/v1/status", dependencies=[Depends(public_read_limit)])
def status(db=Depends(get_db)):
    s = get_settings()
    lease = db.get(Lease, "collector")
    return {
        "environment": s.environment,
        "data_mode": "live_only",
        "fixture_demo_available": s.allow_fixture_demo,
        "providers": {
            "coingecko_configured": bool(s.coingecko_api_key.get_secret_value()),
            "finnhub_configured": bool(s.finnhub_api_key.get_secret_value()),
            "reference_realtime_confirmed": s.reference_is_realtime,
        },
        "collector": {
            "active": bool(lease and lease.expires_at > int(time.time())),
            "heartbeat_at": lease.heartbeat_at if lease else None,
        },
        "policy": {
            "max_age_seconds": s.max_quote_age_seconds,
            "max_skew_seconds": s.max_clock_skew_seconds,
            "minimum_liquidity_usd": s.minimum_liquidity_usd,
        },
        "limitations": [
            "US USD stocks and ETFs only",
            "No onchain price oracle or reserve attestation",
            "Hash is a reproducibility checksum, not proof of truth",
            "No trading or investment advice",
        ],
    }


@app.get("/v1/assets", dependencies=[Depends(public_read_limit)])
def assets(db=Depends(get_db)):
    rows = db.scalars(select(Asset).order_by(Asset.symbol).limit(100)).all()
    latest_ids = (
        select(Snapshot.asset_id, func.max(Snapshot.observed_at).label("t"))
        .group_by(Snapshot.asset_id)
        .subquery()
    )
    latest = db.scalars(
        select(Snapshot).join(
            latest_ids,
            (Snapshot.asset_id == latest_ids.c.asset_id) & (Snapshot.observed_at == latest_ids.c.t),
        )
    ).all()
    snapshots = {s.asset_id: s for s in latest}
    return {"items": [{**asset_dict(a), "latest": snapshot_dict(snapshots.get(a.id))} for a in rows]}


@app.get("/v1/assets/{asset_id}", dependencies=[Depends(public_read_limit)])
def asset_details(asset_id: str, db=Depends(get_db)):
    a = require_asset(db, asset_id)
    latest = db.scalar(
        select(Snapshot).where(Snapshot.asset_id == a.id).order_by(Snapshot.observed_at.desc()).limit(1)
    )
    return {**asset_dict(a), "latest": snapshot_dict(latest)}


@app.get("/v1/assets/{asset_id}/history", dependencies=[Depends(public_read_limit)])
def history(
    asset_id: str,
    before: int | None = Query(None, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db=Depends(get_db),
):
    require_asset(db, asset_id)
    query = select(Snapshot).where(Snapshot.asset_id == asset_id)
    if before is not None:
        query = query.where(Snapshot.observed_at < before)
    rows = db.scalars(query.order_by(Snapshot.observed_at.desc()).limit(limit + 1)).all()
    # Historical validity is evaluated at collection time, never re-labelled by today's age.
    items = []
    for s in rows[:limit]:
        item = snapshot_dict(s)
        item.update(
            eligible=s.eligible, reasons=s.reasons, premium_pct=s.premium_pct, fair_value_usd=s.fair_value
        )
        items.append(item)
    return {"items": items, "next_before": rows[limit - 1].observed_at if len(rows) > limit else None}


@app.get("/v1/snapshots/{snapshot_id}/evidence", dependencies=[Depends(public_read_limit)])
def evidence(snapshot_id: str, db=Depends(get_db)):
    row = db.get(Snapshot, snapshot_id)
    if not row:
        raise HTTPException(404, "Snapshot not found")
    return {
        "evidence": row.evidence,
        "sha256": row.evidence_sha256,
        "checksum_valid": digest(row.evidence) == row.evidence_sha256,
        "notice": "Checksum is not an onchain attestation or proof of reserves.",
    }


@app.post("/v1/auth/challenge")
def challenge(data: ChallengeIn, request: Request, db=Depends(get_db)):
    rate_limit(db, request.client.host if request.client else "unknown", "auth", 10)
    return new_challenge(db, data.wallet)


@app.post("/v1/auth/verify")
def verify(data: VerifyIn, request: Request, db=Depends(get_db)):
    rate_limit(db, request.client.host if request.client else "unknown", "auth", 10)
    return verify_challenge(db, data.challenge_id, data.signature)


@app.get("/v1/me")
def me(wallet=Depends(current_wallet)):
    return {"wallet": wallet, "permissions": ["manage_own_alerts"], "custody": False}


def alert_dict(a):
    return {
        k: getattr(a, k)
        for k in (
            "id",
            "asset_id",
            "direction",
            "threshold_pct",
            "hysteresis_pct",
            "cooldown_seconds",
            "armed",
            "enabled",
            "last_fired_at",
            "created_at",
        )
    }


@app.post("/v1/alerts", status_code=201)
def create_alert(data: AlertIn, wallet=Depends(current_wallet), db=Depends(get_db)):
    rate_limit(db, wallet, "alert-write", 20)
    a = require_asset(db, data.asset_id)
    if not a.enabled:
        raise HTTPException(409, "Asset disabled")
    if (
        db.scalar(
            select(func.count()).select_from(Alert).where(Alert.wallet == wallet, Alert.enabled.is_(True))
        )
        >= 50
    ):
        raise HTTPException(409, "Maximum 50 active alerts per wallet")
    row = Alert(wallet=wallet, **data.model_dump())
    db.add(row)
    db.commit()
    return alert_dict(row)


@app.get("/v1/alerts")
def list_alerts(wallet=Depends(current_wallet), db=Depends(get_db)):
    rate_limit(db, wallet, "private-read", 120)
    return {
        "items": [
            alert_dict(a)
            for a in db.scalars(
                select(Alert)
                .where(Alert.wallet == wallet, Alert.enabled.is_(True))
                .order_by(Alert.created_at.desc())
                .limit(50)
            )
        ]
    }


@app.delete("/v1/alerts/{alert_id}", status_code=204)
def delete_alert(alert_id: str, wallet=Depends(current_wallet), db=Depends(get_db)):
    rate_limit(db, wallet, "alert-write", 20)
    row = db.scalar(select(Alert).where(Alert.id == alert_id, Alert.wallet == wallet))
    if not row:
        raise HTTPException(404, "Alert not found")
    row.enabled = False
    db.commit()
    return Response(status_code=204)


@app.get("/v1/events")
def events(
    limit: int = Query(50, ge=1, le=100),
    before_id: str | None = Query(None, min_length=36, max_length=36),
    wallet=Depends(current_wallet),
    db=Depends(get_db),
):
    rate_limit(db, wallet, "private-read", 120)
    query = select(AlertEvent).where(AlertEvent.wallet == wallet)
    if before_id is not None:
        cursor = db.scalar(select(AlertEvent).where(AlertEvent.id == before_id, AlertEvent.wallet == wallet))
        if not cursor:
            raise HTTPException(404, "Event cursor not found")
        query = query.where(
            (AlertEvent.created_at < cursor.created_at)
            | ((AlertEvent.created_at == cursor.created_at) & (AlertEvent.id < cursor.id))
        )
    rows = db.scalars(
        query.order_by(AlertEvent.created_at.desc(), AlertEvent.id.desc()).limit(limit + 1)
    ).all()
    return {
        "items": [
            {
                k: getattr(e, k)
                for k in ("id", "alert_id", "snapshot_id", "premium_pct", "created_at", "read_at")
            }
            for e in rows[:limit]
        ],
        "next_before_id": rows[limit - 1].id if len(rows) > limit else None,
    }


@app.patch("/v1/events/{event_id}/read")
def mark_read(event_id: str, wallet=Depends(current_wallet), db=Depends(get_db)):
    rate_limit(db, wallet, "alert-write", 20)
    row = db.scalar(select(AlertEvent).where(AlertEvent.id == event_id, AlertEvent.wallet == wallet))
    if not row:
        raise HTTPException(404, "Event not found")
    row.read_at = int(time.time())
    db.commit()
    return {"id": row.id, "read_at": row.read_at}


@app.get("/v1/demo/scenarios", dependencies=[Depends(public_read_limit)])
def demo_scenarios():
    if not get_settings().allow_fixture_demo:
        raise HTTPException(404, "Fixture demonstration disabled")
    from .demo import scenarios

    return {"mode": "SYNTHETIC_FIXTURE_NOT_MARKET_DATA", "persisted": False, "items": scenarios()}


@app.post("/internal/collect", include_in_schema=False)
async def scheduled_collect(request: Request):
    """Private scheduler entrypoint; it never registers assets or changes policy."""
    settings = get_settings()
    secret = settings.collector_secret.get_secret_value()
    if not secret:
        raise HTTPException(503, "Scheduled collection is not configured")
    expected = f"Bearer {secret}"
    if not hmac.compare_digest(request.headers.get("authorization", "").encode(), expected.encode()):
        raise HTTPException(401, "Unauthorized")
    from .scheduled import collect_once

    try:
        return await collect_once(settings)
    except TimeoutError:
        raise HTTPException(503, "Collection time budget exhausted") from None
