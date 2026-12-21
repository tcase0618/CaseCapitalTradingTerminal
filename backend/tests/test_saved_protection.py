from datetime import datetime,timezone
from services.saved_protection import build
NOW=datetime(2026,12,20,15,0,tzinfo=timezone.utc)
STAMP="2026-12-20T14:59:00Z"
def setup():
 s={"snapshot_at":STAMP,"equities":{"broker":"public","position_count":1,"positions":[{"symbol":"VBIO","qty":3}],"open_orders":[]},"management":{"ok":True,"protection_coverage":{"unprotected_open":0,"verified_monitored_open":1}}}
 r={"ticker":"VBIO","broker_base":"public","status":"OPEN","qty_remaining":3,"current_stop":1.35,"peak_price_since_entry":1.8,"pm_ratchet_level":10,"protection_state":"MONITORED_EXIT_ONLY","pm_last_ratchet_check":STAMP}
 return s,r
def test_monitored_not_broker_native():
 s,r=setup();x=build(s,[r],NOW);a=x["rows"][0];assert a["status"]=="MONITORED_ONLY" and a["native_stop_price"] is None and a["ledger_stop"]==1.35
def test_stale_and_missing_not_empty_health():
 s,r=setup();s["snapshot_at"]="2026-12-19T15:00:00Z";a=build(s,[r],NOW);assert not a["ok"] and a["count"] is None
def test_wrong_broker_and_qty():
 s,r=setup();r["qty_remaining"]=2;assert build(s,[r],NOW)["rows"][0]["status"]=="UNVERIFIED";s["equities"]["broker"]="alpaca";assert not build(s,[r],NOW)["ok"]
def test_observed_native_stop_only_with_exact_order():
 s,r=setup();r.update(protective_order_id="test-order",protective_order_checked_at=STAMP)
 s["equities"]["open_orders"]=[{"symbol":"VBIO","id":"test-order","side":"SELL","type":"STOP_LIMIT","status":"WORKING","qty":3,"stop_price":1.2}]
 a=build(s,[r],NOW)["rows"][0];assert a["status"]=="BROKER_STOP_BELOW_LEDGER" and a["native_stop_price"]==1.2 and a["ledger_stop"]==1.35
def test_pending_exit_not_healthy():
 s,r=setup();r["emergency_exit_order_id"]="test-exit";assert build(s,[r],NOW)["rows"][0]["status"]=="EXIT_PENDING_OR_TRIGGERED"
def test_stale_monitor_degrades():
 s,r=setup();r["pm_last_ratchet_check"]="2026-12-19T15:00:00Z";assert build(s,[r],NOW)["rows"][0]["status"]=="MONITOR_STALE_OR_INCOMPLETE"
def test_missing_aggregate_monitor_receipt_not_verified():
 s,r=setup();s["management"].pop("protection_coverage")
 assert build(s,[r],NOW)["rows"][0]["status"]=="MONITOR_STALE_OR_INCOMPLETE"
def test_duplicate_holdings_cannot_match_unique_trade():
 s,r=setup();s["equities"]["positions"]*=2;s["equities"]["position_count"]=2
 assert all(x["status"]=="UNVERIFIED" for x in build(s,[r],NOW)["rows"])
def test_native_order_unknown_price_not_claimed_aligned():
 s,r=setup();r.update(protective_order_id="test-order",protective_order_checked_at=STAMP)
 s["equities"]["open_orders"]=[{"symbol":"VBIO","id":"test-order","side":"SELL","type":"STOP_LIMIT","status":"WORKING","qty":3}]
 assert build(s,[r],NOW)["rows"][0]["status"]=="BROKER_ORDER_PRICE_UNVERIFIED"
