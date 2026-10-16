"""Collect issue comments for a whole repository in one paginated call."""
from __future__ import annotations

import logging

log = logging.getLogger(__name__)


def normalize_comment(raw, repository):
    return {
        "repository": repository,
        "comment_id": raw["id"],
        "issue_number": int(raw["issue_url"].rstrip("/").rsplit("/", 1)[-1]),
        "comment_body": raw.get("body") or "",
        "comment_author": (raw.get("user") or {}).get("login"),
        "created_at": raw.get("created_at"),
        "updated_at": raw.get("updated_at"),
    }


def collect_comments(client, owner, repo, since=None):
    params = {"since": since} if since else {}
    rows = [
        normalize_comment(c, f"{owner}/{repo}")
        for c in client.paginate(f"/repos/{owner}/{repo}/issues/comments", params)
    ]
    log.info("%s/%s: fetched %d comments", owner, repo, len(rows))
    return rows
