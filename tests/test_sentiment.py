from src.processing.cleaner import clean_text, is_bot
from src.processing.sentiment import SentimentAnalyzer

a = SentimentAnalyzer()


def test_negative():
    assert a.score("This release completely broke login. Really frustrating.")["sentiment_label"] == "NEGATIVE"


def test_positive():
    assert a.score("Everything works perfectly now, great work!")["sentiment_label"] == "POSITIVE"


def test_neutral():
    assert a.score("Which version are you using?")["sentiment_label"] == "NEUTRAL"


def test_cleaner_removes_code_urls_html():
    out = clean_text("Broken!\n```\nTraceback awful terrible\n```\nsee https://x.io <b>now</b> `bad()`")
    assert "Traceback" not in out and "https" not in out and "<b>" not in out and "bad()" not in out


def test_empty_text():
    assert clean_text(None) == "" and clean_text("   ") == ""


def test_bot_detection():
    assert is_bot("dependabot[bot]") and not is_bot("alice")
