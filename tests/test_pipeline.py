import pandas as pd

from src.pipeline import main
from src.processing.sentiment import SentimentAnalyzer
from src.processing.transform import build_sentiment_table


def test_sample_pipeline_end_to_end(tmp_path):
    tables = main(["--sample", "--output", str(tmp_path)])
    for name in ["github_sentiment", "issue_intelligence", "repository_health", "daily_sentiment", "topic_trends", "alerts", "release_impact"]:
        assert (tmp_path / f"{name}.csv").exists() and (tmp_path / f"{name}.parquet").exists()
    intel = tables["issue_intelligence"]
    assert set(intel["priority_level"]) <= {"LOW", "MEDIUM", "HIGH"}
    assert (tables["repository_health"]["health_score"].between(0, 100)).all()


def test_data_quality_is_handled():
    issues = [
        {"repository": "o/r", "issue_id": 1, "issue_number": 1, "title": "Login broken", "body": "awful",
         "created_at": "2026-10-01T00:00:00Z", "author": "a"},
        {"repository": "o/r", "issue_id": 1, "issue_number": 1, "title": "dup", "body": "", "created_at": "2026-10-01T00:00:00Z"},
        {"repository": "o/r", "issue_id": None, "issue_number": 2, "title": "x", "created_at": "2026-10-01T00:00:00Z"},
        {"repository": "o/r", "issue_id": 3, "issue_number": 3, "title": "x", "created_at": "not-a-date"},
        {"repository": "o/r", "issue_id": 4, "issue_number": 4, "title": "", "body": "", "created_at": "2026-10-01T00:00:00Z"},
    ]
    comments = [
        {"repository": "o/r", "comment_id": 10, "issue_number": 1, "comment_body": "bad", "comment_author": "b", "created_at": "2026-10-02T00:00:00Z"},
        {"repository": "o/r", "comment_id": 10, "issue_number": 1, "comment_body": "bad", "comment_author": "b", "created_at": "2026-10-02T00:00:00Z"},
        {"repository": "o/r", "comment_id": 11, "issue_number": 1, "comment_body": "hi", "comment_author": "x[bot]", "created_at": "2026-10-02T00:00:00Z"},
        {"repository": "o/r", "comment_id": 12, "issue_number": 99, "comment_body": "hi", "comment_author": "c", "created_at": "2026-10-02T00:00:00Z"},
    ]
    df, stats = build_sentiment_table(issues, comments, SentimentAnalyzer())
    assert len(df) == 2  # 1 issue + 1 comment survive
    assert stats == {"duplicate_issues": 1, "missing_issue_id": 1, "invalid_timestamp": 1, "empty_text": 1,
                     "duplicate_comments": 1, "bot_comments": 1, "orphan_comments": 1}
