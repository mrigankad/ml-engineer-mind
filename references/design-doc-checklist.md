# ML design doc checklist

The checker looks for each item below. An item passes when its section names a concrete value, not only a heading. Use this list as the template for the design doc, in this order.

## 1. Decision and cost of errors
- The decision the score feeds, in one sentence, and who acts on it.
- Prediction unit (one order, one device-hour, one user-day) and daily volume.
- Cost of a false positive and of a false negative, in USD, minutes or harm.
- Where the label comes from and when it becomes known.

Good: "Dispatch expedites the top 2,000 orders a day. Missed late order costs 140 USD. False alarm costs 18 USD. Label known 5 days after dispatch."
Bad: "Predict late orders to improve operations."

## 2. Baseline
- The simplest alternative: a rule, a median, the last value, or the current process.
- Its metric on the same test window, and its cost per week.
- The margin the model must clear, written before training.

Good: "Last week's rate, MAE 4.2. Model must reach MAE 3.5 on the Q3 window."
Bad: "We will compare against other approaches."

## 3. Data and labels
- Sources, dataset version or content hash, and the date range.
- Label definition in one sentence, including the time window.
- Agreement on a labelled sample (kappa or percent agreement), with sample size.
- Class balance: positives per 1,000 rows.
- Missing-value rate for the top features.

## 4. Splits and leakage
- Split method: time-based, grouped, or random, with the reason.
- Sizes of train, validation and test, in rows or entities.
- Cutoff dates for time splits, and a gap if labels lag.
- Leakage controls: point-in-time joins, dropped post-event features, scalers fit on train.

## 5. Metrics and costs
- Primary metric and the guard metric, with the threshold and how it was chosen.
- Validation used for choices. Test read once, with the date.
- Confidence interval (bootstrap or analytic) and sample size.
- Slices: the worst two or three slices, with their values.

## 6. Training
- Seeds for every library in use.
- Config file path, code commit, data hash, run id.
- Compute: hardware, duration, cost per run.

## 7. Features and parity
- Where feature definitions live (feature store or shared library).
- Parity test: how many logged requests replayed, and the tolerance.
- Unknown-value and new-category behaviour at serving time.

## 8. Serving budget
- p95 or p99 latency in ms, split across the parts of the path.
- Memory per replica in MB or GB.
- Throughput in QPS per replica, measured on the serving hardware, with the date.
- Batch size and timeout for batch scoring, if any.

## 9. Monitoring
- Input drift metric per feature (PSI, KS, or divergence) with a threshold.
- Prediction drift metric with a threshold.
- Outcome metric and the label delay that applies.
- Alert names, owners and the first action.

## 10. Rollout
- Shadow period and the agreement rule before acting.
- Canary steps in percent, with the length of each step.
- Stop rule with a number, and the rollback path tested before launch.

## 11. Retraining
- Triggers: drift alert, outcome below a threshold, label volume, schedule.
- Cadence in days or weeks, and the owner.
- Fallback model if the retrain fails its checks.

## 12. Model card
- Intended use and out-of-scope use.
- Training window and known weak slices with their numbers.
- Date of the last review.

## 13. Decisions and open questions
- Decisions numbered D1, D2 with the reason for each.
- Open questions with an owner and a due date.
