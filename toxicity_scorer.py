"""
Toxicity scoring via the Groq API (LLM-based classification).

Originally this used Detoxify (a local PyTorch model), but PyTorch support
for brand-new Python releases usually lags by many months, causing install
failures. Using Groq instead means no heavy local model, no compiled
dependencies, and it reuses the same free API key as ai_advisor.py.
"""

import os
import re
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))
MODEL = "llama-3.1-8b-instant"  # small/fast model -- good enough for this, keeps free-tier usage low


def score_toxicity(text: str) -> float:
    if not text or not text.strip():
        return 0.0

    prompt = (
        "Rate the toxicity of this chat message on a scale from 0.00 (completely "
        "fine) to 1.00 (highly toxic/hateful/harassing). Reply with ONLY the number, "
        f"nothing else.\n\nMessage: {text}"
    )

    try:
        response = client.chat.completions.create(
            model=MODEL,
            max_tokens=10,
            messages=[{"role": "user", "content": prompt}],
        )
        raw = response.choices[0].message.content.strip()
        match = re.search(r"[01](\.\d+)?", raw)
        if match:
            return max(0.0, min(1.0, float(match.group())))
        return 0.0
    except Exception as e:
        print(f"[toxicity_scorer] API error, defaulting to 0.0: {e}")
        return 0.0
