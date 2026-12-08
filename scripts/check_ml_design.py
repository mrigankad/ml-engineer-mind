#!/usr/bin/env python3
"""Review an ML design doc (markdown) against the ml-engineer-mind checklist.

Usage:
    python check_ml_design.py design.md

Checks that the doc names: the decision and the cost of each error, a baseline,
label source and agreement, train/validation/test splits, a time-based split
when the data is time-ordered, leakage control, a primary metric with a
threshold, slices, reproducibility (seed, data version, config, run id),
train/serve parity, a p95 latency and memory budget, drift monitoring with a
threshold, shadow and canary rollout, retraining triggers, a model card, and
numbered decisions. It also reads red-flag phrases such as "retrain when it
feels stale" or tuning on the test set.

Each check prints OK, WARN or FAIL. Score: OK counts 1, WARN counts 0.5,
FAIL counts 0, over all checks. Each red flag then takes points off
(FAIL 5, WARN 2), never below 0. Exit code is always 0.
"""
import argparse
import re

DIGIT = re.compile(r"\d")

# (label, patterns, need). OK when at least `need` patterns hit,
# WARN when at least one hits, FAIL when none hit.
KEYWORD_CHECKS = [
    ("decision: named with the cost of errors",
     [r"\bdecisions?\b", r"false positives?|false negatives?|missed (case|fraud|event)",
      r"cost of|costs? (per|an?|the)|\bUSD\b|\bEUR\b|minutes? of"], 2),
    ("baseline: rule or current process",
     [r"baseline", r"heuristic|rule[- ]based|last value|median|current (process|rule|system)"], 2),
    ("labels: source, agreement and timing",
     [r"\blabels?\b", r"kappa|agreement|annotat", r"available|known (after|by)|label delay|arrives? after"], 2),
    ("splits: train, validation and test",
     [r"\btrain(ing)?\b", r"validation|\bval\b", r"test (set|window)|holdout|hold-out"], 3),
    ("leakage: point-in-time features and proxies",
     [r"leak", r"point-in-time|as[- ]of|prediction time|known at"], 1),
    ("tuning: validation only, test read once",
     [r"validation", r"read once|touched once|only once|test (set|window)[^\n]{0,60}once"], 1),
    ("metric: named and tied to a threshold",
     [r"precision|recall|\bf1\b|\bmae\b|\brmse\b|\bauc\b|ndcg|mape", r"threshold"], 2),
    ("metric: slices reported", [r"slice|segment|subgroup|cohort"], 1),
    ("reproducibility: seed, data version, config and run",
     [r"seed", r"data (version|hash|snapshot)|sha256|content hash", r"config", r"run id|commit|experiment"], 3),
    ("parity: shared feature definition and skew test",
     [r"feature store|feature definition|shared (code|transform)", r"skew|parity"], 2),
    ("serving: latency p95 and memory budget",
     [r"p95|p99", r"memory|\bRAM\b|\bGB\b|\bMB\b", r"QPS|throughput|batch"], 3),
    ("monitoring: drift metric, threshold, label delay",
     [r"drift", r"\bPSI\b|population stability|\bKS\b|Kolmogorov|Wasserstein|divergence",
      r"label delay|delayed label|ground truth", r"alert"], 3),
    ("rollout: shadow, canary and rollback",
     [r"shadow", r"canary", r"rollback|roll back|revert|stop rule"], 2),
    ("retraining: triggers, cadence and owner",
     [r"retrain", r"trigger", r"cadence|schedule|weekly|monthly|every \d+", r"owner"], 3),
    ("model card: intended use and limits",
     [r"intended use", r"out of scope|not for|limits?\b"], 1),
    ("decisions: numbered with open questions",
     [r"(?m)^\s*(-\s*)?D\d+\b", r"open question", r"owner"], 2),
]

# (label, anchor regex, value regex). The anchor line must also carry the value.
NUMBER_CHECKS = [
    ("baseline: metric value", r"baseline", r"\d"),
    ("metric: primary value", r"precision|recall|\bf1\b|\bmae\b|\brmse\b|\bauc\b|ndcg|mape", r"\d"),
    ("serving: p95 latency in ms", r"p95|p99", r"\d\s*(ms|milliseconds?)\b"),
    ("serving: memory in MB or GB", r"memory|\bRAM\b", r"\d\s*(MB|GB|MiB|GiB)\b"),
    ("serving: throughput in QPS", r"\bQPS\b|\bRPS\b|throughput", r"\d"),
    ("monitoring: drift threshold", r"\bPSI\b|drift|\bKS\b|divergence", r"\d"),
    ("rollout: canary steps in percent", r"canary", r"\d\s*(%|percent)"),
    ("splits: sizes or cutoff dates", r"split|validation|test window|holdout", r"\d"),
]

TIME_ORDERED = r"timestamp|event time|daily|hourly|forecast|time series|temporal|sequence|sensor"
TIME_SPLIT = (r"time-based|temporal split|out-of-time|cutoff|train (up to|until|on data before)"
              r"|before 20\d\d|up to 20\d\d")

# Each entry: severity, message, regex, penalty, mode.
# mode "always" flags any line; "no-number" flags only lines without a digit.
RED_FLAGS = [
    (r"retrain (when|if) (it )?(feels|seems) (stale|off)|retrain (ad hoc|manually|by hand)",
     "retraining with no trigger", 5, "always"),
    (r"deploy (it )?to (all|everyone|every user)|big[- ]bang (release|deploy)|skip (the )?(shadow|canary)|no rollback",
     "rollout with no stages or rollback", 5, "always"),
    (r"tun(e|ing)[^\n]{0,30}test (set|data)|best test score|threshold that (gave|maximi[sz]ed) the test",
     "test set used for tuning", 5, "always"),
    (r"(split|shuffle)[^\n]{0,30}\brandom|\brandom(ly)? (split|shuffle)",
     "random split with no check for time or groups", 5, "always"),
    (r"(primary|only|main) metric[^\n]{0,10}accuracy|metric:?\s*accuracy\s*$",
     "accuracy as the only metric", 2, "always"),
    (r"\baccurate\b|\bgood enough\b|\bfast enough\b", "quality adjective with no number", 2, "no-number"),
    (r"monitor(ing)? (later|after launch)|drift (checks?|monitoring) (later|after launch)",
     "monitoring deferred", 2, "always"),
    (r"tune later|figure (it )?out later|we will decide later", "work deferred to later", 2, "always"),
    (r"\b(TBD|TODO)\b|\?\?\?", "unresolved TBD or TODO", 2, "always"),
]


def has(text, pattern):
    return re.search(pattern, text, re.I | re.M) is not None


def lines_with(text, pattern):
    return [ln for ln in text.splitlines() if re.search(pattern, ln, re.I)]


def keyword_result(text, label, patterns, need):
    hits = [p for p in patterns if has(text, p)]
    if len(hits) >= need:
        return "OK", f"{label}: {len(hits)} of {len(patterns)} signals found"
    if hits:
        return "WARN", f"{label}: {len(hits)} of {need} needed signals found"
    return "FAIL", f"{label}: no signal found"


def number_result(text, label, anchor, value):
    anchored = lines_with(text, anchor)
    if not anchored:
        return "FAIL", f"{label}: not written down"
    if any(re.search(value, ln, re.I) for ln in anchored):
        return "OK", f"{label}: number given"
    return "WARN", f"{label}: named but no number on the line"


def time_split_result(text):
    if not has(text, TIME_ORDERED):
        return "OK", "splits: no time-ordered data named, time split not required"
    if has(text, TIME_SPLIT):
        return "OK", "splits: time-based split named for time-ordered data"
    return "FAIL", "splits: time-ordered data but no time-based split"


def run(text):
    res = [keyword_result(text, label, pats, need) for label, pats, need in KEYWORD_CHECKS]
    res += [number_result(text, label, anchor, value) for label, anchor, value in NUMBER_CHECKS]
    res.append(time_split_result(text))
    return res


def red_flags(text):
    found = []
    for pattern, message, penalty, mode in RED_FLAGS:
        for ln in lines_with(text, pattern):
            if mode == "no-number" and DIGIT.search(ln):
                continue
            found.append((message, penalty, ln.strip()[:90]))
            break
    return found


def score(res, flags):
    total = len(res)
    ok = sum(1 for s, _ in res if s == "OK")
    warn = sum(1 for s, _ in res if s == "WARN")
    base = 100 * (ok + 0.5 * warn) / total
    penalty = sum(p for _, p, _ in flags)
    return max(0, round(base - penalty))


def main():
    ap = argparse.ArgumentParser(description="Review an ML design doc against the ml-engineer-mind checklist.")
    ap.add_argument("design", help="path to the ML design markdown file")
    args = ap.parse_args()
    try:
        with open(args.design, encoding="utf-8") as fh:
            text = fh.read()
    except OSError as exc:
        print(f"FAIL cannot read {args.design}: {exc}")
        print("Score: 0/100")
        return 0

    res = run(text)
    flags = red_flags(text)
    print(f"ML design check: {args.design}")
    print()
    for status, msg in res:
        print(f"[{status:<4}] {msg}")
    for msg, penalty, ln in flags:
        status = "FAIL" if penalty >= 5 else "WARN"
        print(f"[{status:<4}] red flag: {msg} (-{penalty}): \"{ln}\"")
    ok = sum(1 for s, _ in res if s == "OK")
    warn = sum(1 for s, _ in res if s == "WARN")
    fail = sum(1 for s, _ in res if s == "FAIL")
    print()
    print(f"OK {ok}  WARN {warn}  FAIL {fail}  of {len(res)} checks, {len(flags)} red flags")
    print(f"Score: {score(res, flags)}/100")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
