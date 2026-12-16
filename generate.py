"""Build revops_metrics_v1.jsonl. Same seed, same bytes. Standard library only.

Usage: python generate.py [output.jsonl]

Every company, account, deal and rep is simulated and has a neutral label.
"""
import json
import random
import sys
from fractions import Fraction as F

SEED = 'revops-metrics-v1'
PER_CELL = 7  # items per metric and difficulty
METRICS = ('nrr', 'grr', 'arr_bridge', 'pipeline_coverage',
           'weighted_forecast', 'win_rate', 'quota_attainment')
LEVELS = ('easy', 'medium', 'hard')
DIGITS = {'percent': 1, 'ratio': 2, 'money': 0}
# A trap must be at least this far from the right answer.
MIN_GAP = {'percent': F(1, 2), 'ratio': F(1, 20), 'money': F(1000)}
YEAR = 2025
QUARTERS = {1: ('1 January', '31 March'), 2: ('1 April', '30 June'),
            3: ('1 July', '30 September'), 4: ('1 October', '31 December')}
PROBS = {'Discovery': (5, 10, 15), 'Proposal': (30, 35, 40, 45),
         'Negotiation': (60, 65, 70, 75)}


class Retry(Exception):
    """The random draw does not make a usable item."""


# ---------------------------------------------------------------- helpers
def table(head, rows):
    out = ['| ' + ' | '.join(head) + ' |', '|' + ' --- |' * len(head)]
    out += ['| ' + ' | '.join(map(str, r)) + ' |' for r in rows]
    return '\n'.join(out)


def num(x):
    return f'{x:,}'


def iso(month, day):
    return f'{YEAR}-{month:02d}-{day:02d}'


def day_in(r, quarter):
    return iso(r.randint(3 * quarter - 2, 3 * quarter), r.randint(1, 28))


def day_out(r, quarter):
    return day_in(r, r.choice([q for q in (quarter - 1, quarter + 1)
                               if 1 <= q <= 4]))


def rates(r):
    """Simulated exchange rates into USD."""
    return {'USD': F(1), 'EUR': F(r.choice((105, 110, 115, 120)), 100),
            'GBP': F(r.choice((125, 130, 135, 140)), 100)}


def rate_text(fx):
    return ('Exchange rates to use for every amount and every date: '
            f'1 EUR = {float(fx["EUR"]):.2f} USD, '
            f'1 GBP = {float(fx["GBP"]):.2f} USD.')


def quarter_text(q):
    return f'Q{q} {YEAR} ({QUARTERS[q][0]} to {QUARTERS[q][1]}, both included)'


def pct(a, b):
    if not b:
        raise Retry
    return F(a) / F(b) * 100


# ---------------------------------------------------------------- NRR, GRR
def retention(r, level, gross):
    keep = min if gross else (lambda start, end: end)
    return (balances if level != 'medium' else movements)(r, level, gross,
                                                          keep)


def retention_rule(gross):
    if gross:
        return (
            'Gross revenue retention (GRR) is measured on the accounts that '
            'had ARR above zero on 1 January. For each of them, the ARR kept '
            'is the lower of its ARR on 1 January and its ARR on 31 December, '
            'so growth never counts; an account with no ARR on 31 December '
            'keeps 0. GRR = total ARR kept / total ARR of these accounts on '
            '1 January. Accounts with no ARR on 1 January are left out of '
            'both totals.')
    return (
        'Net revenue retention (NRR) is measured on the accounts that had '
        'ARR above zero on 1 January. NRR = the ARR of these accounts on '
        '31 December / their ARR on 1 January. Growth counts, and an account '
        'with no ARR on 31 December counts as 0 in the first total and stays '
        'in the second. Accounts with no ARR on 1 January are left out of '
        'both totals.')


def balances(r, level, gross, keep):
    hard = level == 'hard'
    n = r.randint(8, 10) if hard else r.randint(5, 7)
    kinds = ['grow', 'grow', 'shrink', 'churn', 'new']
    if hard:
        kinds += ['returned', 'gap']
    kinds += [r.choice(('flat', 'grow', 'shrink')) for _ in range(n - len(kinds))]
    r.shuffle(kinds)
    fx = rates(r) if hard else {'USD': F(1)}
    rows, acc = [], []
    for i, kind in enumerate(kinds, 1):
        start = r.randrange(20, 160, 2) * 1000
        end = {'grow': start + r.randrange(6, 60, 2) * 1000,
               'shrink': start - r.randrange(4, 18, 2) * 1000,
               'flat': start, 'churn': 0}.get(kind)
        note = ''
        if kind == 'new':
            start, end = 0, r.randrange(20, 90, 2) * 1000
            note = 'first contract signed in May'
        if kind == 'returned':
            start, end = 0, r.randrange(20, 90, 2) * 1000
            note = f'customer until {YEAR - 1}, came back in June'
        if kind == 'gap':
            end = start + r.choice((-10, -6, 8, 12)) * 1000
            note = 'cancelled in March, came back in August'
        cur = r.choice(('USD', 'EUR', 'GBP')) if hard else 'USD'
        acc.append((kind, start, end, fx[cur]))
        row = [f'A{i:02d}', num(start), num(end)]
        rows.append([row[0], cur, *row[1:], note or '-'] if hard else row)

    cohort = [a for a in acc if a[1] > 0]
    base = sum(s * x for _, s, _, x in cohort)
    kept = sum(keep(s, e) * x for _, s, e, x in cohort)
    name = 'GRR' if gross else 'NRR'
    joined = sum(e * x for k, _, e, x in acc if k in ('new', 'returned'))
    traps = {
        'count_accounts_with_no_opening_arr': pct(kept + joined, base),
        'drop_churned_accounts': pct(
            kept, sum(s * x for k, s, _, x in cohort if k != 'churn')),
    }
    if gross:
        traps['count_expansion'] = pct(
            sum(e * x for _, _, e, x in cohort), base)
    if hard:
        traps['add_currencies_without_converting'] = pct(
            sum(keep(s, e) for _, s, e, _ in cohort),
            sum(s for _, s, _, _ in cohort))
        back = sum(e * x for k, _, e, x in acc if k == 'returned')
        traps['count_returned_customer'] = pct(kept + back, base)
        traps['treat_gap_as_churn'] = pct(
            kept - sum(keep(s, e) * x for k, s, e, x in cohort if k == 'gap'),
            base)
    head = ['Account', f'ARR on 1 January {YEAR}', f'ARR on 31 December {YEAR}']
    parts = [f'The table lists every account of a software company'
             f'{"" if hard else ", in USD"}.']
    if hard:
        head = [head[0], 'Currency', *head[1:], 'Note']
        parts += [rate_text(fx)]
    rule = retention_rule(gross)
    if hard:
        rule += (' Only the two balances matter: an account that left and came '
                 'back between the two dates is treated like any other, and a '
                 'former customer with no ARR on 1 January is left out.')
    return dict(unit='percent', answer=pct(kept, base), traps=traps,
                parts=parts + [table(head, rows), rule],
                ask=f'What is the {name} for {YEAR}?')


def movements(r, level, gross, keep):
    n = r.randint(5, 6)
    names = [f'A{i:02d}' for i in range(1, n + 3)]
    start = {a: r.randrange(40, 160, 2) * 1000 for a in names[:n]}
    log = []
    plan = ['both', 'churn', 'late_churn', 'grow', 'shrink', 'flat'][:n]
    end = dict(start)

    def move(account, kind, amount):
        log.append((account, kind, amount))
        sign = 1 if kind in ('New', 'Expansion') else -1
        end[account] = end.get(account, 0) + sign * amount

    for account, kind in zip(names, plan):
        if kind in ('both', 'grow', 'late_churn'):
            move(account, 'Expansion', r.randrange(10, 50, 2) * 1000)
        if kind in ('both', 'shrink'):
            move(account, 'Contraction', r.randrange(6, 30, 2) * 1000)
        if kind in ('churn', 'late_churn'):
            move(account, 'Churn', end[account])
    for account in names[n:]:
        move(account, 'New', r.randrange(20, 80, 2) * 1000)
        move(account, 'Expansion', r.randrange(6, 30, 2) * 1000)
    # Keep each account's own order but mix the accounts.
    order = [a for a, _, _ in log]
    r.shuffle(order)
    queues = {a: [m for m in log if m[0] == a] for a in names}
    log = [queues[a].pop(0) for a in order]
    months = sorted(r.randint(2, 12) for _ in log)
    days = [iso(m, 1) for m in months]

    base = sum(start.values())
    kept = sum(keep(start[a], end[a]) for a in start)
    total = {k: sum(v for a, kind, v in log if kind == k)
             for k in ('New', 'Expansion', 'Contraction', 'Churn')}
    joined = sum(end[a] for a in names[n:])
    traps = {'count_accounts_with_no_opening_arr': pct(kept + joined, base)}
    if gross:
        traps['count_expansion'] = pct(sum(end[a] for a in start), base)
        traps['subtract_every_loss_uncapped'] = pct(
            base - total['Contraction'] - total['Churn'], base)
    else:
        traps['count_expansion_of_new_customers'] = pct(
            base + total['Expansion'] - total['Contraction'] - total['Churn'],
            base)
        traps['leave_out_expansion'] = pct(
            sum(min(start[a], end[a]) for a in start), base)
    name = 'GRR' if gross else 'NRR'
    return dict(
        unit='percent', answer=pct(kept, base), traps=traps,
        parts=[
            'All amounts are in USD. The first table lists every account with '
            f'ARR on 1 January {YEAR}. The second lists every change in ARR '
            'during the year. An account not in the first table had no ARR on '
            '1 January.',
            table(['Account', f'ARR on 1 January {YEAR}'],
                  [(a, num(v)) for a, v in start.items()]),
            table(['Date', 'Account', 'Change', 'Amount'],
                  [(d, a, k, num(v)) for d, (a, k, v) in zip(days, log)]),
            'New and Expansion raise the ARR of an account. Contraction and '
            'Churn lower it. ' + retention_rule(gross)],
        ask=f'What is the {name} for {YEAR}?')


# ---------------------------------------------------------------- ARR bridge
def arr_bridge(r, level, k):
    if level == 'hard':
        return bridge_lines(r, k)
    q = r.randint(1, 4)
    start = r.randrange(1200, 4000, 10) * 1000
    kinds = ['New', 'New', 'Expansion', 'Expansion', 'Contraction', 'Churn']
    kinds += [r.choice(('New', 'Expansion', 'Contraction', 'Churn'))
              for _ in range(r.randint(1, 3))]
    kinds += ['One-off fee'] * r.randint(1, 2)
    r.shuffle(kinds)
    rows, sign = [], {'New': 1, 'Expansion': 1, 'Contraction': -1, 'Churn': -1}
    for i, kind in enumerate(kinds, 1):
        rows.append([f'A{i:02d}', kind, r.randrange(10, 130) * 1000,
                     day_in(r, q), True])
    if level == 'medium':
        for kind in ('New', 'Churn', r.choice(('Expansion', 'Contraction'))):
            rows.append([f'A{len(rows) + 1:02d}', kind,
                         r.randrange(10, 130) * 1000, day_out(r, q), False])
        r.shuffle(rows)
    net = sum(sign.get(kd, 0) * v for _, kd, v, _, ok in rows if ok)
    fees = sum(v for _, kd, v, _, ok in rows if ok and kd == 'One-off fee')
    shrink = sum(v for _, kd, v, _, ok in rows if ok and kd == 'Contraction')
    churn = sum(v for _, kd, v, _, ok in rows if ok and kd == 'Churn')
    shift = start if level == 'easy' else 0
    traps = {'count_one_off_fees': shift + net + fees,
             'leave_out_contraction': shift + net + shrink,
             'leave_out_churn': shift + net + churn}
    rule = ('Net new ARR = new + expansion - contraction - churn. One-off '
            'fees are not recurring and are never part of ARR.')
    if level == 'easy':
        rule += ' ARR at the end = ARR at the start + net new ARR.'
        return dict(
            unit='money', answer=F(shift + net),
            traps={a: F(b) for a, b in traps.items()},
            parts=[f'ARR at the start of the quarter was {num(start)} USD. The '
                   'table lists everything that was booked in the quarter, in '
                   'USD.',
                   table(['Account', 'Type', 'Amount'],
                         [(a, kd, num(v)) for a, kd, v, _, _ in rows]), rule],
            ask='What was the ARR at the end of the quarter, in USD?')
    traps['ignore_the_dates'] = sum(sign.get(kd, 0) * v
                                    for _, kd, v, _, _ in rows)
    return dict(
        unit='money', answer=F(net), traps={a: F(b) for a, b in traps.items()},
        parts=['The table lists bookings in USD with the date they took '
               'effect.',
               table(['Account', 'Type', 'Effective date', 'Amount'],
                     [(a, kd, d, num(v)) for a, kd, v, d, _ in rows]),
               rule + ' A booking belongs to the quarter of its effective '
               'date.'],
        ask=f'What was the net new ARR in {quarter_text(q)}, in USD?')


def bridge_lines(r, k):
    fx = rates(r)
    kinds = ['new', 'new', 'returned', 'grow', 'grow', 'shrink', 'shrink',
             'churn', 'churn', 'flat']
    r.shuffle(kinds)
    rows, acc = [], []
    for i, kind in enumerate(kinds, 1):
        start = r.randrange(60, 160, 2) * 1000
        end = {'grow': start + r.randrange(10, 60, 2) * 1000, 'churn': 0,
               'shrink': start - r.randrange(10, 50, 2) * 1000,
               'flat': start}.get(kind, r.randrange(20, 90, 2) * 1000)
        if kind in ('new', 'returned'):
            start = 0
        cur = r.choice(('USD', 'EUR', 'GBP'))
        acc.append((kind, start, end, fx[cur]))
        rows.append([f'A{i:02d}', cur,
                     'no' if kind == 'new' else 'yes', num(start), num(end)])

    def total(*wanted, fixed=True):
        return sum(abs(e - s) * (x if fixed else 1)
                   for kd, s, e, x in acc if kd in wanted)

    line, good, bad = (
        ('new', ['new'], {'count_returned_customer': ['new', 'returned']}),
        ('expansion', ['grow'],
         {'count_returned_customer': ['grow', 'returned'],
          'count_new_customers': ['grow', 'new', 'returned']}),
        ('contraction', ['shrink'], {'count_churn': ['shrink', 'churn']}),
        ('churned', ['churn'], {'count_contraction': ['shrink', 'churn']}),
    )[k % 4]
    traps = {t: total(*w) for t, w in bad.items()}
    traps['add_currencies_without_converting'] = total(*good, fixed=False)
    if line in ('expansion', 'contraction'):
        traps['net_expansion_against_contraction'] = abs(
            total('grow') - total('shrink'))
    return dict(
        unit='money', answer=F(total(*good)),
        traps={a: F(b) for a, b in traps.items()},
        parts=['The table lists every account of a software company.',
               rate_text(fx),
               table(['Account', 'Currency',
                      f'Was a customer at any time before {YEAR}',
                      f'ARR on 1 January {YEAR}',
                      f'ARR on 31 December {YEAR}'], rows),
               'Compare the two balances of each account and put the change on '
               'exactly one line. New: no ARR on 1 January, ARR on '
               '31 December, and never a customer before. Reactivation: the '
               'same, but a customer at some time before. Expansion: ARR on '
               'both dates and higher at the end. Contraction: ARR on both '
               'dates and lower at the end. Churned: ARR on 1 January and none '
               'on 31 December. Lines are never netted against each other.'],
        ask=f'What was the {line} ARR for {YEAR}, in USD, as a positive '
            'number?')


# ---------------------------------------------------------------- coverage
def coverage(r, level, k):
    q = r.randint(2, 3)
    hard, dated = level == 'hard', level != 'easy'
    fx = rates(r) if hard else {'USD': F(1)}
    plan = [('Open', True)] * r.randint(3, 5) + [('Closed won', True)] * 2
    plan += [('Closed lost', True)] * r.randint(1, 2)
    if dated:
        plan += [('Open', False)] * 2 + [('Closed won', False)]
    if hard:
        plan += [('Early', True)] * 2
    r.shuffle(plan)
    rows, deals = [], []
    for i, (status, inside) in enumerate(plan, 1):
        amount = r.randrange(20, 180, 2) * 1000
        cur = r.choice(('USD', 'EUR', 'GBP')) if hard else 'USD'
        day = day_in(r, q) if inside else day_out(r, q)
        stage = {'Open': r.choice((2, 3, 4)), 'Early': 1}.get(status, '-')
        deals.append((status, inside, amount, fx[cur]))
        row = [f'D{i:02d}', 'Open' if status == 'Early' else status]
        row += [stage] if hard else []
        row += [day] if dated else []
        row += [cur] if hard else []
        rows.append(row + [num(amount)])

    def total(status, inside=(True,), fixed=True):
        return sum(a * (x if fixed else 1) for s, ok, a, x in deals
                   if s == status and ok in inside)

    both = (True, False)
    open_, won = total('Open'), total('Closed won')
    target = int(won) // 10000 * 10000 + r.randrange(10, 40) * 10000
    to_go = k % 3 != 2  # two in three items use the target still to go

    def ratio(pipeline, won_amount, flip=False):
        left = target - won_amount if to_go != flip else target
        if left <= 0:
            raise Retry
        return F(pipeline) / F(left)

    traps = {'count_closed_won_as_pipeline': ratio(open_ + won, won),
             'count_lost_deals': ratio(open_ + total('Closed lost'), won),
             ('use_the_full_target' if to_go else
              'use_the_target_still_to_go'): ratio(open_, won, flip=True)}
    if dated:
        traps['ignore_the_dates'] = ratio(total('Open', both),
                                          total('Closed won', both))
    if hard:
        traps['count_early_stages'] = ratio(open_ + total('Early'), won)
        traps['add_currencies_without_converting'] = ratio(
            total('Open', fixed=False), total('Closed won', fixed=False))
    what = 'open deals'
    if hard:
        what = 'open deals at stage 2 or later'
    if dated:
        what += ' with a close date in the quarter'
    won_text = 'deals closed won' + (' with a close date in the quarter'
                                     if dated else '')
    if to_go:
        rule = (f'Pipeline coverage = the amount of {what} / (the sales target '
                f'for the quarter - the amount of {won_text}).')
    else:
        rule = (f'Pipeline coverage = the amount of {what} / the full sales '
                'target for the quarter. The target is not reduced by deals '
                'already won.')
    rule += ' Closed deals, won or lost, are never pipeline.'
    head = (['Deal', 'Status'] + (['Stage'] if hard else [])
            + (['Close date'] if dated else [])
            + (['Currency'] if hard else []) + ['Amount'])
    intro = (f'The sales target for {quarter_text(q)} is {num(target)} USD. '
             'The table lists the deals of the sales team')
    intro += (', some of which close in other quarters' if dated else
              ', all with a close date in the quarter')
    intro += '.' if hard else '. Amounts are in USD.'
    return dict(unit='ratio', answer=ratio(open_, won), traps=traps,
                parts=[intro] + ([rate_text(fx)] if hard else [])
                + [table(head, rows), rule],
                ask=f'What is the pipeline coverage for Q{q} {YEAR}?')


# ---------------------------------------------------------------- forecast
def forecast(r, level, _k):
    q = r.randint(2, 3)
    hard, dated = level == 'hard', level != 'easy'
    fx = rates(r) if hard else {'USD': F(1)}
    probs = {s: r.choice(p) for s, p in PROBS.items()}
    plan = [('Open', True)] * r.randint(3, 5) + [('Won', True)] * 2
    plan += [('Lost', True)] * 2
    if dated:
        plan += [('Open', False)] * 2 + [('Won', False)]
    r.shuffle(plan)
    rows, deals = [], []
    for i, (status, inside) in enumerate(plan, 1):
        amount = r.randrange(20, 160, 2) * 1000
        stage = r.choice(list(PROBS))
        cur = r.choice(('USD', 'EUR', 'GBP')) if hard else 'USD'
        guess = r.choice((20, 40, 50, 80, 90))
        day = day_in(r, q) if inside else day_out(r, q)
        deals.append((status, inside, amount, F(probs[stage], 100), fx[cur],
                      F(guess, 100)))
        row = [f'D{i:02d}', status, stage]
        row += [f'{guess}%' if status == 'Open' else '-'] if hard else []
        row += [day] if dated else []
        row += [cur] if hard else []
        rows.append(row + [num(amount)])

    def total(lost=False, dates=True, weight=True, won=True, fixed=True,
              rep=False):
        out = F(0)
        for status, inside, amount, p, x, guess in deals:
            if dates and not inside:
                continue
            value = amount * (x if fixed else 1)
            if status == 'Won':
                out += value if won else 0
            elif status == 'Open' or lost:
                use = guess if rep and status == 'Open' else p
                out += value * (use if weight else 1)
        return out

    traps = {'count_lost_deals': total(lost=True),
             'leave_out_closed_won': total(won=False),
             'use_full_amounts': total(weight=False)}
    if dated:
        traps['ignore_the_dates'] = total(dates=False)
    if hard:
        traps['add_currencies_without_converting'] = total(fixed=False)
        traps['use_the_rep_estimate'] = total(rep=True)
    head = (['Deal', 'Status', 'Last stage'] + (['Rep estimate'] if hard else [])
            + (['Close date'] if dated else [])
            + (['Currency'] if hard else []) + ['Amount'])
    when = ' with a close date in the quarter' if dated else ''
    rule = (f'Weighted forecast for a quarter = the full amount of deals won'
            f'{when}, plus, for each deal still open{when}, its amount times '
            'the win probability of its last stage. Lost deals count as 0, '
            'whatever stage they reached.')
    if hard:
        rule += " The rep's own estimate is not used."
    intro = 'The table lists the deals of a sales team'
    intro += (', some of which close in other quarters' if dated else
              ', all with a close date in the same quarter')
    intro += '.' if hard else '. Amounts are in USD.'
    when = quarter_text(q) if dated else 'the quarter'
    return dict(unit='money', answer=total(), traps=traps,
                parts=[intro] + ([rate_text(fx)] if hard else [])
                + [table(head, rows),
                   table(['Stage', 'Win probability'],
                         [(s, f'{p}%') for s, p in probs.items()]), rule],
                ask=f'What is the weighted forecast for {when}, in USD?')


# ---------------------------------------------------------------- win rate
def win_rate(r, level, k):
    q = r.randint(2, 3)
    hard, medium = level == 'hard', level == 'medium'
    by_value = k % 2 == 1
    nd_is_loss = k % 3 != 1  # only used at medium and hard
    fx = rates(r) if hard else {'USD': F(1)}
    plan = [('Won', 0)] * r.randint(2, 5) + [('Lost', 0)] * r.randint(3, 6)
    plan += [('Open', 0)] * r.randint(2, 3)
    if level != 'easy':
        plan += [('No decision', 0)] * r.randint(1, 3)
    if medium:
        plan += [('Duplicate', 0)] * 2
    if hard:
        plan += [(r.choice(('Won', 'Lost')), 'late'), ('Won', 'late'),
                 ('Won', 'renewal'), ('Won', 'renewal')]
    r.shuffle(plan)
    rows, deals = [], []
    for i, (status, odd) in enumerate(plan, 1):
        amount = r.randrange(10, 120, 2) * 1000
        cur = r.choice(('USD', 'EUR', 'GBP')) if hard else 'USD'
        day = day_out(r, q) if odd == 'late' else day_in(r, q)
        deals.append((status, odd, amount, fx[cur]))
        row = [f'D{i:02d}', status]
        if hard:
            row += ['Renewal' if odd == 'renewal' else 'New business', day,
                    cur]
        rows.append(row + [num(amount)])

    def rate(value=by_value, loss=nd_is_loss, extra=(), odd=(0,), fixed=True):
        lost = {'Lost', *extra} | ({'No decision'} if loss else set())
        won_sum = all_sum = F(0)
        for status, kind, amount, x in deals:
            if kind not in odd:
                continue
            size = amount * (x if fixed else 1) if value else 1
            won_sum += size if status == 'Won' else 0
            all_sum += size if status == 'Won' or status in lost else 0
        return pct(won_sum, all_sum)

    traps = {'count_open_deals': rate(extra=('Open',)),
             ('count_deals_not_value' if by_value else 'use_value_not_count'):
             rate(value=not by_value)}
    if level != 'easy':
        traps['leave_out_no_decision' if nd_is_loss else
              'count_no_decision_as_lost'] = rate(loss=not nd_is_loss)
    if medium:
        traps['count_duplicates_as_lost'] = rate(extra=('Duplicate',))
    if hard:
        traps['ignore_the_dates'] = rate(odd=(0, 'late'))
        traps['count_renewals'] = rate(odd=(0, 'renewal'))
        if by_value:
            traps['add_currencies_without_converting'] = rate(fixed=False)
    unit = 'amount' if by_value else 'number'
    if level == 'easy':
        rule = f'the {unit} of deals won + the {unit} of deals lost'
    elif nd_is_loss:
        rule = (f'the {unit} of deals won + the {unit} of deals lost + the '
                f'{unit} of deals that ended in no decision')
    else:
        rule = f'the {unit} of deals won + the {unit} of deals lost'
    rule = f'Win rate = the {unit} of deals won / ({rule}). Open deals are left out.'
    if level != 'easy' and not nd_is_loss:
        rule += ' Deals that ended in no decision are left out too.'
    if medium:
        rule += ' Duplicates were never real deals and are left out.'
    if hard:
        rule += (' Only new business counts, and only deals with a close date '
                 'in the quarter.')
    if not by_value:
        rule += ' Every deal counts once, whatever its amount.'
    head = (['Deal', 'Outcome'] + (['Type', 'Close date', 'Currency']
                                   if hard else []) + ['Amount'])
    intro = 'The table lists the deals of a sales team.'
    intro += '' if hard else ' Amounts are in USD.'
    ask = f'What is the win rate for {quarter_text(q)}?' if hard else \
        'What is the win rate?'
    return dict(unit='percent', answer=rate(), traps=traps,
                parts=[intro] + ([rate_text(fx)] if hard else [])
                + [table(head, rows), rule], ask=ask)


# ---------------------------------------------------------------- quota
def attainment(r, level, _k):
    q = r.randint(2, 3)
    if level == 'medium':
        n = r.randint(5, 7)
        ramping = set(r.sample(range(n), 2))
        reps = [(i in ramping, r.randrange(200, 520, 20) * 1000)
                for i in range(n)]
        reps = [(ramp, quota, round(quota * r.randrange(*(
            (10, 45) if ramp else (55, 135))) / 100 / 1000) * 1000)
                for ramp, quota in reps]
        full = [(b, a) for ramp, a, b in reps if not ramp]
        traps = {
            'count_ramping_reps': pct(sum(b for _, _, b in reps),
                                      sum(a for _, a, _ in reps)),
            'average_the_rep_percentages': sum(
                pct(b, a) for b, a in full) / len(full),
            'ramping_bookings_without_their_quota': pct(
                sum(b for _, _, b in reps), sum(a for _, a in full))}
        return dict(
            unit='percent', traps=traps,
            answer=pct(sum(b for b, _ in full), sum(a for _, a in full)),
            parts=['The table lists every rep of a sales team for one '
                   'quarter, in USD.',
                   table(['Rep', 'Status', 'Quota', 'Credited bookings'],
                         [(f'R{i:02d}', 'ramping' if ramp else 'fully ramped',
                           num(a), num(b))
                          for i, (ramp, a, b) in enumerate(reps, 1)]),
                   'Team quota attainment = the credited bookings of all fully '
                   'ramped reps added up / the quotas of the same reps added '
                   'up. Ramping reps are left out of both totals. It is not '
                   'the average of the reps\' own percentages.'],
            ask='What is the team quota attainment?')
    hard = level == 'hard'
    fx = rates(r) if hard else {'USD': F(1)}
    plan = [('New', True)] * r.randint(2, 3) + [('Expansion', True)] * 2
    plan += [('Renewal', True)] * 2 + [('New', False), ('Expansion', False)]
    r.shuffle(plan)
    rows, deals = [], []
    for i, (kind, inside) in enumerate(plan, 1):
        amount = r.randrange(20, 120, 2) * 1000
        cur = r.choice(('USD', 'EUR', 'GBP')) if hard else 'USD'
        share = r.choice((100, 50, 60, 75, 80)) if hard else 100
        deals.append((kind, inside, amount, fx[cur], F(share, 100)))
        row = [f'D{i:02d}', kind, day_in(r, q) if inside else day_out(r, q)]
        row += [f'{share}%', cur] if hard else []
        rows.append(row + [num(amount)])

    def credited(renewals=False, dates=True, fixed=True, split=True):
        return sum(a * (x if fixed else 1) * (s if split else 1)
                   for kd, ok, a, x, s in deals
                   if (ok or not dates) and (renewals or kd != 'Renewal'))

    quota = round(int(credited()) * 100 / r.randrange(55, 140) / 10000) * 10000
    if not quota:
        raise Retry
    traps = {'count_renewals': pct(credited(renewals=True), quota),
             'ignore_the_dates': pct(credited(dates=False), quota)}
    rule = ('Quota attainment = credited bookings in the quarter / quota for '
            'the quarter. New and expansion bookings are credited; renewals '
            'are not. A booking belongs to the quarter of its close date.')
    if hard:
        traps['ignore_the_credit_share'] = pct(credited(split=False), quota)
        traps['add_currencies_without_converting'] = pct(
            credited(fixed=False), quota)
        rule += (' Where a deal is shared, only the credit share of this rep '
                 'counts.')
    head = (['Deal', 'Type', 'Close date']
            + (['Credit share', 'Currency'] if hard else []) + ['Amount'])
    intro = (f'A rep has a quota of {num(quota)} USD for {quarter_text(q)}. '
             'The table lists the deals the rep closed')
    intro += '.' if hard else ', in USD.'
    return dict(unit='percent', answer=pct(credited(), quota), traps=traps,
                parts=[intro] + ([rate_text(fx)] if hard else [])
                + [table(head, rows), rule],
                ask=f'What is the quota attainment of this rep for Q{q} '
                    f'{YEAR}?')


# ---------------------------------------------------------------- assembly
FORMAT = {
    'percent': ('Give the answer as a percentage rounded to one decimal, for '
                'example 41.7 for 41.7%.'),
    'ratio': 'Give the answer as a ratio rounded to two decimals, for example '
             '0.94.',
    'money': 'Give the answer in full USD rounded to a whole number, for '
             'example 1234567.',
}


def build(metric, r, level, k):
    if metric in ('nrr', 'grr'):
        return retention(r, level, metric == 'grr')
    return {'arr_bridge': arr_bridge, 'pipeline_coverage': coverage,
            'weighted_forecast': forecast, 'win_rate': win_rate,
            'quota_attainment': attainment}[metric](r, level, k)


def rounded(value, digits):
    """Round half up, refusing values so close to a tie that the direction of
    rounding could be argued about."""
    scaled = F(value) * 10**digits
    if abs(scaled % 1 - F(1, 2)) < F(1, 50):
        raise Retry
    whole = int(scaled + F(1, 2)) if scaled >= 0 else -int(-scaled + F(1, 2))
    sign, whole = '-' if whole < 0 else '', abs(whole)
    if not digits:
        return f'{sign}{whole}'
    return f'{sign}{whole // 10**digits}.{whole % 10**digits:0{digits}d}'


def make_item(metric, level, k, used):
    r = random.Random(f'{SEED}/{metric}/{level}/{k}')
    for _ in range(5000):
        try:
            raw = build(metric, r, level, k)
            unit, right = raw['unit'], raw['answer']
            digits, gap = DIGITS[unit], MIN_GAP[unit]
            if unit == 'money' and F(right).denominator != 1:
                raise Retry
            answer = rounded(right, digits)
            if right <= 0 or answer in used:
                raise Retry
            traps = [{'rule_ignored': name, 'answer': rounded(v, digits)}
                     for name, v in raw['traps'].items()]
            if any(abs(v - right) < gap for v in raw['traps'].values()):
                raise Retry
            if len({t['answer'] for t in traps}) < len(traps):
                raise Retry  # each wrong answer must point to one rule
            question = '\n\n'.join(raw['parts'] + [raw['ask'] + ' '
                                                   + FORMAT[unit]])
            words = question.replace(',', '').replace('|', ' ').split()
            if answer in (w.strip('.%()') for w in words):
                raise Retry  # the answer must not be readable in the question
        except Retry:
            continue
        used.add(answer)
        return dict(id=f'{metric}-{level}-{k + 1:02d}', metric=metric,
                    difficulty=level, question=question, answer=answer,
                    unit=unit, traps=traps)
    raise RuntimeError(f'no usable draw for {metric} {level} {k}')


def main(path='revops_metrics_v1.jsonl'):
    used = set()
    items = [make_item(m, lv, k, used)
             for m in METRICS for lv in LEVELS for k in range(PER_CELL)]
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        for item in items:
            f.write(json.dumps(item, ensure_ascii=False) + '\n')
    print(f'{len(items)} items written to {path}')


if __name__ == '__main__':
    main(*sys.argv[1:])
