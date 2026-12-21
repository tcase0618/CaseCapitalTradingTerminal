"""Deployment checks that must be true before the terminal goes behind HTTPS."""
import asyncio
import importlib

import pytest


def _checks(monkeypatch, **env):
    for key in ("TERMINAL_SESSION_SECRET", "PUBLIC_BASE_URL", "TELEGRAM_BOT_TOKEN",
                "TELEGRAM_WEBHOOK_SECRET", "TELEGRAM_WEBHOOK_ENABLED", "TERMINAL_ACCESS_CODE_HASH"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("APP_ENV", "cloud")
    monkeypatch.setenv("TERMINAL_ACCESS_CODE", "offline-fixture-code")
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    import server

    importlib.reload(server)
    result = asyncio.run(server.admin_config_validation())
    return {item["key"]: item["ok"] for item in result["checks"]}


def test_session_secret_must_be_set_and_independent(monkeypatch):
    assert _checks(monkeypatch)["session_secret_independent"] is False
    assert _checks(monkeypatch, TERMINAL_SESSION_SECRET="short")["session_secret_independent"] is False
    assert _checks(monkeypatch, TERMINAL_SESSION_SECRET="s" * 48)["session_secret_independent"] is True


def test_session_secret_equal_to_code_hash_is_rejected(monkeypatch):
    import hashlib
    code_hash = hashlib.sha256(b"case-capital:offline-fixture-code").hexdigest()
    assert _checks(monkeypatch, TERMINAL_SESSION_SECRET=code_hash)["session_secret_independent"] is False


@pytest.mark.parametrize("base,ok", [("", False), ("http://129.0.0.1", False), ("https://terminal.example.test", True)])
def test_public_base_url_must_be_https(monkeypatch, base, ok):
    assert _checks(monkeypatch, PUBLIC_BASE_URL=base)["public_base_url_https"] is ok


def test_telegram_webhook_needs_secret_only_when_webhook_in_use(monkeypatch):
    assert _checks(monkeypatch)["telegram_webhook_secret"] is True
    assert _checks(monkeypatch, TELEGRAM_BOT_TOKEN="000:x")["telegram_webhook_secret"] is False
    assert _checks(monkeypatch, TELEGRAM_BOT_TOKEN="000:x", TELEGRAM_WEBHOOK_ENABLED="false")["telegram_webhook_secret"] is True
    assert _checks(monkeypatch, TELEGRAM_BOT_TOKEN="000:x", TELEGRAM_WEBHOOK_SECRET="abc_123")["telegram_webhook_secret"] is True
