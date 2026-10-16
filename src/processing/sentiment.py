from __future__ import annotations

from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

POS_THRESHOLD = 0.05
NEG_THRESHOLD = -0.05


def label_from_compound(compound):
    if compound >= POS_THRESHOLD:
        return "POSITIVE"
    if compound <= NEG_THRESHOLD:
        return "NEGATIVE"
    return "NEUTRAL"


class SentimentAnalyzer:
    def __init__(self):
        self._vader = SentimentIntensityAnalyzer()

    def score(self, text):
        s = self._vader.polarity_scores(text or "")
        return {
            "vader_positive": s["pos"],
            "vader_negative": s["neg"],
            "vader_neutral": s["neu"],
            "vader_compound": s["compound"],
            "sentiment_label": label_from_compound(s["compound"]),
        }
