# Live Stream Chat Health & Moderation Analytics

A real-time system that ingests live YouTube stream chat, scores every message
with an LLM (toxicity, sentiment, language), tracks per-user reputation,
predicts rising risk before it peaks, and generates AI-written session recaps —
mirroring the moderation tooling platforms like YouTube Live and Twitch invest
in internally.

## Features

1. **Real-time scoring** — every message scored for toxicity, sentiment, and
   language in one Groq API call (handles English, Hindi, Hinglish, and other
   languages — most moderation tools are English-only and quietly fail on
   mixed-language chat).
2. **Predictive early-warning** — tracks toxicity/spam trend over time and
   flags when risk is climbing, before it actually spikes (`trend_analyzer.py`).
3. **Per-user trust scoring** — every chatter has a rolling trust score;
   repeat offenders are weighted more heavily than first-time slips, both in
   the health score and in the AI's suggestions (`trust_score.py`).
4. **AI-generated session recap** — on demand, generates a written recap of
   the whole session: overall vibe, worst moment, best moment, top topics
   (`recap_generator.py`).

## Architecture

```
YouTube Live Chat API
        │
        ▼
Chat Ingestion Poller (chat_poller.py)
        │
        ▼
Combined AI Scorer (scorer.py) ──► toxicity, sentiment, language
        │
        ├──► Spam/Rate Detection (spam_detector.py)
        ├──► Trust Score Update (trust_score.py)
        └──► SQLite Storage (db.py)
                │
                ├──► Health Score (health_score.py, trust-weighted)
                ├──► Risk Trend (trend_analyzer.py)
                ├──► AI Mod Advisor (ai_advisor.py)
                └──► AI Recap Generator (recap_generator.py, on demand)
                        │
                        ▼
                Live Dashboard (dashboard.py — Streamlit)
```

## Setup

1. **YouTube Data API key** (free): [console.cloud.google.com](https://console.cloud.google.com) → new project → enable "YouTube Data API v3" → Credentials → API key (select "Public data").
2. **Groq API key** (free, no card): [console.groq.com/keys](https://console.groq.com/keys).
3. **Install dependencies**:
   ```bash
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   ```
4. **Set up `.env`**:
   ```bash
   copy .env.example .env
   ```
   Fill in `YOUTUBE_API_KEY` and `GROQ_API_KEY`.

## Running it

Two terminals, both with `venv` activated.

**Terminal 1:**
```bash
python main_pipeline.py
```
Paste a live YouTube video ID when asked.

**Terminal 2:**
```bash
streamlit run dashboard.py
```

## Design notes / trade-offs

- Scoring is entirely LLM-based (Groq) rather than a local model like
  Detoxify/PyTorch — avoids heavy compiled dependencies that can fail to
  install on newer Python versions, and one combined call covers toxicity +
  sentiment + language instead of three separate steps.
- Trust scoring uses a simple, explainable rule set (fast drop for bad
  behavior, slow rebuild for good behavior) rather than a trained model —
  easy to justify the design choice in an interview.
- The risk trend detector buckets recent messages and checks for a
  consistent upward pattern — deliberately simple and explainable over a
  heavier forecasting model.
- LLM calls are rate-limited by design (scoring per message, advisor once
  per refresh cycle, recap only on demand) to stay within Groq's free tier.

## Possible future extensions

- Multi-platform support (add Twitch alongside YouTube)
- Persist trust scores across sessions (currently per-database-file)
- Slack/Discord webhook alerts when rising risk is detected
