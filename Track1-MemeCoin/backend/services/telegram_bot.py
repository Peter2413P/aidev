"""
Telegram Alert Bot Service
Sends real-time alerts for meme coin hype spikes to your Telegram channel/group
"""

import aiohttp
import os
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")
TELEGRAM_API = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}"


class TelegramAlerter:
    def __init__(self):
        self.bot_token = TELEGRAM_BOT_TOKEN
        self.chat_id = TELEGRAM_CHAT_ID
        self.enabled = bool(self.bot_token and self.chat_id)

    async def send_message(self, text: str, parse_mode: str = "HTML") -> dict:
        """Send a message via Telegram bot"""
        if not self.enabled:
            print("[Telegram] Bot not configured. Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID in .env")
            return {"ok": False, "description": "Bot not configured"}

        async with aiohttp.ClientSession() as session:
            payload = {
                "chat_id": self.chat_id,
                "text": text,
                "parse_mode": parse_mode,
                "disable_web_page_preview": True
            }
            async with session.post(f"{TELEGRAM_API}/sendMessage", json=payload) as resp:
                return await resp.json()

    async def send_alert(self, coin_name: str, custom_message: str = "") -> dict:
        """Send a coin alert"""
        message = (
            f"🚨 <b>MEMERADAR ALERT</b> 🚨\n\n"
            f"🪙 <b>Coin:</b> {coin_name}\n"
            f"📅 <b>Time:</b> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        )
        if custom_message:
            message += f"📢 <b>Signal:</b> {custom_message}\n"
        message += "\n⚠️ <i>This is not financial advice. DYOR!</i>"
        return await self.send_message(message)

    async def send_prediction_alert(self, prediction: dict) -> dict:
        """Send a formatted prediction alert"""
        score = prediction.get("score", 0)
        signal = prediction.get("signal", "")
        coin = prediction.get("name", "Unknown")
        symbol = prediction.get("symbol", "")
        reasons = prediction.get("reasons", [])
        sentiment = prediction.get("sentiment_label", "neutral")
        change_24h = prediction.get("price_24h", 0)

        emoji = "🚀" if score > 75 else "📈" if score > 60 else "😐"

        message = (
            f"{emoji} <b>MEMERADAR PREDICTION</b> {emoji}\n\n"
            f"🪙 <b>{coin} ({symbol})</b>\n"
            f"📊 <b>Score:</b> {score}/100\n"
            f"🎯 <b>Signal:</b> {signal}\n"
            f"💬 <b>Sentiment:</b> {sentiment.upper()}\n"
            f"📉 <b>24h Change:</b> {'+' if change_24h >= 0 else ''}{change_24h:.2f}%\n\n"
            f"<b>📝 Key Reasons:</b>\n"
        )
        for r in reasons[:3]:
            message += f"  • {r}\n"

        message += f"\n⏰ {datetime.now().strftime('%Y-%m-%d %H:%M')}\n"
        message += "⚠️ <i>DYOR. Not financial advice.</i>"

        return await self.send_message(message)

    async def send_hype_spike_alert(self, coin_name: str, spike_data: dict) -> dict:
        """Alert when a hype spike is detected"""
        direction = spike_data.get("direction", "")
        delta = spike_data.get("delta", 0)
        magnitude = spike_data.get("magnitude", "")

        message = (
            f"⚡ <b>HYPE SPIKE DETECTED!</b> ⚡\n\n"
            f"🪙 <b>{coin_name}</b>\n"
            f"📡 <b>Direction:</b> {direction}\n"
            f"📊 <b>Magnitude:</b> {magnitude}\n"
            f"🔢 <b>Delta:</b> {delta:+.3f}\n"
            f"⏰ {datetime.now().strftime('%H:%M:%S')}\n\n"
            f"⚠️ <i>Not financial advice. DYOR!</i>"
        )
        return await self.send_message(message)

    async def send_startup_message(self) -> dict:
        """Send a message when the bot starts"""
        message = (
            "🤖 <b>MemeRadar Bot Started!</b>\n\n"
            "✅ Monitoring meme coins for hype spikes...\n"
            "📊 Analyzing Reddit social sentiment\n"
            "📈 Tracking CoinGecko market data\n\n"
            f"⏰ Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        )
        return await self.send_message(message)

    async def test_connection(self) -> bool:
        """Test if the bot is properly configured"""
        if not self.enabled:
            return False
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{TELEGRAM_API}/getMe") as resp:
                data = await resp.json()
                return data.get("ok", False)
