"""
Rolling chat health score, now trust-aware: messages from low-trust users
count more heavily against the score than the same message from a
trusted regular, mirroring how real moderation systems weigh repeat
offenders differently from first-time mistakes.
"""

import sqlite3
import pandas as pd
from db import DB_PATH


def compute_health_score(recent_n: int = 200):
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql("SELECT * FROM messages ORDER BY id DESC LIMIT ?", conn, params=(recent_n,))
    users_df = pd.read_sql("SELECT author, trust_score FROM users", conn)
    conn.close()

    if df.empty:
        return None

    if not users_df.empty:
        df = df.merge(users_df, on="author", how="left")
        df["trust_score"] = df["trust_score"].fillna(70)
        # low trust (near 0) -> weight up to 1.5x, high trust (near 100) -> weight down to 0.7x
        df["weight"] = 1.5 - (df["trust_score"] / 100) * 0.8
    else:
        df["weight"] = 1.0

    spam_rate = df["is_spam"].mean()
    avg_toxicity = (df["toxicity"] * df["weight"]).sum() / df["weight"].sum()
    avg_sentiment = df["sentiment"].mean()

    score = 100 - (spam_rate * 40) - (avg_toxicity * 50) - (max(0, -avg_sentiment) * 10)
    score = round(max(0, min(100, score)), 1)

    return {
        "score": score,
        "spam_rate": spam_rate,
        "avg_toxicity": avg_toxicity,
        "avg_sentiment": avg_sentiment,
        "message_count": len(df),
    }
