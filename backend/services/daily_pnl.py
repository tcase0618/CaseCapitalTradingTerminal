"""Read-only Public account bridge over retained snapshots and cash postings."""
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
import hashlib

from .public_sessions import ET, exchange

LIMIT = 10000
MAX_AGE = timedelta(minutes=5)
EPS, ZERO = Decimal('0.00001'), Decimal(0)


def dec(value):
    try:
        value = Decimal(str(value))
        return value if value.is_finite() else None
    except (TypeError, ValueError, InvalidOperation):
        return None


def stamp(value):
    try:
        value = datetime.fromisoformat(str(value).replace('Z', '+00:00'))
        return value.astimezone(timezone.utc) if value.tzinfo else None
    except (TypeError, ValueError):
        return None


def plain(value):
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, dict):
        return {k: plain(v) for k, v in value.items()}
    if isinstance(value, list):
        return [plain(v) for v in value]
    return value


def _snapshot(row, boundary):
    section = (row or {}).get('equities') or {}
    account = section.get('account') or {}
    at = stamp((row or {}).get('snapshot_at'))
    positions = section.get('positions')
    equity = dec(account.get('equity'))
    received = stamp(account.get('account_received_at'))
    source = account.get('equity_source')
    requested = stamp(account.get('account_request_started_at'))
    # Old snapshots have neither field; keep those provisional. New estimates
    # must never pass as observed broker equity, even if numerically plausible.
    provenance_valid = (source is None and account.get('account_received_at') is None) or (
        source == 'BROKER_TOTAL' and received and at and boundary - MAX_AGE <= received <= at <= boundary
    )
    request_valid = account.get('account_request_started_at') is None or (
        requested and received and boundary - MAX_AGE <= requested <= received
    )
    valid = (section.get('broker') == 'public' and section.get('status') == 'OBSERVED'
             and account.get('status') == 'ACTIVE' and at and boundary - MAX_AGE <= at <= boundary
             and provenance_valid and request_valid and equity is not None and isinstance(positions, list) and section.get('position_count') == len(positions))
    return dict(timestamp=at.isoformat() if at else None, boundary=boundary.isoformat(), equity=equity if valid else None,
                positions=positions if valid else None, account_key=account.get('account_key'),
                equity_source=source, account_received_at=received.isoformat() if received else None,
                account_request_started_at=requested.isoformat() if requested else None,
                ledger_cutoff=(received or at).isoformat() if received or at else None,
                orders=section.get('open_orders') if valid else None,
                status=('OBSERVED' if source == 'BROKER_TOTAL' and requested and account.get('account_key') else 'PROVISIONAL') if valid else 'STALE_OR_UNAVAILABLE')


def _open_gross(snap, lots):
    at = stamp(snap['ledger_cutoff'])
    if snap['positions'] is None:
        return None
    quantities, basis = defaultdict(lambda: ZERO), defaultdict(lambda: ZERO)
    for lot in lots:
        entry = stamp(lot.get('entry_at'))
        if not entry:
            return None
        if entry > at:
            continue
        q, cash, fee = (dec(lot.get(k)) for k in ('quantity', 'cash_cost', 'buy_fees'))
        allocation = lot.get('exit_allocations')
        if q is None or q <= 0 or not isinstance(allocation, list) or not lot.get('ticker'):
            return None
        sold = ZERO
        for sale in allocation:
            time, size = stamp(sale.get('at')), dec(sale.get('quantity'))
            if not time or size is None or size <= 0:
                return None
            if time <= at:
                sold += size
        remaining = q - sold
        if remaining < -EPS:
            return None
        if remaining > EPS:
            if cash is None or fee is None:
                return None
            quantities[lot['ticker']] += remaining
            basis[lot['ticker']] += (cash - fee) * remaining / q
    observed, value = {}, ZERO
    for row in snap['positions']:
        symbol, mark_at = row.get('symbol'), stamp(row.get('price_timestamp'))
        q = dec(row.get('qty'))
        if 'broker_market_value' in row:
            # An explicit null must not fall back to the legacy default zero.
            mv = dec(row['broker_market_value'])
        else:
            # Historical nonzero values remain useful but provisional; an old
            # zero cannot be distinguished from the adapter's missing default.
            mv = dec(row.get('market_value'))
            if mv == ZERO:
                mv = None
        if not symbol or symbol in observed or q is None or q <= 0 or mv is None or mv < ZERO or not mark_at or not at - MAX_AGE <= mark_at <= at:
            return None
        observed[symbol] = q
        value += mv
    if set(observed) != set(quantities) or any(abs(q - quantities[s]) > EPS for s, q in observed.items()):
        return None
    return value - sum(basis.values(), ZERO)


def _protection(snap):
    if snap['positions'] is None or not isinstance(snap['orders'], list):
        return None
    counts = dict(whole_share_with_working_broker_stop=0, whole_share_without_verified_stop=0, fractional_or_mixed=0)
    for p in snap['positions']:
        q = dec(p.get('qty'))
        if q is None or q <= 0 or not p.get('symbol'):
            return None
        if q != q.to_integral_value():
            counts['fractional_or_mixed'] += 1
            continue
        native = []
        for order in snap['orders']:
            if (order.get('symbol') == p['symbol'] and order.get('side') == 'SELL'
                    and order.get('type') in ('STOP', 'STOP_LIMIT') and order.get('status') in ('NEW', 'PARTIALLY_FILLED')
                    and (dec(order.get('stop_price')) or ZERO) > 0):
                total, filled = dec(order.get('qty')), dec(order.get('filled_quantity'))
                if total is not None and filled is not None:
                    native.append(total-filled)
        counts['whole_share_with_working_broker_stop' if native == [q] else 'whole_share_without_verified_stop'] += 1
    return counts


def _execution_summary(events, trades):
    buys = {x.get('id'): x for x in events if x.get('type') == 'TRADE' and x.get('side') == 'BUY' and x.get('id')}
    sells = {x.get('id') for x in events if x.get('type') == 'TRADE' and x.get('side') == 'SELL' and x.get('id')}
    entries, exits = defaultdict(list), defaultdict(list)
    for row in trades:
        if row.get('accounting_entry_verified') is True:
            for key in set(row.get('broker_entry_transaction_ids') or []) & buys.keys():
                entries[key].append(row)
        exit_ids = set(row.get('broker_exit_transaction_ids') or [])
        if row.get('accounting_verified') is True and row.get('broker_exit_verified') is True and len(exit_ids) == 1:
            for key in exit_ids & sells:
                exits[key].append(row)
    drift = []
    for key, rows in entries.items():
        if len(rows) != 1:
            continue
        row, buy = rows[0], buys[key]
        quote = row.get('execution_quote') or {}
        at, submitted = stamp(quote.get('quote_time')), stamp(row.get('submitted_at'))
        mid, qty, gross = dec(quote.get('mid')), dec(buy.get('quantity')), dec(buy.get('principalAmount'))
        if at and submitted and timedelta(0) <= submitted-at <= timedelta(seconds=90) and (mid or ZERO) > 0 and qty and gross is not None:
            drift.append((abs(gross/qty)/mid - 1)*100)
    # The generic accounting source proves cash, not the exit mechanism.
    native = {'public_protective_stop_filled'}
    monitored = {'public_emergency_limit_exit_filled'}
    result = dict(buy_postings=len(buys), sell_postings=len(sells), drift_count=len(drift),
                  mean_fill_vs_arrival_mid_pct=sum(drift, ZERO)/len(drift) if drift else None,
                  broker_stop_exit_postings=0, monitored_limit_exit_postings=0, unclassified_exit_postings=len(sells))
    for key, rows in exits.items():
        if len(rows) != 1:
            continue
        reason, source = rows[0].get('close_reason'), rows[0].get('broker_exit_source')
        if (reason in native and source == 'public_direct_protective_order_fill') or (reason in monitored and source == 'public_direct_emergency_order_fill'):
            result['broker_stop_exit_postings' if reason in native else 'monitored_limit_exit_postings'] += 1
            result['unclassified_exit_postings'] -= 1
    return plain(result)


def bridge(opening, closing, transactions, lots, accounting, start, end, *, capped=False, account_key=None):
    o, c = _snapshot(opening, start), _snapshot(closing, end)
    generated = stamp(accounting.get('generated_at'))
    lo, hi = stamp(o['ledger_cutoff']), stamp(c['ledger_cutoff'])
    persisted_hi = stamp(c['timestamp'])
    interval = o['equity'] is not None and c['equity'] is not None and lo < hi
    scope = all(s['account_key'] in (None, account_key) for s in (o, c))
    source_ready = bool(interval and scope and not capped and accounting.get('ok') is True and generated and persisted_hi and generated >= persisted_hi)
    notes = []
    if not interval:
        notes.append('Opening or closing equity snapshot missing, stale, or not ordered.')
    if not scope or not all(s['account_key'] for s in (o, c)):
        notes.append('Snapshot account identity is not fully evidenced; older snapshots are provisional.')
    if not all(s['equity_source'] == 'BROKER_TOTAL' and s['account_received_at'] for s in (o, c)):
        notes.append('Broker total or receipt provenance missing; historical estimates cannot be confirmed.')
    if not all(s['account_request_started_at'] for s in (o, c)):
        notes.append('Broker request timing missing; historical boundaries are provisional.')
    if any('broker_market_value' not in position for snap in (o, c) for position in (snap['positions'] or [])):
        notes.append('Historical position-value provenance missing; nonzero retained marks are provisional and ambiguous zeros are unknown.')
    if not source_ready:
        notes.append('Posted accounting does not verify this interval or a retained read limit was reached.')
    parts = dict(external_flows=None, realized_trade_gross=None, trade_fees=None, other_account_fees=None,
                 other_posted_activity=None, open_pnl_change_gross=None, unexplained_residual=None)
    realized, fee, external, other_fee, other = ZERO, ZERO, ZERO, ZERO, ZERO
    rows = []
    if source_ready:
        stamps = [stamp(x.get('timestamp')) for x in transactions]
        source_ready = all(stamps)
        # The portfolio response does not supply an account-wide server valuation
        # timestamp. Use receipt as a common cutoff, but quarantine any posted
        # activity that overlaps the request-to-persistence uncertainty windows.
        windows = [(stamp(z['account_request_started_at']) or stamp(z['account_received_at']),
                    stamp(z['timestamp'])) for z in (o, c)]
        if source_ready and any(
            first and last and first <= t <= last
            for t in stamps for first, last in windows
        ):
            notes.append('Posted activity overlaps an uncertain broker snapshot boundary; ledger attribution is unavailable.')
            source_ready = False
    if source_ready:
        rows = [x for x in transactions if stamp(x.get('timestamp')) and lo < stamp(x['timestamp']) <= hi]
        by_sale = defaultdict(list)
        for lot in lots:
            for x in lot.get('exit_allocations') or []:
                by_sale[x.get('sell_id')].append((lot, x))
        bad_trade = bad_cash = bad_fee = False
        seen = set()
        for row in rows:
            identity = row.get('id')
            if not identity or identity in seen or row.get('type') == 'POSITION_ADJUSTMENT':
                source_ready = False
                break
            seen.add(identity)
            net = dec(row.get('netAmount'))
            if row.get('type') == 'TRADE':
                trade_fee, principal, qty = (dec(row.get(k)) for k in ('fees', 'principalAmount', 'quantity'))
                side = row.get('side')
                if trade_fee is None or principal is None or net is None or side not in ('BUY', 'SELL') or abs(net - ((abs(principal) if side == 'SELL' else -abs(principal)) - trade_fee)) > dec('0.02'):
                    bad_fee = True
                else:
                    fee -= trade_fee
                if side == 'SELL':
                    allocations = by_sale.get(identity, [])
                    sizes = [dec(x.get('quantity')) for _, x in allocations]
                    if not qty or principal is None or not sizes or any(q is None or q <= 0 for q in sizes) or abs(sum(sizes, ZERO) - abs(qty)) > EPS:
                        bad_trade = True
                        continue
                    for (lot, _), size in zip(allocations, sizes):
                        buy_fee, cost, bought = (dec(lot.get(k)) for k in ('buy_fees', 'cash_cost', 'quantity'))
                        if buy_fee is None or cost is None or not bought or bought < size:
                            bad_trade = True
                        else:
                            realized += abs(principal) * size / abs(qty) - (cost - buy_fee) * size / bought
                elif side != 'BUY':
                    bad_trade = True
            elif net is None:
                bad_cash = True
            elif row.get('type') == 'MONEY_MOVEMENT' and row.get('subType') in ('DEPOSIT', 'WITHDRAWAL'):
                external += net
            elif row.get('type') == 'MONEY_MOVEMENT' and row.get('subType') == 'FEE':
                other_fee += net
            else:
                other += net
        if source_ready:
            parts.update(external_flows=None if bad_cash else external, other_account_fees=None if bad_cash else other_fee,
                         other_posted_activity=None if bad_cash else other, trade_fees=None if bad_fee else fee,
                         realized_trade_gross=None if bad_trade else realized)
            op, cp = _open_gross(o, lots), _open_gross(c, lots)
            if op is not None and cp is not None:
                parts['open_pnl_change_gross'] = cp - op
    if not source_ready and interval and not any('accounting does not' in n or 'uncertain broker snapshot boundary' in n for n in notes):
        notes.append('Duplicate, malformed, or position-adjustment history prevents a complete bridge.')
    delta = c['equity'] - o['equity'] if interval and scope else None
    if delta is not None and all(v is not None for k, v in parts.items() if k != 'unexplained_residual'):
        parts['unexplained_residual'] = delta - sum((v for v in parts.values() if v is not None), ZERO)
    if parts['unexplained_residual'] is None:
        notes.append('Residual unavailable: at least one bridge component is unknown.')
    if source_ready and parts['open_pnl_change_gross'] is None:
        notes.append('Open P&L requires matching broker quantities, retained lot costs, valid position values and fresh marks at both snapshots.')
    protection = _protection(c) if scope else None
    for s in (o, c):
        s.pop('positions')
        s.pop('account_key')
        s.pop('orders')
    return plain(dict(opening=o, closing=c, equity_change=delta,
                      equity_change_pct=delta/o['equity']*100 if delta is not None and o['equity'] else None,
                      components=parts, accounting_at=generated.isoformat() if generated else None,
                      posted_rows=len(rows) if source_ready else None, notes=notes, closing_protection=protection,
                      status='PARTIAL' if parts['unexplained_residual'] is None else 'PROVISIONAL' if notes else 'OBSERVED'))


async def saved_daily_pnl(day=None):
    from . import public_api
    from .db import get_db
    now = datetime.now(timezone.utc)
    day = day or now.astimezone(ET).date()
    cal = exchange(day.year)
    account = public_api.config().account_id
    if not cal.is_session(day.isoformat()) or not account:
        return dict(status='UNAVAILABLE', date=day.isoformat(), notes=['No Public account or regular exchange session.'])
    start = cal.session_open(day.isoformat()).to_pydatetime()
    end = min(now, cal.session_close(day.isoformat()).to_pydatetime())
    if end <= start:
        return dict(status='UNAVAILABLE', date=day.isoformat(), notes=['Regular session has not started.'])
    key = hashlib.sha256(account.encode()).hexdigest()[:20]
    db = get_db()
    async def snapshot(at):
        # Always include the fraction for lexical UTC ranges, including :00.
        def iso(t):
            return t.isoformat(timespec='microseconds')
        candidates = await db.live_position_snapshots.find({'equities.broker': 'public', 'snapshot_at': {'$gte': (at-MAX_AGE-timedelta(seconds=1)).isoformat(), '$lte': iso(at)}}, {'_id': 0, 'snapshot_at': 1, 'equities': 1}).sort('snapshot_at', -1).to_list(60)
        return max((r for r in candidates if (t := stamp(r.get('snapshot_at'))) and t <= at), key=lambda r: stamp(r['snapshot_at']), default=None)
    opening, closing = await snapshot(start), await snapshot(end)
    state = await db.bot_state.find_one({'_id': f'public_accounting:{key}'}, {'_id': 0, 'generated_at': 1, 'ok': 1}) or {}
    lo, hi = stamp((opening or {}).get('snapshot_at')), stamp((closing or {}).get('snapshot_at'))
    events, lots = [], []
    if lo and hi and lo < hi:
        # Filter on date prefixes first: retained Public offsets and Z timestamps differ.
        events = await db.public_accounting_transactions.find({'account_key': key, 'timestamp': {'$gte': (lo-timedelta(days=1)).date().isoformat(), '$lt': (hi+timedelta(days=2)).date().isoformat()}}, {'_id': 0}).to_list(LIMIT+1)
        lots = await db.public_accounting_lots.find({'account_key': key}, {'_id': 0}).to_list(LIMIT+1)
    out = bridge(opening, closing, events, lots, state, start, end, capped=max(len(events), len(lots)) > LIMIT, account_key=key)
    if out['posted_rows'] is not None:
        lo, hi = stamp(out['opening']['ledger_cutoff']), stamp(out['closing']['ledger_cutoff'])
        within = [x for x in events if stamp(x.get('timestamp')) and lo < stamp(x['timestamp']) <= hi and x.get('type') == 'TRADE']
        symbols = sorted({x['symbol'] for x in within if x.get('symbol')})
        owners = await db.tf_trades.find({'broker_base': 'public', 'accounting_account_key': key, 'ticker': {'$in': symbols}}, {'_id': 0, 'accounting_entry_verified': 1, 'broker_entry_transaction_ids': 1, 'accounting_verified': 1, 'broker_exit_verified': 1, 'broker_exit_transaction_ids': 1, 'broker_exit_source': 1, 'close_reason': 1, 'execution_quote': 1, 'submitted_at': 1}).to_list(LIMIT+1) if symbols else []
        out['execution_summary'] = _execution_summary(within, owners) if len(owners) <= LIMIT else None
    return {**out, 'date': day.isoformat(), 'window': 'REGULAR_SESSION_TO_DATE' if end == now else 'REGULAR_SESSION'}
