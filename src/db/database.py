"""SQLite serving database (local stand-in for Athena)."""
from __future__ import annotations

import sqlite3
from pathlib import Path


def write_db(tables, db_path):
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as con:
        for name, df in tables.items():
            out = df.copy()
            for c in out.columns:
                if str(out[c].dtype) == "Int64":
                    out[c] = out[c].astype("float64")
                elif str(out[c].dtype) == "string":
                    out[c] = out[c].astype(object).where(out[c].notna(), None)
                elif out[c].dtype == object:
                    out[c] = out[c].astype(str).where(out[c].notna(), None)
            out.to_sql(name, con, if_exists="replace", index=False)
        con.execute("CREATE INDEX IF NOT EXISTS ix_intel ON issue_intelligence(repository, priority_level, topic)")
        con.execute("CREATE INDEX IF NOT EXISTS ix_sent ON github_sentiment(repository, issue_id)")
