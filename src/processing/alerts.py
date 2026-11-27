"""Rule-based alerts: sentiment spikes, topic surges, high-priority backlog."""
from __future__ import annotations

import logging
from dataclasses import dataclass

import pandas as pd

log = logging.getLogger(__name__)

COLUMNS = {"alert_date": "string", "repository": "string", "alert_type": "string", "severity": "string",
           "message": "string", "metric_value": "float64"}


@dataclass
class AlertConfig:
    window_days: int = 7
    min_records: int = 10          # per window, to avoid alerting on tiny samples
    negative_spike_pct: float = 30.0   # relative increase in negative share
    high_negativity: float = 0.50      # absolute negative share
    topic_surge_min: int = 5
    topic_surge_factor: float = 2.0
    high_priority_backlog: int = 5


def _empty():
    return pd.DataFrame({c: pd.Series(dtype=t) for c, t in COLUMNS.items()})


def _top_topic(intel_repo, start, end):
    d = pd.to_datetime(intel_repo["created_at"], utc=True)
    sub = intel_repo[(d > start) & (d <= end) & (intel_repo["topic"] != "Other")]
    return sub["topic"].mode().iloc[0] if not sub.empty else None


def detect_alerts(sentiment_df, intel_df, now=None, cfg=None):
    cfg = cfg or AlertConfig()
    if sentiment_df.empty:
        return _empty()
    s = sentiment_df.copy()
    s["ts"] = pd.to_datetime(s["created_at"], utc=True)
    i = intel_df.copy()
    i["ts"] = pd.to_datetime(i["created_at"], utc=True)
    now = now or s["ts"].max()        # relative to the newest data, so old datasets still work
    w = pd.Timedelta(days=cfg.window_days)
    rows = []

    def add(repo, typ, sev, msg, val):
        rows.append({"alert_date": now.date().isoformat(), "repository": repo, "alert_type": typ,
                     "severity": sev, "message": msg, "metric_value": round(float(val), 3)})

    for repo, g in s.groupby("repository"):
        cur = g[(g["ts"] > now - w) & (g["ts"] <= now)]
        prev = g[(g["ts"] > now - 2 * w) & (g["ts"] <= now - w)]
        ir = i[i["repository"] == repo]
        if len(cur) >= cfg.min_records:
            neg_cur = (cur["sentiment_label"] == "NEGATIVE").mean()
            topic = _top_topic(ir, now - w, now)
            tail = f" Primary topic: {topic}." if topic else ""
            if len(prev) >= cfg.min_records:
                neg_prev = (prev["sentiment_label"] == "NEGATIVE").mean()
                if neg_prev > 0:
                    change = (neg_cur - neg_prev) / neg_prev * 100
                    if change >= cfg.negative_spike_pct:
                        add(repo, "NEGATIVE_SPIKE", "HIGH" if change >= 50 else "MEDIUM",
                            f"Negative feedback up {change:.0f}% vs the previous {cfg.window_days} days "
                            f"({neg_prev:.0%} -> {neg_cur:.0%}).{tail}", change)
            if neg_cur >= cfg.high_negativity:
                add(repo, "HIGH_NEGATIVITY", "MEDIUM",
                    f"{neg_cur:.0%} of feedback in the last {cfg.window_days} days is negative.{tail}", neg_cur * 100)
        for topic, tg in ir[ir["topic"] != "Other"].groupby("topic"):
            c = ((tg["ts"] > now - w) & (tg["ts"] <= now)).sum()
            p = ((tg["ts"] > now - 2 * w) & (tg["ts"] <= now - w)).sum()
            if c >= cfg.topic_surge_min and c >= cfg.topic_surge_factor * max(p, 1):
                add(repo, "TOPIC_SURGE", "MEDIUM",
                    f"{topic} issues rose from {p} to {c} in the last {cfg.window_days} days.", c)
        backlog = ((ir["priority_level"] == "HIGH") & (ir["state"] == "open")).sum()
        if backlog >= cfg.high_priority_backlog:
            add(repo, "HIGH_PRIORITY_BACKLOG", "HIGH", f"{backlog} open HIGH-priority issues.", backlog)

    return pd.DataFrame(rows).astype(COLUMNS) if rows else _empty()


def send_webhook(url, alerts_df, timeout=10):
    """POST a Slack/Discord-style {"text": ...} message. Never raises."""
    if not url or alerts_df.empty:
        return False
    import requests

    text = "DevPulse alerts:\n" + "\n".join(
        f"[{r.severity}] {r.repository}: {r.message}" for r in alerts_df.itertuples())
    try:
        requests.post(url, json={"text": text, "content": text}, timeout=timeout).raise_for_status()
        return True
    except Exception as exc:  # noqa: BLE001
        log.warning("Alert webhook failed: %s", exc)
        return False
