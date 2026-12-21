"""Execution-path guardrails shared by equity and options order routes."""
from __future__ import annotations

import hashlib
from datetime import datetime, timedelta, timezone
from typing import Any

from .db import get_db, stamped


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _expired(value: Any, *, now: datetime) -> bool:
    """Return whether a persisted intent lease has expired.

    The Postgres compatibility store intentionally does not implement Mongo TTL
    deletion.  A lease must therefore be reclaimable in-process when an order
    died before reaching the broker.
    """
    if isinstance(value, datetime):
        expires_at = value
    elif isinstance(value, str):
        try:
            expires_at = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return False
    else:
        return False
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    return expires_at <= now


def _is_duplicate_key_error(exc: Exception) -> bool:
    """Recognize duplicate-key failures without retaining a Mongo dependency.

    The Postgres compatibility store reports uniqueness violations through
    asyncpg's SQLSTATE ``23505``.  Test doubles and alternate DB drivers may
    expose only a message, so retain a narrow text fallback as well.
    """
    if getattr(exc, "sqlstate", None) == "23505":
        return True
    message = str(exc).lower()
    return "duplicate" in message or "unique" in message


def stable_client_order_id(*parts: Any, prefix: str = "cc", max_len: int = 48) -> str:
    """Build a deterministic broker-safe idempotency key."""
    normalized = "|".join(str(part or "").strip().upper() for part in parts)
    digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:24]
    return f"{prefix}-{digest}"[:max_len]


async def ensure_execution_indexes() -> None:
    db = get_db()
    await db.execution_intents.create_index("expires_at", expireAfterSeconds=0)
    await db.execution_intents.create_index([("scope", 1), ("symbol", 1), ("status", 1)])


async def claim_execution_intent(
    *,
    scope: str,
    client_order_id: str,
    symbol: str,
    side: str,
    ttl_seconds: int = 24 * 60 * 60,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Atomically claim one logical order intent before broker submission."""
    db = get_db()
    if scope.startswith("public_equity"):
        unresolved = await db.execution_intents.find_one({
            "scope": {"$in": ["public_equity", "public_equity_exit", "public_equity_rebalance_exit"]},
            "symbol": str(symbol or "").upper(), "status": {"$in": ["placement_unknown", "exit_outcome_unknown"]},
        }, {"_id": 0, "client_order_id": 1})
        if unresolved:
            return {"ok": False, "reason": "public_placement_requires_reconciliation"}
    now = _now()
    # Monitored Public exits share an immutable claim across manual and
    # automatic workers. Expiry cannot establish whether a sell was placed.
    durable = scope == "public_equity_exit" and (metadata or {}).get("monitored_exit") is True
    doc = stamped({
        "_id": f"intent:{client_order_id}",
        "scope": scope,
        "client_order_id": client_order_id,
        "symbol": str(symbol or "").upper(),
        "side": str(side or "").lower(),
        "status": "claimed",
        "claimed_at": now.isoformat(),
        **({} if durable else {"expires_at": now + timedelta(seconds=ttl_seconds)}),
        "metadata": metadata or {},
    })
    try:
        result = await db.execution_intents.insert_one(doc)
        if getattr(result, "duplicate", False):
            existing = await db.execution_intents.find_one({"_id": doc["_id"]}, {"_id": 0})
            if (
                existing
                and not durable and _expired(existing.get("expires_at"), now=now)
                and existing.get("status") in {"claimed", "broker_rejected", "broker_response_invalid", "expired"}
            ):
                await db.execution_intents.update_one(
                    {"_id": doc["_id"]},
                    {"$set": {k: v for k, v in doc.items() if k != "_id"}},
                )
                return {"ok": True, "claimed": True, "reclaimed": True, "intent": {k: v for k, v in doc.items() if k != "_id"}}
            return {
                "ok": False,
                "claimed": False,
                "reason": "duplicate_execution_intent",
                "client_order_id": client_order_id,
                "existing": existing,
            }
        return {"ok": True, "claimed": True, "intent": {k: v for k, v in doc.items() if k != "_id"}}
    except Exception as exc:
        if not _is_duplicate_key_error(exc):
            raise
        existing = await db.execution_intents.find_one({"_id": doc["_id"]}, {"_id": 0})
        if (
            existing
            and not durable and _expired(existing.get("expires_at"), now=now)
            and existing.get("status") in {"claimed", "broker_rejected", "broker_response_invalid", "expired"}
        ):
            await db.execution_intents.update_one(
                {"_id": doc["_id"]},
                {"$set": {k: v for k, v in doc.items() if k != "_id"}},
            )
            return {"ok": True, "claimed": True, "reclaimed": True, "intent": {k: v for k, v in doc.items() if k != "_id"}}
        return {
            "ok": False,
            "claimed": False,
            "reason": "duplicate_execution_intent",
            "client_order_id": client_order_id,
            "existing": existing,
        }


async def mark_execution_intent(
    client_order_id: str | None, status: str, details: dict[str, Any] | None = None,
    *, expected: dict[str, Any] | None = None,
) -> None:
    """Mark an intent; a supplied expected state requires an acknowledged CAS.

    Legacy reporting callers need not prove a transition. Broker exit dispatch
    and reconciliation must pass an exact scope, symbol, side and prior state.
    """
    if not client_order_id:
        if expected is not None:
            raise RuntimeError("Execution intent identity missing")
        return
    if status == "refresh_required":
        # Only the claimant may release a never-dispatched order. A later
        # monitor pass competes for the same unique ID with a fresh quote.
        await get_db().execution_intents.delete_one({
            "_id": f"intent:{client_order_id}", "status": "claimed",
            "scope": {"$in": ["public_equity", "public_equity_exit", "public_equity_rebalance_exit"]},
        })
        return
    update = {"$set": {"status": status, "updated_at": _now().isoformat(), "details": details or {}}}
    if status in {"placement_unknown", "exit_outcome_unknown"}:
        # A TTL deletion could allow a second exit before reconciliation.
        update["$unset"] = {"expires_at": ""}
    query = {"_id": f"intent:{client_order_id}"}
    if expected is not None:
        query = {"$and": [query, expected]}
    result = await get_db().execution_intents.update_one(query, update)
    if expected is not None and getattr(result, "matched_count", None) != 1:
        raise RuntimeError("Execution intent transition not durably acknowledged")


async def add_risk_allowed(scope: str) -> tuple[bool, dict[str, Any]]:
    from . import safety

    enabled, status = await safety.trading_enabled(scope=scope)
    if not enabled:
        return False, {"reason": status.get("reason") or "safety_halt", "safety": status}
    return True, status
