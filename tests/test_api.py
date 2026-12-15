import time
import base58
from nacl.signing import SigningKey
from app.models import Challenge, Snapshot, uid
from app.domain import digest
from app.security import rate_limit
from fastapi import HTTPException
import pytest


def login(client, key=None):
    key = key or SigningKey.generate()
    wallet = base58.b58encode(bytes(key.verify_key)).decode()
    response = client.post("/v1/auth/challenge", json={"wallet": wallet})
    assert response.status_code == 200
    challenge = response.json()
    signature = base58.b58encode(key.sign(challenge["message"].encode()).signature).decode()
    body = {"challenge_id": challenge["challenge_id"], "signature": signature}
    response = client.post("/v1/auth/verify", json=body)
    assert response.status_code == 200
    return {"Authorization": "Bearer " + response.json()["access_token"]}, body


def test_wallet_login_replay_and_message_binding(client):
    headers, body = login(client)
    assert client.get("/v1/me", headers=headers).status_code == 200
    assert client.post("/v1/auth/verify", json=body).status_code == 401
    assert client.get("/v1/me").status_code == 401


def test_forged_signature(client):
    key = SigningKey.generate()
    wallet = base58.b58encode(bytes(key.verify_key)).decode()
    c = client.post("/v1/auth/challenge", json={"wallet": wallet}).json()
    fake = base58.b58encode(SigningKey.generate().sign(c["message"].encode()).signature).decode()
    assert (
        client.post(
            "/v1/auth/verify", json={"challenge_id": c["challenge_id"], "signature": fake}
        ).status_code
        == 401
    )


def test_expired_challenge(client, db):
    key = SigningKey.generate()
    c = client.post(
        "/v1/auth/challenge", json={"wallet": base58.b58encode(bytes(key.verify_key)).decode()}
    ).json()
    row = db.get(Challenge, c["challenge_id"])
    row.expires_at = 1
    db.commit()
    signature = base58.b58encode(key.sign(c["message"].encode()).signature).decode()
    assert (
        client.post(
            "/v1/auth/verify", json={"challenge_id": c["challenge_id"], "signature": signature}
        ).status_code
        == 401
    )


def test_alert_ownership(client, asset):
    owner, _ = login(client)
    other, _ = login(client)
    alert = client.post("/v1/alerts", json={"asset_id": asset.id}, headers=owner)
    assert alert.status_code == 201
    alert_id = alert.json()["id"]
    assert client.get("/v1/alerts", headers=other).json()["items"] == []
    assert client.delete(f"/v1/alerts/{alert_id}", headers=other).status_code == 404
    assert client.delete(f"/v1/alerts/{alert_id}", headers=owner).status_code == 204


@pytest.mark.parametrize(
    "patch",
    [
        {"threshold_pct": "NaN"},
        {"threshold_pct": "0"},
        {"threshold_pct": "-2"},
        {"hysteresis_pct": "2"},
        {"direction": "buy"},
        {"cooldown_seconds": 0},
        {"wallet": "injected"},
    ],
)
def test_invalid_alert(client, asset, patch):
    headers, _ = login(client)
    assert client.post("/v1/alerts", json={"asset_id": asset.id, **patch}, headers=headers).status_code == 422


def test_empty_live_is_not_fake(client):
    assert client.get("/v1/assets").json() == {"items": []}
    assert client.get("/v1/status").json()["data_mode"] == "live_only"
    fixtures = client.get("/v1/demo/scenarios").json()
    assert fixtures["mode"] == "SYNTHETIC_FIXTURE_NOT_MARKET_DATA"
    assert not fixtures["persisted"]
    assert client.get("/v1/assets").json() == {"items": []}


def test_unknown_asset_and_limit(client):
    assert client.get("/v1/assets/nope/history").status_code == 404
    assert client.get("/v1/assets/nope/history?limit=10000").status_code == 422


def test_shared_rate_limit(db):
    rate_limit(db, "identity", "scope", 1)
    with pytest.raises(HTTPException) as exc:
        rate_limit(db, "identity", "scope", 1)
    assert exc.value.status_code == 429


def test_stale_latest_vs_historical_and_evidence(client, db, asset):
    old = int(time.time()) - 1000
    proof = {"source": "test_only"}
    s = Snapshot(
        id=uid(),
        asset_id=asset.id,
        bucket=old // 60,
        observed_at=old,
        token_price="102",
        reference_price="100",
        fair_value="100",
        premium_pct="2",
        liquidity_usd="100000",
        token_at=old,
        reference_at=old,
        market_open=True,
        eligible=True,
        reasons=[],
        evidence=proof,
        evidence_sha256=digest(proof),
    )
    db.add(s)
    db.commit()
    live = client.get(f"/v1/assets/{asset.id}").json()["latest"]
    assert live["premium_pct"] is None and not live["eligible"]
    historical = client.get(f"/v1/assets/{asset.id}/history").json()["items"][0]
    assert historical["eligible"] and historical["premium_pct"] == "2"
    assert client.get(f"/v1/snapshots/{s.id}/evidence").json()["checksum_valid"]


def test_large_body(client):
    assert client.post("/v1/auth/challenge", content="x" * 17000).status_code == 413


def test_security_headers(client):
    r = client.get("/health/live")
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["x-request-id"]
