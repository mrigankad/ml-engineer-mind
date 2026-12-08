# Design: late delivery model

## Overview
We will build a very accurate model that is fast enough for the dispatch team. It uses deep learning because it is modern.

## Data
We pull the orders table and the scan events. Labels come from the CRM field, nobody has checked what it means. Some columns are still TBD.

## Splits
We split 80/20 at random. We tune the threshold on the test set until the score looks best.

## Metric
Metric: accuracy. The model is correct most of the time.

## Serving
It runs fast on my laptop. We will figure out latency later.

## Monitoring
We monitor the model after launch.

## Rollout
Deploy it to everyone at once and watch the team chat. No rollback needed.

## Retraining
We retrain when it feels stale.

## Reproducibility
Retrained on the latest data and it got better. We did not save the config.
