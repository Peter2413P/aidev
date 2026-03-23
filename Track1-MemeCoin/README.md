# 🚀 MemeRadar — Meme Coin Trend Predictor

> **AI Dev Hype Hackathon | Track 1: Crypto & Trend Intelligence**

A real-time meme coin prediction system that analyzes social media trends and predicts potential growth using multi-factor scoring.

---

## 🏗️ Project Structure

```
Track1-MemeCoin/
│
├── backend/                    ← FastAPI backend (full version)
│   ├── main.py                 ← API server with WebSocket live updates
│   ├── requirements.txt
│   ├── .env.example            ← Copy to .env and fill credentials
│   └── services/
│       ├── data_fetcher.py     ← CoinGecko + Reddit (no key needed)
│       ├── sentiment_analyzer.py ← VADER + TextBlob + crypto lexicon
│       ├── predictor.py        ← Multi-factor scoring model
│       └── telegram_bot.py     ← Real-time alerts
│
├── streamlit_app.py            ← Full dashboard (requires backend)
├── demo_standalone.py          ← 🌟 Standalone demo (no backend needed)
├── requirements.txt            ← All dependencies
├── run.bat                     ← One-click startup (Windows)
└── test_all.py                 ← Pre-demo system check
```

---

## ⚡ Quick Start (Recommended for Hackathon Demo)

### Option A — Standalone Mode (Fastest, no backend needed)
```bash
pip install -r requirements.txt
streamlit run demo_standalone.py
```

### Option B — Full Stack Mode
```bash
# Terminal 1: Start backend
cd backend
pip install -r requirements.txt
python main.py

# Terminal 2: Start dashboard
streamlit run streamlit_app.py
```

### Option C — One Click (Windows)
```
Double-click run.bat
```

---

## 🧠 How It Works

### Data Sources (All Free, No Keys Required)
| Source | What We Fetch | Auth Needed? |
|--------|--------------|-------------|
| **CoinGecko API** | Live prices, market cap, volume, 7d sparklines | ❌ No |
| **Reddit Public JSON** | Posts, comments, engagement, sentiment | ❌ No |
| **Telegram Bot API** | Send alerts to your phone | ✅ Free bot token |

### Prediction Model — Multi-Factor Scoring

```
Final Score (0–100) = Weighted combination of:

  Sentiment Score      (30%) — VADER + TextBlob compound score
  Mention Momentum     (20%) — Post volume, recency, hype spikes
  Price Momentum       (20%) — 24h and 7d price change analysis
  Volume Surge         (15%) — Volume / Market Cap ratio
  Market Cap           (10%) — Smaller cap = higher upside potential
  Trend Velocity        (5%) — Rate of price change over 7 days
```

### Sentiment Analysis Pipeline
```
Reddit Post Text
      ↓
   Clean Text (remove URLs, normalize)
      ↓
   VADER Analysis (with crypto-boosted lexicon)
      ↓
   TextBlob Subjectivity
      ↓
   Crypto Keyword Detection (moon/dump/rug/gem...)
      ↓
   Emoji Sentiment Boost (🚀/📉/💎...)
      ↓
   Engagement-weighted average
      ↓
   Compound Score (-1.0 to +1.0)
```

### Signals
| Score | Signal | Meaning |
|-------|--------|---------|
| 75–100 | 🚀 STRONG BUY | Strong social + price momentum |
| 60–74 | 📈 BUY | Positive signals, watch closely |
| 45–59 | 😐 HOLD/WATCH | Mixed signals |
| 30–44 | ⚠️ CAUTION | Weak momentum |
| 0–29 | 🔴 AVOID | Negative signals detected |

---

## 📱 Telegram Alerts Setup

1. Open Telegram → search **@BotFather** → `/newbot`
2. Copy the token → paste in `backend/.env`:
   ```
   TELEGRAM_BOT_TOKEN=your_token_here
   TELEGRAM_CHAT_ID=your_chat_id_here
   ```
3. Get Chat ID: Visit `https://api.telegram.org/bot<TOKEN>/getUpdates`

---

## 🔌 API Endpoints (Full Mode)

| Endpoint | Description |
|----------|------------|
| `GET /api/market` | Top 20 meme coins live data |
| `GET /api/trending` | CoinGecko trending coins |
| `GET /api/social/{coin}` | Reddit sentiment for a coin |
| `GET /api/predictions` | Prediction scores for top 10 coins |
| `GET /api/hype-meter` | Overall market hype score |
| `POST /api/alert/{coin}` | Send Telegram alert |
| `WS /ws` | WebSocket live price feed |
| `GET /docs` | Interactive API documentation |

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend API | FastAPI + Uvicorn |
| Dashboard | Streamlit + Plotly |
| Sentiment NLP | VADER + TextBlob |
| Market Data | CoinGecko REST API |
| Social Data | Reddit Public JSON API |
| Alerts | Telegram Bot API |
| Async HTTP | aiohttp |

---

## 🏆 Hackathon Checklist

- [x] Social media integration (Reddit — no API key)
- [x] Sentiment analysis (VADER + TextBlob + Crypto lexicon)
- [x] Trend tracking (Mention momentum + spike detection)
- [x] Hype cycle identification (Engagement-weighted scoring)
- [x] Price movement prediction (Multi-factor scoring model)
- [x] Live dashboard (Streamlit + Plotly charts)
- [x] Real-time alerts (Telegram bot integration)
- [x] WebSocket live updates

---

> ⚠️ **Disclaimer:** This tool is for educational/demo purposes only. Not financial advice. Always DYOR (Do Your Own Research).
