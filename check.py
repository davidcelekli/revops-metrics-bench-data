"""Recalculate every answer and every trap from the question text alone.

Usage: python check.py [revops_metrics_v1.jsonl]

This file shares no code with generate.py and does not read its internal
values. It reads the Markdown tables and the rule sentences back out of each
question, works row by row, and uses exact decimal arithmetic with one
division at the end. Only `id`, `question` and `unit` are used to calculate;
`answer` and `traps` are only compared. It also compares the answers worked
out in HAND_WORKED.md. Standard library only.
"""
import json
import re
import sys
from collections import Counter
from decimal import ROUND_HALF_UP, Decimal, getcontext
from pathlib import Path

getcontext().prec = 60
D = Decimal
PLACES = {'percent': D('0.1'), 'ratio': D('0.01'), 'money': D('1')}
TOLERANCE = {'percent': D('0.05'), 'ratio': D('0.005'), 'money': D('0.5')}
QUARTER_MONTHS = {'1': '01 02 03', '2': '04 05 06', '3': '07 08 09',
                  '4': '10 11 12'}


def read_tables(text):
    tables, current = [], None
    for line in text.splitlines():
        if not line.startswith('|'):
            current = None
            continue
        cells = [c.strip() for c in line.strip('|').split('|')]
        if current is None:
            current = (cells, [])
            tables.append(current)
        elif not set(''.join(cells)) <= {'-'}:
            current[1].append(dict(zip(current[0], cells)))
    return [rows for _, rows in tables]


def amount(text):
    return D(text.replace(',', ''))


class Question:

    def __init__(self, text):
        self.text = text
        self.tables = read_tables(text)
        self.fx = {'USD': D(1)}
        for cur, rate in re.findall(r'1 (EUR|GBP) = ([\d.]+) USD', text):
            self.fx[cur] = D(rate)
        found = re.search(r'\bQ(\d) 2025', text)
        self.months = QUARTER_MONTHS[found.group(1)].split() if found else None

    def usd(self, row, column, off):
        rate = D(1)
        if 'Currency' in row and 'add_currencies_without_converting' not in off:
            rate = self.fx[row['Currency']]
        return amount(row[column]) * rate

    def in_quarter(self, row, off):
        day = row.get('Close date') or row.get('Effective date')
        if day is None or 'ignore_the_dates' in off:
            return True
        return day[:4] == '2025' and day[5:7] in self.months


# Each function returns the metric. `off` names the rules to break: empty for
# the right answer, one name for the matching trap.
def retention(q, off):
    gross = 'Gross revenue retention' in q.text
    book = {}  # account -> [opening, closing, extra facts]
    if len(q.tables) == 2:
        for row in q.tables[0]:
            start = amount(row['ARR on 1 January 2025'])
            book[row['Account']] = [start, start, '', D(0), D(0)]
        for row in q.tables[1]:
            entry = book.setdefault(row['Account'],
                                    [D(0), D(0), 'new', D(0), D(0)])
            up = row['Change'] in ('New', 'Expansion')
            value = amount(row['Amount'])
            entry[1] += value if up else -value
            if row['Change'] == 'Expansion':
                entry[3] += value
            elif not up:
                entry[4] += value
    else:
        for row in q.tables[0]:
            book[row['Account']] = [
                q.usd(row, 'ARR on 1 January 2025', off),
                q.usd(row, 'ARR on 31 December 2025', off),
                row.get('Note', ''), D(0), D(0)]
    top = bottom = D(0)
    for start, end, note, gained, lost in book.values():
        if start == 0:
            if 'count_accounts_with_no_opening_arr' in off or (
                    'count_returned_customer' in off
                    and 'customer until' in note):
                top += end
            if 'count_expansion_of_new_customers' in off:
                top += gained
            continue
        if end == 0 and 'drop_churned_accounts' in off:
            continue
        bottom += start
        if 'treat_gap_as_churn' in off and 'cancelled' in note:
            continue
        if 'subtract_every_loss_uncapped' in off:
            top += start - lost
        elif (gross and 'count_expansion' not in off) or (
                'leave_out_expansion' in off):
            top += start if end > start else end
        else:
            top += end
    return 100 * top / bottom


def arr_bridge(q, off):
    rows = q.tables[0]
    if 'ARR on 1 January 2025' in rows[0]:
        asked = re.search(r'What was the (\w+) ARR for 2025', q.text).group(1)
        lines = Counter()
        for row in rows:
            start = q.usd(row, 'ARR on 1 January 2025', off)
            end = q.usd(row, 'ARR on 31 December 2025', off)
            before = row['Was a customer at any time before 2025'] == 'yes'
            if start == end:
                continue
            if start == 0:
                line = 'reactivation' if before else 'new'
            elif end == 0:
                line = 'churned'
            else:
                line = 'expansion' if end > start else 'contraction'
            lines[line] += abs(end - start)
        out = lines[asked]
        if 'count_returned_customer' in off:
            out += lines['reactivation']
        if 'count_new_customers' in off:
            out += lines['reactivation'] + lines['new']
        if 'count_churn' in off:
            out += lines['churned']
        if 'count_contraction' in off:
            out += lines['contraction']
        if 'net_expansion_against_contraction' in off:
            out = abs(lines['expansion'] - lines['contraction'])
        return out
    opening = re.search(r'start of the quarter was ([\d,]+) USD', q.text)
    out = amount(opening.group(1)) if opening else D(0)
    for row in rows:
        if not q.in_quarter(row, off):
            continue
        kind, value = row['Type'], amount(row['Amount'])
        if kind in ('New', 'Expansion') or (kind == 'One-off fee'
                                            and 'count_one_off_fees' in off):
            out += value
        elif kind == 'Contraction' and 'leave_out_contraction' not in off:
            out -= value
        elif kind == 'Churn' and 'leave_out_churn' not in off:
            out -= value
    return out


def pipeline_coverage(q, off):
    target = amount(re.search(r'is ([\d,]+) USD', q.text).group(1))
    reduce = 'not reduced' not in q.text
    if 'use_the_full_target' in off or 'use_the_target_still_to_go' in off:
        reduce = not reduce
    pipeline = D(0)
    for row in q.tables[0]:
        if not q.in_quarter(row, off):
            continue
        value, status = q.usd(row, 'Amount', off), row['Status']
        if status == 'Closed won':
            if reduce:
                target -= value
            if 'count_closed_won_as_pipeline' in off:
                pipeline += value
        elif status == 'Closed lost':
            if 'count_lost_deals' in off:
                pipeline += value
        elif row.get('Stage') != '1' or 'count_early_stages' in off:
            pipeline += value
    return pipeline / target


def weighted_forecast(q, off):
    chance = {row['Stage']: D(row['Win probability'].rstrip('%'))
              for row in q.tables[1]}
    hundredths = D(0)
    for row in q.tables[0]:
        if not q.in_quarter(row, off):
            continue
        if row['Status'] == 'Won':
            weight = D(0) if 'leave_out_closed_won' in off else D(100)
        elif row['Status'] == 'Lost' and 'count_lost_deals' not in off:
            weight = D(0)
        elif 'use_full_amounts' in off:
            weight = D(100)
        elif 'use_the_rep_estimate' in off:
            weight = D(row['Rep estimate'].rstrip('%'))
        else:
            weight = chance[row['Last stage']]
        hundredths += q.usd(row, 'Amount', off) * weight
    return hundredths / 100


def win_rate(q, off):
    by_amount = 'the amount of deals won /' in q.text
    if 'count_deals_not_value' in off or 'use_value_not_count' in off:
        by_amount = not by_amount
    losing = {'Lost'}
    if 'the number of deals that ended in no decision)' in q.text or (
            'the amount of deals that ended in no decision)' in q.text):
        losing.add('No decision')
    if 'leave_out_no_decision' in off or 'count_no_decision_as_lost' in off:
        losing ^= {'No decision'}
    if 'count_open_deals' in off:
        losing.add('Open')
    if 'count_duplicates_as_lost' in off:
        losing.add('Duplicate')
    won = lost = D(0)
    for row in q.tables[0]:
        if row.get('Type') == 'Renewal' and 'count_renewals' not in off:
            continue
        if not q.in_quarter(row, off):
            continue
        size = q.usd(row, 'Amount', off) if by_amount else D(1)
        if row['Outcome'] == 'Won':
            won += size
        elif row['Outcome'] in losing:
            lost += size
    return 100 * won / (won + lost)


def quota_attainment(q, off):
    rows = q.tables[0]
    if 'Rep' in rows[0]:
        booked = quota = shares = reps = D(0)
        for row in rows:
            a, b = amount(row['Quota']), amount(row['Credited bookings'])
            if row['Status'] == 'ramping':
                if 'count_ramping_reps' in off:
                    quota += a
                    booked += b
                if 'ramping_bookings_without_their_quota' in off:
                    booked += b
                continue
            quota += a
            booked += b
            shares += b / a
            reps += 1
        if 'average_the_rep_percentages' in off:
            return 100 * shares / reps
        return 100 * booked / quota
    quota = amount(re.search(r'quota of ([\d,]+) USD', q.text).group(1))
    booked = D(0)
    for row in rows:
        if row['Type'] == 'Renewal' and 'count_renewals' not in off:
            continue
        if q.in_quarter(row, off):
            share = D(100)
            if 'Credit share' in row and 'ignore_the_credit_share' not in off:
                share = D(row['Credit share'].rstrip('%'))
            booked += q.usd(row, 'Amount', off) * share
    return booked / quota


METRICS = dict(nrr=retention, grr=retention, arr_bridge=arr_bridge,
               pipeline_coverage=pipeline_coverage,
               weighted_forecast=weighted_forecast, win_rate=win_rate,
               quota_attainment=quota_attainment)


def check(item):
    """Return a list of problems with one item."""
    problems = []
    metric, unit = item['id'].split('-')[0], item['unit']
    question = Question(item['question'])
    places, tolerance = PLACES[unit], TOLERANCE[unit]

    def solve(*off):
        value = METRICS[metric](question, set(off))
        return value, value.quantize(places, ROUND_HALF_UP)

    exact, shown = solve()
    if str(shown) != item['answer']:
        problems.append(f'answer: file {item["answer"]}, checker {shown}')
    if metric == 'grr' and not 0 <= exact <= 100:
        problems.append(f'GRR out of range: {exact}')
    if not item['traps']:
        problems.append('no trap')
    for trap in item['traps']:
        _, wrong = solve(trap['rule_ignored'])
        if str(wrong) != trap['answer']:
            problems.append(f'trap {trap["rule_ignored"]}: file '
                            f'{trap["answer"]}, checker {wrong}')
        if abs(D(trap['answer']) - D(item['answer'])) < 9 * tolerance:
            problems.append(f'trap {trap["rule_ignored"]} is too close')
    for found in re.findall(r'\d[\d,]*(?:\.\d+)?', item['question']):
        if abs(D(found.replace(',', '')) - D(item['answer'])) <= tolerance:
            problems.append(f'the answer can be read in the question: {found}')
    return problems


def main(path='revops_metrics_v1.jsonl'):
    with open(path, encoding='utf-8') as f:
        items = [json.loads(line) for line in f]
    bad = 0
    for item in items:
        for problem in check(item):
            bad += 1
            print(f'{item["id"]}: {problem}')
    for name, values in (('ids', [i['id'] for i in items]),
                         ('questions', [i['question'] for i in items]),
                         ('answers', [i['answer'] for i in items])):
        if len(set(values)) != len(values):
            bad += 1
            print(f'repeated {name}')
    worked = re.findall(r'^\| (\w+-\w+-\d\d) \|.*\| ([\d.]+) \|$',
                        Path(__file__).with_name('HAND_WORKED.md').read_text(
                            encoding='utf-8'), re.MULTILINE)
    answers = {i['id']: i['answer'] for i in items}
    for item_id, answer in worked:
        if answers.get(item_id) != answer:
            bad += 1
            print(f'{item_id}: worked {answer}, file {answers.get(item_id)}')
    traps = sum(len(i['traps']) for i in items)
    print(f'{len(items)} answers and {traps} trap answers recalculated, '
          f'{len(worked)} worked answers compared, {bad} problems')
    return 1 if bad or not items or not worked else 0


if __name__ == '__main__':
    sys.exit(main(*sys.argv[1:]))
