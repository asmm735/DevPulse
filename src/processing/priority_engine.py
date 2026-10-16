"""Priority = 40% sentiment + 20% engagement + 20% issue type + 10% age + 10% discussion."""
from __future__ import annotations

import math

WEIGHTS = {"sentiment": 0.40, "engagement": 0.20, "issue_type": 0.20, "age": 0.10, "discussion": 0.10}
LOW_MAX, MEDIUM_MAX = 0.35, 0.65

SECURITY_LABELS = {"security", "vulnerability", "cve"}
BUG_LABELS = {"bug", "regression", "crash", "defect", "error", "critical", "p0", "p1"}
MINOR_LABELS = {"enhancement", "documentation", "docs", "question", "feature", "good first issue"}


def _clip(x):
    return max(0.0, min(1.0, x))


def issue_type_score(labels, topic):
    lower = {l.lower() for l in labels}
    if lower & SECURITY_LABELS or topic == "Security":
        return 1.0
    if lower & BUG_LABELS:
        return 0.8
    if lower & MINOR_LABELS:
        return 0.1
    return 0.3


def priority_level(score):
    if score <= LOW_MAX:
        return "LOW"
    if score <= MEDIUM_MAX:
        return "MEDIUM"
    return "HIGH"


def compute_priority(avg_sentiment, comment_count, reaction_count, labels, topic,
                     age_days, state, distinct_commenters):
    comps = {
        "sentiment": _clip(-avg_sentiment),  # only negativity raises priority
        "engagement": _clip(math.log1p(comment_count + 2 * reaction_count) / math.log1p(60)),
        "issue_type": issue_type_score(labels, topic),
        "age": _clip(age_days / 30) if state == "open" else 0.0,  # old *open* issues keep growing
        "discussion": _clip(distinct_commenters / 10),
    }
    score = sum(WEIGHTS[k] * v for k, v in comps.items())
    score = round(score, 4)
    return score, priority_level(score), comps
