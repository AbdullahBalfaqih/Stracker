import time
import uuid
from sqlalchemy import String, Text, Integer, BigInteger, Boolean, JSON, ForeignKey, UniqueConstraint, Index
from sqlalchemy.orm import Mapped, mapped_column
from .db import Base


def uid():
    return str(uuid.uuid4())


def now():
    return int(time.time())


class Asset(Base):
    __tablename__ = "assets"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    symbol: Mapped[str] = mapped_column(String(32), unique=True)
    name: Mapped[str] = mapped_column(String(160))
    mint: Mapped[str] = mapped_column(String(44), unique=True)
    rwa_id: Mapped[str] = mapped_column(String(100))
    reference_symbol: Mapped[str] = mapped_column(String(40))
    units_per_token: Mapped[str] = mapped_column(String(80))
    ratio_review_url: Mapped[str] = mapped_column(String(500))
    ratio_reviewed_at: Mapped[int] = mapped_column(BigInteger)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[int] = mapped_column(BigInteger, default=now)


class Snapshot(Base):
    __tablename__ = "snapshots"
    __table_args__ = (
        UniqueConstraint("asset_id", "bucket"),
        Index("ix_snapshot_asset_time", "asset_id", "observed_at"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    asset_id: Mapped[str] = mapped_column(ForeignKey("assets.id"))
    bucket: Mapped[int] = mapped_column(BigInteger)
    observed_at: Mapped[int] = mapped_column(BigInteger, default=now)
    token_price: Mapped[str | None] = mapped_column(String(100), nullable=True)
    reference_price: Mapped[str | None] = mapped_column(String(100), nullable=True)
    fair_value: Mapped[str | None] = mapped_column(String(100), nullable=True)
    premium_pct: Mapped[str | None] = mapped_column(String(100), nullable=True)
    liquidity_usd: Mapped[str | None] = mapped_column(String(100), nullable=True)
    token_at: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    reference_at: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    market_open: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    eligible: Mapped[bool] = mapped_column(Boolean)
    reasons: Mapped[list] = mapped_column(JSON)
    evidence: Mapped[dict] = mapped_column(JSON)
    evidence_sha256: Mapped[str] = mapped_column(String(64))


class Challenge(Base):
    __tablename__ = "challenges"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    wallet: Mapped[str] = mapped_column(String(44), index=True)
    message: Mapped[str] = mapped_column(Text)
    expires_at: Mapped[int] = mapped_column(BigInteger)
    used: Mapped[bool] = mapped_column(Boolean, default=False)


class Alert(Base):
    __tablename__ = "alerts"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    wallet: Mapped[str] = mapped_column(String(44), index=True)
    asset_id: Mapped[str] = mapped_column(ForeignKey("assets.id"))
    direction: Mapped[str] = mapped_column(String(16))
    threshold_pct: Mapped[str] = mapped_column(String(40))
    hysteresis_pct: Mapped[str] = mapped_column(String(40))
    cooldown_seconds: Mapped[int] = mapped_column(Integer)
    armed: Mapped[bool] = mapped_column(Boolean, default=True)
    last_fired_at: Mapped[int] = mapped_column(BigInteger, default=0)
    last_evaluated_at: Mapped[int] = mapped_column(BigInteger, default=0)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[int] = mapped_column(BigInteger, default=now)


class AlertEvent(Base):
    __tablename__ = "alert_events"
    __table_args__ = (UniqueConstraint("alert_id", "snapshot_id"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    wallet: Mapped[str] = mapped_column(String(44), index=True)
    alert_id: Mapped[str] = mapped_column(ForeignKey("alerts.id"))
    snapshot_id: Mapped[str] = mapped_column(ForeignKey("snapshots.id"))
    premium_pct: Mapped[str] = mapped_column(String(100))
    created_at: Mapped[int] = mapped_column(BigInteger, default=now)
    read_at: Mapped[int | None] = mapped_column(BigInteger, nullable=True)


class Lease(Base):
    __tablename__ = "leases"
    name: Mapped[str] = mapped_column(String(60), primary_key=True)
    owner: Mapped[str] = mapped_column(String(36))
    expires_at: Mapped[int] = mapped_column(BigInteger)
    heartbeat_at: Mapped[int] = mapped_column(BigInteger)


class RateBucket(Base):
    __tablename__ = "rate_buckets"
    key: Mapped[str] = mapped_column(String(128), primary_key=True)
    window: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    count: Mapped[int] = mapped_column(Integer)
