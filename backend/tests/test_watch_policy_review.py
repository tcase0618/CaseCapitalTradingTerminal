import ast
from copy import deepcopy
from datetime import datetime,timedelta,timezone
from pathlib import Path
from services import watch_policy_review as review


def fixture():
    now=datetime(2026,12,14,13,tzinfo=timezone.utc)
    row={'action':'WATCH','pm_score':61,'risk_reward':2,'signals':['A','B'],'cautions':['score is not high enough for algorithmic sizing'],'strategy_profile':'CONSERVATIVE'}
    report={'generated_at':(now-timedelta(days=1)).isoformat(),'execution_effect':'none','automatic_promotion':False,
            'blocker_research':[{'strategy_id':'CORE','train_selected_candidate':{'score_relaxation_points':5,'require_relative5_positive':True,'holding_sessions':3}}]}
    return now,row,report


def test_snapshot_only_consumes_past_research_and_never_modifies_pm_row():
    now,row,report=fixture();before=deepcopy(row)
    snap=review.snapshot(row,'CORE',report,now)
    assert snap['score_relaxation_points']==5 and row==before
    report['generated_at']=now.isoformat()
    assert review.snapshot(row,'CORE',report,now)is None


def test_missing_feature_not_called_a_bad_stock_or_execution_gate():
    now,row,report=fixture();snap=review.snapshot(row,'CORE',report,now)
    result=review.decide(snap,{'excess5_pct':None})
    assert result['include']is None and result['execution_effect']=='none'
    assert review.decide(snap,{'excess5_pct':2})['include']is True
    assert review.decide(snap,{'excess5_pct':-2})['include']is False


def test_unrecognized_profile_not_silently_assumed_balanced():
    now,row,report=fixture();row['strategy_profile']='CUSTOM_UNKNOWN'
    snap=review.snapshot(row,'CORE',report,now)
    assert review.decide(snap,{'excess5_pct':3})['include']is None


def test_source_modules_have_no_execution_weight_or_broker_mutation_calls():
    tree=ast.parse(Path(review.__file__).read_text())
    forbidden={'place_order','cancel_order','submit_equity_order','replace_order','set_weights','run_learning_cycle'}
    assert not any(isinstance(n,ast.Call)and isinstance(n.func,ast.Attribute)and n.func.attr in forbidden for n in ast.walk(tree))


def test_forward_results_require_decision_frozen_before_hypothetical_entry():
    now,row,report=fixture();snap=review.snapshot(row,'CORE',report,now)
    observation={'strategy_id':'CORE','action':'WATCH','observed_at':now.isoformat(),'entry_at':(now+timedelta(hours=2)).isoformat(),
        'watch_policy_snapshot':snap,'watch_policy_decision':{'include':True,'decided_at':now.isoformat()},
        'outcomes':[{'horizon_sessions':3,'returns':{'time_exit':{'100':2}},'benchmark_net_pct':{'100':-1}}]}
    assert review.forward_cards([observation])[0]['hypothetical_inclusions']==1
    observation['watch_policy_decision']['decided_at']=observation['entry_at']
    assert review.forward_cards([observation])==[]
