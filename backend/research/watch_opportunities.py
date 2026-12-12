"""Offline WATCH opportunity audit and train-only blocker proposals.

No broker, database, scheduler, score, weight or order authority. Daily-bar
counterfactuals are not actual limit fills or executable ratchet replays.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timezone
from statistics import mean

from .public_strategy_review import cluster_ci

HORIZONS = (1, 3, 5, 10)
COSTS = (25, 100, 250)
NOTIONAL = 6.0
SPLIT = datetime(2026, 11, 1, tzinfo=timezone.utc)
VERSION = "watch-opportunity-review-v1"


def stamp(value):
    value = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if value.tzinfo is None:
        raise ValueError("aware_observation_timestamp_required")
    return value.astimezone(timezone.utc)


def number(value):
    import math
    try:
        value = float(value)
        return value if math.isfinite(value) else None
    except (ValueError, TypeError):
        return None


def primary(row):
    selected = row.get("entry_strategy") or {}
    value = selected.get("strategy_id") or row.get("strategy_id") or row.get("screener_id") or row.get("source_scan")
    if not value:
        value = "CORE" if row.get("scanner_family") in (None, "CORE") else "UNATTRIBUTED"
    return "CORE" if str(value).upper() == "CORE" else str(value).lower()


def reasons(row):
    # Affirmative thesis reasons often contain a perfectly adequate RR;
    # those are not rejection reasons.
    text = " | ".join(str(v).lower() for v in row.get("cautions") or [])
    groups = []
    for key, needles in {
        "ALREADY_HELD": ("already held", "existing position"),
        "CASH": ("cash buying power", "cash unavailable", "cash insufficient"),
        "PORTFOLIO_CAP": ("deployment cap", "sector cap", "sleeve cap", "exposure cap"),
        "REGIME": ("whitelist", "regime", "downtrend", "doomsday"),
        "SCORE": ("score is not high", "score threshold"),
        "THESIS_RISK_REWARD": ("risk/reward", "risk reward", "stop", "target"),
        "EVENT": ("earnings", "binary", "dilution"),
        "RISK": ("risk score elevated",),
    }.items():
        if any(s in text for s in needles):
            groups.append(key)
    if row.get("equity_execution_blocker"):
        groups.append("BOOK_BLOCKER")
    return sorted(set(groups)) or ["UNSPECIFIED"]


def build_episodes(snapshots, sessions, asof):
    """First decision per ticker/primary strategy, purged across ten sessions."""
    unique = {}
    for doc in sorted(snapshots, key=lambda d: d["generated_at"]):
        if stamp(doc["generated_at"]) > asof:
            continue
        unique.setdefault(doc.get("scan_at") or doc["generated_at"], doc)
    ends, episodes, raw = {}, [], []
    for doc in sorted(unique.values(), key=lambda d: d["generated_at"]):
        at = stamp(doc["generated_at"])
        future = [s for s in sessions if s["open"] > at][:10]
        for row in doc.get("rows") or []:
            ticker = str(row.get("ticker") or "").upper()
            if not ticker:
                continue
            strategy = primary(row)
            item = {**row, "strategy_id": strategy, "observed_at": at.isoformat(),
                    "mode": (doc.get("summary") or {}).get("mode", "BALANCED"),
                    "regime": ((doc.get("summary") or {}).get("regime") or {}).get("status", "unknown"),
                    "watch_reasons": reasons(row)}
            raw.append(item)
            if len(future) != 10:
                continue
            key = (ticker, strategy)
            if key in ends and future[0]["open"] <= ends[key]:
                continue
            ends[key] = future[-1]["close"]
            item.update(episode_id=f"{strategy}:{ticker}:{at.isoformat()}",
                        entry_day=future[0]["day"], entry_at=future[0]["open"].isoformat(),
                        full_window_end=future[-1]["close"].isoformat(), days=[s["day"] for s in future],
                        end_times={str(h):future[h-1]["close"].isoformat() for h in HORIZONS},
                        split="train" if future[-1]["close"] < SPLIT else "test" if future[0]["open"] >= SPLIT else "purged")
            episodes.append(item)
    return raw, episodes


def evaluate(episode, book, spy, sessions, asof, actual_buys=()):
    """Whole exchange windows; missing dates are not compressed away."""
    row = {**episode, "outcomes": [], "relative5_pct": None, "extension_pct": None, "basis_flags": []}
    prior = [s["day"] for s in sessions if s["close"] < stamp(row["observed_at"])][-6:]
    if len(prior) == 6 and all(d in book and d in spy for d in prior):
        row["relative5_pct"] = (book[prior[-1]]["close"] / book[prior[0]]["close"] - spy[prior[-1]]["close"] / spy[prior[0]]["close"]) * 100
        mark = number(row.get('price'))
        if mark and mark>0:row['extension_pct']=(mark/book[prior[-1]]['close']-1)*100
    days = row["days"]
    if not book:
        row["coverage"] = "PUBLIC_BARS_UNAVAILABLE"
        return row
    if days[0] not in book or days[0] not in spy:
        row["coverage"] = "ENTRY_BAR_MISSING"
        return row
    entry = book[days[0]]["open"]
    mark = number(row.get("price"))
    if mark and (entry / mark > 4 or entry / mark < .25):
        row["basis_flags"].append("PM_MARK_VS_NEXT_OPEN_FACTOR_OVER_FOUR_REQUIRES_REVIEW")
    previous = None
    for day in days:
        bar = book.get(day)
        if not bar:
            continue
        if previous and (bar["open"] / previous > 4 or bar["open"] / previous < .25):
            row["basis_flags"].append("LARGE_GAP_POSSIBLE_ACTION_OR_REAL_MOVE_REQUIRES_REVIEW")
        previous = bar["close"]
    for horizon in HORIZONS:
        if stamp(row["end_times"][str(horizon)]) > asof:
            continue
        window = days[:horizon]
        if any(d not in book or d not in spy for d in window):
            continue
        gross = book[window[-1]]["close"] / entry - 1
        from .equity_policy_comparison import reconstructed_stop
        stop,peak,ratchet_exit=entry*.9,entry,None
        for day in window:
            bar=book[day]
            if bar['open']<=stop:
                ratchet_exit=bar['open'];break
            if bar['low']<=stop:
                ratchet_exit=stop;break
            peak=max(peak,bar['high'])
            stop=reconstructed_stop(entry,peak,stop)['active_stop']
        if ratchet_exit is None:ratchet_exit=book[window[-1]]['close']
        ratchet_gross=ratchet_exit/entry-1
        spy_gross = spy[window[-1]]["close"] / spy[window[0]]["open"] - 1
        end = stamp(row["end_times"][str(horizon)])
        bought = any(b.get("ticker") == row["ticker"] and stamp(row["observed_at"]) <= stamp(b["entry_at"]) <= end for b in actual_buys)
        row["outcomes"].append({"sessions":horizon,"start":row["entry_at"],"end":end.isoformat(),
            "gross_return_pct":gross*100,"net_pct":{str(c):(gross-c/10000)*100 for c in COSTS},
            "pnl":{str(c):NOTIONAL*(gross-c/10000) for c in COSTS},
            "spy_pnl":{str(c):NOTIONAL*(spy_gross-c/10000) for c in COSTS},
            "daily_prior_high_ratchet_pnl":{str(c):NOTIONAL*(ratchet_gross-c/10000)for c in COSTS},
            "intraday_ratchet_reproduced":False,
            "actually_bought_during_window":bought,"modeled_not_filled":True})
    row["coverage"] = "COMPLETE_10_SESSION" if len(row["outcomes"]) == 4 else "PARTIAL_OR_UNMATURED"
    return row


def stats(samples, cost=100):
    values = [o["pnl"][str(cost)] for _,o in samples]
    if not samples:
        return {"n":0,"wins":0,"losses":0,"win_rate_pct":None,"pnl":None,"spy_pnl":None}
    return {"n":len(values),"wins":sum(v>1e-9 for v in values),"losses":sum(v< -1e-9 for v in values),
        "flat":sum(abs(v)<=1e-9 for v in values),
        "win_rate_pct":100*sum(v>1e-9 for v in values)/len(values),"pnl":sum(values),
        "winner_profit":sum(v for v in values if v>0),"loser_loss":sum(v for v in values if v<0),
        "largest_win":max(values),"largest_loss":min(values),
        "pnl_without_largest_win":sum(values)-max(0,max(values)),
        "mean_net_return_pct":mean(o["net_pct"][str(cost)] for _,o in samples),
        "spy_pnl":sum(o["spy_pnl"][str(cost)] for _,o in samples),
        "alpha_pnl":sum(o["pnl"][str(cost)]-o["spy_pnl"][str(cost)] for _,o in samples),
        "daily_prior_high_ratchet_pnl":sum(o['daily_prior_high_ratchet_pnl'][str(cost)]for _,o in samples),
        "actually_bought_later":sum(o["actually_bought_during_window"] for _,o in samples),
        "basis_flagged":sum(bool(r["basis_flags"]) for r,_ in samples)}


def characteristics(samples):
    result = {}
    for name, positive in (("winners",True),("losers",False)):
        cohort = [(r,o)for r,o in samples if (o['pnl']['100']>1e-9)==positive and abs(o['pnl']['100'])>1e-9 and not r['basis_flags']]
        features = {}
        for feature in ('pm_score','risk_reward','case_score','relative5_pct','independent_signal_count'):
            values=[number(r.get(feature))for r,_ in cohort]
            values=[v for v in values if v is not None]
            features[feature]={'known':len(values),'mean':mean(values)if values else None}
        result[name]={'n':len(cohort),'features':features,
            'regimes':dict(Counter(r['regime']for r,_ in cohort)),
            'proxy_targets':sum(bool(r.get('target_is_proxy'))for r,_ in cohort)}
    return result


def threshold(row):
    lottery = row["strategy_id"].startswith("lottery_")
    scores = {"RISK_OFF":76 if lottery else 72,"CONSERVATIVE":58 if lottery else 64,
              "BALANCED":52 if lottery else 58,"AGGRESSIVE":48 if lottery else 52}
    rr = {"RISK_OFF":1.9,"CONSERVATIVE":1.3 if lottery else 1.6,
          "BALANCED":1.15 if lottery else 1.3,"AGGRESSIVE":1.05 if lottery else 1.1}
    return scores.get(row["mode"],scores["BALANCED"]),rr.get(row["mode"],rr["BALANCED"])


def permits(row, delta, require_rs):
    # Never propose relaxing cash, existing holdings, event, or regime limits.
    if row.get("action") != "WATCH" or set(row["watch_reasons"]) != {"SCORE"}:
        return False
    minimum, minimum_rr = threshold(row)
    score, rr = number(row.get("pm_score")), number(row.get("risk_reward"))
    if score is None or rr is None or score < minimum-delta or rr < minimum_rr:
        return False
    if len(set(row.get("signals") or [])) < 2:
        return False
    if require_rs and (row.get("relative5_pct") is None or row["relative5_pct"] <= 0):
        return False
    return True


def proposals(episodes, strategy):
    source = [r for r in episodes if r["strategy_id"] == strategy and not r["basis_flags"]
              and len(r["outcomes"]) == 4 and r["split"] in {"train","test"}]
    trials=[]
    for delta in (5,10):
        for rs in (False,True):
            for horizon in HORIZONS:
                cohorts={}
                for split in ("train","test"):
                    cohorts[split]=[(r,next(o for o in r["outcomes"] if o["sessions"]==horizon)) for r in source
                                    if r["split"]==split and permits(r,delta,rs)]
                trials.append({"score_relaxation_points":delta,"require_relative5_positive":rs,"holding_sessions":horizon,
                    "train":stats(cohorts["train"]),"train_stress_250bps":stats(cohorts['train'],250),"test":stats(cohorts["test"]),
                    "test_stress_250bps":stats(cohorts["test"],250),"_test":cohorts["test"]})
    # A no-additional-WATCH baseline has zero incremental P/L. Do not select
    # the least-bad losing alteration or optimize on already-seen test data.
    supported=[p for p in trials if p["train"]["n"]>=20 and (p["train"]["pnl"]or 0)>0]
    selected=max(supported,key=lambda p:(p["train"]["pnl"],-p["score_relaxation_points"],-p["holding_sessions"])) if supported else None
    reasons=[]
    if selected:
        paired=selected["_test"]
        n=len(paired)
        days=len({r["entry_day"] for r,_ in paired});tickers=len({r["ticker"] for r,_ in paired})
        ci={}
        if (selected['train_stress_250bps']['pnl']or 0)<=0:reasons.append('training_not_profitable_250bps')
        for cost in (100,250):
            values=[o["pnl"][str(cost)] for _,o in paired]
            alpha=[o["pnl"][str(cost)]-o["spy_pnl"][str(cost)] for _,o in paired]
            ci[str(cost)]={"day_pnl":cluster_ci([r for r,_ in paired],values,"entry_day"),
                "ticker_pnl":cluster_ci([r for r,_ in paired],values,"ticker"),
                "day_alpha":cluster_ci([r for r,_ in paired],alpha,"entry_day"),
                "ticker_alpha":cluster_ci([r for r,_ in paired],alpha,"ticker")}
            if not values or sum(values)<=0:reasons.append(f"test_not_profitable_{cost}bps")
            if any(not v or v['sum_delta_95'][0]<=0 for v in ci[str(cost)].values()):reasons.append(f"positive_clustered_edge_not_established_{cost}bps")
        if n<30:reasons.append("fewer_than_30_later_test_opportunities")
        if days<10:reasons.append("fewer_than_10_later_entry_days")
        if tickers<10:reasons.append("fewer_than_10_later_tickers")
        selected={k:v for k,v in selected.items()if k!="_test"}
        selected.update(test_confidence=ci,test_entry_days=days,test_tickers=tickers)
    else:
        reasons.append("no_training_profitable_candidate_with_20_supported_observations")
    # Historical approximation cannot authorize production policy mutations.
    reasons += ["daily_open_close_not_verified_limit_order_fills","portfolio_cash_contention_not_simulated",
                "PM_snapshot_and_strategy_identity_not_guaranteed_immutable_at_original_decision",
                "corporate_action_basis_requires_independent_verification","forward_confirmation_required"]
    return {"strategy_id":strategy,"candidate_trials":len(trials),"train_selected_candidate":selected,
            "best_descriptive_train_candidate":{k:v for k,v in max(trials,key=lambda p:p["train"]["pnl"]or 0).items()if k!="_test"}if trials else None,
            "live_promotion":"NOT_ELIGIBLE","execution_effect":"none","reasons":reasons}


def approved_review(episodes,strategy):
    source=[r for r in episodes if r['strategy_id']==strategy and r.get('action')in {'STARTER','ACCUMULATE'}
            and not r['basis_flags'] and len(r['outcomes'])==4 and r['split']in {'train','test'}]
    trials=[]
    for feature,cutoff,direction in [('relative5_pct',0,'above'),('extension_pct',5,'below'),('extension_pct',10,'below')]:
        for horizon in HORIZONS:
            splits={}
            for split in ('train','test'):
                pairs=[(r,next(o for o in r['outcomes']if o['sessions']==horizon))for r in source if r['split']==split]
                def keep(r):
                    value=number(r.get(feature))
                    return value is None or (value>cutoff if direction=='above'else value<=cutoff)
                retained=[(r,o)for r,o in pairs if keep(r)]
                rejected=[(r,o)for r,o in pairs if not keep(r)]
                splits[split]={'baseline':stats(pairs),'kept':stats(retained),'kept_250bps':stats(retained,250),
                    'rejected':stats(rejected),'unknown_retained':sum(number(r.get(feature))is None for r,_ in pairs),
                    'net_change_vs_baseline':sum(o['pnl']['100']for _,o in retained)-sum(o['pnl']['100']for _,o in pairs)}
            trials.append({'feature':feature,'cutoff':cutoff,'direction':direction,'holding_sessions':horizon,**splits})
    eligible=[r for r in trials if r['train']['baseline']['n']>=20 and r['train']['kept']['n']>=10 and r['train']['net_change_vs_baseline']>0]
    chosen=max(eligible,key=lambda r:r['train']['net_change_vs_baseline'])if eligible else None
    return {'strategy_id':strategy,'train_selected_reduction':chosen,'execution_effect':'none','live_promotion':'NOT_ELIGIBLE',
        'limitations':['Avoided losses are compared with missed winners, not just retained-trade win rate.',
            'Unknown features preserve the original approval in research; no missing-data execution gate.',
            'Historical daily models and cash opportunity costs require forward validation.']}


def report(raw, episodes, catalog=()):
    strategies=sorted(set(catalog)|{r["strategy_id"] for r in raw})
    result=[]
    for strategy in strategies:
        sightings=[r for r in raw if r["strategy_id"]==strategy]
        watches=[r for r in sightings if r.get("action")=="WATCH"]
        group=[r for r in episodes if r["strategy_id"]==strategy]
        watch=[r for r in group if r.get("action")=="WATCH"]
        cards={}
        for horizon in HORIZONS:
            samples=[(r,o) for r in watch for o in r["outcomes"] if o["sessions"]==horizon]
            cards[str(horizon)]={"watch_all":stats(samples),
                "watch_basis_unflagged":stats([(r,o)for r,o in samples if not r['basis_flags']]),
                "winner_loser_characteristics":characteristics(samples),
                "watch_no_recorded_later_buy":stats([(r,o)for r,o in samples if not o["actually_bought_during_window"] and 'ALREADY_HELD'not in r['watch_reasons']]),
                "watch_250bps":stats(samples,250),
                "watch_25bps":stats(samples,25),
                "approved_comparison":stats([(r,o)for r in group if r.get("action")in {"STARTER","ACCUMULATE"}for o in r["outcomes"]if o["sessions"]==horizon]),
                "watch_by_reason":{reason:stats([(r,o)for r,o in samples if reason in r["watch_reasons"]]) for reason in sorted({v for r,_ in samples for v in r["watch_reasons"]})}}
        result.append({"strategy_id":strategy,"raw_decisions":len(sightings),"watch_decisions":len(watches),
            "unique_watch_tickers":len({r["ticker"]for r in watches}),"independent_watch_episodes":len(watch),
            "watch_reason_sightings":dict(Counter(v for r in watches for v in r["watch_reasons"])),
            "coverage":dict(Counter(r["coverage"]for r in watch)),"horizons":cards})
    global_watch=[];ends={}
    for row in sorted((r for r in episodes if r.get('action')=='WATCH'),key=lambda r:r['observed_at']):
        if row['ticker']in ends and stamp(row['entry_at'])<=ends[row['ticker']]:continue
        global_watch.append(row);ends[row['ticker']]=stamp(row['full_window_end'])
    equity_watch=[];ends={}
    for row in sorted((r for r in episodes if r.get('action')=='WATCH'and not r['strategy_id'].startswith('options_')),key=lambda r:r['observed_at']):
        if row['ticker']in ends and stamp(row['entry_at'])<=ends[row['ticker']]:continue
        equity_watch.append(row);ends[row['ticker']]=stamp(row['full_window_end'])
    return {"version":VERSION,"split_at":SPLIT.isoformat(),"notional_per_opportunity":NOTIONAL,"horizons_sessions":list(HORIZONS),
            "raw_watch_decisions":sum(r.get("action")=="WATCH"for r in raw),
            "unique_watch_tickers_global":len({r['ticker']for r in raw if r.get('action')=='WATCH'}),
            "cross_strategy_deduped_watch_episodes":len(global_watch),
            "cross_strategy_deduped_horizons":{str(h):stats([(r,o)for r in global_watch for o in r['outcomes']if o['sessions']==h])for h in HORIZONS},
            "equity_origin_cross_strategy_deduped_watch_episodes":len(equity_watch),
            "equity_origin_deduped_horizons":{str(h):{
                'all':stats([(r,o)for r in equity_watch for o in r['outcomes']if o['sessions']==h]),
                'basis_unflagged':stats([(r,o)for r in equity_watch if not r['basis_flags']for o in r['outcomes']if o['sessions']==h])}for h in HORIZONS},
            "strategy_reports":result,"blocker_research":[proposals(episodes,s)for s in strategies],
            "approved_entry_research":[approved_review(episodes,s)for s in strategies],
            "execution_effect":"none","automatic_promotion":False,
            "limitations":["Dollar sums are independent $6 hypothetical opportunities, not achievable account P&L or actual money lost.",
                "Primary strategy attribution only; overlapping strategy views are not independent approved decisions.",
                "Ten-session same-ticker/strategy overlap purge; cross-strategy overlaps still exist.",
                "Next-open entry is after the PM timestamp, never the pre-signal session open.",
                "Options-origin rows measure underlying equities only, never option contract P&L.",
                "Legacy WATCH text can misidentify low score when RR or signal count actually fails; profile thresholds in research are estimates.",
                "Missing bars and suspicious price-basis changes are explicit, not imputed."]}
