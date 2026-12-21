"""The Telegram webhook is exempt from operator auth, so its shared secret is
the only proof an update came from Telegram. It must fail closed."""
import asyncio
import importlib

import pytest
from fastapi.testclient import TestClient

SECRET = "offline_fixture_secret-123"
UPDATE = {"update_id": 1, "message": {"text": "/help", "chat": {"id": 42}}}


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("APP_ENV", "cloud")
    monkeypatch.setenv("ENABLE_SCHEDULER", "false")
    monkeypatch.setenv("TERMINAL_ACCESS_CODE", "offline-fixture-code")
    import server

    importlib.reload(server)
    handled = []

    async def fake_handle(update):
        handled.append(update)

    monkeypatch.setattr(server.telegram_service, "handle_update", fake_handle)
    # No lifespan: startup would touch the scheduler and database.
    return TestClient(server.app), handled


def test_webhook_rejects_everything_when_secret_unset(monkeypatch, client):
    monkeypatch.delenv("TELEGRAM_WEBHOOK_SECRET", raising=False)
    http, handled = client
    r = http.post("/api/telegram/webhook", json=UPDATE)
    assert r.status_code == 403
    r = http.post("/api/telegram/webhook", json=UPDATE,
                  headers={"X-Telegram-Bot-Api-Secret-Token": ""})
    assert r.status_code == 403
    assert handled == []


def test_webhook_rejects_wrong_secret(monkeypatch, client):
    monkeypatch.setenv("TELEGRAM_WEBHOOK_SECRET", SECRET)
    http, handled = client
    for headers in ({}, {"X-Telegram-Bot-Api-Secret-Token": SECRET + "x"}):
        r = http.post("/api/telegram/webhook", json=UPDATE, headers=headers)
        assert r.status_code == 403
    assert handled == []


def test_webhook_accepts_matching_secret(monkeypatch, client):
    monkeypatch.setenv("TELEGRAM_WEBHOOK_SECRET", SECRET)
    http, handled = client
    r = http.post("/api/telegram/webhook", json=UPDATE,
                  headers={"X-Telegram-Bot-Api-Secret-Token": SECRET})
    assert r.status_code == 200 and r.json() == {"ok": True}
    assert handled == [UPDATE]


@pytest.mark.parametrize("secret,base", [
    ("", "https://terminal.example.test"),
    ("has space", "https://terminal.example.test"),
    ("x" * 257, "https://terminal.example.test"),
    (SECRET, "http://terminal.example.test"),
])
def test_register_webhook_refuses_unauthenticated_or_plain_http(monkeypatch, secret, base):
    from services import telegram_service

    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "000:offline-fixture")
    monkeypatch.setenv("TELEGRAM_WEBHOOK_SECRET", secret)

    class Boom:
        def __init__(self, *a, **k):
            raise AssertionError("must not call Telegram")

    monkeypatch.setattr(telegram_service.httpx, "AsyncClient", Boom)
    result = asyncio.run(telegram_service.register_webhook(base))
    assert result["ok"] is False
