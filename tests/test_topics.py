from src.processing.topic_detector import detect_topic


def test_auth():
    topic, kws = detect_topic("Login fails after updating to version 4.2")
    assert topic == "Authentication" and "login" in kws


def test_performance():
    assert detect_topic("API is incredibly slow")[0] == "Performance"  # title 'slow' ... vs 'api'


def test_docs():
    assert detect_topic("Documentation for installation is confusing")[0] == "Documentation"


def test_author_is_not_auth():
    assert detect_topic("Author name misspelled")[0] == "Other"


def test_other():
    assert detect_topic("Hello world")[0] == "Other"
