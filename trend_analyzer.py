"""
Feature: Predictive Early-Warning System.

Instead of only reporting the CURRENT chat health, this looks at the
trend across the last several time buckets and flags when toxicity/spam
is rising steadily -- so a moderator can act BEFORE a spike, not after.

Approach: split recent messages into small time buckets, compute average
toxicity per bucket, and check if it's been consistently increasing.
This is a deliberately simple, explainable trend detector (linear-ish
"is each bucket worse than the last"), not a heavy forecasting model --
easy to explain in an interview, which matters more than sophistication
for a portfolio project.
"""

import sqlite3
import pandas as pd
from db import DB_PATH


def compute_risk_trend(bucket_size: int = 10, num_buckets: int = 5):
    """
    Splits the most recent (bucket_size * num_buckets) messages into
    `num_buckets` chronological chunks and returns their average toxicity,
    plus whether risk appears to be rising.
    """
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql(
        "SELECT * FROM messages ORDER BY id DESC LIMIT ?",
        conn,
        params=(bucket_size * num_buckets,),
    )
    conn.close()

    if len(df) < bucket_size * 2:
        return {"rising_risk": False, "buckets": [], "message": "Not enough data yet"}

    df = df.iloc[::-1].reset_index(drop=True)  # chronological order
    bucket_scores = []
    for i in range(0, len(df), bucket_size):
        chunk = df.iloc[i:i + bucket_size]
        if len(chunk) == 0:
            continue
        combined = chunk["toxicity"].mean() * 0.7 + chunk["is_spam"].mean() * 0.3
        bucket_scores.append(round(combined, 3))

    # rising risk = each of the last 3 buckets is higher than the one before it
    rising = False
    if len(bucket_scores) >= 3:
        last_three = bucket_scores[-3:]
        rising = last_three[0] < last_three[1] < last_three[2] and last_three[2] > 0.15

    return {
        "rising_risk": rising,
        "buckets": bucket_scores,
        "message": "Risk trending upward" if rising else "Risk stable",
    }
