"""
Combined message scorer using Groq: toxicity + sentiment + language, all
in ONE API call per message.

Why combined: the original design used VADER for sentiment, which only
understands English and fails silently on Hindi/Hinglish/code-mixed chat --
a real, common blind spot in most moderation tools, especially for Indian
livestreams. Routing everything through the LLM instead means one model
that actually understands mixed-language, informal chat text, and it also
halves the number of API calls versus separate toxicity + sentiment calls.
"""

import os
import json
import re
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))
MODEL = "llama-3.1-8b-instant"  # fast + free-tier friendly


def score_message(text: str) -> dict:
    """
    Returns:
        {
            "toxicity": float 0-1,
            "sentiment": float -1 to 1,
            "language": short language name, e.g. "English", "Hindi", "Hinglish"
        }
    """
    default = {"toxicity": 0.0, "sentiment": 0.0, "language": "Unknown"}

    if not text or not text.strip():
        return default

    prompt = f"""Analyze this live stream chat message. It may be in English, Hindi,
Hinglish (mixed Hindi/English), or another language -- handle all of these correctly.

Message: {text}

Reply with ONLY valid JSON, no other text, in exactly this format:
{{"toxicity": 0.00, "sentiment": 0.00, "language": "English"}}

toxicity: 0.00 (clean) to 1.00 (highly toxic/hateful/harassing)
sentiment: -1.00 (very negative) to 1.00 (very positive)
language: the primary language/script of the message, one or two words"""

    try:
        response = client.chat.completions.create(
            model=MODEL,
            max_tokens=60,
            messages=[{"role": "user", "content": prompt}],
        )
        raw = response.choices[0].message.content.strip()

        # be defensive -- pull out just the {...} JSON object even if the
        # model adds stray text, markdown fences, or extra lines around it
        match = re.search(r"\{.*?\}", raw, re.DOTALL)
        if not match:
            return default
        data = json.loads(match.group())

        return {
            "toxicity": max(0.0, min(1.0, float(data.get("toxicity", 0.0)))),
            "sentiment": max(-1.0, min(1.0, float(data.get("sentiment", 0.0)))),
            "language": str(data.get("language", "Unknown"))[:20],
        }
    except Exception as e:
        print(f"[scorer] API error, using defaults: {e}")
        return default
