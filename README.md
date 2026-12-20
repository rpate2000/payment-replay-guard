# Payment Replay Guard

[Open interactive demo](https://rydham-ops-dec21.vercel.app/payment-replay-guard) · [Design notes](DESIGN.md)

![Rendered dashboard preview](preview.png)

**Decision.** Compare the operational impact of holding candidate payment events as the review window changes. A 30-minute window catches 95,053 more labeled replays than the 10-minute baseline, but creates 378,557 additional holds on legitimate repeats in this simulation. That is about 4.0 additional legitimate holds per additional replay caught. This is a policy comparison, not a production recommendation.

| Window | Labeled replays held | Legitimate payments held | Labeled replays passed |
|---|---:|---:|---:|
| 10 minutes | 73,477 | 188,918 | 191,376 |
| 30 minutes | 168,530 | 567,475 | 96,323 |

## Reproduce

Run `python audit.py` with Python 3 and NumPy 2.3.5. The runner generates facts using PCG64, seed 20261221, and uses SQLite from Python's standard library. It writes `decisions.json` and `explain.txt` alongside the sources. No network access, input files, secrets or persistent database required.

## Grain and method

Six million unique payment-candidate events, identified by generation position (IDs presented in the exhibit preserve that position). A candidate is a submitted payment paired conceptually with a recent comparable instruction by upstream processing; it is not a payment message or account. Each row gets a simulated rail, a hidden replay truth label, a minute delay since the comparison instruction, and an integer similarity score 0–100. Draws are conditional on rail for replay prevalence and on truth for delay and score; distributions are invented, intentionally overlapping, and not fitted to live data. IDs are unique by construction even when the four modeled traits coincide. The pipeline compresses the four categorical features losslessly for the stated aggregate decisions, summing their counts in SQLite. SQL evaluates thresholds per window; an independent raw-stream NumPy mask calculation checks all 24 cohort/window outputs, including cross-rail and replay conservation. The attached EXPLAIN reflects the actual audit query. No decision is made about real transactions.

## Browser data

`decisions.json`: schema version, seed, event_count, baseline_window, score_floor, windows, cohorts. The `results` array has rows with cohort, window, events, replays, true_holds, false_holds, missed_replays. The `samples` object has four illustrated raw examples per rail, selected to show baseline and widened-window effects and deliberately not representative; each has id, channel, minutes, score and duplicate (the truth label). Exhibit aggregates use the full population, not these example counts.

## Limits

The model omits payment value, transaction graph, staffing, investigation outcomes and dynamic thresholds. Synthetic score and prevalence assumptions strongly drive results; do not transfer this threshold or its rates to a live workflow. No native payments network or desktop tooling is required or implied.

