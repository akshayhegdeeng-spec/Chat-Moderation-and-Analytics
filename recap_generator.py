"""
Feature: AI-Generated Post-Stream Recap Report.

Pulls the full session's messages from the database and asks the LLM to
write a structured recap: overall trend, the worst moment, the best
moment, and recurring topics -- something a streamer could actually
screenshot and review after going live.
"""

import os
import sqlite3
import pandas as pd
from dotenv import load_dotenv
from groq import Groq
from db import DB_PATH

load_dotenv()
client = Groq(api_key=os.getenv("GROQ_API_KEY"))
MODEL = "llama-3.3-70b-versatile"  # larger model -- this runs once, quality matters more than speed


def generate_recap() -> str:
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql("SELECT * FROM messages ORDER BY id ASC", conn)
    conn.close()

    if df.empty:
        return "No chat data recorded yet -- run the pipeline against a live stream first."

    worst = df.loc[df["toxicity"].idxmax()]
    best = df.loc[df["sentiment"].idxmax()]
    sample_messages = "\n".join(df["text"].tail(80).tolist())  # recent sample for topic extraction

    prompt = f"""You are summarizing a live stream's chat session for the streamer.

Stats:
- Total messages: {len(df)}
- Average toxicity: {df['toxicity'].mean():.2f}
- Average sentiment: {df['sentiment'].mean():.2f}
- Spam rate: {df['is_spam'].mean():.1%}
- Worst moment (highest toxicity): "{worst['text']}" (toxicity {worst['toxicity']:.2f})
- Best moment (highest positive sentiment): "{best['text']}" (sentiment {best['sentiment']:.2f})

Recent chat sample for topic context:
{sample_messages}

Write a short recap report with these sections, using markdown headers:
## Overall Vibe
## Worst Moment
## Best Moment
## Top Topics Discussed
Keep each section to 1-3 sentences. Be specific and concrete, not generic."""

    response = client.chat.completions.create(
        model=MODEL,
        max_tokens=500,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.choices[0].message.content
