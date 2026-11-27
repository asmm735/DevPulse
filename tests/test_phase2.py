import pandas as pd

from src.ingestion.release_collector import collect_releases
from src.processing.alerts import detect_alerts, send_webhook
from src.processing.analytics import release_impact
from src.processing.transform import build_issue_intelligence


def _records(repo, start, days, label, n_per_day):
    rows = []
    for d in range(days):
        for k in range(n_per_day):
            ts = pd.Timestamp(start, tz="UTC") + pd.Timedelta(days=d, hours=k)
            rows.append({"repository": repo, "created_at": ts.isoformat(), "sentiment_label": label,
                         "vader_compound": -0.6 if label == "NEGATIVE" else 0.5})
    return rows


def _intel(repo, topic, n, start, level="LOW"):
    return [{"repository": repo, "issue_id": i, "topic": topic, "state": "open", "priority_level": level,
             "created_at": (pd.Timestamp(start, tz="UTC") + pd.Timedelta(hours=i)).isoformat()} for i in range(n)]


def test_negative_spike_alert():
    rows = _records("o/r", "2026-10-01", 7, "POSITIVE", 3) + _records("o/r", "2026-10-08", 7, "NEGATIVE", 3)
    # previous week: 30% negative, current week: 100% negative
    rows[:3] = [dict(rows[0], sentiment_label="NEGATIVE")] * 3
    sent = pd.DataFrame(rows)
    intel = pd.DataFrame(_intel("o/r", "Authentication", 6, "2026-10-09"))
    out = detect_alerts(sent, intel)
    assert "NEGATIVE_SPIKE" in set(out["alert_type"])
    assert "Authentication" in out.loc[out["alert_type"] == "NEGATIVE_SPIKE", "message"].iloc[0]


def test_no_alert_on_tiny_sample_and_empty_schema():
    sent = pd.DataFrame(_records("o/r", "2026-10-01", 2, "NEGATIVE", 1))
    out = detect_alerts(sent, pd.DataFrame(_intel("o/r", "API", 1, "2026-10-01")))
    assert out.empty and list(out.columns) == ["alert_date", "repository", "alert_type", "severity", "message", "metric_value"]


def test_backlog_and_topic_surge():
    sent = pd.DataFrame(_records("o/r", "2026-10-01", 14, "POSITIVE", 2))
    intel = pd.DataFrame(_intel("o/r", "Performance", 6, "2026-10-10", level="HIGH"))
    types = set(detect_alerts(sent, intel)["alert_type"])
    assert {"HIGH_PRIORITY_BACKLOG", "TOPIC_SURGE"} <= types


def test_webhook_failure_is_swallowed(monkeypatch):
    import requests

    def boom(*a, **k):
        raise requests.ConnectionError("down")

    monkeypatch.setattr(requests, "post", boom)
    alerts = pd.DataFrame([{"severity": "HIGH", "repository": "o/r", "message": "m"}])
    assert send_webhook("http://x", alerts) is False
    assert send_webhook(None, alerts) is False


def test_release_impact_detects_drop_and_skips_incomplete():
    sent = pd.DataFrame(_records("o/r", "2026-09-01", 7, "POSITIVE", 2) + _records("o/r", "2026-09-08", 8, "NEGATIVE", 2))
    rels = [{"repository": "o/r", "tag_name": "v1", "published_at": "2026-09-08T00:00:00Z"},
            {"repository": "o/r", "tag_name": "v2", "published_at": "2026-09-14T00:00:00Z"}]  # after-window not covered
    out = release_impact(sent, rels)
    assert list(out["tag_name"]) == ["v1"] and out.iloc[0]["verdict"] == "Sentiment dropped"
    assert out.iloc[0]["negative_change_pts"] == 100.0


def test_collect_releases_skips_drafts():
    class C:
        def paginate(self, path, params=None):
            yield {"id": 1, "tag_name": "v1", "published_at": "2026-01-01T00:00:00Z"}
            yield {"id": 2, "tag_name": "v2", "published_at": None, "draft": True}

    assert [r["tag_name"] for r in collect_releases(C(), "o", "r")] == ["v1"]


def test_attention_tier_is_per_repository():
    from src.processing.sentiment import SentimentAnalyzer
    from src.processing.transform import build_sentiment_table

    issues = [{"repository": r, "issue_id": n + (100 if r == "b/b" else 0), "issue_number": n, "title": f"Login broken {n}",
               "body": "terrible", "state": "open", "author": "x", "created_at": "2026-10-01T00:00:00Z",
               "labels": [], "comments_count": n, "reaction_count": 0} for r in ("a/a", "b/b") for n in range(1, 21)]
    sent, _ = build_sentiment_table(issues, [], SentimentAnalyzer())
    intel = build_issue_intelligence(issues, sent)
    for _, g in intel.groupby("repository"):
        assert (g["attention_tier"] == "Top 5% in repo").sum() >= 1


def test_release_impact_ignores_releases_before_comment_coverage():
    rows = _records("o/r", "2026-09-01", 7, "POSITIVE", 2) + _records("o/r", "2026-09-08", 8, "NEGATIVE", 2)
    for r in rows:
        r["source"] = "comment" if r["created_at"] >= "2026-09-05" else "issue"  # old data = issues only
    rels = [{"repository": "o/r", "tag_name": "old", "published_at": "2026-09-08T00:00:00Z"}]
    # 'old' needs data from 2026-09-01, but comment coverage starts 2026-09-05 -> not scored
    assert release_impact(pd.DataFrame(rows), rels).empty
