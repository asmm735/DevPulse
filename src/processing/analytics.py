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
