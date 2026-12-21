"""Read-only evidence for Public protection cards; never submits or refreshes orders."""
from datetime import datetime, timezone
from collections import Counter
import math
from .db import get_db
from .public_sessions import session_now

def age(value, now):
    try:
        t=datetime.fromisoformat(str(value).replace("Z","+00:00"))
        if t.tzinfo is None:return None
        d=(now-t.astimezone(timezone.utc)).total_seconds()
        return d if d>=0 else None
    except (TypeError,ValueError):return None

def number(v):
    try:
        a=float(v)
        return a if math.isfinite(a) else None
    except (TypeError,ValueError):return None

def build(snapshot, trades, now):
    # A saved account snapshot and a ledger's synthetic stop are not a
    # broker-native stop confirmation. Match the broker/order evidence.
    snap=snapshot if isinstance(snapshot,dict) else {}
    eq=snap.get("equities") or {}
    positions=eq.get("positions");orders=eq.get("open_orders")
    a=age(snap.get("snapshot_at"),now)
    ready=(a is not None and a<=180 and eq.get("broker")=="public" and isinstance(positions,list)
           and isinstance(orders,list) and snap.get("protection_unverified") is not True
           and eq.get("status")!="UNVERIFIED" and eq.get("position_count")==len(positions))
    if not ready:
        return {"ok":False,"status":"UNVERIFIED","observed_at":snap.get("snapshot_at"),"rows":[],"count":None,
                "reason":"Public broker snapshot missing, stale, incomplete or unavailable"}
    ledger=[r for r in trades if isinstance(r,dict) and r.get("broker_base")=="public" and r.get("status")=="OPEN"]
    count=Counter(str(r.get("ticker") or "").upper() for r in ledger)
    position_count=Counter(str(r.get("symbol") or "").upper() for r in positions if isinstance(r,dict))
    out=[]
    for pos in positions:
        if not isinstance(pos,dict):
            return {"ok":False,"status":"UNVERIFIED","observed_at":snap.get("snapshot_at"),"rows":[],"count":None,"reason":"Malformed position record"}
        t=str(pos.get("symbol") or "").upper()
        qty=number(pos.get("qty"))
        r=next((r for r in ledger if str(r.get("ticker") or "").upper()==t),{})
        rqty=number(r.get("qty_remaining"))
        match=bool(t and count[t]==1 and position_count[t]==1 and qty is not None and qty>0 and rqty is not None and math.isclose(qty,rqty,abs_tol=1e-8))
        candidates=[o for o in orders if isinstance(o,dict) and str(o.get("symbol") or "").upper()==t and str(o.get("id") or "")==str(r.get("protective_order_id") or "") and r.get("protective_order_id")]
        o=candidates[0] if len(candidates)==1 else {}
        checked=r.get("protective_order_checked_at") or r.get("protective_order_verified_at")
        check_age=age(checked,now)
        monitor_age=age(r.get("pm_last_ratchet_check"),now)
        order_qty=number(o.get("qty"))
        native=bool(match and o and str(o.get("side") or "").upper()=="SELL" and str(o.get("status") or "").upper() in ("NEW","OPEN","WORKING") and str(o.get("type") or "").upper() in ("STOP","STOP_LIMIT") and order_qty is not None and 0 < order_qty <= qty+1e-8 and check_age is not None and check_age<=180)
        mg=snap.get("management") or {}
        coverage=mg.get("protection_coverage") or {}
        # Aggregate coverage isn't per-position confirmation; a monitored
        # synthetic stop is explicitly labeled, not described as broker-native.
        pending=bool(r.get("emergency_exit_order_id") or r.get("public_phase_order_id") or r.get("emergency_exit_triggered_at"))
        status="UNVERIFIED"
        ledger_stop=number(r.get("current_stop") or r.get("pm_active_stop")) if match else None
        native_price=number(o.get("stop_price")) if native else None
        if match:
            if pending:status="EXIT_PENDING_OR_TRIGGERED"
            elif native:
                if native_price is None or native_price<=0:status="BROKER_ORDER_PRICE_UNVERIFIED"
                elif ledger_stop is not None and native_price < ledger_stop-1e-8:status="BROKER_STOP_BELOW_LEDGER"
                elif order_qty < qty-1e-8:status="BROKER_STOP_PARTIAL_QUANTITY"
                elif session_now(now)!="CORE":status="BROKER_STOP_QUEUED_CORE_ONLY"
                else:status="BROKER_ORDER_OBSERVED"
            elif r.get("protection_state")=="MONITORED_EXIT_ONLY" and monitor_age is not None and monitor_age<=180 and mg.get("ok") is True and coverage.get("unprotected_open")==0 and (number(coverage.get("verified_monitored_open")) or 0)>0:status="MONITORED_ONLY"
            elif r.get("protection_state")=="MONITORED_EXIT_ONLY":status="MONITOR_STALE_OR_INCOMPLETE"
            else:status="NO_VERIFIED_STOP"
        out.append({"ticker":t,"qty":qty,"status":status,"ledger_stop":ledger_stop,
                    "peak":number(r.get("peak_price_since_entry")) if match else None,"ratchet_level":number(r.get("pm_ratchet_level")) if match else None,
                    "native_stop_price":native_price,"native_order_id":str(o.get("id")) if native else None,
                    "native_stop_qty":order_qty if native else None,
                    "uncovered_qty":max(0,qty-order_qty) if native else qty,
                    "monitor_at":r.get("pm_last_ratchet_check") if match else None,"order_checked_at":checked if match else None,
                    "pending_exit":pending if match else None})
    return {"ok":True,"status":"SAVED_EVIDENCE","observed_at":snap.get("snapshot_at"),"rows":out,"count":len(out),
            "reason":"Saved observations only; limit or stop execution not guaranteed."}

async def latest():
    try:
        db=get_db()
        snap=await db.bot_state.find_one({"_id":"live_position_snapshot_latest"},{"_id":0})
        trades=await db.tf_trades.find({"broker_base":"public","status":"OPEN"},{"_id":0}).to_list(501)
        if len(trades)>500:return {"ok":False,"status":"UNVERIFIED","rows":[],"count":None,"reason":"Trade ledger limit exceeded"}
        return build(snap,trades,datetime.now(timezone.utc))
    except Exception:
        return {"ok":False,"status":"UNVERIFIED","rows":[],"count":None,"reason":"Saved protection source unavailable"}
