"""
Main entry point. Run this to start ingesting a live chat, scoring each
message (toxicity + sentiment + language, all via one Groq call), updating
per-user trust scores, and saving everything to the database.

Run this in ONE terminal, then `streamlit run dashboard.py` in a SECOND
terminal to watch it live.

Usage:
    python main_pipeline.py
"""

from get_live_chat_id import get_live_chat_id
from chat_poller import poll_chat
from spam_detector import is_spam
from scorer import score_message
from trust_score import update_user_trust
from db import init_db, insert_message

conn = init_db()


def process_message(msg: dict):
    spam = is_spam(msg["author"], msg["text"])
    result = score_message(msg["text"])

    insert_message(
        conn, msg["author"], msg["text"], msg["timestamp"],
        result["toxicity"], result["sentiment"], result["language"], spam
    )
    update_user_trust(conn, msg["author"], result["toxicity"], spam)

    flag = "🚩SPAM" if spam else "  OK  "
    print(
        f"[{flag}] tox={result['toxicity']:.2f} sent={result['sentiment']:+.2f} "
        f"lang={result['language']:<10} | {msg['author']}: {msg['text']}"
    )


if __name__ == "__main__":
    video_id = input("Paste a live YouTube video ID: ").strip()
    live_chat_id = get_live_chat_id(video_id)
    print(f"\nConnected. Listening for chat messages... (Ctrl+C to stop)\n")
    poll_chat(live_chat_id, process_message)
