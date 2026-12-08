# Serving and monitoring

A model that scores well offline still has to meet a latency budget, a memory budget, and a live data stream that changes. This file holds the numbers and the procedures.

## Latency budget table
Split the p95 budget before writing code. The parts must add up to less than the budget with a margin.

| Part | Example budget | How it is measured |
|---|---|---|
| Network to service | 5 ms | Load balancer logs, same region |
| Feature fetch | 25 ms | Span on the feature store call, p95 |
| Model inference | 30 ms | Span around the model call, p95, batch 1 |
| Post-processing and response | 5 ms | Span, p95 |
| Total budget | 60 ms p95 | Sum of spans, measured end to end |

Measure on the serving hardware with production-sized inputs. A laptop number is a development number. Record the instance type, vCPU count, batch size, concurrency and the date next to each figure.

## Memory and throughput
- Model size on disk and in RAM. Quantised and full precision are different rows.
- Peak RAM per replica under the load test, with the largest input.
- Sustainable QPS per replica at the p95 budget, not at the highest QPS the replica survives.
- Replicas needed = peak QPS / sustainable QPS per replica, plus one for failover.

## Parity test procedure
1. Log 1,000 requests from the serving path with their raw inputs and the features they used.
2. Recompute the features through the training path from the same raw inputs and the same timestamps.
3. Compare each feature. Record the maximum absolute difference and the count of mismatched categories.
4. Fail the build when any numeric difference exceeds 1e-6 or any category mismatch is above 0.1 percent.
5. Run it in CI on every change to a feature definition, and on each model release.

Common skew causes: different null handling, timezone of timestamps, a default value that differs between the two paths, and a category list that changed in one path only.

## Drift formulas
- Population stability index (PSI) for a feature: split the training distribution into 10 bins by quantile. For each bin, compute the share in training (p) and in the live window (q). PSI = sum of (q - p) * ln(q / p). Rough reading: below 0.1 stable, 0.1 to 0.2 watch, above 0.2 act.
- Kolmogorov-Smirnov statistic for continuous features: the largest gap between the two empirical CDFs. Use a large sample, because small samples always look different.
- Prediction drift: track the mean and the 90th percentile of the score per day. Alert on a shift larger than an agreed value.
- Label-based performance: recompute recall and precision on the labelled window, and print the label delay next to the number.

Drift is a signal, not a verdict. Check the upstream change first: a schema change or a broken join produces drift that a retrain will not fix.

## Rollout stages with stop rules
| Stage | Traffic | Length | Stop rule (write before starting) |
|---|---|---|---|
| Shadow | 0 percent acting, 100 percent scored | 7 days | Agreement with current system below 90 percent on flagged rows |
| Canary 1 | 1 percent | 2 days | Error rate above 1.2 times baseline, or p95 above budget |
| Canary 2 | 5 percent | 5 days | Business metric below the floor in the design doc |
| Partial | 25 percent | 7 days | Same rules, plus any slice below its floor |
| Full | 100 percent | Ongoing | Rollback switch stays in place for 30 days |

Rollback is a switch, not a redeploy. Test the switch in staging, and record the date it was last tested.

## Retraining triggers
- Scheduled: a fixed cadence (weekly or monthly) that runs even when nothing alerts.
- Drift-based: PSI above the threshold on any top feature for a number of days.
- Performance-based: labelled recall or precision below the floor for a full label window.
- Data-based: new labelled rows above a set count.

Each retrain runs the same checks as the first training: baseline comparison, parity test, leakage review of new features, and a shadow stage before it acts.

## Alert design
- Name the alert, the metric, the threshold and the window. Example: "late-risk PSI above 0.2 on any top-10 feature for 3 days".
- Route it to one owner with a runbook link.
- Set a suppression rule so a single noisy day does not page anyone.
- Review alerts monthly. An alert that fired and was ignored three times is a bad threshold.
