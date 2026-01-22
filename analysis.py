"""
Simple summary analysis utilities (sentiment scoring + keyword extraction).
"""

import re
from collections import Counter
from typing import Dict, List


_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "has", "have",
    "he", "in", "is", "it", "its", "of", "on", "or", "that", "the", "to", "was",
    "were", "will", "with", "this", "these", "those", "their", "they", "them",
    "you", "your", "we", "our", "us", "i", "me", "my", "but", "if", "not", "so",
    "than", "then", "there", "here", "about", "into", "over", "under", "more",
    "most", "less", "least", "can", "could", "should", "would",
}

_POSITIVE = {
    "positive", "optimistic", "benefit", "benefits", "improve", "improved",
    "efficient", "efficiency", "success", "successful", "strong", "growth",
    "opportunity", "opportunities", "gain", "gains", "support", "supported",
    "helpful", "clear", "promising",
}

_NEGATIVE = {
    "negative", "pessimistic", "risk", "risks", "issue", "issues", "concern",
    "concerns", "challenge", "challenges", "problem", "problems", "threat",
    "threats", "uncertain", "uncertainty", "difficult", "difficulty",
    "cost", "costs", "harm", "harmful",
}


def _tokenize(text: str) -> List[str]:
    return re.findall(r"[a-zA-Z']+", text.lower())


def analyze_summary(summary: str, top_k: int = 8) -> Dict[str, object]:
    tokens = [t for t in _tokenize(summary) if t not in _STOPWORDS]
    if not tokens:
        return {"sentiment_score": 0.0, "sentiment_label": "neutral", "keywords": []}

    pos = sum(1 for t in tokens if t in _POSITIVE)
    neg = sum(1 for t in tokens if t in _NEGATIVE)
    total = max(1, pos + neg)
    score = (pos - neg) / total

    if score > 0.2:
        label = "positive"
    elif score < -0.2:
        label = "negative"
    else:
        label = "neutral"

    counts = Counter(tokens)
    keywords = [word for word, _ in counts.most_common(top_k)]

    return {"sentiment_score": score, "sentiment_label": label, "keywords": keywords}


def analyze_all_summaries(summaries: List[str], top_k: int = 10) -> Dict[str, object]:
    if not summaries:
        return {
            "count": 0,
            "avg_sentiment_score": 0.0,
            "sentiment_label": "neutral",
            "keywords": [],
        }

    analyses = [analyze_summary(s, top_k=top_k) for s in summaries if s.strip()]
    if not analyses:
        return {
            "count": 0,
            "avg_sentiment_score": 0.0,
            "sentiment_label": "neutral",
            "keywords": [],
        }

    avg_score = sum(a["sentiment_score"] for a in analyses) / len(analyses)
    if avg_score > 0.2:
        label = "positive"
    elif avg_score < -0.2:
        label = "negative"
    else:
        label = "neutral"

    all_keywords: List[str] = []
    for a in analyses:
        all_keywords.extend(a["keywords"])
    keyword_counts = Counter(all_keywords)
    top_keywords = [word for word, _ in keyword_counts.most_common(top_k)]

    return {
        "count": len(analyses),
        "avg_sentiment_score": avg_score,
        "sentiment_label": label,
        "keywords": top_keywords,
    }
