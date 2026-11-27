"""Trend tables: sentiment by day, topic complaints by week."""
from __future__ import annotations

import pandas as pd


def daily_sentiment(sentiment_df):
    df = sentiment_df.copy()
    df["date"] = pd.to_datetime(df["created_at"], utc=True).dt.date
    out = (df.groupby(["repository", "date"])
             .agg(avg_sentiment=("vader_compound", "mean"),
                  records=("vader_compound", "size"),
                  negative_records=("sentiment_label", lambda s: (s == "NEGATIVE").sum()))
             .reset_index())
    out["avg_sentiment"] = out["avg_sentiment"].round(4)
    return out


def topic_trends(intel):
    """Issues per topic per week (+ % change vs previous week). Only negative/neutral-ish noise: all issues."""
    df = intel.copy()
    df["week"] = pd.to_datetime(df["created_at"], utc=True).dt.tz_localize(None).dt.to_period("W").dt.start_time.dt.date
    out = df.groupby(["repository", "topic", "week"]).size().reset_index(name="issue_count")
    out = out.sort_values(["repository", "topic", "week"])
    out["pct_change"] = (out.groupby(["repository", "topic"])["issue_count"].pct_change() * 100).round(1)
    return out


RELEASE_COLUMNS = ["repository", "tag_name", "published_at", "records_before", "records_after",
                   "avg_sentiment_before", "avg_sentiment_after", "sentiment_change",
                   "negative_pct_before", "negative_pct_after", "negative_change_pts", "verdict"]


def release_impact(sentiment_df, releases, window_days=7, min_records=10):
    """Compare feedback in the N days before vs after each release.

    Only releases whose before/after windows are fully covered are scored. Comments are only collected from the
    first-run lookback onward, so anything older rests on the few old issues that happened to be active recently
    (survivorship bias). Coverage therefore starts at the earliest collected comment."""
    if sentiment_df.empty or not releases:
        return pd.DataFrame(columns=RELEASE_COLUMNS)
    s = sentiment_df.copy()
    s["ts"] = pd.to_datetime(s["created_at"], utc=True)
    newest, w, rows = s["ts"].max(), pd.Timedelta(days=window_days), []
    coverage_start = s.loc[s["source"] == "comment", "ts"].min() if "source" in s.columns else pd.NaT
    for r in releases:
        pub = pd.to_datetime(r.get("published_at"), utc=True, errors="coerce")
        if pd.isna(pub) or pub + w > newest:
            continue
        if pd.notna(coverage_start) and pub - w < coverage_start:
            continue
        g = s[s["repository"] == r["repository"]]
        before, after = g[(g["ts"] >= pub - w) & (g["ts"] < pub)], g[(g["ts"] >= pub) & (g["ts"] < pub + w)]
        if len(before) < min_records or len(after) < min_records:
            continue
        sb, sa = before["vader_compound"].mean(), after["vader_compound"].mean()
        nb, na = (before["sentiment_label"] == "NEGATIVE").mean() * 100, (after["sentiment_label"] == "NEGATIVE").mean() * 100
        change = sa - sb
        rows.append({
            "repository": r["repository"], "tag_name": r.get("tag_name"), "published_at": r["published_at"],
            "records_before": len(before), "records_after": len(after),
            "avg_sentiment_before": round(sb, 4), "avg_sentiment_after": round(sa, 4),
            "sentiment_change": round(change, 4), "negative_pct_before": round(nb, 1),
            "negative_pct_after": round(na, 1), "negative_change_pts": round(na - nb, 1),
            "verdict": "Sentiment dropped" if change <= -0.10 else "Sentiment improved" if change >= 0.10 else "Stable",
        })
    return pd.DataFrame(rows, columns=RELEASE_COLUMNS)
