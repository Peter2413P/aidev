"""
MemeRadar - Streamlit Dashboard (MAIN DEMO)
The primary live dashboard for hackathon presentation.
Run with: streamlit run streamlit_app.py
"""

import streamlit as st
import requests
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime
import time

# ─── Page Configuration ────────────────────────────────────────────────────────
st.set_page_config(
    page_title="🚀 MemeRadar - Meme Coin Predictor",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded"
)

API_BASE = "http://localhost:8000"

# ─── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .main { background-color: #0e1117; }
    .stMetric { background: #1e2130; border-radius: 12px; padding: 15px; border: 1px solid #2d3446; }
    .coin-card { background: #1e2130; border-radius: 16px; padding: 20px; margin: 10px 0;
                 border: 1px solid #2d3446; transition: all 0.3s; }
    .bullish { border-left: 4px solid #00ff88; }
    .bearish { border-left: 4px solid #ff4444; }
    .neutral { border-left: 4px solid #ffaa00; }
    .signal-buy { color: #00ff88; font-weight: bold; font-size: 1.2em; }
    .signal-sell { color: #ff4444; font-weight: bold; font-size: 1.2em; }
    .signal-hold { color: #ffaa00; font-weight: bold; font-size: 1.2em; }
    .hype-bar { background: linear-gradient(90deg, #ff4444, #ffaa00, #00ff88);
                border-radius: 10px; height: 20px; }
    h1 { color: #ffffff; }
    .stTabs [data-baseweb="tab"] { color: #aaaaaa; }
    .stTabs [aria-selected="true"] { color: #ffffff; border-bottom: 2px solid #6c63ff; }
</style>
""", unsafe_allow_html=True)


# ─── Helper Functions ──────────────────────────────────────────────────────────

def fetch_api(endpoint: str):
    """Fetch data from FastAPI backend"""
    try:
        resp = requests.get(f"{API_BASE}{endpoint}", timeout=15)
        if resp.status_code == 200:
            return resp.json()
    except requests.ConnectionError:
        st.error("⚠️ Backend not running! Start with: `cd backend && python main.py`")
    except Exception as e:
        st.error(f"API Error: {e}")
    return None


def get_signal_color(signal: str) -> str:
    if "BUY" in signal:
        return "#00ff88"
    elif "AVOID" in signal or "CAUTION" in signal:
        return "#ff4444"
    return "#ffaa00"


def format_price(price: float) -> str:
    if price is None:
        return "N/A"
    if price < 0.000001:
        return f"${price:.10f}"
    elif price < 0.001:
        return f"${price:.7f}"
    elif price < 1:
        return f"${price:.5f}"
    else:
        return f"${price:,.4f}"


def format_large_number(num: float) -> str:
    if num is None:
        return "N/A"
    if num >= 1e9:
        return f"${num/1e9:.2f}B"
    elif num >= 1e6:
        return f"${num/1e6:.2f}M"
    elif num >= 1e3:
        return f"${num/1e3:.2f}K"
    return f"${num:.2f}"


def sentiment_badge(label: str) -> str:
    colors = {"positive": "#00ff88", "negative": "#ff4444", "neutral": "#ffaa00"}
    icons = {"positive": "📈", "negative": "📉", "neutral": "😐"}
    color = colors.get(label, "#aaaaaa")
    icon = icons.get(label, "❓")
    return f'<span style="color:{color}; font-weight:bold">{icon} {label.upper()}</span>'


# ─── Sidebar ───────────────────────────────────────────────────────────────────

with st.sidebar:
    st.markdown("## 🚀 MemeRadar")
    st.markdown("*Real-time Meme Coin Intelligence*")
    st.divider()

    auto_refresh = st.toggle("🔄 Auto-Refresh (30s)", value=False)
    if st.button("🔃 Refresh Now", use_container_width=True):
        st.rerun()

    st.divider()
    st.markdown("### 🎯 Data Sources")
    st.success("✅ CoinGecko API")
    st.success("✅ Reddit (no key needed)")
    st.info("📱 Telegram Alerts")

    st.divider()
    st.markdown("### ⚡ Quick Search")
    search_coin = st.text_input("Search coin sentiment", placeholder="e.g. DOGE, PEPE")
    if search_coin and st.button("Analyze", use_container_width=True):
        st.session_state["search_coin"] = search_coin

    st.divider()
    st.caption(f"Last update: {datetime.now().strftime('%H:%M:%S')}")
    st.caption("⚠️ Not financial advice. DYOR!")


# ─── Header ────────────────────────────────────────────────────────────────────

col_logo, col_title = st.columns([1, 8])
with col_logo:
    st.markdown("# 🚀")
with col_title:
    st.markdown("# MemeRadar — Meme Coin Trend Predictor")
    st.caption("Real-time social analytics · Sentiment analysis · Trend prediction")

st.divider()


# ─── Hype Meter ────────────────────────────────────────────────────────────────

st.markdown("### 🌡️ Market Hype Meter")
hype_data = fetch_api("/api/hype-meter")

if hype_data and hype_data.get("status") == "success":
    hype_score = hype_data.get("hype_score", 50)
    mood = hype_data.get("market_mood", "😐 NEUTRAL")
    sentiment_breakdown = hype_data.get("sentiment_breakdown", {})

    col1, col2, col3, col4, col5 = st.columns(5)
    with col1:
        st.metric("🌡️ Hype Score", f"{hype_score}/100",
                  delta=f"{'🔥 HOT' if hype_score > 70 else '📊 TRACKING'}")
    with col2:
        st.metric("🎭 Market Mood", mood)
    with col3:
        pct = sentiment_breakdown.get("sentiment_percentage", {})
        st.metric("📈 Positive Posts", f"{pct.get('positive', 0):.0f}%")
    with col4:
        st.metric("📉 Negative Posts", f"{pct.get('negative', 0):.0f}%")
    with col5:
        st.metric("💬 Posts Analyzed", sentiment_breakdown.get("total_posts_analyzed", 0))

    # Hype gauge
    fig_gauge = go.Figure(go.Indicator(
        mode="gauge+number+delta",
        value=hype_score,
        domain={"x": [0, 1], "y": [0, 1]},
        title={"text": "Market Hype Score", "font": {"color": "white"}},
        gauge={
            "axis": {"range": [0, 100], "tickcolor": "white"},
            "bar": {"color": "#6c63ff"},
            "bgcolor": "#1e2130",
            "bordercolor": "#2d3446",
            "steps": [
                {"range": [0, 30], "color": "#2d1b1b"},
                {"range": [30, 60], "color": "#2d2b1b"},
                {"range": [60, 85], "color": "#1b2d1b"},
                {"range": [85, 100], "color": "#0d3b1b"},
            ],
            "threshold": {
                "line": {"color": "#00ff88", "width": 4},
                "thickness": 0.75,
                "value": 70
            }
        }
    ))
    fig_gauge.update_layout(
        paper_bgcolor="#0e1117",
        font={"color": "white"},
        height=220,
        margin=dict(t=40, b=10, l=30, r=30)
    )
    st.plotly_chart(fig_gauge, use_container_width=True)
else:
    st.info("Hype meter loading... (Start backend with `cd backend && python main.py`)")


# ─── Main Tabs ─────────────────────────────────────────────────────────────────

tab1, tab2, tab3, tab4 = st.tabs([
    "🪙 Market Overview", "🔮 Predictions", "💬 Social Sentiment", "📡 Trending"
])


# ─────────────────────────────────── TAB 1: MARKET ────────────────────────────
with tab1:
    st.markdown("### 🪙 Top Meme Coins — Live Market Data")
    market_data = fetch_api("/api/market")

    if market_data and market_data.get("status") == "success":
        coins = market_data.get("data", [])

        if coins:
            # Build DataFrame
            df = pd.DataFrame([{
                "Coin": f"{c.get('name')} ({c.get('symbol', '').upper()})",
                "Price": c.get("current_price", 0),
                "24h %": c.get("price_change_percentage_24h", 0),
                "7d %": c.get("price_change_percentage_7d_in_currency", 0),
                "Market Cap": c.get("market_cap", 0),
                "Volume": c.get("total_volume", 0),
            } for c in coins if c])

            # Metrics row
            col_m1, col_m2, col_m3 = st.columns(3)
            with col_m1:
                gainers = len([c for c in coins if (c.get("price_change_percentage_24h") or 0) > 0])
                st.metric("📈 Gainers Today", gainers, delta=f"out of {len(coins)}")
            with col_m2:
                avg_change = sum(c.get("price_change_percentage_24h", 0) or 0 for c in coins) / max(len(coins), 1)
                st.metric("📊 Avg 24h Change", f"{avg_change:+.2f}%")
            with col_m3:
                total_vol = sum(c.get("total_volume", 0) or 0 for c in coins)
                st.metric("💹 Total Volume", format_large_number(total_vol))

            st.divider()

            # Coin cards
            cols = st.columns(2)
            for i, coin in enumerate(coins[:8]):
                change_24h = coin.get("price_change_percentage_24h", 0) or 0
                card_class = "bullish" if change_24h > 0 else "bearish"
                arrow = "▲" if change_24h > 0 else "▼"
                color = "#00ff88" if change_24h > 0 else "#ff4444"

                with cols[i % 2]:
                    st.markdown(f"""
                    <div class="coin-card {card_class}">
                        <div style="display:flex; justify-content:space-between; align-items:center">
                            <div>
                                <h4 style="margin:0;color:white">{coin.get('name')} 
                                    <span style="color:#aaa;font-size:0.8em">({coin.get('symbol','').upper()})</span>
                                </h4>
                                <p style="margin:5px 0;font-size:1.3em;color:white">{format_price(coin.get('current_price'))}</p>
                            </div>
                            <div style="text-align:right">
                                <p style="color:{color};font-size:1.1em;font-weight:bold;margin:0">{arrow} {abs(change_24h):.2f}%</p>
                                <p style="color:#aaa;font-size:0.8em;margin:0">24h</p>
                            </div>
                        </div>
                        <div style="display:flex;gap:20px;margin-top:8px">
                            <span style="color:#aaa;font-size:0.85em">MCap: {format_large_number(coin.get('market_cap'))}</span>
                            <span style="color:#aaa;font-size:0.85em">Vol: {format_large_number(coin.get('total_volume'))}</span>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)

            st.divider()

            # 24h Change Bar Chart
            st.markdown("#### 📊 24h Price Change Comparison")
            df_chart = df[df["24h %"].notna()].sort_values("24h %", ascending=True)
            fig_bar = px.bar(
                df_chart, x="24h %", y="Coin",
                orientation="h",
                color="24h %",
                color_continuous_scale=["#ff4444", "#ffaa00", "#00ff88"],
                title="24h % Change — Meme Coins"
            )
            fig_bar.update_layout(
                paper_bgcolor="#0e1117", plot_bgcolor="#1e2130",
                font={"color": "white"}, height=350,
                coloraxis_showscale=False
            )
            st.plotly_chart(fig_bar, use_container_width=True)

    else:
        st.info("Market data loading... make sure backend is running.")


# ─────────────────────────────────── TAB 2: PREDICTIONS ──────────────────────
with tab2:
    st.markdown("### 🔮 AI Prediction Scores — Meme Coins")
    st.caption("Multi-factor model: Sentiment (30%) + Mentions (20%) + Price (20%) + Volume (15%) + Market Cap (10%) + Velocity (5%)")

    if st.button("⚡ Generate Predictions", use_container_width=True, type="primary"):
        with st.spinner("Analyzing social signals + market data..."):
            pred_data = fetch_api("/api/predictions")

        if pred_data and pred_data.get("status") == "success":
            predictions = pred_data.get("predictions", [])
            st.session_state["predictions"] = predictions
            st.success(f"✅ Analyzed {len(predictions)} meme coins!")

    predictions = st.session_state.get("predictions", [])

    if predictions:
        # Top pick callout
        top = predictions[0]
        st.markdown(f"""
        <div style="background:linear-gradient(135deg,#1a1a2e,#16213e);border-radius:16px;
                    padding:20px;border:2px solid #6c63ff;margin-bottom:20px">
            <h3 style="color:#6c63ff;margin:0">🏆 Top Pick This Hour</h3>
            <h2 style="color:white;margin:5px 0">{top.get('name')} ({top.get('symbol')})</h2>
            <p style="color:#00ff88;font-size:1.3em;margin:0">{top.get('signal')} — Score: {top.get('score')}/100</p>
            <p style="color:#aaa;margin:5px 0">{top.get('recommendation','')}</p>
        </div>
        """, unsafe_allow_html=True)

        # Score comparison chart
        fig_scores = go.Figure(go.Bar(
            x=[p["symbol"] for p in predictions],
            y=[p["score"] for p in predictions],
            marker=dict(
                color=[p["score"] for p in predictions],
                colorscale=[[0, "#ff4444"], [0.5, "#ffaa00"], [1, "#00ff88"]],
                showscale=True,
                colorbar=dict(title="Score", tickfont=dict(color="white"))
            ),
            text=[f"{p['score']}" for p in predictions],
            textposition="outside",
        ))
        fig_scores.update_layout(
            title="Prediction Scores — All Tracked Coins",
            paper_bgcolor="#0e1117", plot_bgcolor="#1e2130",
            font={"color": "white"}, height=300,
            xaxis=dict(color="white"), yaxis=dict(range=[0, 110], color="white")
        )
        st.plotly_chart(fig_scores, use_container_width=True)

        # Detailed prediction cards
        st.markdown("#### 📋 Detailed Predictions")
        for pred in predictions:
            score = pred.get("score", 0)
            with st.expander(
                f"{'🟢' if score > 60 else '🟡' if score > 40 else '🔴'} "
                f"{pred.get('name')} ({pred.get('symbol')}) — Score: {score}/100 | {pred.get('signal')}"
            ):
                c1, c2, c3 = st.columns(3)
                with c1:
                    st.metric("Score", f"{score}/100")
                    st.metric("Signal", pred.get("signal", ""))
                with c2:
                    st.metric("Confidence", pred.get("confidence", ""))
                    st.metric("24h Change", f"{pred.get('price_24h', 0):+.2f}%")
                with c3:
                    st.metric("Posts Analyzed", pred.get("post_count", 0))
                    st.metric("Sentiment", pred.get("sentiment_label", "").upper())

                # Factor breakdown radar
                factors = pred.get("factor_scores", {})
                if factors:
                    categories = ["Sentiment", "Mentions", "Price", "Volume", "Market Cap", "Velocity"]
                    values = [
                        factors.get("sentiment", 0),
                        factors.get("mention_momentum", 0),
                        factors.get("price_momentum", 0),
                        factors.get("volume_surge", 0),
                        factors.get("market_cap", 0),
                        factors.get("trend_velocity", 0),
                    ]
                    fig_radar = go.Figure(go.Scatterpolar(
                        r=values + [values[0]],
                        theta=categories + [categories[0]],
                        fill="toself",
                        fillcolor="rgba(108, 99, 255, 0.2)",
                        line=dict(color="#6c63ff", width=2)
                    ))
                    fig_radar.update_layout(
                        polar=dict(
                            radialaxis=dict(range=[0, 100], color="white"),
                            angularaxis=dict(color="white"),
                            bgcolor="#1e2130"
                        ),
                        paper_bgcolor="#0e1117",
                        font=dict(color="white"),
                        height=280,
                        margin=dict(t=20, b=20)
                    )
                    st.plotly_chart(fig_radar, use_container_width=True)

                st.markdown("**📝 Key Reasons:**")
                for reason in pred.get("reasons", []):
                    st.markdown(f"- {reason}")

                if pred.get("hype_spikes"):
                    st.markdown("**⚡ Hype Spikes Detected:**")
                    for spike in pred["hype_spikes"]:
                        st.info(f"🔥 {spike.get('title','')[:80]}... | Engagement: {spike.get('engagement', 0):,}")
    else:
        st.info("Click 'Generate Predictions' to run the analysis!")


# ─────────────────────────────────── TAB 3: SENTIMENT ─────────────────────────
with tab3:
    st.markdown("### 💬 Social Sentiment Analysis")

    coin_to_analyze = st.text_input(
        "Enter coin name or symbol to analyze Reddit sentiment",
        value=st.session_state.get("search_coin", "DOGE"),
        placeholder="DOGE, PEPE, SHIB, WIF..."
    )

    if st.button("🔍 Analyze Sentiment", type="primary"):
        with st.spinner(f"Scraping Reddit for '{coin_to_analyze}' mentions..."):
            data = fetch_api(f"/api/social/{coin_to_analyze}")

        if data and data.get("status") == "success":
            sentiment = data.get("sentiment", {})
            compound = sentiment.get("compound_score", 0)
            pct = sentiment.get("sentiment_percentage", {})

            # Main sentiment display
            color = "#00ff88" if compound > 0.15 else "#ff4444" if compound < -0.15 else "#ffaa00"
            label = sentiment.get("sentiment_label", "neutral").upper()

            st.markdown(f"""
            <div style="text-align:center;background:#1e2130;border-radius:16px;padding:30px;
                        border:2px solid {color};margin:10px 0">
                <h1 style="color:{color};margin:0">{compound:+.3f}</h1>
                <h3 style="color:white;margin:5px 0">Overall Sentiment: {label}</h3>
                <p style="color:#aaa">{data.get('post_count', 0)} Reddit posts analyzed</p>
            </div>
            """, unsafe_allow_html=True)

            # Sentiment breakdown pie
            c1, c2 = st.columns(2)
            with c1:
                fig_pie = go.Figure(go.Pie(
                    labels=["Positive", "Negative", "Neutral"],
                    values=[pct.get("positive", 0), pct.get("negative", 0), pct.get("neutral", 0)],
                    marker=dict(colors=["#00ff88", "#ff4444", "#ffaa00"]),
                    hole=0.4
                ))
                fig_pie.update_layout(
                    paper_bgcolor="#0e1117", font=dict(color="white"),
                    title=f"Sentiment Distribution — {coin_to_analyze}",
                    height=300
                )
                st.plotly_chart(fig_pie, use_container_width=True)

            with c2:
                st.metric("📈 Positive Posts", f"{pct.get('positive', 0):.1f}%")
                st.metric("📉 Negative Posts", f"{pct.get('negative', 0):.1f}%")
                st.metric("😐 Neutral Posts", f"{pct.get('neutral', 0):.1f}%")
                st.metric("💬 Total Engagement", f"{sentiment.get('total_engagement', 0):,}")
                st.metric("📊 Mention Momentum", f"{sentiment.get('mention_momentum', 0):.3f}")

            # Hype spikes
            spikes = sentiment.get("hype_spikes", [])
            if spikes:
                st.markdown("#### ⚡ Hype Spike Posts Detected")
                for spike in spikes:
                    st.markdown(f"""
                    <div class="coin-card bullish">
                        <p style="color:white;margin:0"><b>{spike.get('title','')[:100]}</b></p>
                        <span style="color:#aaa">Engagement: {spike.get('engagement',0):,} | 
                        Sentiment: {spike.get('sentiment',0):+.3f}</span>
                    </div>
                    """, unsafe_allow_html=True)
        else:
            st.warning("Could not fetch sentiment data. Make sure backend is running.")


# ─────────────────────────────────── TAB 4: TRENDING ─────────────────────────
with tab4:
    st.markdown("### 📡 Trending Meme Coins — CoinGecko")
    trend_data = fetch_api("/api/trending")

    if trend_data and trend_data.get("status") == "success":
        trending = trend_data.get("data", [])

        if trending:
            st.markdown(f"**{len(trending)} coins trending now on CoinGecko**")

            # Highlight meme coins
            meme_coins = [c for c in trending if c.get("is_meme")]
            other_coins = [c for c in trending if not c.get("is_meme")]

            if meme_coins:
                st.markdown("#### 🐸 Meme Coins in Today's Trending")
                cols = st.columns(min(len(meme_coins), 4))
                for i, coin in enumerate(meme_coins[:4]):
                    with cols[i]:
                        st.markdown(f"""
                        <div class="coin-card bullish" style="text-align:center">
                            <h4 style="color:#6c63ff;margin:0">{coin.get('symbol','')}</h4>
                            <p style="color:white;margin:5px 0">{coin.get('name','')}</p>
                            <p style="color:#aaa;margin:0;font-size:0.8em">Rank #{coin.get('market_cap_rank','?')}</p>
                            <p style="color:#00ff88;margin:0">🔥 Trending</p>
                        </div>
                        """, unsafe_allow_html=True)

            # All trending table
            st.markdown("#### 📊 All Trending Coins")
            df_trend = pd.DataFrame([{
                "Name": c.get("name", ""),
                "Symbol": c.get("symbol", "").upper(),
                "MCap Rank": c.get("market_cap_rank", "?"),
                "Is Meme?": "🐸 Yes" if c.get("is_meme") else "No",
                "Trend Score": c.get("score", 0),
            } for c in trending])

            st.dataframe(
                df_trend.style.apply(
                    lambda x: ["background-color: #1a2e1a" if "Yes" in str(v) else "" for v in x],
                    axis=1
                ),
                use_container_width=True,
                hide_index=True
            )
    else:
        st.info("Trending data loading...")


# ─── Auto-refresh ──────────────────────────────────────────────────────────────
if auto_refresh:
    time.sleep(30)
    st.rerun()

# ─── Footer ────────────────────────────────────────────────────────────────────
st.divider()
st.markdown(
    "<div style='text-align:center;color:#555'>MemeRadar v1.0 | "
    "Data: CoinGecko + Reddit | "
    "AI: VADER + TextBlob | "
    "Built for AI Dev Hype Hackathon 🚀</div>",
    unsafe_allow_html=True
)
