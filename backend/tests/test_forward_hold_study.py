import ast
import copy
from datetime import datetime,timedelta,timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from services import forward_hold_study as study


def fixture():
    start=datetime(2026,12,14,14,30,tzinfo=timezone.utc)
    sessions=[{"day":(start+timedelta(days=i)).date().isoformat(),"open":start+timedelta(days=i),
               "close":start+timedelta(days=i,hours=6.5)} for i in range(20)]
    book={s["day"]:{"open":100,"high":110,"low":99,"close":110} for s in sessions}
    lot={"buy_id":"one","ticker":"TEST","strategy_id":"CORE","entry_at":(start-timedelta(hours=1)).isoformat(),
         "quantity":.06,"cash_cost":6,"status":"CLOSED","realized_pnl":.2,"exit_at":(start+timedelta(days=11)).isoformat()}
    return start,sessions,book,lot


def test_core_same_next_open_and_tenth_close_no_lookahead():
    start,sessions,book,lot=fixture()
    assert study.outcome(lot,book,book,sessions,start+timedelta(days=9),study.POLICIES["CORE"]) is None
    result=study.outcome(lot,book,book,sessions,start+timedelta(days=10),study.POLICIES["CORE"])
    assert result["end_at"]==sessions[9]["close"].isoformat()
    assert result["candidate_pnl"]["100"]==pytest.approx(.54)
    assert result["spy_pnl"]["100"]==pytest.approx(.54)
    assert result["spy_entry"]["exact"]


def test_fill_at_open_core_waits_next_open():
    start,sessions,_,lot=fixture()
    lot["entry_at"]=start.isoformat()
    assert study.window(lot,sessions,study.POLICIES["CORE"])["start"]==sessions[1]["open"]


def test_day2_preserves_actual_fill_quantity_and_cash_and_explicit_spy_proxy():
    start,sessions,book,lot=fixture()
    lot["entry_at"]=(start+timedelta(seconds=23)).isoformat()
    payload={"regularMarket":{"bars":[{"timestamp":start.isoformat(),"open":100}]}}
    result=study.outcome(lot,book,book,sessions,start+timedelta(days=1),study.POLICIES["lottery_day2_continuation"],payload)
    assert result["candidate_pnl"]["100"]==pytest.approx(.54)
    assert result["spy_entry"]["exact"] is False
    assert result["spy_entry"]["offset_seconds"]==23
    assert result["end_at"]==sessions[0]["close"].isoformat()


def test_minute_reference_missing_future_and_duplicate_not_fabricated():
    start,_,_,_=fixture()
    bar={"timestamp":start.isoformat(),"open":100}
    assert study.minute_reference({"regularMarket":{"bars":[bar]}},start-timedelta(seconds=1)) is None
    assert study.minute_reference({"regularMarket":{"bars":[bar,bar]}},start) is None
    assert study.minute_reference({"regularMarket":{"bars":[bar]}},start+timedelta(minutes=1)) is None


def test_missing_spy_retains_candidate_but_not_paired_evidence():
    start,sessions,book,lot=fixture()
    lot["entry_at"]=start.isoformat()
    result=study.outcome(lot,book,book,sessions,start+timedelta(days=1),study.POLICIES["lottery_day2_continuation"])
    assert result["candidate_pnl"] and result["spy_pnl"] is None
    lot.update(outcome=result,planned_end_at=result["end_at"])
    card=study.progress({"registered_at":start.isoformat(),"population":"test"},[lot],start+timedelta(days=12))["strategies"][0]
    assert card["fully_paired_closed"]==0


def test_calendar_hole_does_not_compress_ten_session_hold():
    start,sessions,book,lot=fixture()
    del book[sessions[2]["day"]]
    assert study.outcome(lot,book,book,sessions,start+timedelta(days=12),study.POLICIES["CORE"])["coverage"]=="MISSING_COMPLETE_PUBLIC_DAILY_BARS"


def test_open_actual_baseline_not_counted_as_closed_even_if_candidate_mature():
    start,sessions,book,lot=fixture()
    result=study.outcome(lot,book,book,sessions,start+timedelta(days=12),study.POLICIES["CORE"])
    lot.update(status="OPEN",outcome=result,planned_end_at=result["end_at"])
    card=study.progress({"registered_at":start.isoformat(),"population":"test"},[lot],start+timedelta(days=12))["strategies"][0]
    assert card["candidate_matured"]==1 and card["fully_paired_closed"]==0
    assert card["waiting_actual_close_or_benchmark"]==1


def test_actual_hold_overlap_excluded_even_after_shorter_candidate_exit():
    start,sessions,book,lot=fixture()
    now=start+timedelta(days=18)
    result=study.outcome(lot,book,book,sessions,now,study.POLICIES["CORE"])
    lot.update(outcome=result,planned_end_at=result["end_at"])
    other={**lot,"buy_id":"two","entry_at":(start+timedelta(days=10)).isoformat()}
    card=study.progress({"registered_at":start.isoformat(),"population":"test"},[lot,other],now)["strategies"][0]
    assert card["overlapping_excluded"]==1


def test_no_samples_cannot_look_ready_or_return_zero_profit_as_evidence():
    start,_,_,_=fixture()
    report=study.progress({"registered_at":start.isoformat(),"population":"test"},[],start)
    assert len(report["strategies"])==2
    for card in report["strategies"]:
        assert card["judgment"]=="COLLECTING_OR_INCONCLUSIVE" and card["comparisons"]=={}
        assert card["remaining_minimum_episodes"]==30
    assert report["automatic_promotion"] is False


def test_sufficient_positive_diverse_evidence_requires_manual_review_not_live_promotion():
    start,sessions,book,lot=fixture()
    now=start+timedelta(days=90)
    result=study.outcome(lot,book,book,sessions,now,study.POLICIES["CORE"])
    rows=[]
    for i in range(30):
        row={**lot,"ticker":f"T{i}","buy_id":str(i),"outcome":copy.deepcopy(result),"planned_end_at":result["end_at"],"realized_pnl":-.1}
        row["outcome"]["entry_day"]=(start+timedelta(days=i)).date().isoformat()
        row["outcome"]["spy_pnl"]={"100":-.2,"250":-.3}
        rows.append(row)
    card=study.progress({"registered_at":start.isoformat(),"population":"test"},rows,now)["strategies"][0]
    assert card["judgment"]=="READY_FOR_MANUAL_EVIDENCE_REVIEW"
    assert card["live_promotion"]=="NEVER_AUTOMATIC" and card["remaining_manual_checks"]


def test_future_actual_exit_cannot_count_as_mature_paired_evidence():
    start,sessions,book,lot=fixture()
    now=start+timedelta(days=10)
    result=study.outcome(lot,book,book,sessions,now,study.POLICIES["CORE"])
    lot.update(outcome=result,planned_end_at=result["end_at"])
    card=study.progress({"registered_at":start.isoformat(),"population":"test"},[lot],now)["strategies"][0]
    assert card["candidate_matured"]==1 and card["fully_paired_closed"]==0


def test_many_same_day_trades_cannot_satisfy_diversity_requirement():
    start,sessions,book,lot=fixture()
    now=start+timedelta(days=15)
    result=study.outcome(lot,book,book,sessions,now,study.POLICIES["CORE"])
    rows=[{**lot,"ticker":f"T{i}","buy_id":str(i),"outcome":copy.deepcopy(result),"planned_end_at":result["end_at"]} for i in range(35)]
    card=study.progress({"registered_at":start.isoformat(),"population":"test"},rows,now)["strategies"][0]
    assert card["fully_paired_closed"]==35
    assert "fewer_than_10_distinct_entry_days" in card["reasons"]


@pytest.mark.asyncio
async def test_registration_is_immutable_per_account(monkeypatch):
    docs={}
    class Collection:
        async def update_one(self,q,u,**kw):docs.setdefault(q["_id"],copy.deepcopy(u["$setOnInsert"]))
        async def find_one(self,q,*args):return copy.deepcopy(docs.get(q["_id"]))
    monkeypatch.setattr(study,"get_db",lambda:SimpleNamespace(forward_hold_registrations=Collection()))
    monkeypatch.setattr(study,"account_key",lambda:"test-account")
    first=await study.register()
    second=await study.register()
    assert first==second and len(docs)==1


def test_module_has_no_execution_or_weight_mutation_calls():
    tree=ast.parse(Path(study.__file__).read_text())
    forbidden={"place_order","submit_equity_order","replace_order","cancel_order","set_weights","run_learning_cycle","check"}
    assert not any(isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr in forbidden for n in ast.walk(tree))


@pytest.mark.asyncio
async def test_worker_uses_only_future_verified_lots_and_never_mutates_live_collections(monkeypatch):
    from services import public_api,public_accounting
    from services.postgres_store import _matches
    start,sessions,book,lot=fixture()
    clock=[start-timedelta(hours=2)]
    class Clock(datetime):
        @classmethod
        def now(cls,tz=None):return clock[0]
    monkeypatch.setattr(study,"datetime",Clock)
    monkeypatch.setattr(study,"account_key",lambda:"account")
    monkeypatch.setattr(study,"calendar_sessions",lambda _:sessions)
    docs={}
    class Cursor:
        def __init__(self,rows):self.rows=rows
        def sort(self,*_):return self
        async def to_list(self,n):return copy.deepcopy(self.rows[:n])
    class Collection:
        def __init__(self,name,initial=()):self.name=name;docs[name]={str(i):copy.deepcopy(r) for i,r in enumerate(initial)}
        def find(self,q,*_):return Cursor([r for r in docs[self.name].values() if _matches(r,q)])
        async def find_one(self,q,*_):return next((copy.deepcopy(r) for r in docs[self.name].values() if _matches(r,q)),None)
        async def update_one(self,q,u,**_):
            assert self.name not in {"tf_trades","lots"}
            row=next((r for r in docs[self.name].values() if _matches(r,q)),None)
            if row is None:
                row={**q,**copy.deepcopy(u.get("$setOnInsert",{}))};docs[self.name][q["_id"]]=row
            row.update(copy.deepcopy(u.get("$set",{})))
    old={**lot,"buy_id":"historical","entry_at":(start-timedelta(days=1)).isoformat(),"terminal_order_id":"native","account_key":"account"}
    future={**lot,"terminal_order_id":"native","account_key":"account"}
    db=SimpleNamespace(forward_hold_registrations=Collection("registrations"),forward_hold_observations=Collection("observations"),
        public_accounting_lots=Collection("lots",[old,future]),tf_trades=Collection("tf_trades",[{"client_order_id":"native","broker_base":"public"}]),bot_state=Collection("state"))
    monkeypatch.setattr(study,"get_db",lambda:db)
    monkeypatch.setattr(public_accounting,"status",AsyncMock(return_value={"ok":True,"stale":False}))
    requests=[]
    class Client:
        async def __aenter__(self):return self
        async def __aexit__(self,*_):pass
        async def intraday_bars(self,ticker,**kw):
            requests.append(ticker)
            return {"regularMarket":{"bars":[{"timestamp":day+"T00:00:00Z",**bar}for day,bar in book.items()]}}
    monkeypatch.setattr(public_api,"PublicAPIClient",lambda **kw:Client())
    first=await study.run()
    assert first["strategies"][0]["enrolled_buy_lots"]==1 and not requests
    clock[0]=start+timedelta(days=15)
    second=await study.run()
    assert second["strategies"][0]["fully_paired_closed"]==1
    saved=copy.deepcopy(docs["observations"])
    await study.run()
    assert saved==docs["observations"]
    assert "historical" not in str(docs["observations"])
