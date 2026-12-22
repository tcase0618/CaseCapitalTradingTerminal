from datetime import datetime, timedelta, timezone

import pytest

from services.daily_pnl import _execution_summary, bridge


START = datetime(2026, 12, 21, 14, 30, tzinfo=timezone.utc)
END = START + timedelta(hours=6, minutes=30)


def snapshot(at, equity, quantity, value):
    return {'snapshot_at': at.isoformat(), 'equities': {'broker': 'public', 'status': 'OBSERVED',
            'account': {'status': 'ACTIVE', 'equity': equity, 'account_key': 'key'}, 'position_count': 1,
            'positions': [{'symbol': 'TEST', 'qty': quantity, 'market_value': value, 'price_timestamp': at.isoformat()}],
            'open_orders': []}}


def fixture():
    a, b = snapshot(START, 210, 10, 110), snapshot(END, 223, 6, 66)
    t = (START + timedelta(hours=1)).isoformat()
    events = [{'id': 's', 'timestamp': t, 'type': 'TRADE', 'side': 'SELL', 'quantity': 4,
               'netAmount': 47, 'principalAmount': 48, 'fees': 1},
              {'id': 'd', 'timestamp': t, 'type': 'MONEY_MOVEMENT', 'subType': 'DEPOSIT', 'netAmount': 10}]
    lots = [{'entry_at': (START-timedelta(days=1)).isoformat(), 'ticker': 'TEST', 'quantity': 10,
             'cash_cost': 101, 'buy_fees': 1, 'exit_allocations': [{'sell_id':'s', 'at':t, 'quantity':4}]}]
    return a, b, events, lots, {'ok': True, 'generated_at': END.isoformat()}


def run(args, **kwargs):
    return bridge(*args, START, END, account_key='key', **kwargs)


def test_overnight_partial_sale_cash_flow_and_fee_not_double_counted():
    result = run(fixture())
    assert result['equity_change'] == 13
    assert result['components'] == {'external_flows': 10, 'realized_trade_gross': 8, 'trade_fees': -1,
        'other_account_fees': 0, 'other_posted_activity': 0, 'open_pnl_change_gross': -4, 'unexplained_residual': 0}


@pytest.mark.parametrize('failure', ['stale_snapshot', 'stale_mark', 'missing_fee', 'missing_lot', 'stale_accounting', 'different_account', 'capped'])
def test_missing_evidence_never_forces_residual(failure):
    a,b,events,lots,state = fixture()
    if failure == 'stale_snapshot': a['snapshot_at'] = (START-timedelta(minutes=6)).isoformat()
    if failure == 'stale_mark': a['equities']['positions'][0]['price_timestamp'] = (START-timedelta(minutes=6)).isoformat()
    if failure == 'missing_fee': events[0].pop('fees')
    if failure == 'missing_lot': lots.clear()
    if failure == 'stale_accounting': state['generated_at'] = START.isoformat()
    if failure == 'different_account': b['equities']['account']['account_key'] = 'other'
    assert run((a,b,events,lots,state), capped=failure=='capped')['components']['unexplained_residual'] is None


def test_unexplained_residual_is_visible_and_fractional_is_not_native():
    a,b,events,lots,state = fixture()
    b['equities']['account']['equity'] = 221
    b['equities']['open_orders'] = [{'symbol':'TEST','side':'SELL','type':'STOP_LIMIT','status':'NEW','stop_price':10,'qty':6,'filled_quantity':0}]
    assert run((a,b,events,lots,state))['components']['unexplained_residual'] == -2
    b['equities']['positions'][0]['qty'] = 6.25
    result = run((a,b,events,lots,state))
    assert result['closing_protection']['whole_share_with_working_broker_stop'] == 0
    assert result['closing_protection']['fractional_or_mixed'] == 1


def test_ledger_label_alone_never_classifies_exit():
    sale = {'id':'s','type':'TRADE','side':'SELL'}
    r = dict(accounting_verified=True, broker_exit_verified=True, broker_exit_transaction_ids=['s'], close_reason='public_protective_stop_filled')
    assert _execution_summary([sale], [r])['unclassified_exit_postings'] == 1
    r['broker_exit_source'] = 'public_direct_protective_order_fill'
    assert _execution_summary([sale], [r])['broker_stop_exit_postings'] == 1
