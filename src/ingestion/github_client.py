"""GitHub REST client with pagination, retries and rate-limit back-off."""
from __future__ import annotations

import logging
import os
import time

import requests

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # pragma: no cover
    pass

log = logging.getLogger(__name__)


class GitHubAPIError(Exception):
    pass


class GitHubClient:
    BASE_URL = "https://api.github.com"

    def __init__(self, token=None, session=None, max_retries=5, max_wait=900, sleep=time.sleep):
        self.token = token or os.getenv("GITHUB_TOKEN")
        if not self.token:
            raise ValueError("GITHUB_TOKEN not found. Put it in .env (see .env.example).")
        self.session = session or requests.Session()
        self.max_retries = max_retries
        self.max_wait = max_wait
        self.sleep = sleep
        self.headers = {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }

    # ---- internals -------------------------------------------------
    def _rate_limit_wait(self, resp):
        """Seconds to wait if this 403/429 is a rate limit, else None."""
        retry_after = resp.headers.get("Retry-After")
        if retry_after:
            return min(int(retry_after) + 1, self.max_wait)
        if resp.headers.get("X-RateLimit-Remaining") == "0":
            reset = int(resp.headers.get("X-RateLimit-Reset", 0))
            return min(max(reset - time.time(), 1) + 1, self.max_wait)
        return None

    def _request(self, url, params=None):
        last_exc = None
        for attempt in range(1, self.max_retries + 1):
            try:
                resp = self.session.get(url, headers=self.headers, params=params, timeout=30)
            except requests.RequestException as exc:
                last_exc = exc
                wait = 2**attempt
                log.warning("Network error (%s). Retry %d/%d in %ss", exc, attempt, self.max_retries, wait)
                self.sleep(wait)
                continue

            if resp.status_code == 200:
                return resp
            if resp.status_code in (403, 429):
                wait = self._rate_limit_wait(resp)
                if wait is not None:
                    log.warning("GitHub rate limit reached. Waiting %.0fs before retrying...", wait)
                    self.sleep(wait)
                    continue
            if resp.status_code >= 500:
                wait = 2**attempt
                log.warning("GitHub server error %s. Retry in %ss", resp.status_code, wait)
                self.sleep(wait)
                continue
            resp.raise_for_status()  # 404, 401, real 403 ...
            return resp
        raise GitHubAPIError(f"Giving up on {url} after {self.max_retries} attempts") from last_exc

    # ---- public API ------------------------------------------------
    def get_repository(self, owner, repo):
        return self._request(f"{self.BASE_URL}/repos/{owner}/{repo}").json()

    def paginate(self, path, params=None):
        """Yield every item across all pages (follows the Link: rel=next header)."""
        url = path if path.startswith("http") else f"{self.BASE_URL}{path}"
        params = dict(params or {})
        params.setdefault("per_page", 100)
        while url:
            resp = self._request(url, params)
            yield from resp.json()
            url = resp.links.get("next", {}).get("url")
            params = None  # the next-URL already carries the query string
