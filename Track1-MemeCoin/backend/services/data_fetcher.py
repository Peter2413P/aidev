"""
Data Fetcher Service
Fetches data from CoinGecko API and Reddit public JSON (no auth needed)
"""

import aiohttp
import asyncio
import json
from typing import List, Dict, Any, Optional
from datetime import datetime
import os
from dotenv import load_dotenv

load_dotenv()

COINGECKO_BASE = "https://api.coingecko.com/api/v3"
REDDIT_BASE = "https://www.reddit.com"

# Meme coin subreddits to monitor (no API key needed)
MEME_SUBREDDITS = [
    "dogecoin", "SHIBArmy", "CryptoMoonShots",
    "memecoin", "cryptocurrency", "altcoin", "pepe"
]

# Known meme coins for filtering
MEME_KEYWORDS = [
    "doge", "shib", "pepe", "floki", "bonk", "wojak",
    "inu", "elon", "moon", "rocket", "meme", "chad",
    "dogwifhat", "wif", "brett", "popcat", "neiro", "pnut"
]

HEADERS = {
    "User-Agent": "MemeRadar-HackathonBot/1.0 (Trend Analysis Tool)"
}


class DataFetcher:
    def __init__(self):
        self.session: Optional[aiohttp.ClientSession] = None
        self._cache = {}
        self._cache_ttl = 60  # seconds

    async def _get_session(self):
        if self.session is None or self.session.closed:
            self.session = aiohttp.ClientSession(headers=HEADERS)
        return self.session

    async def _fetch(self, url: str, params: Dict = None) -> Any:
        """Generic fetch with error handling"""
        session = await self._get_session()
        try:
            async with session.get(url, params=params, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                if resp.status == 200:
                    return await resp.json()
                elif resp.status == 429:
                    print(f"Rate limited on {url}, waiting...")
                    await asyncio.sleep(2)
                    return None
                else:
                    print(f"HTTP {resp.status} for {url}")
                    return None
        except Exception as e:
            print(f"Fetch error for {url}: {e}")
            return None

    # ─── COINGECKO METHODS ─────────────────────────────────────────────────────

    async def get_trending_meme_coins(self) -> List[Dict]:
        """Get CoinGecko trending coins and filter for meme coins"""
        data = await self._fetch(f"{COINGECKO_BASE}/search/trending")
        if not data:
            return self._mock_trending()

        coins = data.get("coins", [])
        meme_trending = []

        for item in coins:
            coin = item.get("item", {})
            name = coin.get("name", "").lower()
            symbol = coin.get("symbol", "").lower()

            # Check if it's a meme coin
            is_meme = any(kw in name or kw in symbol for kw in MEME_KEYWORDS)

            meme_trending.append({
                "id": coin.get("id"),
                "name": coin.get("name"),
                "symbol": coin.get("symbol", "").upper(),
                "market_cap_rank": coin.get("market_cap_rank"),
                "thumb": coin.get("thumb"),
                "is_meme": is_meme,
                "score": coin.get("score", 0),
                "price_btc": coin.get("price_btc", 0)
            })

        return meme_trending

    async def get_meme_market_data(self) -> List[Dict]:
        """Get top meme coins by market cap using CoinGecko category"""
        data = await self._fetch(
            f"{COINGECKO_BASE}/coins/markets",
            params={
                "vs_currency": "usd",
                "category": "meme-token",
                "order": "market_cap_desc",
                "per_page": 20,
                "page": 1,
                "sparkline": True,
                "price_change_percentage": "1h,24h,7d"
            }
        )
        if not data:
            return self._mock_market_data()
        return data

    async def get_price_history(self, coin_id: str, days: int = 7) -> List[List]:
        """Get price history for a coin"""
        data = await self._fetch(
            f"{COINGECKO_BASE}/coins/{coin_id}/market_chart",
            params={"vs_currency": "usd", "days": days}
        )
        if not data:
            return []
        return data.get("prices", [])

    async def get_coin_details(self, coin_id: str) -> Dict:
        """Get detailed coin info"""
        data = await self._fetch(f"{COINGECKO_BASE}/coins/{coin_id}")
        if not data:
            return {}
        return {
            "id": data.get("id"),
            "name": data.get("name"),
            "symbol": data.get("symbol", "").upper(),
            "description": data.get("description", {}).get("en", ""),
            "links": data.get("links", {}),
            "market_data": data.get("market_data", {}),
            "community_data": data.get("community_data", {}),
            "developer_data": data.get("developer_data", {}),
            "sentiment_votes_up": data.get("sentiment_votes_up_percentage"),
            "sentiment_votes_down": data.get("sentiment_votes_down_percentage"),
        }

    # ─── REDDIT METHODS (No API Key Required) ──────────────────────────────────

    async def get_reddit_posts(self, query: str, limit: int = 25) -> List[Dict]:
        """
        Fetch Reddit posts using public JSON API (no auth needed!)
        Searches crypto meme subreddits for mentions
        """
        all_posts = []

        # Method 1: Search across r/CryptoMoonShots and r/cryptocurrency
        search_tasks = [
            self._fetch_reddit_search(query, limit),
            self._fetch_subreddit_hot("CryptoMoonShots", limit // 2),
            self._fetch_subreddit_hot("memecoin", limit // 2),
        ]

        results = await asyncio.gather(*search_tasks, return_exceptions=True)

        for result in results:
            if isinstance(result, list):
                all_posts.extend(result)

        # Filter posts that mention the query
        query_lower = query.lower()
        relevant = [
            p for p in all_posts
            if query_lower in p.get("title", "").lower()
            or query_lower in p.get("text", "").lower()
        ]

        # If not enough relevant posts, return all posts from subreddits
        return relevant if len(relevant) > 3 else all_posts

    async def _fetch_reddit_search(self, query: str, limit: int = 25) -> List[Dict]:
        """Search Reddit without API key"""
        data = await self._fetch(
            f"{REDDIT_BASE}/r/cryptocurrency/search.json",
            params={"q": query, "sort": "new", "limit": limit, "t": "week"}
        )
        return self._parse_reddit_data(data)

    async def _fetch_subreddit_hot(self, subreddit: str, limit: int = 25) -> List[Dict]:
        """Fetch hot posts from a subreddit without API key"""
        data = await self._fetch(
            f"{REDDIT_BASE}/r/{subreddit}/hot.json",
            params={"limit": limit}
        )
        return self._parse_reddit_data(data)

    def _parse_reddit_data(self, data: Any) -> List[Dict]:
        """Parse Reddit JSON response into clean post list"""
        if not data:
            return []
        try:
            posts = []
            children = data.get("data", {}).get("children", [])
            for child in children:
                post_data = child.get("data", {})
                posts.append({
                    "title": post_data.get("title", ""),
                    "text": post_data.get("selftext", ""),
                    "score": post_data.get("score", 0),
                    "upvote_ratio": post_data.get("upvote_ratio", 0.5),
                    "num_comments": post_data.get("num_comments", 0),
                    "subreddit": post_data.get("subreddit", ""),
                    "created_utc": post_data.get("created_utc", 0),
                    "url": f"https://reddit.com{post_data.get('permalink', '')}",
                    "awards": post_data.get("total_awards_received", 0),
                    "flair": post_data.get("link_flair_text", ""),
                })
            return posts
        except Exception as e:
            print(f"Reddit parse error: {e}")
            return []

    # ─── MOCK DATA (fallback when APIs rate-limit during demo) ─────────────────

    def _mock_trending(self) -> List[Dict]:
        return [
            {"id": "dogecoin", "name": "Dogecoin", "symbol": "DOGE", "market_cap_rank": 8, "is_meme": True, "score": 95},
            {"id": "shiba-inu", "name": "Shiba Inu", "symbol": "SHIB", "market_cap_rank": 15, "is_meme": True, "score": 88},
            {"id": "pepe", "name": "Pepe", "symbol": "PEPE", "market_cap_rank": 25, "is_meme": True, "score": 82},
            {"id": "dogwifhat", "name": "dogwifhat", "symbol": "WIF", "market_cap_rank": 30, "is_meme": True, "score": 75},
            {"id": "bonk", "name": "Bonk", "symbol": "BONK", "market_cap_rank": 45, "is_meme": True, "score": 70},
        ]

    def _mock_market_data(self) -> List[Dict]:
        import random
        coins = [
            ("dogecoin", "Dogecoin", "DOGE", 0.16, 8),
            ("shiba-inu", "Shiba Inu", "SHIB", 0.000023, 15),
            ("pepe", "Pepe", "PEPE", 0.0000132, 25),
            ("dogwifhat", "dogwifhat", "WIF", 2.45, 30),
            ("bonk", "Bonk", "BONK", 0.0000285, 45),
            ("floki", "FLOKI", "FLOKI", 0.000195, 50),
            ("brett", "Brett", "BRETT", 0.128, 55),
            ("popcat", "Popcat", "POPCAT", 0.85, 60),
        ]
        return [
            {
                "id": c[0], "name": c[1], "symbol": c[2],
                "current_price": c[3] * (1 + random.uniform(-0.05, 0.05)),
                "price_change_percentage_24h": random.uniform(-15, 25),
                "price_change_percentage_7d_in_currency": random.uniform(-30, 50),
                "market_cap": random.randint(500_000_000, 20_000_000_000),
                "total_volume": random.randint(100_000_000, 2_000_000_000),
                "market_cap_rank": c[4],
                "image": f"https://coin-images.coingecko.com/coins/images/1/small/{c[0]}.png",
                "sparkline_in_7d": {"price": [c[3] * (1 + random.uniform(-0.1, 0.1)) for _ in range(168)]}
            }
            for c in coins
        ]

    async def close(self):
        if self.session and not self.session.closed:
            await self.session.close()
