"""
Feature: Per-User Reputation & Trust Scoring.

Every chatter starts at a neutral trust score (70/100). Good behavior
nudges it up slowly; toxic or spammy behavior drops it sharply -- mirroring
how real trust & safety systems treat a first-time slip differently from
a repeat offender.
"""

import sqlite3
from db import DB_PATH

STARTING_TRUST = 70.0
MIN_TRUST = 0.0
MAX_TRUST = 100.0


def update_user_trust(conn, author: str, toxicity: float, is_spam: bool):
    row = conn.execute(
        "SELECT message_count, spam_count, total_toxicity, trust_score FROM users WHERE author = ?",
        (author,),
    ).fetchone()

    if row is None:
        message_count, spam_count, total_toxicity, trust_score = 0, 0, 0.0, STARTING_TRUST
    else:
        message_count, spam_count, total_toxicity, trust_score = row

    message_count += 1
    total_toxicity += toxicity
    if is_spam:
        spam_count += 1

    # Trust moves DOWN fast for bad behavior, UP slowly for good behavior --
    # asymmetric on purpose, same principle real moderation systems use.
    if toxicity > 0.6:
        trust_score -= 15
    elif toxicity > 0.3:
        trust_score -= 5
    elif is_spam:
        trust_score -= 8
    else:
        trust_score += 0.5  # slow rebuild for clean messages

    trust_score = max(MIN_TRUST, min(MAX_TRUST, trust_score))

    conn.execute(
        """INSERT INTO users (author, message_count, spam_count, total_toxicity, trust_score)
           VALUES (?, ?, ?, ?, ?)
           ON CONFLICT(author) DO UPDATE SET
             message_count = excluded.message_count,
             spam_count = excluded.spam_count,
             total_toxicity = excluded.total_toxicity,
             trust_score = excluded.trust_score""",
        (author, message_count, spam_count, total_toxicity, trust_score),
    )
    conn.commit()
    return trust_score


def get_low_trust_users(recent_n: int = 10):
    """Return the users with the lowest trust scores who have sent multiple messages
    (avoids flagging someone based on a single unlucky message)."""
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute(
        """SELECT author, message_count, spam_count, trust_score
           FROM users
           WHERE message_count >= 2
           ORDER BY trust_score ASC
           LIMIT ?""",
        (recent_n,),
    ).fetchall()
    conn.close()
    return [
        {"author": r[0], "message_count": r[1], "spam_count": r[2], "trust_score": round(r[3], 1)}
        for r in rows
    ]
