"""Score fixed strategies that need no model with the OpenCompass evaluator.

Usage, from an OpenCompass checkout that has RevOpsMetricsEvaluator:
    python /path/to/baselines.py /path/to/revops_metrics_v1.jsonl
"""
import json
import random
import re
import sys

from opencompass.datasets.revops_metrics import RevOpsMetricsEvaluator

with open(sys.argv[1], encoding='utf-8') as f:
    ITEMS = [json.loads(line) for line in f]


def numbers(item):
    """Numbers in the question, without those in the answer instruction."""
    text = item['question'].rsplit('Give the answer', 1)[0]
    return [n.replace(',', '') for n in re.findall(r'\d[\d,]*(?:\.\d+)?', text)]


def same_unit_before(i):
    """Answer of the previous item that has the same unit."""
    same = [j for j in ITEMS if j['unit'] == ITEMS[i]['unit']]
    return same[same.index(ITEMS[i]) - 1]['answer']


def guess(r, unit):
    return {'percent': f'{r.uniform(20, 140):.1f}',
            'ratio': f'{r.uniform(0.3, 3):.2f}',
            'money': str(r.randrange(50, 3000) * 1000)}[unit]


def share(answers):
    result = RevOpsMetricsEvaluator().score(
        [f'Final answer: {a}' for a in answers],
        [i['answer'] for i in ITEMS], ITEMS)
    return result['accuracy'], result['trap_rate']


ROWS = {
    'Right answer (control)': [i['answer'] for i in ITEMS],
    'First stored wrong answer': [i['traps'][0]['answer'] for i in ITEMS],
    'Last stored wrong answer': [i['traps'][-1]['answer'] for i in ITEMS],
    'Answer of the previous question': [
        ITEMS[n - 1]['answer'] for n in range(len(ITEMS))],
    'Answer of the previous question with the same unit': [
        same_unit_before(n) for n in range(len(ITEMS))],
    'Last number in the question': [numbers(i)[-1] for i in ITEMS],
    'Largest number in the question': [max(numbers(i), key=float)
                                       for i in ITEMS],
    'Empty': ['' for _ in ITEMS],
}
for name, answers in ROWS.items():
    print('%-52s accuracy %6.2f  trap_rate %6.2f' % (name, *share(answers)))
runs = []
for seed in range(200):
    r = random.Random(seed)
    runs.append(share([guess(r, i['unit']) for i in ITEMS])[0])
print('%-52s accuracy %6.2f  highest run %.2f' % (
    'Random number in a plausible range, 200 runs', sum(runs) / len(runs),
    max(runs)))
every = [a for i in ITEMS for a in i['traps']]
one_by_one = sum(
    RevOpsMetricsEvaluator().score([f'Final answer: {t["answer"]}'],
                                   [i['answer']], [i])['accuracy'] > 0
    for i in ITEMS for t in i['traps'])
print(f'{len(every)} stored wrong answers scored one by one, '
      f'{one_by_one} accepted')
