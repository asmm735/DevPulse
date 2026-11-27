import pytest
from fastapi.testclient import TestClient

from src.api.main import create_app
from src.pipeline import main


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    out = tmp_path_factory.mktemp("out")
    main(["--sample", "--output", str(out)])
    return TestClient(create_app(out / "devpulse.db"))


def test_summary(client):
    s = client.get("/api/summary").json()
    assert s["total_issues"] == 90 and s["repositories"] == 3


def test_filters(client):
    rows = client.get("/api/issues", params={"repository": "acme/webapp", "limit": 5}).json()
    assert len(rows) == 5 and all(r["repository"] == "acme/webapp" for r in rows)
    scores = [r["priority_score"] for r in rows]
    assert scores == sorted(scores, reverse=True)


def test_other_endpoints(client):
    for path in ["/api/repositories", "/api/topics", "/api/sentiment/daily", "/api/trends/topics", "/api/health", "/api/alerts", "/api/releases"]:
        assert client.get(path).status_code == 200


def test_frontend_served(client):
    r = client.get("/")
    assert r.status_code == 200 and "DevPulse" in r.text
