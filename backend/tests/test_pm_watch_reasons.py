from services import portfolio_manager as pm


def test_high_score_watch_from_bad_rr_not_mislabeled_low_score():
    _,cautions=pm._reasons({'signals':['A','B']},'WATCH',1,10,30,score=90,profile={'starter_score':64,'starter_rr':1.6})
    assert cautions==['risk/reward is below the current starter requirement']


def test_low_score_and_missing_signals_both_reported():
    _,cautions=pm._reasons({'signals':['A']},'WATCH',2,10,30,score=50,profile={'starter_score':64,'starter_rr':1.6})
    assert 'score is not high enough for algorithmic sizing'in cautions
    assert 'fewer than two signal types for starter sizing'in cautions


def test_unknown_context_does_not_invent_a_specific_cause():
    _,cautions=pm._reasons({'signals':['A','B']},'WATCH',2,10,30)
    assert 'unavailable'in cautions[0]


def test_reason_fix_never_changes_action_or_sizing_math():
    profile=pm.MODE_PROFILES['CONSERVATIVE']
    for score in [40,60,65,80,95]:
        for rr in [1,1.6,3]:
            action=pm._action(score,rr,2,30,profile)
            before=pm._sizing(action,score,10,9,100,profile)
            pm._reasons({'signals':['A','B']},action,rr,10,30,score=score,profile=profile)
            assert pm._action(score,rr,2,30,profile)==action
            assert pm._sizing(action,score,10,9,100,profile)==before
