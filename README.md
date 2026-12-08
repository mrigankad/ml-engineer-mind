<p align="center"><img src="assets/logo.png" width="88" alt="ml-engineer-mind logo"></p>
<h1 align="center">ml-engineer-mind</h1>
<p align="center">How a strong ML engineer thinks: baseline first, no leakage, metrics tied to the cost of errors, reproducible training, drift watched.</p>
<p align="center"><a href="https://github.com/mrigankad/ml-engineer-mind/releases"><img src="https://img.shields.io/github/v/release/mrigankad/ml-engineer-mind?color=111111&label=release" alt="release"></a> <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-111111" alt="MIT"></a> <img src="https://img.shields.io/badge/python-3.8%2B-111111?logo=python&logoColor=white" alt="python"> <img src="https://img.shields.io/badge/Claude%20Code-skill-111111?logo=anthropic&logoColor=white" alt="Claude Code skill"></p>
<p align="center"><img src="assets/hero.png" alt="ml-engineer-mind"></p>
## What it does
Makes the agent think like a strong ML engineer before a model is trained or served: baseline first, splits without leakage, label quality, metrics tied to the cost of errors, reproducible runs, train/serve parity, drift monitoring, staged rollouts, latency and memory budgets, and retraining triggers. Includes a checker that reviews an ML design doc for each of those items and for red-flag phrases, and scores it out of 100. Use when someone says "ML design", "model design review", "how should we train this", "is this model ready to ship", "serving plan for the model", "retraining plan", or asks for a design doc before training or deploying a model.

## How it works
1. **Scope gate.** Write the decision, the error costs, the volume and the label source. Stop and ask when the cost of errors is unknown, because no metric can be chosen without it.
2. **Set the baseline.** Measure a rule, a median, the last value or the current process on the same test window. Record its metric and its cost.
3. **Audit data and labels.** Check sources, label agreement on a sample, class balance and missing values. Name the dataset version.
4. **Split and check leakage.** Pick the split from how the model will be used. Walk the leakage list in `references/splits-and-leakage.md`.
5. **Train and log.** Fix seeds, pin the data and config, record each run. Compare against the baseline on the held-out window only.
6. **Plan serving and monitoring.** Latency and memory budgets, a parity test, drift metrics, rollout stages and retraining triggers.
7. **Check and fix.** Run `python -I scripts/check_ml_design.py design.md`. Fix every FAIL. For each WARN, write one sentence on why it stays. Run again until there are no FAILs and the score is at least 90.
8. **Return the design, the check output and the status line.**

## Install
```sh
git clone https://github.com/mrigankad/ml-engineer-mind ~/.claude/skills/ml-engineer-mind
```
Restart Claude Code, then ask for it by name or run `/ml-engineer-mind`.

## Check the output
Every run ends with a checker pass. You can also run it yourself, no dependencies:
```sh
python scripts/check_ml_design.py scripts/examples/design.bad.md
```

## The rules (14)
| # | Rule |
|---|---|
| 1 | Price each error before choosing a metric |
| 2 | Beat a baseline before training a model |
| 3 | Audit the labels before the model |
| 4 | Split by how the model will be used |
| 5 | Stop leakage at the feature level |
| 6 | Tune on validation, read the test set once |
| 7 | Make every run reproducible |
| 8 | Remove train/serve skew by sharing the feature code |
| 9 | Budget latency and memory for serving |
| 10 | Watch inputs, predictions and outcomes |
| 11 | Roll out in stages with a stop rule written first |
| 12 | Retrain on named triggers, not on feelings |
| 13 | Report uncertainty and slices with every metric |
| 14 | Write the model card with its limits |

Full rules with examples are in [SKILL.md](SKILL.md).

## Repo layout
| Path | What |
|---|---|
| `SKILL.md` | the skill Claude loads |
| `references/design-doc-checklist.md` | design doc checklist |
| `references/serving-and-monitoring.md` | serving and monitoring |
| `references/splits-and-leakage.md` | splits and leakage |
| `scripts/check_ml_design.py` | output checker |

## Part of a set
One of a family of Claude Code skills that ship with a checker and a designed README. See also [humanize](https://github.com/mrigankad/humanize).

## Contributing
See [CONTRIBUTING.md](CONTRIBUTING.md).

## License
[MIT](LICENSE)
