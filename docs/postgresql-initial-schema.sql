BEGIN;

CREATE TABLE alembic_version (
    version_num VARCHAR(32) NOT NULL, 
    CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
);

-- Running upgrade  -> 726c9c91df9d

CREATE TABLE assets (
    id VARCHAR(36) NOT NULL, 
    symbol VARCHAR(32) NOT NULL, 
    name VARCHAR(160) NOT NULL, 
    mint VARCHAR(44) NOT NULL, 
    rwa_id VARCHAR(100) NOT NULL, 
    reference_symbol VARCHAR(40) NOT NULL, 
    units_per_token VARCHAR(80) NOT NULL, 
    ratio_review_url VARCHAR(500) NOT NULL, 
    ratio_reviewed_at BIGINT NOT NULL, 
    enabled BOOLEAN NOT NULL, 
    created_at BIGINT NOT NULL, 
    PRIMARY KEY (id), 
    UNIQUE (mint), 
    UNIQUE (symbol)
);

CREATE TABLE challenges (
    id VARCHAR(36) NOT NULL, 
    wallet VARCHAR(44) NOT NULL, 
    message TEXT NOT NULL, 
    expires_at BIGINT NOT NULL, 
    used BOOLEAN NOT NULL, 
    PRIMARY KEY (id)
);

CREATE INDEX ix_challenges_wallet ON challenges (wallet);

CREATE TABLE leases (
    name VARCHAR(60) NOT NULL, 
    owner VARCHAR(36) NOT NULL, 
    expires_at BIGINT NOT NULL, 
    heartbeat_at BIGINT NOT NULL, 
    PRIMARY KEY (name)
);

CREATE TABLE rate_buckets (
    key VARCHAR(128) NOT NULL, 
    "window" BIGINT NOT NULL, 
    count INTEGER NOT NULL, 
    PRIMARY KEY (key, "window")
);

CREATE TABLE alerts (
    id VARCHAR(36) NOT NULL, 
    wallet VARCHAR(44) NOT NULL, 
    asset_id VARCHAR(36) NOT NULL, 
    direction VARCHAR(16) NOT NULL, 
    threshold_pct VARCHAR(40) NOT NULL, 
    hysteresis_pct VARCHAR(40) NOT NULL, 
    cooldown_seconds INTEGER NOT NULL, 
    armed BOOLEAN NOT NULL, 
    last_fired_at BIGINT NOT NULL, 
    last_evaluated_at BIGINT NOT NULL, 
    enabled BOOLEAN NOT NULL, 
    created_at BIGINT NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(asset_id) REFERENCES assets (id)
);

CREATE INDEX ix_alerts_wallet ON alerts (wallet);

CREATE TABLE snapshots (
    id VARCHAR(36) NOT NULL, 
    asset_id VARCHAR(36) NOT NULL, 
    bucket BIGINT NOT NULL, 
    observed_at BIGINT NOT NULL, 
    token_price VARCHAR(100), 
    reference_price VARCHAR(100), 
    fair_value VARCHAR(100), 
    premium_pct VARCHAR(100), 
    liquidity_usd VARCHAR(100), 
    token_at BIGINT, 
    reference_at BIGINT, 
    market_open BOOLEAN, 
    eligible BOOLEAN NOT NULL, 
    reasons JSON NOT NULL, 
    evidence JSON NOT NULL, 
    evidence_sha256 VARCHAR(64) NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(asset_id) REFERENCES assets (id), 
    UNIQUE (asset_id, bucket)
);

CREATE INDEX ix_snapshot_asset_time ON snapshots (asset_id, observed_at);

CREATE TABLE alert_events (
    id VARCHAR(36) NOT NULL, 
    wallet VARCHAR(44) NOT NULL, 
    alert_id VARCHAR(36) NOT NULL, 
    snapshot_id VARCHAR(36) NOT NULL, 
    premium_pct VARCHAR(100) NOT NULL, 
    created_at BIGINT NOT NULL, 
    read_at BIGINT, 
    PRIMARY KEY (id), 
    FOREIGN KEY(alert_id) REFERENCES alerts (id), 
    FOREIGN KEY(snapshot_id) REFERENCES snapshots (id), 
    UNIQUE (alert_id, snapshot_id)
);

CREATE INDEX ix_alert_events_wallet ON alert_events (wallet);

INSERT INTO alembic_version (version_num) VALUES ('726c9c91df9d') RETURNING alembic_version.version_num;

COMMIT;

