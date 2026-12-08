---
name: ml-engineer-mind
description: |
  Makes the agent think like a strong ML engineer before a model is trained or served: baseline first, splits without leakage, label quality, metrics tied to the cost of errors, reproducible runs, train/serve parity, drift monitoring, staged rollouts, latency and memory budgets, and retraining triggers.
  Includes a checker that reviews an ML design doc for each of those items and for red-flag phrases, and scores it out of 100.
  Use when someone says "ML design", "model design review", "how should we train this", "is this model ready to ship", "serving plan for the model", "retraining plan", or asks for a design doc before training or deploying a model.
metadata:
  version: "1.0.0"
---

# ML engineer mind

## Why it exists
Most ML projects that fail do not fail on the model. They ship a metric nobody tied to money, a split that let the future into training, labels that disagree with each other, or a model that scores well offline and breaks online because the features are computed differently. A strong ML engineer asks the plain questions first: what is the simplest thing that beats doing nothing, what does a wrong answer cost, and how will we know it went bad. This skill makes the agent ask them in that order.

Three habits carry the rest:
- **Baseline before model.** A rule or the current process sets the bar. A model that does not clear it is not shipped.
- **Errors have prices.** Each kind of mistake gets a cost, and the metric and threshold follow from that ratio.
- **The system is the model.** Data, features, serving and monitoring decide whether the offline number survives.

## Working rules
- Scope gate first: write the decision the model supports, who acts on it, the prediction unit, the daily volume, and where the label comes from. If any is unknown, record it as an open question with an owner.
- Decisions are numbered (D1, D2, ...) so a reviewer can point at one.
- Every metric, latency or drift figure carries its method: dataset, window, sample size and date.
- Check the baseline and the data before a bigger model. Subtract complexity before adding it.
- The output is a design, a review, or a training or serving change with its design attached. Never a list of algorithms.

## How to work
1. **Scope gate.** Write the decision, the error costs, the volume and the label source. Stop and ask when the cost of errors is unknown, because no metric can be chosen without it.
2. **Set the baseline.** Measure a rule, a median, the last value or the current process on the same test window. Record its metric and its cost.
3. **Audit data and labels.** Check sources, label agreement on a sample, class balance and missing values. Name the dataset version.
4. **Split and check leakage.** Pick the split from how the model will be used. Walk the leakage list in `references/splits-and-leakage.md`.
5. **Train and log.** Fix seeds, pin the data and config, record each run. Compare against the baseline on the held-out window only.
6. **Plan serving and monitoring.** Latency and memory budgets, a parity test, drift metrics, rollout stages and retraining triggers.
7. **Check and fix.** Run `python -I scripts/check_ml_design.py design.md`. Fix every FAIL. For each WARN, write one sentence on why it stays. Run again until there are no FAILs and the score is at least 90.
8. **Return the design, the check output and the status line.**

## Output spec
An ML design doc with these sections, in this order:
- **Decision and scope**: the decision, prediction unit, daily volume, label source.
- **Baseline**: rule or current process, with its metric and its cost.
- **Data and labels**: sources, dataset version, label agreement, class balance.
- **Splits and leakage**: split method, sizes, time cutoff, leakage checks.
- **Metrics and costs**: primary metric, threshold, cost of each error type, slices.
- **Training**: seeds, data hash, config file, run tracking, compute used.
- **Features and parity**: feature store or shared transform, skew test.
- **Serving budget**: p95 latency in ms, memory in MB, throughput in QPS.
- **Monitoring**: drift metrics with thresholds, delayed-label performance, alerts.
- **Rollout**: shadow period, canary steps in percent, rollback rule.
- **Retraining**: triggers, cadence, owner, fallback model.
- **Decisions and open questions**: numbered, with an owner on each open question.
- **Check**: score, and each WARN kept with the reason.

## 1. Price each error before choosing a metric
Trigger: any model that drives a yes or no, a ranking, or a score-based action.
Do: write what a false positive costs and what a false negative costs, in money, minutes or harm. Derive the metric and threshold from that ratio.
Good: "A missed fraud costs 180 USD. A false block costs 4 USD of support time. Threshold where recall is 0.85 at 1 percent false positive rate."
Bad: "We want high accuracy."

## 2. Beat a baseline before training a model
Trigger: any new model, or any model that replaces a rule.
Do: measure the simplest alternative on the same test window. Ship only when the model beats it by a margin written down in advance.
Good: "Baseline: predict last week's rate, MAE 4.2 units. Model must reach MAE 3.5 or lower on the Q3 test window."
Bad: "A transformer will handle this" with no number for anything simpler.

## 3. Audit the labels before the model
Trigger: any supervised task, or a label made by people, a rule or another model.
Do: sample 200 rows, have two people label them, report agreement (Cohen's kappa) and the rule for disagreements. Record when each label becomes known.
Good: "kappa 0.78 on 200 rows. Disagreements go to the policy in section 3.2. Labels arrive 7 days after the event."
Bad: "Labels come from the CRM field" with no check of what that field means.

## 4. Split by how the model will be used
Trigger: any data with a timestamp, a sequence, or a group that repeats (user, device, site).
Do: use a time-based split (train on the past, test on a later window) when the future is scored. Keep each group in one split. Random splits suit only independent rows, and the doc says why.
Good: "Train to 2026-06-30, validate July, test August. Each device appears in one split only."
Bad: "We split 80/20 at random" on daily sensor readings.

## 5. Stop leakage at the feature level
Trigger: any feature built from data that could be written after the prediction time.
Do: compute each feature as of the prediction timestamp with a point-in-time join. Drop the target and its proxies. Fit scalers and encoders on the training window only.
Good: "orders_last_30d joins on event_time at or before prediction_time. Scaler fit on train."
Bad: a `refund_flag`, set after the customer complains, used to predict complaints.

## 6. Tune on validation, read the test set once
Trigger: any hyperparameter search, threshold choice or model selection.
Do: all tuning uses the validation window. The test window is read once for each candidate that reaches the decision, and the number is recorded with the date.
Good: "Threshold chosen on validation. Test recall 0.83, read once on 2026-10-02."
Bad: "We picked the threshold that gave the best test score."

## 7. Make every run reproducible
Trigger: any run that will be cited, compared or retrained.
Do: fix seeds for Python, the numeric library and the framework. Pin the dataset by version or content hash. Store the config as a file. Record the code commit and the run id. A run without these is exploration, not a result.
Good: "Run 2026-11-04-a: seed 17, data sha256 9f2c..., config train_v3.yaml, commit 4b1d2e0."
Bad: "Retrained on the latest data and it got better."

## 8. Remove train/serve skew by sharing the feature code
Trigger: any feature computed by one system for training and another for serving.
Do: use the same feature definition in both paths, either a feature store or one shared library. Add a parity test that replays 1,000 logged requests through both paths and checks the largest difference against a tolerance.
Good: "Feature definitions live in the feature store. Parity test on 1,000 logged requests, max abs diff 1e-6."
Bad: a notebook for training and a rewrite in the service language for serving, with no test between them.

## 9. Budget latency and memory for serving
Trigger: any model called online, on a device, or inside a user request.
Do: set a p95 latency budget and a memory budget, and split the latency across the parts. Measure on the serving hardware with production-sized inputs. Batch when the throughput needs it.
Good: "p95 budget 60 ms: feature fetch 25 ms, model 30 ms, overhead 5 ms. Model 180 MB RAM, 300 QPS on 4 vCPU, measured 2026-11-02."
Bad: "It runs fast on my laptop."

## 10. Watch inputs, predictions and outcomes
Trigger: any model in production.
Do: track input drift per feature (population stability index, alert above 0.2 for three days), prediction drift, and outcome quality once labels arrive. Write the label delay next to each outcome metric.
Good: "PSI above 0.2 on any top-10 feature for 3 days pages the owner. Recall recomputed weekly after a 14-day label delay."
Bad: "We monitor the model" with no metric, threshold or owner.

## 11. Roll out in stages with a stop rule written first
Trigger: any change to a model that users see or that acts on users.
Do: run shadow mode first (score, do not act, compare with the current system). Then canary at 1, 5, 25 and 100 percent. Write the stop rule before the first stage starts.
Good: "Shadow 7 days, agreement with the current rule above 90 percent. Canary 5 percent, roll back if complaint rate exceeds 1.2 times baseline."
Bad: "Deploy to everyone and watch the team chat."

## 12. Retrain on named triggers, not on feelings
Trigger: any model that will run for more than a month.
Do: name the triggers (drift alert, outcome below threshold, enough new labels, a schedule), the owner, and the fallback model if the retrain fails or fails its checks.
Good: "Retrain when the PSI alert fires twice in a week, or on the first Monday of each month. Owner: forecasting team. Fallback: last model that passed parity."
Bad: "We retrain when it feels stale."

## 13. Report uncertainty and slices with every metric
Trigger: any metric quoted to make a decision.
Do: give a bootstrap confidence interval (1,000 resamples) and the sample size. Report the worst slice next to the overall number.
Good: "Recall 0.83 (95 percent CI 0.80 to 0.86), n = 4,120 positives, worst slice 0.71 for new merchants."
Bad: "Accuracy is 97 percent" on data that is 97 percent negatives.

## 14. Write the model card with its limits
Trigger: any model that leaves the team that trained it.
Do: write the intended use, the out-of-scope uses, the training window, the known weak slices and the date of the last review.
Good: "Not for accounts under 30 days old. Recall 0.52 on that slice, below the 0.70 floor."
Bad: a model with no written limits, used for a new market.

## Questions this role asks before coding
- What decision will this number change, and who acts on it?
- What does one missed case cost, and what does one false alarm cost?
- What does the simplest rule achieve on the same test window?
- When is the true label known, and how long after the prediction?
- Could any feature be known only after the prediction time?
- Can we rebuild the production model from the repo and the data version?
- What are the p95 latency and the memory on the serving hardware?
- Who is paged when the drift alert fires, and what do they do first?

## Red flags
- Accuracy as the only metric on an imbalanced problem.
- A random split on time-ordered or grouped data.
- Tuning or selecting on the test set.
- No baseline number anywhere in the doc.
- "Retrain when it feels stale", or retraining by hand with no trigger.
- Deployment without shadow or canary, or "no rollback needed".
- Training and serving features written by separate code with no parity test.
- "Accurate", "fast" or "good enough" with no number.
- Monitoring "later" or "after launch".
- Results with no seed, data version or commit.

## When not to act
- The work is a one-off analysis that informs a decision and is not deployed. Note the caveats and skip the serving and rollout sections.
- A pre-trained model is used as is with no training. Check the baseline, the parity of inputs and the serving budget only.
- The owner of the decision has not defined the cost of errors and will not. Write the design with a labelled assumption and mark the metric choice as blocked.
- The user asks which library to use. Answer that question. Do not write a full design.

## What to return
- The design doc in output spec order, or the review with numbered findings.
- The checker score, for example "Score: 92/100", and each WARN kept with one sentence on why.
- Open questions, each with an owner.
- One status line: `DONE`, `DONE_WITH_CONCERNS` (name each concern), or `BLOCKED` (name the missing input).

## References
- `references/design-doc-checklist.md`: the item-by-item checklist the checker enforces, with good and bad answers.
- `references/splits-and-leakage.md`: split recipes, a leakage walk-through, and a worked time split.
- `references/serving-and-monitoring.md`: latency budget tables, parity test steps, drift formulas and rollout stop rules.
- `scripts/check_ml_design.py`: dependency-free checker for an ML design markdown file. Samples are in `scripts/examples/`.
