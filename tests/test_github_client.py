import pytest
import requests

from src.ingestion.github_client import GitHubAPIError, GitHubClient
from src.ingestion.issue_collector import collect_issues


class FakeResponse:
    def __init__(self, status=200, data=None, headers=None, links=None):
        self.status_code, self._data = status, data if data is not None else []
        self.headers, self.links = headers or {}, links or {}

    def json(self):
        return self._data

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"{self.status_code}")


class FakeSession:
    def __init__(self, responses):
        self.responses, self.calls = list(responses), []

    def get(self, url, headers=None, params=None, timeout=None):
        self.calls.append((url, params))
        r = self.responses.pop(0)
        if isinstance(r, Exception):
            raise r
        return r


def make_client(responses, sleeps=None):
    sleeps = sleeps if sleeps is not None else []
    return GitHubClient(token="x", session=FakeSession(responses), sleep=sleeps.append), sleeps


def test_missing_token_raises(monkeypatch):
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    with pytest.raises(ValueError):
        GitHubClient(token=None)


def test_pagination_follows_next_link():
    p1 = FakeResponse(data=[{"id": 1}], links={"next": {"url": "https://api.github.com/page2"}})
    p2 = FakeResponse(data=[{"id": 2}])
    client, _ = make_client([p1, p2])
    assert [x["id"] for x in client.paginate("/repos/o/r/issues")] == [1, 2]
    assert client.session.calls[1][1] is None  # next URL already has its query string


def test_rate_limit_waits_then_retries():
    limited = FakeResponse(403, headers={"Retry-After": "2"})
    client, sleeps = make_client([limited, FakeResponse(data=[{"id": 1}])])
    assert list(client.paginate("/x")) == [{"id": 1}]
    assert sleeps == [3]


def test_network_error_retries_with_backoff():
    client, sleeps = make_client([requests.ConnectionError("boom"), FakeResponse(data=[])])
    assert list(client.paginate("/x")) == []
    assert sleeps == [2]


def test_gives_up_after_max_retries():
    client, _ = make_client([FakeResponse(500)] * 5)
    with pytest.raises(GitHubAPIError):
        list(client.paginate("/x"))


def test_real_403_is_not_retried():
    client, sleeps = make_client([FakeResponse(403)])
    with pytest.raises(requests.HTTPError):
        list(client.paginate("/x"))
    assert sleeps == []


def test_collect_issues_skips_pull_requests():
    raw = [
        {"id": 1, "number": 1, "title": "bug", "state": "open", "labels": [{"name": "bug"}],
         "assignees": [], "user": {"login": "a"}, "reactions": {"total_count": 3}, "comments": 2},
        {"id": 2, "number": 2, "title": "pr", "pull_request": {}, "labels": [], "assignees": []},
    ]
    client, _ = make_client([FakeResponse(data=raw)])
    issues, truncated = collect_issues(client, "o", "r")
    assert len(issues) == 1 and issues[0]["labels"] == ["bug"] and issues[0]["reaction_count"] == 3
    assert not truncated
