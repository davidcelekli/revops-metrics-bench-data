# RevOps Metrics benchmark data

147 questions that ask for one sales or revenue metric, calculated from one or two small tables. Every question states the rule to use, so there is one right number. Each item also stores the wrong numbers that come from ignoring one part of the rule.

All companies, accounts, deals, reps, amounts and exchange rates are simulated by a script. No real business data was used.

**What it measures:** calculation from a stated rule. **What it does not measure:** RevOps judgement, such as choosing a definition, spotting bad data or deciding what to do about a number. In real work several of these metrics have more than one accepted definition; here the question always picks one.

## Files

| File | Content |
| --- | --- |
| `revops_metrics_v1.jsonl` | The 147 items |
| `revops_metrics.zip` | The same file with the licence, in the folder layout that OpenCompass uses |
| `generate.py` | Writes the items. Fixed seed, same bytes on every run |
| `check.py` | Second calculator that recalculates every answer from the question text |
| `HAND_WORKED.md` | 21 items worked line by line |
| `baselines.py` | Scores fixed strategies with the OpenCompass evaluator |
| `build_zip.py` | Builds the zip |

## Fields

| Field | Meaning |
| --- | --- |
| `id` | Metric, difficulty and number, such as `nrr-hard-03` |
| `metric`, `difficulty` | Groups for reporting |
| `question` | Full text with Markdown tables, the rule, the question and the number format |
| `answer` | Right answer as text, rounded half up to the format asked for |
| `unit` | `percent` (one decimal), `ratio` (two decimals) or `money` (whole USD) |
| `traps` | List of `rule_ignored` and the wrong `answer` it gives |

## Items

Each metric has 21 items: 7 easy, 7 medium and 7 hard.

| Metric | Rule stated in the question | Rules that a trap ignores |
| --- | --- | --- |
| `nrr` | Closing ARR of the accounts that had ARR at the start / their opening ARR | Leave out new and returned accounts; keep churned accounts in the base |
| `grr` | The same accounts, each counted at the lower of its opening and closing ARR, so it cannot pass 100% | Do not count growth; cap losses per account |
| `arr_bridge` | Opening ARR + new + expansion - contraction - churn. Hard items ask for one line, with returned customers on a line of their own | Leave out one-off fees; use the right quarter; do not mix lines |
| `pipeline_coverage` | Open deals / (target - deals already won). In 6 items the full target instead | Do not count won or lost deals as pipeline; use the target as defined |
| `weighted_forecast` | Won amount + open amount x win probability of the stage | Lost deals count 0; use the right quarter; do not use the rep's estimate |
| `win_rate` | Won / (won + lost), by number or by amount. Some items count no decision as lost, some leave it out | Leave out open deals; follow the stated basis |
| `quota_attainment` | Credited bookings / quota, for one rep or for all ramped reps | Leave out renewals and ramping reps; apply the credit share |

Easy items have one table and few exceptions. Medium items add dates, a change log or more deal outcomes. Hard items add two or three currencies with fixed rates. The hard win rate items that go by number list currencies that are not needed. Every one of the 548 traps is at least 0.5 percentage points, 0.05 in a ratio or 1,000 USD away from the right answer, which is 10 times the tolerance or more.

The definitions were written for this dataset from existing notes on these public sources. The pages themselves were not read again for it.

- [SaaS Capital on retention](https://www.saas-capital.com/blog/good-retention-rate-for-saas-company/) (NRR, GRR)
- [The SaaS Metrics That Matter](https://sacks.substack.com/p/the-saas-metrics-that-matter) (ARR bridge)
- [Kellblog on to-go coverage](https://www.kellblog.com/using-to-go-coverage-to-better-understand-pipeline-and-improve-forecasting/) (pipeline coverage)
- [Kellblog on triangulation forecasts](https://www.kellblog.com/use-triangulation-forecasts-for-better-conversations-about-the-forecast/) (weighted forecast)
- [Gong on win rates](https://help.gong.io/docs/review-win-loss-analytics) (win rate)
- [Dreamdata on win rates](https://dreamdata.io/library/win-rate-how-to-calculate-and-improve-your-b2b-win-rate) and [Kellblog on win rates](https://www.kellblog.com/how-to-align-marketing-budgets-with-sales-targets-using-win-rates-close-rates-and-milestone-vs-flow-analysis/) (deals that end in no decision)
- [Kellblog on ramped reps](https://www.kellblog.com/the-use-of-ramped-rep-equivalents-rres-in-sales-analytics-and-modeling/) (quota attainment without ramping reps)

## How the answers were checked

1. `generate.py` calculates each answer and each trap with exact fractions from the records it draws.
2. `check.py` reads only the question text. It parses the tables and the rule, works row by row with exact decimal arithmetic and compares all 147 answers and 548 traps. It shares no code with the generator. Result: no disagreement.
3. `HAND_WORKED.md` has one item from each metric and difficulty, worked step by step. Result: 21 of 21 agree.

The check also fails if an answer can be read in its own question, if a trap is too close to the right answer, if a GRR is above 100% or if an item repeats.

Limits: the generator, the checker and the worked items were all written by Claude Code, an AI assistant. They are separate calculations, but a misreading of a definition could be shared by all three. No person has checked the items yet.

## Scoring

A reply must end with `Final answer: <number>`. The number must be within 0.05 for a percentage, 0.005 for a ratio and 0.5 for an amount, which is half of the last digit asked for. The evaluator is `RevOpsMetricsEvaluator` in OpenCompass.

No model has been run on this dataset yet. Strategies that need no model:

| Strategy | Accuracy |
| --- | --- |
| Always the right answer (control) | 100.0 |
| Always a stored wrong answer (all 548, scored one by one) | 0.0 |
| Always the answer of the previous question | 0.0 |
| The last or the largest number in the question | 0.0 |
| Empty reply | 0.0 |
| Random number in a plausible range (200 runs) | 0.1 on average, 1.4 in the best run |

## Rebuild

Python 3.9 or later, standard library only.

```bash
python generate.py   # writes revops_metrics_v1.jsonl
python check.py      # recalculates it
python build_zip.py  # packs it
```

## Licence

Apache-2.0 for the data and the scripts, see `LICENSE`. OpenCompass uses the same licence.
