"""DevPulse REST API.  Run: uvicorn src.api.main:app --reload   ->  http://127.0.0.1:8000"""
from __future__ import annotations

import sqlite3

import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse

from src import config

DB_PATH = config.PROCESSED_DIR / "devpulse.db"
INDEX = config.ROOT / "frontend" / "index.html"


def create_app(db_path=DB_PATH):
    app = FastAPI(title="DevPulse API", version="1.0")

    def q(sql, params=()):
        if not db_path.exists():
            raise HTTPException(503, "Database missing. Run: python -m src.pipeline --sample")
        with sqlite3.connect(db_path) as con:
            df = pd.read_sql_query(sql, con, params=params)
        return df.astype(object).where(df.notna(), None).to_dict("records")

    def where(repository, **extra):
        clauses, params = [], []
        for col, val in {"repository": repository, **extra}.items():
            if val:
                clauses.append(f"{col} = ?")
                params.append(val)
        return (" WHERE " + " AND ".join(clauses)) if clauses else "", params

    @app.get("/", include_in_schema=False)
    def home():
        return FileResponse(INDEX)

    @app.get("/api/health")
    def health():
        return {"status": "ok", "db": db_path.exists()}

    @app.get("/api/summary")
    def summary(repository: str | None = None):
        w, p = where(repository)
        k = q(f"""SELECT COUNT(*) total_issues, SUM(state='open') open_issues,
                  SUM(priority_level='HIGH') high_priority FROM issue_intelligence{w}""", p)[0]
        s = q(f"""SELECT ROUND(100.0*AVG(sentiment_label='NEGATIVE'),1) negative_pct,
                  ROUND(AVG(vader_compound),3) avg_sentiment FROM github_sentiment{w}""", p)[0]
        h = q(f"SELECT ROUND(AVG(health_score)) health_score, COUNT(*) repositories FROM repository_health{w}", p)[0]
        return {**k, **s, **h}

    @app.get("/api/repositories")
    def repositories():
        return q("SELECT * FROM repository_health ORDER BY health_score DESC")

    @app.get("/api/issues")
    def issues(repository: str | None = None, priority: str | None = None, topic: str | None = None,
               limit: int = Query(50, le=500)):
        w, p = where(repository, priority_level=priority.upper() if priority else None, topic=topic)
        return q(f"SELECT * FROM issue_intelligence{w} ORDER BY priority_score DESC LIMIT ?", p + [limit])

    @app.get("/api/topics")
    def topics(repository: str | None = None):
        w, p = where(repository)
        return q(f"""SELECT topic, COUNT(*) issue_count, ROUND(AVG(avg_sentiment),3) avg_sentiment,
                     SUM(priority_level='HIGH') high_priority FROM issue_intelligence{w}
                     GROUP BY topic ORDER BY issue_count DESC""", p)

    @app.get("/api/sentiment/daily")
    def sentiment_daily(repository: str | None = None, days: int = Query(90, le=3650)):
        """Weekly-bucketed average sentiment over the last `days` days (relative to the newest data)."""
        w, p = where(repository)
        cond = "date >= date((SELECT MAX(date) FROM daily_sentiment), ?)"
        w = f"{w} AND {cond}" if w else f" WHERE {cond}"
        return q(f"""SELECT date(date, '-6 days', 'weekday 1') AS date,
                     ROUND(SUM(avg_sentiment*records)/SUM(records),4) avg_sentiment, SUM(records) records
                     FROM daily_sentiment{w} GROUP BY 1 ORDER BY 1""", p + [f"-{days} days"])

    @app.get("/api/trends/topics")
    def topic_trends(repository: str | None = None):
        w, p = where(repository)
        return q(f"""SELECT topic, week, SUM(issue_count) issue_count FROM topic_trends{w}
                     GROUP BY topic, week ORDER BY week""", p)

    @app.get("/api/alerts")
    def alerts(repository: str | None = None):
        w, p = where(repository)
        return q(f"SELECT * FROM alerts{w} ORDER BY severity, repository", p)

    @app.get("/api/releases")
    def releases(repository: str | None = None):
        w, p = where(repository)
        return q(f"SELECT * FROM release_impact{w} ORDER BY published_at DESC", p)

    return app


app = create_app()
