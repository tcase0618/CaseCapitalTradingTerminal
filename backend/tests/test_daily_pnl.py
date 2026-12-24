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


def test_estimated_equity_never_passes_as_observed():
    a, b, events, lots, state = fixture()
    b['equities']['account'].update(equity_source='ESTIMATED_OR_MISSING', account_received_at=END.isoformat())
    result = run((a,b,events,lots,state))
    assert result['equity_change'] is None
    assert result['components']['unexplained_residual'] is None


def test_new_snapshot_receipt_and_old_provisional():
    a, b, events, lots, state = fixture()
    assert run((a,b,events,lots,state))['status'] == 'PROVISIONAL'
    for row, at in ((a, START), (b, END)):
        row['equities']['account'].update(equity_source='BROKER_TOTAL', account_received_at=at.isoformat())
    assert run((a,b,events,lots,state))['status'] == 'PROVISIONAL'
    for row in (a, b):
        position = row['equities']['positions'][0]
        position['broker_market_value'] = position['market_value']
    assert run((a,b,events,lots,state))['status'] == 'PROVISIONAL'
    for row, at in ((a,START),(b,END)):
        row['equities']['account']['account_request_started_at'] = at.isoformat()
    assert run((a,b,events,lots,state))['status'] == 'OBSERVED'
    b['equities']['account']['account_received_at'] = (END-timedelta(minutes=6)).isoformat()
    assert run((a,b,events,lots,state))['equity_change'] is None


@pytest.mark.parametrize('representation', ['null', 'nonnumeric', 'old_zero'])
def test_missing_position_market_value_keeps_known_equity_but_unknown_open_pnl(representation):
    a, b = snapshot(START, 210, 10, 110), snapshot(END, 210, 10, 0)
    for row, at in ((a, START), (b, END)):
        row['equities']['account'].update(equity_source='BROKER_TOTAL', account_received_at=at.isoformat())
    a['equities']['positions'][0]['broker_market_value'] = 110
    if representation != 'old_zero':
        b['equities']['positions'][0]['broker_market_value'] = None if representation == 'null' else 'invalid'
    lots = [{'entry_at': (START-timedelta(days=1)).isoformat(), 'ticker': 'TEST', 'quantity': 10,
             'cash_cost': 100, 'buy_fees': 0, 'exit_allocations': []}]
    result = run((a,b,[],lots,{'ok':True,'generated_at':END.isoformat()}))
    assert result['equity_change'] == 0
    assert result['status'] == 'PARTIAL'
    assert result['components']['open_pnl_change_gross'] is None
    assert result['components']['unexplained_residual'] is None


def test_previous_close_to_observation_is_not_regular_session_change():
    friday = START - timedelta(days=3) + timedelta(hours=6, minutes=30)
    def empty(at, equity):
        r = snapshot(at, equity, 0, 0)
        r['equities'].update(positions=[], position_count=0)
        r['equities']['account'].update(equity_source='BROKER_TOTAL', account_received_at=at.isoformat())
        return r
    regular = bridge(empty(START, 970), empty(END, 970), [], [], {'ok':True,'generated_at':END.isoformat()}, START, END, account_key='key')
    previous = bridge(empty(friday, 1000), empty(END, 970), [], [], {'ok':True,'generated_at':END.isoformat()}, friday, END, account_key='key')
    assert regular['equity_change_pct'] == 0
    assert previous['equity_change_pct'] == -3


@pytest.mark.parametrize('value', [110, 0])
def test_explicit_valid_position_value_and_unchanged_equity(value):
    a,b = snapshot(START, 210, 10, 110), snapshot(END, 210, 10, value)
    for row, at in ((a, START), (b, END)):
        row['equities']['account'].update(equity_source='BROKER_TOTAL', account_received_at=at.isoformat(), account_request_started_at=at.isoformat())
        position = row['equities']['positions'][0]
        position['broker_market_value'] = position['market_value']
    lots = [{'entry_at': (START-timedelta(days=1)).isoformat(), 'ticker': 'TEST', 'quantity': 10,
             'cash_cost': 100, 'buy_fees': 0, 'exit_allocations': []}]
    result = run((a,b,[],lots,{'ok':True,'generated_at':END.isoformat()}))
    assert result['status'] == 'OBSERVED'
    assert result['equity_change'] == 0
    assert result['components']['open_pnl_change_gross'] == value - 110
    assert result['components']['unexplained_residual'] == 110 - value

@pytest.mark.parametrize('edge', ['opening', 'closing'])
def test_posting_between_receipt_and_persistence_is_ambiguous(edge):
    def empty(at, equity):
        r = snapshot(at, equity, 0, 0)
        r['equities'].update(positions=[], position_count=0)
        r['equities']['account'].update(equity_source='BROKER_TOTAL',
            account_received_at=(at-timedelta(seconds=10)).isoformat(),
            account_request_started_at=(at-timedelta(seconds=15)).isoformat())
        return r
    a,b = empty(START,100),empty(END,110 if edge=='opening' else 100)
    boundary = START if edge=='opening' else END
    events = [{'id':'deposit','timestamp':(boundary-timedelta(seconds=5)).isoformat(),
               'type':'MONEY_MOVEMENT','subType':'DEPOSIT','netAmount':10}]
    r = run((a,b,events,[],{'ok':True,'generated_at':END.isoformat()}))
    assert r['status']=='PARTIAL'
    assert r['components']['external_flows'] is None
    assert r['components']['unexplained_residual'] is None

@pytest.mark.parametrize('offset', [0, -1, -5, -10, -12, -15])
@pytest.mark.parametrize('edge', ['opening', 'closing'])
def test_boundary_includes_request_and_persistence_endpoints(offset, edge):
    def empty(at, equity):
        r = snapshot(at,equity,0,0)
        r['equities'].update(positions=[], position_count=0)
        r['equities']['account'].update(equity_source='BROKER_TOTAL',
            account_received_at=(at-timedelta(seconds=10)).isoformat(),
            account_request_started_at=(at-timedelta(seconds=15)).isoformat())
        return r
    a,b=empty(START,100),empty(END,110)
    event={'id':'d','timestamp':((START if edge=='opening' else END)+timedelta(seconds=offset)).isoformat(),
           'type':'MONEY_MOVEMENT','subType':'DEPOSIT','netAmount':10}
    out=run((a,b,[event],[],{'ok':True,'generated_at':END.isoformat()}))
    assert out['equity_change']==10
    assert out['components']['unexplained_residual'] is None
    assert out['posted_rows'] is None
    assert out['status']=='PARTIAL'
    assert any('uncertain broker snapshot boundary' in note for note in out['notes'])

def test_boundary_clean_interior_flow_and_outside_activity():
    def empty(at,equity):
        r=snapshot(at,equity,0,0)
        r['equities'].update(positions=[],position_count=0)
        r['equities']['account'].update(equity_source='BROKER_TOTAL',
            account_received_at=(at-timedelta(seconds=10)).isoformat(),
            account_request_started_at=(at-timedelta(seconds=15)).isoformat())
        return r
    a,b=empty(START,100),empty(END,110)
    def deposit(identity,t):
        return {'id':identity,'timestamp':t.isoformat(),'type':'MONEY_MOVEMENT','subType':'DEPOSIT','netAmount':10}
    events=[deposit('before',START-timedelta(seconds=16)),deposit('inside',START+timedelta(seconds=1)),
            deposit('after',END+timedelta(seconds=1))]
    out=run((a,b,events,[],{'ok':True,'generated_at':END.isoformat()}))
    assert out['status']=='OBSERVED'
    assert out['components']['external_flows']==10
    assert out['components']['unexplained_residual']==0
    assert out['posted_rows']==1
    assert out['opening']['ledger_cutoff']==(START-timedelta(seconds=10)).isoformat()
    assert out['closing']['ledger_cutoff']==(END-timedelta(seconds=10)).isoformat()

def test_request_start_after_receipt_invalidates_observation():
    a,b,events,lots,state=fixture()
    a['equities']['account'].update(equity_source='BROKER_TOTAL',account_received_at=START.isoformat(),
        account_request_started_at=(START+timedelta(seconds=1)).isoformat())
    r=run((a,b,events,lots,state))
    assert r['equity_change'] is None
    assert r['components']['unexplained_residual'] is None
