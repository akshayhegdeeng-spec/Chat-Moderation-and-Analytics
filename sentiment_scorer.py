"""
Step 3c: Sentiment scoring using VADER, which is tuned for short,
informal text (perfect for chat messages, unlike models trained on
formal writing).

Returns a compound score between -1 (very negative) and +1 (very positive).
"""

from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

_analyzer = SentimentIntensityAnalyzer()


def score_sentiment(text: str) -> float:
    if not text or not text.strip():
        return 0.0
    return _analyzer.polarity_scores(text)["compound"]
