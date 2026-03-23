"""
Quick test script — verifies all components work before demo.
Run: python test_all.py
"""
import asyncio
import sys

print("=" * 55)
print("  MemeRadar — Pre-Demo System Check")
print("=" * 55)

errors = []

# ── 1. Import Check ─────────────────────────────────────────
print("\n[1/5] Checking imports...")
try:
    from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
    from textblob import TextBlob
    import aiohttp, fastapi, uvicorn, pandas, plotly, streamlit
    print("  ✅ All packages imported successfully")
except ImportError as e:
    print(f"  ❌ Import error: {e}")
    print("  → Run: pip install -r requirements.txt")
    errors.append("imports")

# ── 2. Sentiment Engine ──────────────────────────────────────
print("\n[2/5] Testing sentiment engine...")
try:
    from backend.services.sentiment_analyzer import SentimentAnalyzer
    analyzer = SentimentAnalyzer()
    test_posts = [
        {"title": "DOGE is going to the moon! 🚀 Super bullish!", "text": "", "score": 500, "num_comments": 120, "created_utc": 0},
        {"title": "This meme coin is a total scam, rekt!", "text": "", "score": 10, "num_comments": 5, "created_utc": 0},
        {"title": "Watching PEPE — neutral for now", "text": "", "score": 50, "num_comments": 20, "created_utc": 0},
    ]
    result = analyzer.analyze_posts(test_posts)
    print(f"  ✅ Sentiment engine OK — compound: {result['compound_score']:.3f}, label: {result['sentiment_label']}")
except Exception as e:
    print(f"  ❌ Sentiment error: {e}")
    errors.append("sentiment")

# ── 3. Predictor ─────────────────────────────────────────────
print("\n[3/5] Testing prediction engine...")
try:
    from backend.services.predictor import MemePredictor
    predictor = MemePredictor()
    mock_market = {
        "current_price": 0.16,
        "price_change_percentage_24h": 12.5,
        "price_change_percentage_7d_in_currency": 30.0,
        "total_volume": 1_200_000_000,
        "market_cap": 22_000_000_000
    }
    mock_sentiment = {
        "compound_score": 0.45,
        "sentiment_label": "positive",
        "mention_momentum": 0.4,
        "total_engagement": 8500,
        "hype_spikes": [{"title": "DOGE mooning", "engagement": 600, "sentiment": 0.8}]
    }
    pred = predictor.predict("Dogecoin", "DOGE", mock_market, mock_sentiment, [], 45)
    print(f"  ✅ Predictor OK — Score: {pred['score']}/100, Signal: {pred['signal']}")
except Exception as e:
    print(f"  ❌ Predictor error: {e}")
    errors.append("predictor")

# ── 4. CoinGecko API ─────────────────────────────────────────
print("\n[4/5] Testing CoinGecko API...")
async def test_coingecko():
    try:
        from backend.services.data_fetcher import DataFetcher
        fetcher = DataFetcher()
        data = await fetcher.get_meme_market_data()
        await fetcher.close()
        if data:
            print(f"  ✅ CoinGecko OK — {len(data)} meme coins fetched (top: {data[0].get('name','?')})")
        else:
            print("  ⚠️  CoinGecko returned empty — using mock data (rate limit?)")
    except Exception as e:
        print(f"  ❌ CoinGecko error: {e}")
        errors.append("coingecko")

asyncio.run(test_coingecko())

# ── 5. Reddit Public API ──────────────────────────────────────
print("\n[5/5] Testing Reddit public API...")
async def test_reddit():
    try:
        from backend.services.data_fetcher import DataFetcher
        fetcher = DataFetcher()
        posts = await fetcher.get_reddit_posts("DOGE", limit=5)
        await fetcher.close()
        if posts:
            print(f"  ✅ Reddit OK — {len(posts)} posts fetched")
        else:
            print("  ⚠️  Reddit returned empty — using mock data")
    except Exception as e:
        print(f"  ❌ Reddit error: {e}")
        errors.append("reddit")

asyncio.run(test_reddit())

# ── Summary ───────────────────────────────────────────────────
print("\n" + "=" * 55)
if not errors:
    print("  🎉 ALL CHECKS PASSED — Ready for demo!")
    print("\n  Start options:")
    print("  [QUICK]  streamlit run demo_standalone.py")
    print("  [FULL]   run.bat")
    print("  [API]    cd backend && python main.py")
else:
    print(f"  ⚠️  {len(errors)} issue(s) found: {', '.join(errors)}")
    print("  Fix issues above, then re-run this test.")
print("=" * 55)
