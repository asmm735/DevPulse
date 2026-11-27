import pytest


@pytest.fixture(autouse=True)
def _isolate_aws(monkeypatch):
    """`.env` may set AWS_PROFILE for real runs; tests must never touch real AWS config."""
    monkeypatch.delenv("AWS_PROFILE", raising=False)
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "testing")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "testing")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-1")
