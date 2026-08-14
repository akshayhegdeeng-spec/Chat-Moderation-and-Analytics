"""
Live dashboard -- polished UI with all four features surfaced:
1. Predictive early-warning banner + trend chart
2. Per-user trust leaderboard
3. Language breakdown
4. On-demand AI-generated post-stream recap

Run in a SEPARATE terminal from main_pipeline.py:
    streamlit run dashboard.py
"""

import time
import sqlite3
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from health_score import compute_health_score
from ai_advisor import generate_mod_suggestion
from trend_analyzer import compute_risk_trend
from trust_score import get_low_trust_users
from recap_generator import generate_recap
from db import DB_PATH

st.set_page_config(page_title="Chat Health Monitor", page_icon="🛡️", layout="wide")

# ---------------------------------------------------------------- styling
st.markdown("""
<style>
    .stApp {
        background: radial-gradient(circle at top left, #171a2b 0%, #0c0e17 55%, #0a0b12 100%);
    }
    #MainMenu, footer, header {visibility: hidden;}

    .hero {
        display: flex; align-items: center; justify-content: space-between;
        padding: 1.6rem 2rem; border-radius: 18px; margin-bottom: 1.4rem;
        background: linear-gradient(135deg, #1b1f3b 0%, #241a3d 100%);
        border: 1px solid rgba(255,255,255,0.06);
    }
    .hero h1 {
        font-size: 1.6rem; margin: 0; color: #f4f4fb;
        font-weight: 700; letter-spacing: -0.02em;
    }
    .hero p { margin: 0.2rem 0 0 0; color: #9a9cc4; font-size: 0.9rem; }
    .pulse-dot {
        height: 10px; width: 10px; border-radius: 50%; background: #ff4d6d;
        display: inline-block; margin-right: 8px;
        box-shadow: 0 0 0 0 rgba(255,77,109, 0.7);
        animation: pulse 1.8s infinite;
    }
    @keyframes pulse {
        0% { box-shadow: 0 0 0 0 rgba(255,77,109, 0.6); }
        70% { box-shadow: 0 0 0 10px rgba(255,77,109, 0); }
        100% { box-shadow: 0 0 0 0 rgba(255,77,109, 0); }
    }

    div[data-testid="stMetric"] {
        background: linear-gradient(160deg, #181b30 0%, #14172a 100%);
        border: 1px solid rgba(255,255,255,0.07);
        border-radius: 16px; padding: 1rem 1.2rem;
    }
    div[data-testid="stMetricLabel"] { color: #9a9cc4 !important; font-size: 0.8rem !important; }
    div[data-testid="stMetricValue"] { color: #f4f4fb !important; font-weight: 700 !important; }

    .risk-banner-high {
        background: linear-gradient(90deg, #451323 0%, #2b0e1a 100%);
        border: 1px solid #ff4d6d55; border-radius: 14px;
        padding: 0.9rem 1.4rem; color: #ffb3c1; font-weight: 600;
        margin-bottom: 1rem;
    }
    .risk-banner-ok {
        background: linear-gradient(90deg, #0f2e24 0%, #0b1e18 100%);
        border: 1px solid #2ee6a855; border-radius: 14px;
        padding: 0.9rem 1.4rem; color: #7ff0c4; font-weight: 600;
        margin-bottom: 1rem;
    }

    .section-title {
        color: #f4f4fb; font-size: 1.05rem; font-weight: 700;
        margin: 1.4rem 0 0.6rem 0; letter-spacing: -0.01em;
    }

    .trust-card {
        background: #14172a; border: 1px solid rgba(255,255,255,0.06);
        border-radius: 12px; padding: 0.7rem 1rem; margin-bottom: 0.5rem;
        display: flex; justify-content: space-between; align-items: center;
    }
    .trust-name { color: #e4e4f4; font-weight: 600; font-size: 0.88rem; }
    .trust-meta { color: #7d7fa3; font-size: 0.75rem; }
    .trust-score-badge {
        padding: 0.25rem 0.7rem; border-radius: 20px; font-weight: 700; font-size: 0.8rem;
    }

    div[data-testid="stDataFrame"] { border-radius: 14px; overflow: hidden; }
</style>
""", unsafe_allow_html=True)

REFRESH_SECONDS = 12

# ---------------------------------------------------------------- header
st.markdown("""
<div class="hero">
    <div>
        <h1>🛡️ Live Chat Health &amp; Moderation Monitor</h1>
        <p><span class="pulse-dot"></span>Streaming live · AI-powered · Auto-refreshing every 12s</p>
    </div>
</div>
""", unsafe_allow_html=True)

placeholder = st.empty()
loop_count = 0

while True:
    loop_count += 1
    stats = compute_health_score()

    with placeholder.container():
        if stats is None:
            st.warning("No messages yet. Make sure main_pipeline.py is running and the stream has active chat.")
            time.sleep(REFRESH_SECONDS)
            continue

        trend = compute_risk_trend()
        low_trust_users = get_low_trust_users()

        # ---- top metrics
        col1, col2, col3, col4, col5 = st.columns(5)
        col1.metric("Chat Health", f"{stats['score']}/100")
        col2.metric("Spam Rate", f"{stats['spam_rate']:.1%}")
        col3.metric("Avg Toxicity", f"{stats['avg_toxicity']:.2f}")
        col4.metric("Avg Sentiment", f"{stats['avg_sentiment']:+.2f}")
        col5.metric("Messages Seen", stats["message_count"])

        # ---- Feature 1: predictive early-warning banner
        if trend["rising_risk"]:
            st.markdown(
                '<div class="risk-banner-high">⚠️ Rising Risk Detected — toxicity/spam has been '
                'climbing over the last few minutes. Consider acting now, before it peaks.</div>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                f'<div class="risk-banner-ok">✅ {trend["message"]} — no early-warning signals right now.</div>',
                unsafe_allow_html=True,
            )

        left, right = st.columns([1.4, 1])

        with left:
            st.markdown('<div class="section-title">📈 Risk Trend (early-warning)</div>', unsafe_allow_html=True)
            if trend["buckets"]:
                fig = go.Figure()
                fig.add_trace(go.Scatter(
                    y=trend["buckets"], mode="lines+markers",
                    line=dict(color="#ff6b9d", width=3, shape="spline"),
                    marker=dict(size=7, color="#ff6b9d"),
                    fill="tozeroy", fillcolor="rgba(255,107,157,0.08)",
                ))
                fig.update_layout(
                    height=220, margin=dict(l=10, r=10, t=10, b=10),
                    plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                    xaxis=dict(showgrid=False, showticklabels=False),
                    yaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.06)", color="#9a9cc4"),
                    font=dict(color="#9a9cc4"),
                )
                st.plotly_chart(fig, width="stretch", config={"displayModeBar": False}, key=f"trend_chart_{loop_count}")
            else:
                st.caption("Collecting data for trend analysis...")

            st.markdown('<div class="section-title">🤖 AI Moderation Suggestion</div>', unsafe_allow_html=True)
            try:
                st.info(generate_mod_suggestion(stats, trend, low_trust_users))
            except Exception as e:
                st.error(f"Could not reach AI advisor: {e}")

        with right:
            # ---- Feature 2: trust leaderboard
            st.markdown('<div class="section-title">👤 Lowest Trust Chatters</div>', unsafe_allow_html=True)
            if low_trust_users:
                for u in low_trust_users[:5]:
                    score = u["trust_score"]
                    color = "#ff4d6d" if score < 40 else ("#ffb020" if score < 65 else "#2ee6a8")
                    st.markdown(f"""
                    <div class="trust-card">
                        <div>
                            <div class="trust-name">{u['author']}</div>
                            <div class="trust-meta">{u['message_count']} msgs · {u['spam_count']} flagged spam</div>
                        </div>
                        <div class="trust-score-badge" style="background:{color}22; color:{color};">{score}</div>
                    </div>
                    """, unsafe_allow_html=True)
            else:
                st.caption("No repeat chatters tracked yet.")

            # ---- Feature 3: language breakdown
            st.markdown('<div class="section-title">🌐 Language Breakdown</div>', unsafe_allow_html=True)
            conn = sqlite3.connect(DB_PATH)
            lang_df = pd.read_sql(
                "SELECT language, COUNT(*) as count FROM messages GROUP BY language ORDER BY count DESC LIMIT 6",
                conn,
            )
            conn.close()
            if not lang_df.empty:
                fig2 = go.Figure(go.Bar(
                    x=lang_df["count"], y=lang_df["language"], orientation="h",
                    marker=dict(color="#8b7cf6"),
                ))
                fig2.update_layout(
                    height=200, margin=dict(l=10, r=10, t=10, b=10),
                    plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                    xaxis=dict(showgrid=False, color="#9a9cc4"),
                    yaxis=dict(showgrid=False, color="#e4e4f4"),
                    font=dict(color="#9a9cc4"),
                )
                st.plotly_chart(fig2, width="stretch", config={"displayModeBar": False}, key=f"lang_chart_{loop_count}")

        # ---- Feature 4: post-stream recap (on demand)
        st.markdown('<div class="section-title">📝 AI Session Recap</div>', unsafe_allow_html=True)
        if st.button("Generate Recap Report", width="content", key=f"recap_btn_{loop_count}"):
            with st.spinner("Reading through the session and writing your recap..."):
                st.markdown(generate_recap())

        # ---- recent messages table
        st.markdown('<div class="section-title">💬 Recent Messages</div>', unsafe_allow_html=True)
        conn = sqlite3.connect(DB_PATH)
        df = pd.read_sql(
            "SELECT author, text, toxicity, sentiment, language, is_spam FROM messages ORDER BY id DESC LIMIT 50",
            conn,
        )
        conn.close()
        st.dataframe(df, width="stretch", hide_index=True, key=f"messages_table_{loop_count}")

    time.sleep(REFRESH_SECONDS)
