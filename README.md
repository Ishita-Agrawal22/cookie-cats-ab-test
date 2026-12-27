# Cookie Cats gate experiment: should the gate move from level 30 to 40?

**[Open the live dashboard](https://ishita-agrawal22.github.io/cookie-cats-ab-test/output/dashboard.html)**

A personal project that analyses a public A/B test of 90,189 mobile game players and ends in a decision.

Cookie Cats is a puzzle game by Tactile Entertainment. At certain levels a gate makes players wait or pay before they continue. The test put new players at random into two groups: the first gate at level 30 (control) or at level 40 (treatment).

## Decision

**Do not move the gate to level 40.** No metric improved. The well-known 0.82-point drop in day-7 retention should not be used as a forecast, though, because the test has a quality problem that most of that drop depends on.

![Day-7 retention effect by group](output/images/day7_effect.png)

## Findings

| # | Finding | Evidence |
|---|---|---|
| 1 | Day-7 retention was lower with the gate at 40 | 18.20% vs 19.02%, a gap of −0.82 points (95% interval −1.33 to −0.31, p = 0.002, or 0.005 after Holm correction for three metrics) |
| 2 | Day-1 retention and rounds played show no clear difference | Day 1: −0.59 points, p = 0.074. Mean rounds: 51.30 vs 51.34 |
| 3 | The groups are not a clean 50/50 split | 45,489 vs 44,700 players, p = 0.009. The surplus is entirely among players with under 30 rounds (p = 0.0005). Above that, the split is even (p = 0.81) |
| 4 | About 61% of the day-7 gap arises before a gate could matter | Players with under 30 rounds had not got past level 30, yet they also returned less often and were more numerous in the gate-40 group |
| 5 | Among players who could have met a gate, the effect is not conclusive | −0.87 points, 95% interval −1.94 to +0.19, p = 0.108 |
| 6 | The direction holds in the worst case | If the 789 players missing from the gate-30 group are added back, the gap is between −0.49 and −2.22 points whatever they would have done |

## Recommendations

1. Keep the gate at level 30.
2. Find out why the gate-30 group is short of players, starting with assignment and logging for players who left early.
3. If gate 40 is still of interest, rerun the test and assign players when they reach level 30. Confirming a gap like the one in finding 5 takes about 50,500 players per group at that point.
4. Record purchases, because a gate also affects revenue and this data does not include any.

## Dashboard

[`output/dashboard.html`](output/dashboard.html) is one file that also works offline. [Open it live](https://ishita-agrawal22.github.io/cookie-cats-ab-test/output/dashboard.html). It has six sections: decision, trust checks, retention with a live shuffle test, who saw a gate, rounds played, and a planner for a rerun.

![Players by rounds near the gates](output/images/rounds_near_gate.png)

## How it works

| File | What it does |
|---|---|
| `abtest.py` | Statistics: sample ratio check, two-proportion test, sample size, Holm correction, worst-case bounds and the gap split |
| `test_abtest.py` | Tests of those functions against worked examples |
| `analysis.py` | Downloads and checks the data, runs the analysis, writes the results, charts and dashboard |
| `dashboard_template.html` | The dashboard page before the data is added |

```bash
pip install -r requirements.txt
pytest
python analysis.py
```

## Methods

- **Primary metric:** day-7 retention. I chose it for this analysis; the original test plan is not public.
- **Retention:** two-sided two-proportion z-test, with a 95% interval for the difference.
- **Rounds played:** Mann-Whitney test and a bootstrap interval for the mean. One account with 49,854 rounds in 14 days is left out here and kept for retention.
- **Before and after the gate:** split at 30 rounds. Every level takes at least one round, so players below that had not got past level 30. Cutoffs from 28 to 32 rounds give the same conclusion.
- **Gap split:** differences in return rate and in group mix, weighted by the average of the two groups so that the parts add up exactly.

## Limits

- The uneven split is a warning and not proof of a fault. It fails a 0.01 threshold and passes a 0.001 one.
- The 61% share is an estimate with its own uncertainty.
- Rounds played stands in for level reached, which the data does not record.
- There are no dates, purchases or player attributes, so trends, revenue and segments cannot be studied.

## Data

Public Cookie Cats dataset, downloaded by `analysis.py` from [a GitHub copy](https://github.com/ryanschaub/Mobile-Games-A-B-Testing-with-Cookie-Cats) and verified by checksum. The raw file is not included in this repository.
