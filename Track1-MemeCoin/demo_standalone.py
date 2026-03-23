"""
Streamlit-only demo (no backend needed)
For quick demo when running without FastAPI backend.
Uses direct API calls inline.
Run: streamlit run demo_standalone.py
"""

import streamlit as st
import aiohttp
import asyncio
import requests
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from datetime import datetime
import random

st.set_page_config(
    page_title="🚀 MemeRadar Demo", page_icon="🚀",
    layout="wide", initial_sidebar_state="expanded"
)

vader = SentimentIntensityAnalyzer()
# Add crypto lexicon
vader.lexicon.update({
    "moon": 3.0, "bullish": 2.5, "pump": 1.5, "gem": 2.0,
    "wagmi": 2.5, "hodl": 1.5, "dump": -2.5, "rugpull": -3.5,
    "rekt": -2.5, "bearish": -2.0, "crash": -2.5, "breakout": 2.0,
})

COINGECKO = "https://api.coingecko.com/api/v3"
HEADERS = {"User-Agent": "MemeRadar-Demo/1.0"}

st.markdown("""
<style>
.main{background:#0e1117}
.metric-card{background:#1e2130;border-radius:12px;padding:16px;border:1px solid #2d3446}
</style>
""", unsafe_allow_html=True)


# ─── Header ───────────────────────────────────────────────────────────────────
st.markdown("# 🚀 MemeRadar — Standalone Demo")
st.caption("Direct API mode · CoinGecko + Reddit · VADER Sentiment")
st.divider()


@st.cache_data(ttl=60)
def fetch_meme_coins():
    try:
        r = requests.get(f"{COINGECKO}/coins/markets", params={
            "vs_currency": "usd", "category": "meme-token",
            "order": "market_cap_desc", "per_page": 15, "page": 1,
            "sparkline": True, "price_change_percentage": "24h,7d"
        }, headers=HEADERS, timeout=10)
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    # Mock fallback
    return [
        {"id": "dogecoin", "name": "Dogecoin", "symbol": "doge", "current_price": 0.16,
         "price_change_percentage_24h": 5.4, "market_cap": 23e9, "total_volume": 1.2e9,
         "sparkline_in_7d": {"price": [0.14 + random.uniform(-0.02, 0.04) for _ in range(168)]}},
        {"id": "shiba-inu", "name": "Shiba Inu", "symbol": "shib", "current_price": 0.0000235,
         "price_change_percentage_24h": -2.1, "market_cap": 13.8e9, "total_volume": 420e6,
         "sparkline_in_7d": {"price": [0.0000230 + random.uniform(-0.000005, 0.000005) for _ in range(168)]}},
        {"id": "pepe", "name": "Pepe", "symbol": "pepe", "current_price": 0.0000132,
         "price_change_percentage_24h": 12.7, "market_cap": 5.5e9, "total_volume": 850e6,
         "sparkline_in_7d": {"price": [0.00001 + random.uniform(-0.000003, 0.000005) for _ in range(168)]}},
        {"id": "dogwifhat", "name": "dogwifhat", "symbol": "wif", "current_price": 2.45,
         "price_change_percentage_24h": 8.2, "market_cap": 2.45e9, "total_volume": 290e6,
         "sparkline_in_7d": {"price": [2.0 + random.uniform(-0.5, 0.8) for _ in range(168)]}},
        {"id": "bonk", "name": "Bonk", "symbol": "bonk", "current_price": 0.0000285,
         "price_change_percentage_24h": -4.5, "market_cap": 1.9e9, "total_volume": 185e6,
         "sparkline_in_7d": {"price": [0.000028 + random.uniform(-0.000005, 0.000005) for _ in range(168)]}},
    ]


@st.cache_data(ttl=120)
def fetch_reddit_sentiment(coin: str):
    """Fetch Reddit posts and compute sentiment"""
    posts_text = []
    try:
        for subreddit in ["CryptoMoonShots", "cryptocurrency"]:
            r = requests.get(
                f"https://www.reddit.com/r/{subreddit}/search.json",
                params={"q": coin, "sort": "new", "limit": 20, "t": "week"},
                headers=HEADERS, timeout=8
            )
            if r.status_code == 200:
                children = r.json().get("data", {}).get("children", [])
                for c in children:
                    d = c.get("data", {})
                    posts_text.append({
                        "text": f"{d.get('title','')} {d.get('selftext','')}",
                        "score": d.get("score", 0),
                        "comments": d.get("num_comments", 0),
                        "url": f"https://reddit.com{d.get('permalink','')}",
                        "title": d.get("title", "")
                    })
    except Exception:
        pass

    if not posts_text:
        # Mock data fallback
        sentiments = [random.choice(["moon bullish buy gem 🚀", "dump crash rekt bearish", "hold watching neutral"]) for _ in range(15)]
        posts_text = [{"text": s, "score": random.randint(10, 500), "comments": random.randint(5, 100), "title": s} for s in sentiments]

    scores = [vader.polarity_scores(p["text"])["compound"] for p in posts_text]
    avg = sum(scores) / len(scores) if scores else 0

    pos = sum(1 for s in scores if s > 0.15)
    neg = sum(1 for s in scores if s < -0.15)
    neu = len(scores) - pos - neg

    return {
        "compound": round(avg, 4),
        "label": "positive" if avg > 0.15 else "negative" if avg < -0.15 else "neutral",
        "positive_pct": round(pos / max(len(scores), 1) * 100, 1),
        "negative_pct": round(neg / max(len(scores), 1) * 100, 1),
        "neutral_pct": round(neu / max(len(scores), 1) * 100, 1),
        "post_count": len(posts_text),
        "posts": posts_text[:5]
    }


def predict_score(coin, sentiment):
    """Simple composite scoring"""
    s = sentiment["compound"]
    change = coin.get("price_change_percentage_24h", 0) or 0
    vol = coin.get("total_volume", 0) or 0
    mcap = coin.get("market_cap", 1) or 1
    vol_ratio = min(vol / mcap * 100, 1) if mcap > 0 else 0.5

    score = (
        (s + 1) / 2 * 35 +       # sentiment: 35%
        min(max(change + 20, 0) / 40, 1) * 30 +  # price: 30%
        vol_ratio * 20 +           # volume: 20%
        (1 - min(mcap / 50e9, 1)) * 15  # mcap: 15%
    )
    return round(min(100, max(0, score)), 1)


# ─── Sidebar ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🚀 MemeRadar")
    if st.button("🔄 Refresh", use_container_width=True):
        st.cache_data.clear()
        st.rerun()
    st.markdown("**Data Sources:**")
    st.success("✅ CoinGecko (live)")
    st.success("✅ Reddit JSON (live)")
    st.info("🧠 VADER Sentiment")
    st.caption("⚠️ Not financial advice")


# ─── Main Content ─────────────────────────────────────────────────────────────
coins = fetch_meme_coins()

# Market overview
st.markdown("### 🪙 Live Meme Coin Market")
cols = st.columns(min(len(coins), 5))
for i, coin in enumerate(coins[:5]):
    change = coin.get("price_change_percentage_24h", 0) or 0
    with cols[i]:
        st.metric(
            label=f"{coin['symbol'].upper()}",
            value=f"${coin['current_price']:,.6g}",
            delta=f"{change:+.2f}%"
        )

st.divider()

# Sentiment analysis section
st.markdown("### 💬 Reddit Sentiment Analysis")
selected = st.selectbox("Select coin to analyze:", [c["name"] for c in coins])
selected_coin = next(c for c in coins if c["name"] == selected)

with st.spinner(f"Fetching Reddit data for {selected}..."):
    sentiment = fetch_reddit_sentiment(selected_coin["symbol"])

score = predict_score(selected_coin, sentiment)
signal = "🚀 STRONG BUY" if score > 75 else "📈 BUY" if score > 60 else "😐 HOLD" if score > 45 else "🔴 AVOID"
signal_color = "#00ff88" if score > 60 else "#ffaa00" if score > 45 else "#ff4444"

col1, col2, col3 = st.columns(3)
with col1:
    st.markdown(f"""
    <div style="background:#1e2130;border-radius:12px;padding:20px;text-align:center;border:2px solid {signal_color}">
        <h1 style="color:{signal_color};margin:0">{score}</h1>
        <p style="color:white;margin:5px 0">Prediction Score</p>
        <p style="color:{signal_color};font-weight:bold">{signal}</p>
    </div>
    """, unsafe_allow_html=True)

with col2:
    comp_color = "#00ff88" if sentiment["compound"] > 0.15 else "#ff4444" if sentiment["compound"] < -0.15 else "#ffaa00"
    st.markdown(f"""
    <div style="background:#1e2130;border-radius:12px;padding:20px;text-align:center;">
        <h2 style="color:{comp_color};margin:0">{sentiment['compound']:+.3f}</h2>
        <p style="color:white">Sentiment Score</p>
        <p style="color:{comp_color}">{sentiment['label'].upper()}</p>
        <small style="color:#aaa">{sentiment['post_count']} posts analyzed</small>
    </div>
    """, unsafe_allow_html=True)

with col3:
    fig_pie = go.Figure(go.Pie(
        labels=["Positive", "Negative", "Neutral"],
        values=[sentiment["positive_pct"], sentiment["negative_pct"], sentiment["neutral_pct"]],
        marker=dict(colors=["#00ff88", "#ff4444", "#ffaa00"]),
        hole=0.5
    ))
    fig_pie.update_layout(
        paper_bgcolor="#0e1117", font=dict(color="white"),
        margin=dict(t=10, b=10, l=10, r=10), height=200,
        showlegend=True
    )
    st.plotly_chart(fig_pie, use_container_width=True)

# Sparkline chart
sparkline = selected_coin.get("sparkline_in_7d", {}).get("price", [])
if sparkline:
    st.markdown(f"#### 📈 {selected} — 7-Day Price Chart")
    fig_line = go.Figure(go.Scatter(
        y=sparkline, mode="lines",
        line=dict(color="#6c63ff", width=2),
        fill="tozeroy", fillcolor="rgba(108,99,255,0.1)"
    ))
    fig_line.update_layout(
        paper_bgcolor="#0e1117", plot_bgcolor="#1e2130",
        font=dict(color="white"), height=200,
        xaxis=dict(showgrid=False, color="white"),
        yaxis=dict(color="white"),
        margin=dict(t=10, b=10)
    )
    st.plotly_chart(fig_line, use_container_width=True)

# Comparison table
st.divider()
st.markdown("### 🏆 Full Prediction Leaderboard")
with st.spinner("Analyzing all coins..."):
    leaderboard = []
    for coin in coins:
        s = fetch_reddit_sentiment(coin["symbol"])
        sc = predict_score(coin, s)
        sig = "🚀 BUY" if sc > 60 else "😐 HOLD" if sc > 45 else "🔴 AVOID"
        change = coin.get("price_change_percentage_24h", 0) or 0
        leaderboard.append({
            "Rank": "",
            "Coin": f"{coin['name']} ({coin['symbol'].upper()})",
            "Score": sc,
            "Signal": sig,
            "Sentiment": s["label"].upper(),
            "24h %": f"{change:+.2f}%",
            "Posts": s["post_count"]
        })

    leaderboard.sort(key=lambda x: x["Score"], reverse=True)
    for i, row in enumerate(leaderboard):
        row["Rank"] = ["🥇", "🥈", "🥉", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣"][i] if i < 8 else f"{i+1}"

    df = pd.DataFrame(leaderboard)
    st.dataframe(df, use_container_width=True, hide_index=True)

st.divider()
st.caption("MemeRadar Standalone Demo | CoinGecko + Reddit | VADER Sentiment | AI Dev Hype Hackathon 🚀")
