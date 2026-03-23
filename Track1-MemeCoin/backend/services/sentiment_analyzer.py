"""
Sentiment Analyzer Service
Uses VADER (Valence Aware Dictionary and sEntiment Reasoner)
+ TextBlob for multi-layered sentiment analysis
"""

from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from textblob import TextBlob
from typing import List, Dict, Any
import re
from datetime import datetime, timezone


# Crypto-specific positive/negative keywords (boosts VADER accuracy)
CRYPTO_POSITIVE = {
    "moon", "bullish", "pump", "wen moon", "wagmi", "hodl", "buy",
    "launch", "gem", "100x", "1000x", "breakout", "surge", "rally",
    "trending", "viral", "explode", "rocket", "🚀", "🔥", "💎", "🐸",
    "ath", "all time high", "parabolic", "gains", "green", "up only",
    "accumulate", "alpha", "early", "undervalued"
}

CRYPTO_NEGATIVE = {
    "dump", "bearish", "crash", "rug", "rugpull", "scam", "sell",
    "dead", "ponzi", "rekt", "down", "fall", "drop", "avoid",
    "exit", "overvalued", "overbought", "correction", "dip", "blood",
    "red", "ngmi", "paper hands", "capitulate", "fear", "panic"
}

EMOJIS_BULLISH = {"🚀", "🌙", "🔥", "💎", "🐂", "📈", "🤑", "💰", "🟢"}
EMOJIS_BEARISH = {"📉", "🔴", "💀", "😱", "🤮", "🩸", "⬇️"}


class SentimentAnalyzer:
    def __init__(self):
        self.vader = SentimentIntensityAnalyzer()
        # Add crypto-specific words to VADER lexicon
        self._boost_vader_lexicon()

    def _boost_vader_lexicon(self):
        """Add crypto-specific terms to VADER for better accuracy"""
        new_words = {
            "moon": 3.0, "bullish": 2.5, "pump": 1.5, "gem": 2.0,
            "wagmi": 2.5, "hodl": 1.5, "ath": 2.0, "parabolic": 2.5,
            "dump": -2.5, "rugpull": -3.5, "rug": -3.0, "scam": -3.5,
            "rekt": -2.5, "bearish": -2.0, "crash": -2.5, "ngmi": -2.0,
            "breakout": 2.0, "rally": 2.0, "surge": 2.5, "rocket": 2.0,
        }
        self.vader.lexicon.update(new_words)

    def clean_text(self, text: str) -> str:
        """Clean text for better analysis"""
        if not text:
            return ""
        # Keep emojis, remove URLs
        text = re.sub(r"http\S+|www\S+", "", text)
        text = re.sub(r"\s+", " ", text).strip()
        return text[:500]  # Truncate long posts

    def analyze_single(self, text: str) -> Dict[str, float]:
        """Analyze sentiment of a single text"""
        clean = self.clean_text(text)
        if not clean:
            return {"compound": 0, "pos": 0, "neu": 1, "neg": 0, "label": "neutral"}

        # VADER analysis
        vader_scores = self.vader.polarity_scores(clean)

        # TextBlob analysis
        try:
            blob = TextBlob(clean)
            tb_polarity = blob.sentiment.polarity      # -1 to 1
            tb_subjectivity = blob.sentiment.subjectivity  # 0 to 1
        except Exception:
            tb_polarity = 0
            tb_subjectivity = 0.5

        # Crypto keyword boost
        words = set(clean.lower().split())
        crypto_boost = 0
        pos_matches = words & CRYPTO_POSITIVE
        neg_matches = words & CRYPTO_NEGATIVE
        emoji_bulls = set(clean) & EMOJIS_BULLISH
        emoji_bears = set(clean) & EMOJIS_BEARISH

        crypto_boost += len(pos_matches) * 0.15
        crypto_boost -= len(neg_matches) * 0.15
        crypto_boost += len(emoji_bulls) * 0.1
        crypto_boost -= len(emoji_bears) * 0.1

        # Combine scores (weighted)
        compound = (vader_scores["compound"] * 0.6) + (tb_polarity * 0.3) + (crypto_boost * 0.1)
        compound = max(-1.0, min(1.0, compound))

        # Determine label
        if compound >= 0.15:
            label = "positive"
        elif compound <= -0.15:
            label = "negative"
        else:
            label = "neutral"

        return {
            "compound": round(compound, 4),
            "pos": round(vader_scores["pos"], 4),
            "neu": round(vader_scores["neu"], 4),
            "neg": round(vader_scores["neg"], 4),
            "subjectivity": round(tb_subjectivity, 4),
            "label": label,
            "crypto_keywords_found": list(pos_matches | neg_matches)[:5],
        }

    def analyze_posts(self, posts: List[Dict]) -> Dict[str, Any]:
        """Analyze a list of Reddit posts and return aggregate sentiment"""
        if not posts:
            return self._empty_sentiment()

        scores = []
        labels = {"positive": 0, "negative": 0, "neutral": 0}
        total_engagement = 0
        spike_indicators = []

        for post in posts:
            # Combine title + text for analysis
            text = f"{post.get('title', '')} {post.get('text', '')}"
            result = self.analyze_single(text)

            # Weight by engagement (upvotes + comments)
            engagement = post.get("score", 1) + post.get("num_comments", 0) * 2
            engagement = max(1, engagement)

            scores.append((result["compound"], engagement))
            labels[result["label"]] += 1
            total_engagement += engagement

            # Detect hype spikes (high engagement + positive sentiment)
            if engagement > 500 and result["compound"] > 0.3:
                spike_indicators.append({
                    "title": post.get("title", "")[:80],
                    "engagement": engagement,
                    "sentiment": result["compound"],
                    "url": post.get("url", "")
                })

        # Weighted average compound score
        if total_engagement > 0:
            weighted_compound = sum(s * e for s, e in scores) / total_engagement
        else:
            weighted_compound = sum(s for s, _ in scores) / len(scores)

        weighted_compound = round(max(-1.0, min(1.0, weighted_compound)), 4)

        # Calculate mention momentum (posts in last hour vs overall)
        recent_posts = [
            p for p in posts
            if (datetime.now(timezone.utc).timestamp() - p.get("created_utc", 0)) < 3600
        ]
        mention_momentum = len(recent_posts) / max(len(posts), 1)

        return {
            "compound_score": weighted_compound,
            "sentiment_label": "positive" if weighted_compound > 0.15 else "negative" if weighted_compound < -0.15 else "neutral",
            "sentiment_percentage": {
                "positive": round(labels["positive"] / len(posts) * 100, 1),
                "negative": round(labels["negative"] / len(posts) * 100, 1),
                "neutral": round(labels["neutral"] / len(posts) * 100, 1),
            },
            "total_posts_analyzed": len(posts),
            "total_engagement": total_engagement,
            "avg_engagement_per_post": round(total_engagement / len(posts), 1),
            "mention_momentum": round(mention_momentum, 3),
            "hype_spikes": spike_indicators[:3],  # Top 3 spike indicators
            "raw_scores": [round(s, 4) for s, _ in scores[:10]]
        }

    def detect_spike(self, current_sentiment: Dict, baseline_compound: float = 0.0) -> Dict:
        """Detect if there's a sentiment spike compared to baseline"""
        current = current_sentiment.get("compound_score", 0)
        delta = current - baseline_compound
        spike_detected = abs(delta) > 0.3

        return {
            "spike_detected": spike_detected,
            "delta": round(delta, 4),
            "direction": "BULLISH SPIKE 🚀" if delta > 0.3 else "BEARISH SPIKE 📉" if delta < -0.3 else "STABLE",
            "magnitude": "HIGH" if abs(delta) > 0.5 else "MEDIUM" if abs(delta) > 0.3 else "LOW"
        }

    def _empty_sentiment(self) -> Dict:
        return {
            "compound_score": 0,
            "sentiment_label": "neutral",
            "sentiment_percentage": {"positive": 33.3, "negative": 33.3, "neutral": 33.4},
            "total_posts_analyzed": 0,
            "total_engagement": 0,
            "avg_engagement_per_post": 0,
            "mention_momentum": 0,
            "hype_spikes": [],
            "raw_scores": []
        }
