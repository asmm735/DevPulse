from __future__ import annotations

import logging

log = logging.getLogger(__name__)


def normalize_release(raw, repository):
    return {
        "repository": repository, "release_id": raw["id"], "tag_name": raw.get("tag_name"),
        "name": raw.get("name") or raw.get("tag_name"), "published_at": raw.get("published_at"),
        "prerelease": bool(raw.get("prerelease")), "draft": bool(raw.get("draft")),
    }


def collect_releases(client, owner, repo, max_releases=50):
    rows = []
    for item in client.paginate(f"/repos/{owner}/{repo}/releases"):
        if item.get("draft") or not item.get("published_at"):
            continue
        rows.append(normalize_release(item, f"{owner}/{repo}"))
        if len(rows) >= max_releases:
            break
    log.info("%s/%s: fetched %d releases", owner, repo, len(rows))
    return rows
