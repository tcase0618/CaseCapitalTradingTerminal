from copy import deepcopy
from datetime import datetime,timedelta,timezone

import pytest
from research import watch_opportunities as audit


def fixture():
    start=datetime(2026,9,9,13,30,tzinfo=timezone.utc)
    sessions=[{'day':(start+timedelta(days=i)).date().isoformat(),'open':start+timedelta(days=i),'close':start+timedelta(days=i,hours=6.5)}for i in range(90)]
    book={s['day']:{'open':10,'high':11,'low':9,'close':11}for s in sessions}
    row={'ticker':'TEST','action':'WATCH','pm_score':60,'risk_reward':2,'signals':['A','B'],
         'cautions':['score is not high enough for algorithmic sizing'],'reasons':['2.00 risk/reward']}
    doc={'scan_at':(start-timedelta(hours=1)).isoformat(),'generated_at':(start-timedelta(minutes=15)).isoformat(),
         'summary':{'mode':'CONSERVATIVE','regime':{'status':'green'}},'rows':[row]}
    return start,sessions,book,doc


def test_no_pre_signal_open_and_repeat_sightings_not_independent():
    start,sessions,_,doc=fixture()
    later=deepcopy(doc);later['scan_at']=(start+timedelta(days=1)).isoformat();later['generated_at']=(start+timedelta(days=1,hours=1)).isoformat()
    raw,episodes=audit.build_episodes([doc,later],sessions,start+timedelta(days=30))
    assert len(raw)==2 and len(episodes)==1
    assert episodes[0]['entry_at']==start.isoformat()
    assert episodes[0]['observed_at']==doc['generated_at']


def test_duplicate_snapshot_does_not_multiply_decisions():
    start,sessions,_,doc=fixture()
    raw,episodes=audit.build_episodes([doc,deepcopy(doc)],sessions,start+timedelta(days=30))
    assert len(raw)==len(episodes)==1


def test_first_approved_episode_not_recast_as_later_missed_watch():
    start,sessions,_,doc=fixture()
    first=deepcopy(doc);first['rows'][0]['action']='STARTER'
    later=deepcopy(doc);later['scan_at']=(start+timedelta(days=1)).isoformat();later['generated_at']=later['scan_at']
    _,episodes=audit.build_episodes([first,later],sessions,start+timedelta(days=30))
    assert episodes[0]['action']=='STARTER' and len(episodes)==1


def test_matched_spy_cost_and_avoided_losses_conserve_pnl():
    start,sessions,book,doc=fixture()
    raw,episodes=audit.build_episodes([doc],sessions,start+timedelta(days=30))
    row=audit.evaluate(episodes[0],book,book,sessions,start+timedelta(days=30))
    result=audit.stats([(row,row['outcomes'][0])])
    assert result['pnl']==pytest.approx(.54)
    assert result['pnl']==pytest.approx(result['winner_profit']+result['loser_loss'])
    assert result['alpha_pnl']==0


def test_missing_candle_does_not_compress_session_window():
    start,sessions,book,doc=fixture()
    _,episodes=audit.build_episodes([doc],sessions,start+timedelta(days=30))
    broken=deepcopy(book);del broken[sessions[1]['day']]
    result=audit.evaluate(episodes[0],broken,book,sessions,start+timedelta(days=30))
    assert [o['sessions']for o in result['outcomes']]==[1]


def test_unmatured_returns_not_imputed_as_zero():
    start,sessions,book,doc=fixture()
    _,episodes=audit.build_episodes([doc],sessions,start+timedelta(days=30))
    result=audit.evaluate(episodes[0],book,book,sessions,start)
    assert result['outcomes']==[] and audit.stats([])['pnl']is None


def test_actual_later_buy_is_not_called_entirely_missed():
    start,sessions,book,doc=fixture()
    _,episodes=audit.build_episodes([doc],sessions,start+timedelta(days=30))
    row=audit.evaluate(episodes[0],book,book,sessions,start+timedelta(days=30),[{'ticker':'TEST','entry_at':start.isoformat()}])
    assert row['outcomes'][0]['actually_bought_during_window']


def test_proxy_and_misaligned_price_basis_remain_visible():
    start,sessions,book,doc=fixture()
    _,episodes=audit.build_episodes([doc],sessions,start+timedelta(days=30))
    episodes[0]['price']=.1
    result=audit.evaluate(episodes[0],book,book,sessions,start+timedelta(days=30))
    assert result['basis_flags'] and len(result['outcomes'])==4
    assert audit.proposals([result],'CORE')['train_selected_candidate']is None


def test_affirmative_rr_is_not_a_blocker():
    _,_,_,doc=fixture()
    assert audit.reasons(doc['rows'][0])==['SCORE']


@pytest.mark.parametrize('caution',['already held in Public equity book','Public cash buying power $0 is below allocation','portfolio gross deployment cap reached','downtrend whitelist: unanchored longs stay watch-only','risk score elevated at 90'])
def test_never_propose_bypassing_portfolio_regime_or_risk(caution):
    row={'action':'WATCH','pm_score':64,'risk_reward':3,'signals':['A','B'],'watch_reasons':audit.reasons({'cautions':[caution]}),'strategy_id':'CORE','mode':'CONSERVATIVE','relative5_pct':10}
    assert not audit.permits(row,10,False)


def test_primary_attribution_not_multiplied_by_incidental_views():
    row={'source_scan':'CORE','strategy_views':[{'screener_id':'lottery_day2_continuation'}]}
    assert audit.primary(row)=='CORE'


def test_policy_selection_does_not_use_test_winners():
    start,sessions,book,doc=fixture()
    _,episodes=audit.build_episodes([doc],sessions,start+timedelta(days=30))
    row=audit.evaluate(episodes[0],book,book,sessions,start+timedelta(days=30))
    rows=[{**deepcopy(row),'ticker':f'T{i}'}for i in range(20)]
    for r in rows:r['split']='train'
    test={**deepcopy(row),'ticker':'FUTURE','split':'test'}
    first=audit.proposals(rows+[test],'CORE')['train_selected_candidate']
    for o in test['outcomes']:o['pnl']['100']=-9999
    second=audit.proposals(rows+[test],'CORE')['train_selected_candidate']
    assert first['score_relaxation_points']==second['score_relaxation_points']
    assert first['holding_sessions']==second['holding_sessions']
