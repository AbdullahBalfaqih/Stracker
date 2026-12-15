from types import SimpleNamespace
from pydantic import SecretStr
import app.main as api
import app.scheduled as scheduled


def settings(secret):
    return SimpleNamespace(collector_secret=SecretStr(secret))


def test_scheduled_collection_disabled_without_secret(client, monkeypatch):
    monkeypatch.setattr(api, "get_settings", lambda: settings(""))
    response = client.post("/internal/collect")
    assert response.status_code == 503
    assert "not configured" in response.json()["detail"]


def test_scheduled_collection_rejects_anonymous_and_wrong_secret(client, monkeypatch):
    monkeypatch.setattr(api, "get_settings", lambda: settings("test-only-not-a-real-secret"))
    for headers in ({}, {"Authorization": "Bearer wrong"}):
        response = client.post("/internal/collect", headers=headers)
        assert response.status_code == 401
        assert response.headers["cache-control"] == "no-store"


def test_scheduled_collection_waits_for_bounded_collector(client, monkeypatch):
    secret = "test-only-not-a-real-secret"
    monkeypatch.setattr(api, "get_settings", lambda: settings(secret))
    called = []

    async def fake_collect(config):
        called.append(True)
        return {"status": "leader", "snapshots_written": 0}

    monkeypatch.setattr(scheduled, "collect_once", fake_collect)
    response = client.post("/internal/collect", headers={"Authorization": f"Bearer {secret}"})
    assert response.status_code == 200
    assert response.json()["snapshots_written"] == 0
    assert called == [True]
    assert secret not in response.text


def test_scheduled_collection_budget_exhaustion_is_safe(client, monkeypatch):
    secret = "test-only-not-a-real-secret"
    monkeypatch.setattr(api, "get_settings", lambda: settings(secret))

    async def timeout(config):
        raise TimeoutError("private upstream URL must not escape")

    monkeypatch.setattr(scheduled, "collect_once", timeout)
    response = client.post("/internal/collect", headers={"Authorization": f"Bearer {secret}"})
    assert response.status_code == 503
    assert "private upstream" not in response.text
