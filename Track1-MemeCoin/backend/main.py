"""
Meme Coin Trend Predictor - FastAPI Backend
Hackathon Track 1: Crypto & Trend Intelligence
"""

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import asyncio
import json
from datetime import datetime
from typing import List

from services.data_fetcher import DataFetcher
from services.sentiment_analyzer import SentimentAnalyzer
from services.predictor import MemePredictor
from services.telegram_bot import TelegramAlerter

app = FastAPI(
    title="MemeRadar - Meme Coin Trend Predictor",
    description="Real-time meme coin prediction using social media analytics",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

fetcher = DataFetcher()
analyzer = SentimentAnalyzer()
predictor = MemePredictor()
telegram = TelegramAlerter()

active_connections: List[WebSocket] = []


@app.get("/")
async def root():
    return {"message": "MemeRadar API is live 🚀", "timestamp": datetime.now().isoformat()}


@app.get("/api/trending")
async def get_trending_coins():
    """Get trending meme coins from CoinGecko"""
    try:
        trending = await fetcher.get_trending_meme_coins()
        return {"status": "success", "data": trending, "timestamp": datetime.now().isoformat()}
    except Exception as e:
        return JSONResponse(status_code=500, content={"status": "error", "message": str(e)})


@app.get("/api/market")
async def get_market_data():
    """Get meme coin market data (top 20 meme coins)"""
    try:
        market = await fetcher.get_meme_market_data()
        return {"status": "success", "data": market, "timestamp": datetime.now().isoformat()}
    except Exception as e:
        return JSONResponse(status_code=500, content={"status": "error", "message": str(e)})


@app.get("/api/social/{coin_name}")
async def get_social_sentiment(coin_name: str):
    """Get Reddit social sentiment for a specific coin"""
    try:
        posts = await fetcher.get_reddit_posts(coin_name)
        sentiment = analyzer.analyze_posts(posts)
        return {
            "status": "success",
            "coin": coin_name,
            "sentiment": sentiment,
            "post_count": len(posts),
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        return JSONResponse(status_code=500, content={"status": "error", "message": str(e)})


@app.get("/api/predictions")
async def get_predictions():
    """Get prediction scores for top meme coins"""
    try:
        market_data = await fetcher.get_meme_market_data()
        predictions = []

        for coin in market_data[:10]:
            coin_id = coin.get("id", "")
            coin_name = coin.get("name", "")
            symbol = coin.get("symbol", "").upper()

            posts = await fetcher.get_reddit_posts(symbol)
            sentiment = analyzer.analyze_posts(posts)
            price_history = await fetcher.get_price_history(coin_id, days=7)

            prediction = predictor.predict(
                coin_name=coin_name,
                symbol=symbol,
                market_data=coin,
                sentiment=sentiment,
                price_history=price_history,
                post_count=len(posts)
            )
            predictions.append(prediction)

        predictions.sort(key=lambda x: x["score"], reverse=True)
        return {
            "status": "success",
            "predictions": predictions,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        return JSONResponse(status_code=500, content={"status": "error", "message": str(e)})


@app.get("/api/hype-meter")
async def get_hype_meter():
    """Get overall crypto meme hype score"""
    try:
        posts = await fetcher.get_reddit_posts("meme coin crypto")
        sentiment = analyzer.analyze_posts(posts)
        hype_score = predictor.calculate_hype_score(sentiment)

        return {
            "status": "success",
            "hype_score": hype_score,
            "market_mood": "🔥 HYPED" if hype_score > 70 else "📈 BULLISH" if hype_score > 50 else "😐 NEUTRAL" if hype_score > 30 else "📉 BEARISH",
            "sentiment_breakdown": sentiment,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        return JSONResponse(status_code=500, content={"status": "error", "message": str(e)})


@app.post("/api/alert/{coin_name}")
async def send_alert(coin_name: str, message: str = ""):
    """Send Telegram alert for a coin"""
    try:
        result = await telegram.send_alert(coin_name, message)
        return {"status": "success", "message": "Alert sent!", "result": result}
    except Exception as e:
        return JSONResponse(status_code=500, content={"status": "error", "message": str(e)})


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    active_connections.append(websocket)
    try:
        while True:
            try:
                market_data = await fetcher.get_meme_market_data()
                top5 = market_data[:5] if market_data else []
                live_data = {
                    "type": "live_update",
                    "timestamp": datetime.now().isoformat(),
                    "coins": [
                        {
                            "name": c.get("name"),
                            "symbol": c.get("symbol", "").upper(),
                            "price": c.get("current_price"),
                            "change_24h": c.get("price_change_percentage_24h"),
                            "volume": c.get("total_volume"),
                            "market_cap": c.get("market_cap"),
                            "image": c.get("image")
                        }
                        for c in top5
                    ]
                }
                await websocket.send_json(live_data)
            except Exception:
                pass
            await asyncio.sleep(30)
    except WebSocketDisconnect:
        active_connections.remove(websocket)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
