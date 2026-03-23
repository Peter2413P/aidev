"""
Meme Coin Predictor Service
Combines market data + social signals to generate prediction scores
Uses a multi-factor scoring model (no heavy ML needed for real-time hackathon demo)
"""

from typing import Dict, List, Any
import math


class MemePredictor:
    """
    Multi-factor meme coin prediction engine.
    
    Scoring factors:
    1. Social Sentiment Score     (30%) - VADER + TextBlob compound
    2. Mention Momentum Score     (20%) - Post volume & engagement spikes
    3. Price Momentum Score       (20%) - 24h & 7d price change
    4. Volume Surge Score         (15%) - Trading volume vs market cap
    5. Market Cap Score           (10%) - Smaller cap = higher potential
    6. Trend Velocity Score       (5%)  - Rate of change in price
    """

    WEIGHTS = {
        "sentiment": 0.30,
        "mention_momentum": 0.20,
        "price_momentum": 0.20,
        "volume_surge": 0.15,
        "market_cap": 0.10,
        "trend_velocity": 0.05,
    }

    def predict(
        self,
        coin_name: str,
        symbol: str,
        market_data: Dict,
        sentiment: Dict,
        price_history: List,
        post_count: int
    ) -> Dict[str, Any]:
        """Generate a full prediction for a meme coin"""

        scores = {}

        # 1. Sentiment Score (0-100)
        compound = sentiment.get("compound_score", 0)
        scores["sentiment"] = self._normalize_sentiment(compound)

        # 2. Mention Momentum Score (0-100)
        momentum = sentiment.get("mention_momentum", 0)
        engagement = sentiment.get("total_engagement", 0)
        spikes = len(sentiment.get("hype_spikes", []))
        scores["mention_momentum"] = self._score_mention_momentum(
            post_count, momentum, engagement, spikes
        )

        # 3. Price Momentum Score (0-100)
        change_24h = market_data.get("price_change_percentage_24h", 0) or 0
        change_7d = market_data.get("price_change_percentage_7d_in_currency", 0) or 0
        scores["price_momentum"] = self._score_price_momentum(change_24h, change_7d)

        # 4. Volume Surge Score (0-100)
        volume = market_data.get("total_volume", 0) or 0
        market_cap = market_data.get("market_cap", 1) or 1
        scores["volume_surge"] = self._score_volume_surge(volume, market_cap)

        # 5. Market Cap Score (0-100) - smaller = higher upside potential
        scores["market_cap"] = self._score_market_cap(market_cap)

        # 6. Trend Velocity Score (0-100)
        scores["trend_velocity"] = self._score_trend_velocity(price_history)

        # Weighted final score
        final_score = sum(
            scores[factor] * weight
            for factor, weight in self.WEIGHTS.items()
        )
        final_score = round(min(100, max(0, final_score)), 1)

        # Generate signal
        signal, confidence = self._get_signal(final_score, scores)

        # Generate reasoning
        reasons = self._generate_reasons(scores, sentiment, market_data, post_count)

        return {
            "name": coin_name,
            "symbol": symbol,
            "score": final_score,
            "signal": signal,
            "confidence": confidence,
            "factor_scores": {k: round(v, 1) for k, v in scores.items()},
            "reasons": reasons,
            "sentiment_label": sentiment.get("sentiment_label", "neutral"),
            "sentiment_compound": sentiment.get("compound_score", 0),
            "post_count": post_count,
            "price_24h": round(change_24h, 2),
            "price_7d": round(change_7d, 2),
            "hype_spikes": sentiment.get("hype_spikes", [])[:2],
            "recommendation": self._get_recommendation(final_score)
        }

    def _normalize_sentiment(self, compound: float) -> float:
        """Convert VADER compound (-1 to 1) to 0-100 score"""
        return round((compound + 1) / 2 * 100, 1)

    def _score_mention_momentum(
        self, post_count: int, momentum: float, engagement: int, spikes: int
    ) -> float:
        """Score based on social mention volume and engagement"""
        base = min(post_count / 50 * 60, 60)       # Up to 60 pts for volume
        momentum_pts = momentum * 20                  # Up to 20 pts for recency
        spike_pts = min(spikes * 10, 20)             # Up to 20 pts for spikes
        return min(100, base + momentum_pts + spike_pts)

    def _score_price_momentum(self, change_24h: float, change_7d: float) -> float:
        """Score price momentum — positive is good but not too extreme"""
        # Normalize: +25% 24h change = 100 score, -25% = 0
        score_24h = min(100, max(0, (change_24h + 25) / 50 * 100))
        score_7d = min(100, max(0, (change_7d + 50) / 100 * 100))
        # Penalize extreme pumps (likely to dump)
        if change_24h > 100:
            score_24h *= 0.6
        return round(score_24h * 0.7 + score_7d * 0.3, 1)

    def _score_volume_surge(self, volume: float, market_cap: float) -> float:
        """High volume / market cap ratio = high interest"""
        if market_cap == 0:
            return 50
        ratio = volume / market_cap
        # ratio > 0.5 is extremely high volume (100), < 0.01 is low (10)
        if ratio >= 0.5:
            return 100
        elif ratio >= 0.1:
            return 70 + (ratio - 0.1) / 0.4 * 30
        elif ratio >= 0.01:
            return 20 + (ratio - 0.01) / 0.09 * 50
        else:
            return 10

    def _score_market_cap(self, market_cap: float) -> float:
        """Smaller market cap = more upside potential"""
        if market_cap < 10_000_000:        # < 10M: very small cap
            return 95
        elif market_cap < 100_000_000:     # < 100M: small cap
            return 80
        elif market_cap < 500_000_000:     # < 500M: mid-small cap
            return 65
        elif market_cap < 2_000_000_000:   # < 2B: mid cap
            return 50
        elif market_cap < 10_000_000_000:  # < 10B: large cap
            return 35
        else:
            return 20

    def _score_trend_velocity(self, price_history: List) -> float:
        """Score the rate of change in recent price trend"""
        if not price_history or len(price_history) < 24:
            return 50

        # Compare last 24 points vs previous 24 points
        recent = [p[1] for p in price_history[-24:]]
        prev = [p[1] for p in price_history[-48:-24]]

        if not prev or prev[0] == 0:
            return 50

        avg_recent = sum(recent) / len(recent)
        avg_prev = sum(prev) / len(prev)

        velocity = (avg_recent - avg_prev) / avg_prev * 100  # % change

        # Normalize: +20% velocity = 90, -20% = 10
        score = min(100, max(0, (velocity + 20) / 40 * 100))
        return round(score, 1)

    def _get_signal(self, score: float, factor_scores: Dict) -> tuple:
        """Determine buy/hold/sell signal and confidence"""
        if score >= 75:
            signal = "🚀 STRONG BUY"
            confidence = "HIGH"
        elif score >= 60:
            signal = "📈 BUY"
            confidence = "MEDIUM"
        elif score >= 45:
            signal = "😐 HOLD / WATCH"
            confidence = "LOW"
        elif score >= 30:
            signal = "📉 CAUTION"
            confidence = "MEDIUM"
        else:
            signal = "🔴 AVOID"
            confidence = "HIGH"

        return signal, confidence

    def _get_recommendation(self, score: float) -> str:
        if score >= 75:
            return "Strong social momentum and positive sentiment. Potential upward movement likely."
        elif score >= 60:
            return "Positive signals detected. Watch for confirmation before entry."
        elif score >= 45:
            return "Mixed signals. Monitor for trend confirmation."
        elif score >= 30:
            return "Weak social signals. Caution advised."
        else:
            return "Negative momentum. High risk of downward movement."

    def _generate_reasons(
        self, scores: Dict, sentiment: Dict, market_data: Dict, post_count: int
    ) -> List[str]:
        """Generate human-readable reasons for the prediction"""
        reasons = []
        s = scores

        if s["sentiment"] > 70:
            reasons.append(f"✅ Strong positive social sentiment ({sentiment.get('compound_score', 0):.2f})")
        elif s["sentiment"] < 30:
            reasons.append(f"❌ Negative social sentiment detected ({sentiment.get('compound_score', 0):.2f})")

        if s["mention_momentum"] > 70:
            reasons.append(f"🔥 High mention momentum — {post_count} posts, {len(sentiment.get('hype_spikes', []))} hype spikes")
        elif s["mention_momentum"] < 30:
            reasons.append(f"⚠️ Low social engagement ({post_count} posts analyzed)")

        change_24h = market_data.get("price_change_percentage_24h", 0) or 0
        if change_24h > 10:
            reasons.append(f"📈 Strong 24h price surge (+{change_24h:.1f}%)")
        elif change_24h < -10:
            reasons.append(f"📉 Significant 24h price drop ({change_24h:.1f}%)")

        if s["volume_surge"] > 70:
            reasons.append("💹 Unusually high trading volume detected")

        if s["market_cap"] > 75:
            reasons.append("💡 Small market cap — high potential upside")

        if not reasons:
            reasons.append("📊 Average signals across all factors")

        return reasons

    def calculate_hype_score(self, sentiment: Dict) -> float:
        """Calculate overall market hype score 0-100"""
        compound = sentiment.get("compound_score", 0)
        momentum = sentiment.get("mention_momentum", 0)
        engagement = min(sentiment.get("total_engagement", 0) / 10000, 1)
        spikes = min(len(sentiment.get("hype_spikes", [])) / 5, 1)

        hype = (
            (compound + 1) / 2 * 40 +  # Sentiment: up to 40 pts
            momentum * 20 +              # Recency: up to 20 pts
            engagement * 25 +            # Volume: up to 25 pts
            spikes * 15                  # Spikes: up to 15 pts
        )
        return round(min(100, max(0, hype)), 1)
