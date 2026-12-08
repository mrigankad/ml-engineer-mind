# Splits and leakage

A split decides what the offline number means. If the split does not match how the model will be used, the metric is a guess dressed as a result.

## Choose the split by the use
| How the model is used | Split | Why |
|---|---|---|
| Scores tomorrow from today's data | Time-based: train on past, test on a later window | The future must stay in test |
| Scores a new user or device never seen | Group split: each entity in one split only | Repeat rows inflate the metric |
| Scores a fixed population at one moment, rows independent | Random stratified split | Acceptable only when rows are independent |
| Ranking or recommendation with sessions | Split by session or by time, never by row | Sessions leak across rows |
| Rare events | Stratified or time split, plus a count check | Keeps enough positives in test |

Write the choice and the reason in the doc. A random split needs a sentence that says why rows are independent.

## Time-based split recipe
1. Pick the scoring moment: the time the prediction is made.
2. Pick the label delay: how long after the event the label is known. Orders dispatched after `scoring_time - label_delay` have no label yet.
3. Cut train, validation and test on the timeline with a gap at each boundary equal to the label delay or to the longest feature window.
4. Example: label delay 5 days, longest feature window 30 days. Train ends 2026-06-30. A 31-day gap (July 2026) is left empty. Validation starts 2026-08-01. Test is September.

Gaps matter. A 30-day rolling feature built on June 30 uses data from June, so validation rows near the boundary can see training labels.

## Group split recipe
1. Choose the group: user, device, store, patient, site.
2. Assign each group to one split with a hash of the group id.
3. Check that no group id appears in two splits.
4. Report the number of groups per split, not only the rows.

## Leakage walk-through
Ask each feature these questions:
- Is it computed from data that could be written after the prediction time? Use a point-in-time join.
- Is it a proxy for the target? Example: a field set when a complaint is opened, used to predict complaints.
- Was it fit on all rows? Scalers, encoders, imputers and target statistics must fit on train only.
- Does it use an identifier that encodes the answer? Example: a tracking number that embeds the delivery date.
- Does the same entity appear in train and test with a near-duplicate row? Check duplicates on the key columns.

A quick test: train with the candidate feature, then check whether the feature alone predicts the label far better than any business signal. That is a leak until shown otherwise.

## Worked example: late orders
- Prediction time: 06:00 on the dispatch day.
- Label: delivered more than 24 hours after the promised date, known 5 days after dispatch.
- Longest feature window: 30 days.
- Train: dispatches 2025-10-01 to 2026-06-30. Gap: July 2026, not used.
- Validation: August 2026. Test: September 2026, read once.
- Note: the sample design doc uses a shorter split (train to June, validate July, test August) with a 5-day label delay only. This worked example adds the 30-day feature gap.
- Leakage found: `delivery_exception_flag` was set after the first failed scan. Dropped. Recall fell from 0.91 to 0.73 on validation, which is the honest number.

Report the drop. A metric that falls after removing a leak is a result, not a failure.

## Checks to write in the doc
- Split method and reason.
- Split sizes and the date or key boundaries.
- Gap between splits, in days.
- List of dropped features with the reason.
- Number of groups per split when a group split is used.
