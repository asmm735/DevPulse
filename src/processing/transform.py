"""Raw issues/comments -> sentiment table -> issue intelligence -> repository health."""
from __future__ import annotations

import logging
from collections import Counter

import pandas as pd

from src.processing.cleaner import clean_text, is_bot
from src.processing.priority_engine import compute_priority
from src.processing.sentiment import SentimentAnalyzer
from src.processing.topic_detector import detect_topic

log = logging.getLogger(__name__)


def _ts(value):
    return pd.to_datetime(value, utc=True, errors="coerce")


def build_sentiment_table(issues, comments, analyzer=None):
    analyzer = analyzer or SentimentAnalyzer()
    stats = Counter()
    processed_at = pd.Timestamp.now(tz="UTC").isoformat()
    rows = []

    id_by_number = {
        (i["repository"], i["issue_number"]): i["issue_id"]
        for i in issues if i.get("issue_id") and i.get("issue_number")
    }

    seen = set()
    for i in issues:
        iid = i.get("issue_id")
        if not iid:
            stats["missing_issue_id"] += 1
            continue
        if iid in seen:
            stats["duplicate_issues"] += 1
            continue
        seen.add(iid)
        if pd.isna(_ts(i.get("created_at"))):
            stats["invalid_timestamp"] += 1
            continue
        text = clean_text(f"{i.get('title') or ''}\n{i.get('body') or ''}")
        if not text:
            stats["empty_text"] += 1
            continue
        rows.append({
            "repository": i["repository"], "issue_id": iid, "issue_number": i["issue_number"],
            "comment_id": None, "source": "issue", "author": i.get("author"),
            "created_at": i["created_at"], "text": text, **analyzer.score(text),
            "processed_at": processed_at,
        })

    seen_c = set()
    for c in comments:
        cid = c.get("comment_id")
        if not cid:
            stats["missing_comment_id"] += 1
            continue
        if cid in seen_c:
            stats["duplicate_comments"] += 1
            continue
        seen_c.add(cid)
        if is_bot(c.get("comment_author")):
            stats["bot_comments"] += 1
            continue
        iid = id_by_number.get((c["repository"], c["issue_number"]))
        if iid is None:
            stats["orphan_comments"] += 1  # comment on a PR or an issue outside our window
            continue
        if pd.isna(_ts(c.get("created_at"))):
            stats["invalid_timestamp"] += 1
            continue
        text = clean_text(c.get("comment_body"))
        if not text:
            stats["empty_text"] += 1
            continue
        rows.append({
            "repository": c["repository"], "issue_id": iid, "issue_number": c["issue_number"],
            "comment_id": cid, "source": "comment", "author": c.get("comment_author"),
            "created_at": c["created_at"], "text": text, **analyzer.score(text),
            "processed_at": processed_at,
        })

    df = pd.DataFrame(rows)
    if not df.empty:
        df["comment_id"] = df["comment_id"].astype("Int64")
    if stats:
        log.warning("Data-quality issues handled: %s", dict(stats))
    return df, dict(stats)


def build_issue_intelligence(issues, sentiment_df, now=None):
    now = now or pd.Timestamp.now(tz="UTC")
    groups = {k: g for k, g in sentiment_df.groupby("issue_id")} if not sentiment_df.empty else {}
    rows, seen = [], set()
    for i in issues:
        iid = i.get("issue_id")
        if iid not in groups or iid in seen:
            continue
        seen.add(iid)
        g = groups[iid]
        comments_g = g[g["source"] == "comment"]
        avg_sent = float(g["vader_compound"].mean())
        topic, keywords = detect_topic(i.get("title", ""), " ".join(g["text"]))
        created = _ts(i["created_at"])
        end = _ts(i.get("closed_at")) if i.get("state") == "closed" else now
        if pd.isna(end):
            end = now
        age_days = max((end - created).days, 0)
        score, level, comps = compute_priority(
            avg_sentiment=avg_sent,
            comment_count=i.get("comments_count", 0),
            reaction_count=i.get("reaction_count", 0),
            labels=i.get("labels", []), topic=topic, age_days=age_days,
            state=i.get("state"), distinct_commenters=comments_g["author"].nunique(),
        )
        rows.append({
            "repository": i["repository"], "issue_id": iid, "issue_number": i["issue_number"],
            "title": i.get("title"), "state": i.get("state"), "labels": ",".join(i.get("labels", [])),
            "created_at": i["created_at"], "topic": topic, "topic_keywords": ",".join(keywords),
            "avg_sentiment": round(avg_sent, 4),
            "negative_ratio": round(float((g["sentiment_label"] == "NEGATIVE").mean()), 4),
            "comment_count": i.get("comments_count", 0), "reaction_count": i.get("reaction_count", 0),
            "issue_age_days": age_days, "priority_score": score, "priority_level": level,
        })
    df = pd.DataFrame(rows)
    if not df.empty:
        df["repo_percentile"] = df.groupby("repository")["priority_score"].rank(pct=True).round(3)
        df["attention_tier"] = df["repo_percentile"].apply(
            lambda x: "Top 5% in repo" if x >= 0.95 else "Top 10% in repo" if x >= 0.90 else "Normal")
    return df


def build_repository_health(intel, sentiment_df, today=None):
    today = today or pd.Timestamp.now(tz="UTC").date().isoformat()
    rows = []
    for repo, g in intel.groupby("repository"):
        s = sentiment_df[sentiment_df["repository"] == repo]
        total = len(g)
        open_ = int((g["state"] == "open").sum())
        high = int((g["priority_level"] == "HIGH").sum())
        avg = float(s["vader_compound"].mean())
        neg_ratio = float((s["sentiment_label"] == "NEGATIVE").mean())
        topics = g.loc[g["topic"] != "Other", "topic"]
        sub = {
            "sentiment": (avg + 1) / 2 * 100,
            "resolution": (total - open_) / total * 100,
            "priority": (1 - high / total) * 100,
            "feedback": (1 - neg_ratio) * 100,
        }
        health = 0.30 * sub["sentiment"] + 0.25 * sub["resolution"] + 0.25 * sub["priority"] + 0.20 * sub["feedback"]
        rows.append({
            "repository": repo, "date": today, "total_issues": total, "open_issues": open_,
            "closed_issues": total - open_, "avg_sentiment": round(avg, 4),
            "negative_percentage": round(neg_ratio * 100, 1), "high_priority_issues": high,
            "top_topic": topics.mode().iloc[0] if not topics.empty else "Other",
            "sentiment_score": round(sub["sentiment"]), "resolution_score": round(sub["resolution"]),
            "priority_score": round(sub["priority"]), "feedback_score": round(sub["feedback"]),
            "health_score": round(health),
        })
    return pd.DataFrame(rows)
