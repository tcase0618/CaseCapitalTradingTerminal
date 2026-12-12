"""Research proposal reader and frozen virtual decisions. No live authority."""
import hashlib
from datetime import datetime, timezone

from .db import get_db
from .equity_shadow_lab import number,timestamp
from research.watch_opportunities import permits,reasons


async def latest():
    from . import public_api
    account=public_api.config().account_id
    if not account:return {'status':'PUBLIC_ACCOUNT_NOT_CONFIGURED','execution_effect':'none'}
    key=hashlib.sha256(account.encode()).hexdigest()[:20]
    return await get_db().bot_state.find_one({'_id':'watch_policy_review:'+key},{'_id':0})or{
        'status':'NO_REVIEW','execution_effect':'none','automatic_promotion':False}


def snapshot(row,strategy,review,now):
    if review.get('execution_effect')!='none' or review.get('automatic_promotion')is not False:
        return None
    try:
        if timestamp(review['generated_at'])>=now:return None
    except (TypeError,ValueError,KeyError):return None
    proposal=next((p for p in review.get('blocker_research')or[]if p['strategy_id']==strategy),{})
    selected=proposal.get('train_selected_candidate')
    if not selected:return None
    profile=str(row.get('strategy_profile')or'')
    mode=profile.removeprefix('LOTTERY_')
    if mode not in {'RISK_OFF','CONSERVATIVE','BALANCED','AGGRESSIVE'}:mode=None
    return {'review_at':review['generated_at'],'strategy_id':strategy,'mode':mode,
        'score_relaxation_points':selected['score_relaxation_points'],
        'require_relative5_positive':selected['require_relative5_positive'],'holding_sessions':selected['holding_sessions'],
        'frozen_features':{'action':row.get('action'),'pm_score':number(row.get('pm_score')),
            'risk_reward':number(row.get('risk_reward')),'signals':list(row.get('signals')or[]),
            'watch_reasons':reasons(row),'strategy_id':strategy,'mode':mode},
        'execution_effect':'none','modeled_not_filled':True,'automatic_promotion':False}


def decide(snapshot,relative_strength):
    row=dict(snapshot['frozen_features'])
    if not row['mode'] or row.get('pm_score')is None or row.get('risk_reward')is None:
        return {'status':'UNVERIFIABLE_INPUT','include':None,'execution_effect':'none'}
    value=number(relative_strength.get('excess5_pct'))
    if snapshot['require_relative5_positive']and value is None:
        return {'status':'UNVERIFIABLE_RELATIVE_STRENGTH','include':None,'execution_effect':'none'}
    row['relative5_pct']=value
    return {'status':'FROZEN_SHADOW_DECISION','include':permits(row,snapshot['score_relaxation_points'],snapshot['require_relative5_positive']),
            'execution_effect':'none','decided_at':datetime.now(timezone.utc).isoformat()}


def forward_cards(rows):
    from collections import defaultdict
    grouped=defaultdict(list)
    for row in rows:
        policy=row.get('watch_policy_snapshot')or{}
        decision=row.get('watch_policy_decision')or{}
        if row.get('action')!='WATCH' or decision.get('include')is None:continue
        try:
            if timestamp(policy['review_at'])>=timestamp(row['observed_at']) or timestamp(decision['decided_at'])>=timestamp(row['entry_at']):continue
        except (ValueError,TypeError,KeyError):continue
        outcome=next((o for o in row.get('outcomes')or[]if o['horizon_sessions']==policy.get('holding_sessions')),None)
        if outcome:
            grouped[(row['strategy_id'],policy['review_at'],policy['holding_sessions'])].append((row,outcome))
    result=[]
    for (strategy,review,horizon),pairs in sorted(grouped.items()):
        n=len(pairs)
        kept=[(r,o)for r,o in pairs if r['watch_policy_decision']['include']]
        result.append({'strategy_id':strategy,'review_at':review,'horizon_sessions':horizon,'mature_watch_opportunities':n,
            'hypothetical_inclusions':len(kept),'buy_all_watch_mean_net_pct':sum(o['returns']['time_exit']['100']for _,o in pairs)/n,
            'selected_mean_per_opportunity_net_pct':sum(o['returns']['time_exit']['100']for _,o in kept)/n,
            'selected_spy_mean_per_opportunity_net_pct':sum(o['benchmark_net_pct']['100']for _,o in kept)/n,
            'execution_effect':'none','automatic_promotion':False,'current_live_rules_replayed':False})
    return result
