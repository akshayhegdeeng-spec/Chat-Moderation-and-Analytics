"""
AI moderation advisor -- now incorporates the risk TREND (rising or
stable) and any low-trust repeat offenders, not just a single snapshot.
"""

import os
from dotenv import load_dotenv
from groq import Groq

load_dotenv()
client = Groq(api_key=os.getenv("GROQ_API_KEY"))
MODEL = "llama-3.3-70b-versatile"


def generate_mod_suggestion(stats: dict, trend: dict, low_trust_users: list) -> str:
    low_trust_summary = "None flagged." if not low_trust_users else "; ".join(
        f"{u['author']} (trust {u['trust_score']}/100, {u['message_count']} msgs)"
        for u in low_trust_users[:3]
    )

    prompt = f"""You are a live stream moderation assistant. Given these live chat stats:
- Chat health score: {stats['score']}/100
- Spam rate: {stats['spam_rate']:.1%}
- Average toxicity: {stats['avg_toxicity']:.2f} (0=clean, 1=highly toxic)
- Average sentiment: {stats['avg_sentiment']:.2f} (-1=very negative, +1=very positive)
- Risk trend: {trend['message']} (rising_risk={trend['rising_risk']})
- Lowest-trust repeat chatters: {low_trust_summary}

Write ONE short, specific, actionable suggestion for the streamer or moderator
(maximum 2 sentences). Prioritize the risk trend and low-trust users over the
raw current numbers if they suggest a real problem. If everything looks fine,
say so briefly and don't invent a problem."""

    response = client.chat.completions.create(
        model=MODEL,
        max_tokens=150,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.choices[0].message.content
