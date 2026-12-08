# Design: late delivery risk model

## Decision and scope
The dispatch desk decides each morning which orders to expedite. The model scores each order at 06:00 with the risk that it ships late. Prediction unit: one order. Volume: about 40,000 orders per day, 2,000 scored as high risk. Label source: the shipment log, which records the delivered time.

## Baseline
The current rule flags any order whose carrier has been late more than 12 percent of the last 30 days. Baseline on the Q3 test window: precision 0.31, recall 0.44, cost per week about 9,200 USD in missed expedites plus 3,400 USD in unneeded expedites.

## Decision and cost of errors
D1: a false negative (missed late order) costs about 140 USD in refund and goodwill. A false positive costs about 18 USD in expedite fee. Threshold is set where recall is at least 0.70 at the lowest precision that keeps unneeded expedites under 2,500 USD a week.

## Data and labels
Sources: order table, carrier scan events, weather feed. Dataset version: orders_v7, content hash sha256 4c1e09.... Order timestamps come from the shipment log. Labels: late means delivered more than 24 hours after the promised date. Agreement check: 200 orders relabelled by two analysts, kappa 0.81. Label available 5 days after dispatch, so training uses orders at least 5 days old.

## Splits and leakage
Time-based split: train on orders dispatched from 2025-10-01 to 2026-06-30, validate July 2026, test August 2026. Each carrier appears in one split only for the carrier-level features. Sizes: train 412,000 rows, validation 31,000, test 33,500.
Leakage: every feature joins on event_time at or before the prediction time, a point-in-time join. Features such as `delivery_exception_flag` are dropped because they are set after the failure. Scalers are fit on the training window only.

## Metrics and costs
Primary metric: recall at the chosen threshold, with precision as the guard. Threshold chosen on validation only. Test result read once on 2026-10-02: recall 0.73 (95 percent CI 0.70 to 0.76), precision 0.36, n = 6,120 late orders. Slices reported: worst slice is cross-border orders, recall 0.61. Slices by carrier and region are in the appendix.

## Training
Seeds: Python 17, NumPy 17, framework 17. Config file `configs/late_risk_v3.yaml`. Run id `2026-11-04-a`, commit 4b1d2e0. Experiment tracking through the run registry. Training on 1 GPU for 25 minutes.

## Features and parity
Feature definitions live in the feature store. The serving path reads the same definitions. Parity test: replay 1,000 logged requests through training and serving, max absolute difference per feature 1e-6, run in CI on every change.

## Serving budget
p95 latency budget 60 ms: feature fetch 25 ms, model 30 ms, overhead 5 ms. Memory: model 180 MB RAM per replica. Throughput: 300 QPS per replica on 4 vCPU, measured on 2026-11-02 with production-sized inputs. Batch size 32 for the nightly rescore.

## Monitoring
Input drift: population stability index per feature. Alert when PSI is above 0.2 on any top-10 feature for 3 days, owner is the dispatch analytics team. Prediction drift: mean score moves more than 0.05 in a week. Outcome performance: recall and precision recomputed weekly, with a 5-day label delay stated on the dashboard. Alerts route to the on-call data engineer.

## Rollout
Shadow mode for 7 days: the model scores but does not act. Agreement with the current rule must be above 90 percent on flagged orders before the next stage. Canary at 5 percent of dispatch regions, then 25 percent, then 100 percent. Stop rule: roll back when the expedite fee spend exceeds 1.2 times the baseline week for two days. Rollback is a config switch to the rule, tested on 2026-11-20.

## Retraining
Retrain when the PSI alert fires twice in one week, or on the first Monday of each month. Trigger owner: ML platform lead. Fallback: the last model that passed parity and the 0.70 recall floor. Model card: intended use is the morning expedite list. Out of scope: pricing decisions and carrier scoring. Known limit: cross-border recall 0.61.

## Decisions and open questions
- D1: threshold targets recall 0.70 with the weekly fee cap. Reason: missed late orders cost about 8 times a false alarm.
- D2: time-based split with 5-day label delay. Reason: the future must not leak into training.
- Open question: are weather features available for the Nordic region? Owner: data platform. Due 2026-12-15.
