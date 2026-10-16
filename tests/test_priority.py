from src.processing.priority_engine import compute_priority, priority_level


def test_high_engagement_negative_bug_is_high():
    score, level, _ = compute_priority(-0.81, 43, 31, ["bug"], "Authentication", 12, "open", 9)
    assert level == "HIGH" and score > 0.66


def test_positive_closed_docs_is_low():
    _, level, _ = compute_priority(0.6, 1, 0, ["documentation"], "Documentation", 5, "closed", 1)
    assert level == "LOW"


def test_security_beats_plain():
    a = compute_priority(-0.3, 3, 1, [], "Security", 5, "open", 2)[0]
    b = compute_priority(-0.3, 3, 1, [], "Other", 5, "open", 2)[0]
    assert a > b


def test_thresholds():
    assert priority_level(0.35) == "LOW" and priority_level(0.36) == "MEDIUM" and priority_level(0.66) == "HIGH"
