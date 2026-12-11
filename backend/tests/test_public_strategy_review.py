from research.public_strategy_review import review


def fixtures():
    features, policies = [], []
    for i, (day, split) in enumerate([("2026-09-01", "train"), ("2026-10-01", "test")]):
        key = str(i)
        features.append({"episode_id":key,"strategy_id":"CORE","ticker":"ABC","entry_at_utc":day+"T13:00:00Z",
                         "status":"CLOSED","realized_pnl":-1,"train_test":split,"relative5_pct":None})
        for name, pnl in [("actual_fill_1s_time_exit", 1 if split=="train" else -2), ("next_open_3s_ratchet", 0 if split=="train" else 10)]:
            policies.append({"episode_id":key,"policy":name,"pnl":pnl,"pnl_100bps":pnl-.06,"buy_gross":6,
                             "paired_dollar_excess":pnl-.2,"train_test":split,"end_at":day+"T20:00:00Z"})
    return features,policies


def test_policy_is_selected_on_training_not_the_best_test_return():
    features,policies=fixtures()
    result=review(features,policies)["strategy_reviews"][0]
    assert result["train_selected_shadow_policy"]["policy"]=="actual_fill_1s_time_exit"
    assert result["live_promotion"]=="NOT_ELIGIBLE" and result["execution_effect"]=="none"
    assert result["relative_strength_review"]["test"]["unknown_features_preserved"]==1


def test_unknown_strategies_remain_explicitly_without_evidence():
    features,policies=fixtures()
    result=review(features,policies,catalog=["lottery_day2_continuation"])
    row=next(r for r in result["strategy_reviews"] if r["strategy_id"]=="lottery_day2_continuation")
    assert row["actual_record"]["n"]==0 and row["train_selected_shadow_policy"] is None


def test_overlapping_ticker_windows_are_not_independent_samples():
    features,policies=fixtures()
    features.append({**features[0],"episode_id":"duplicate","entry_at_utc":"2026-09-01T14:00:00Z"})
    policies.extend([{**r,"episode_id":"duplicate"} for r in list(policies) if r["episode_id"]=="0"])
    row=review(features,policies)["strategy_reviews"][0]
    assert row["exclusions"]["overlapping_same_ticker_window"]==1
    assert row["common_train_episodes"]==1


def test_proxy_spy_entry_never_becomes_exact_benchmark():
    features,policies=fixtures()
    row=review(features,policies)["strategy_reviews"][0]
    assert row["train_selected_shadow_policy"]["test_spy_paired_dollar_excess"] is None
