"""Collect issues from a repository and flatten them into plain dicts."""
from __future__ import annotations

import logging

log = logging.getLogger(__name__)


def normalize_issue(raw, repository):
    return {
        "repository": repository,
        "issue_id": raw["id"],
        "issue_number": raw["number"],
        "title": raw.get("title") or "",
        "body": raw.get("body") or "",
        "state": raw.get("state"),
        "author": (raw.get("user") or {}).get("login"),
        "created_at": raw.get("created_at"),
        "updated_at": raw.get("updated_at"),
        "closed_at": raw.get("closed_at"),
        "labels": [l["name"] for l in raw.get("labels", []) if isinstance(l, dict)],
        "assignees": [a["login"] for a in raw.get("assignees", [])],
        "comments_count": raw.get("comments", 0),
        "reaction_count": (raw.get("reactions") or {}).get("total_count", 0),
    }


def collect_issues(client, owner, repo, since=None, max_issues=None):
    """Return (issues, truncated). Pull requests are skipped."""
    params = {"state": "all", "sort": "updated", "direction": "desc"}
    if since:
        params["since"] = since
    rows, truncated = [], False
    for item in client.paginate(f"/repos/{owner}/{repo}/issues", params):
        if "pull_request" in item:  # the issues endpoint also returns PRs
            continue
        rows.append(normalize_issue(item, f"{owner}/{repo}"))
        if max_issues and len(rows) >= max_issues:
            truncated = True
            break
    log.info("%s/%s: fetched %d issues", owner, repo, len(rows))
    return rows, truncated
