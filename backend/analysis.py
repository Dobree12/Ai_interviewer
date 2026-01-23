"""
Lexicon-based analysis for interview answers (sentiment + feelings).
Enhanced to categorize interviews by dominant feelings.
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
    "ai", "being", "interviewee", "interviewer", "interview",
}

_SENTIMENT_POSITIVE = {
    "positive", "optimistic", "benefit", "benefits", "improve", "improved",
    "efficient", "efficiency", "success", "successful", "strong", "growth",
    "opportunity", "opportunities", "gain", "gains", "support", "supported",
    "helpful", "clear", "promising", "productive", "productivity",
}

_SENTIMENT_NEGATIVE = {
    "negative", "pessimistic", "risk", "risks", "issue", "issues", "concern",
    "concerns", "challenge", "challenges", "problem", "problems", "threat",
    "threats", "uncertain", "uncertainty", "difficult", "difficulty",
    "cost", "costs", "harm", "harmful", "fear", "afraid", "scared",
    "worry", "worried", "displacement",
}

_FEELING_LEXICON = {
    "satisfaction": {
        "benefit", "benefits", "improve", "improved", "productivity",
        "efficient", "efficiency", "opportunity", "opportunities",
        "optimistic", "positive", "growth", "helpful", "advantage",
        "advantages", "promising", "success", "successful",
    },
    "frustration": {
        "frustration", "frustrated", "blocker", "blocked", "slow",
        "inefficient", "pain", "painful", "annoying", "difficult",
        "difficulty", "problem", "problems",
    },
    "worry": {
        "worry", "worried", "concern", "concerns", "risk", "risks",
        "uncertain", "uncertainty", "fear", "afraid",
    },
    "doubt": {
        "doubt", "doubts", "skeptical", "unsure", "question", "questions",
    },
    "hope": {
        "hope", "hopeful", "potential", "promising", "opportunity",
        "opportunities", "improve", "growth",
    },
    "trust": {
        "trust", "reliable", "reliability", "confidence", "confident",
        "credible", "transparent",
    },
}


def _tokenize(text: str) -> List[str]:
    return re.findall(r"[a-zA-Z']+", text.lower())


def _normalize_topic(text: str) -> str:
    cleaned = text.replace("\u00A0", " ")
    cleaned = re.sub(r"\s+", " ", cleaned).strip().lower()
    return cleaned or "unknown"


def _analyze_text(text: str, top_k: int) -> Dict[str, object]:
    tokens = [t for t in _tokenize(text) if t not in _STOPWORDS]
    if not tokens:
        return {"sentiment_score": 0.0, "sentiment_label": "neutral", "keywords": []}

    pos = sum(1 for t in tokens if t in _SENTIMENT_POSITIVE)
    neg = sum(1 for t in tokens if t in _SENTIMENT_NEGATIVE)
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


def analyze_summary(summary: str) -> Dict[str, object]:
    return _analyze_text(summary, top_k=8)


def analyze_all_summaries(summaries: List[str], top_k: int = 10) -> Dict[str, object]:
    if not summaries:
        return {
            "count": 0,
            "avg_sentiment_score": 0.0,
            "sentiment_label": "neutral",
            "sentiment_distribution": {"positive": 0, "neutral": 0, "negative": 0},
            "keywords": [],
        }

    analyses = [_analyze_text(s, top_k=top_k) for s in summaries if s.strip()]
    if not analyses:
        return {
            "count": 0,
            "avg_sentiment_score": 0.0,
            "sentiment_label": "neutral",
            "sentiment_distribution": {"positive": 0, "neutral": 0, "negative": 0},
            "keywords": [],
        }

    avg_score = sum(a["sentiment_score"] for a in analyses) / len(analyses)
    sentiment_counts = Counter(a["sentiment_label"] for a in analyses)
    total = len(analyses)
    sentiment_distribution = {
        "positive": round((sentiment_counts.get("positive", 0) / total) * 100),
        "neutral": round((sentiment_counts.get("neutral", 0) / total) * 100),
        "negative": round((sentiment_counts.get("negative", 0) / total) * 100),
    }
    sentiment_label = max(sentiment_distribution, key=sentiment_distribution.get)

    all_keywords: List[str] = []
    for analysis in analyses:
        all_keywords.extend(analysis["keywords"])
    keyword_counts = Counter(all_keywords)
    top_keywords = [word for word, _ in keyword_counts.most_common(top_k)]

    return {
        "count": len(analyses),
        "avg_sentiment_score": avg_score,
        "sentiment_label": sentiment_label,
        "sentiment_distribution": sentiment_distribution,
        "keywords": top_keywords,
    }


def categorize_interviews_by_feeling(interviews: List[Dict[str, object]]) -> Dict[str, List[Dict[str, object]]]:
    """
    Categorize interviews by their dominant feeling.
    Returns a dict mapping each feeling to a list of interviews that express it most strongly.
    """
    categorized = {feeling: [] for feeling in _FEELING_LEXICON.keys()}
    categorized["neutral"] = []
    
    for interview in interviews:
        qa_pairs = interview.get("qa_pairs", []) or []
        answers = [str(qa.get("answer", "")).strip() for qa in qa_pairs if qa.get("answer")]
        filtered = _filter_answers(answers)
        
        if not filtered:
            categorized["neutral"].append(interview)
            continue
        
        tokens = _tokenize(" ".join(filtered))
        feeling_scores = Counter()
        
        for label, words in _FEELING_LEXICON.items():
            if not words:
                continue
            hits = sum(1 for t in tokens if t in words)
            if hits:
                feeling_scores[label] = hits
        
        if feeling_scores:
            dominant_feeling = feeling_scores.most_common(1)[0][0]
            categorized[dominant_feeling].append(interview)
        else:
            categorized["neutral"].append(interview)
    
    return categorized


def get_feeling_summary(interviews: List[Dict[str, object]]) -> Dict[str, object]:
    """
    Get overall feeling distribution across all interviews with percentages.
    """
    categorized = categorize_interviews_by_feeling(interviews)
    total = len(interviews)
    
    if total == 0:
        return {}
    
    summary = {}
    for feeling, interview_list in categorized.items():
        count = len(interview_list)
        percentage = round((count / total) * 100)
        summary[feeling] = {
            "count": count,
            "percentage": percentage,
            "interviews": interview_list
        }
    
    # Sort by percentage descending
    summary = dict(sorted(summary.items(), key=lambda x: x[1]["percentage"], reverse=True))
    
    return summary


def analyze_interviews_by_topic(interviews: List[Dict[str, object]]) -> Dict[str, Dict[str, object]]:
    """
    Derive feeling labels from interviewee answers and compute top-3 by topic.
    Percentages are based on total hits of the top 3 labels for that topic.
    """
    results: Dict[str, Dict[str, object]] = {}
    for interview in interviews:
        raw_topic = str(interview.get("topic", "Unknown")).strip() or "Unknown"
        topic_key = _normalize_topic(raw_topic)
        qa_pairs = interview.get("qa_pairs", []) or []
        answers = [str(qa.get("answer", "")).strip() for qa in qa_pairs if qa.get("answer")]
        filtered = _filter_answers(answers)
        tokens = _tokenize(" ".join(filtered))

        if topic_key not in results:
            results[topic_key] = {
                "display": raw_topic.strip(),
                "label_counts": Counter(),
                "examples": [],
                "interviews_used": 0,
            }

        if not filtered:
            continue

        results[topic_key]["interviews_used"] += 1

        for label, words in _FEELING_LEXICON.items():
            if not words:
                continue
            hits = sum(1 for t in tokens if t in words)
            if hits:
                results[topic_key]["label_counts"][label] += hits

        example = _pick_example_phrase(answers)
        if example:
            results[topic_key]["examples"].append(example)

    formatted: Dict[str, Dict[str, object]] = {}
    for topic_key, data in results.items():
        counts = data["label_counts"]
        total_hits = sum(counts.values())
        feelings_percent = {}
        for label in _FEELING_LEXICON.keys():
            pct = round((counts.get(label, 0) / total_hits) * 100) if total_hits else 0
            feelings_percent[label] = pct

        display = data.get("display") or topic_key
        formatted[display] = {
            "total": sum(counts.values()),
            "interviews_used": data["interviews_used"],
            "feelings_percent": feelings_percent,
            "top_feeling": counts.most_common(1)[0][0] if counts else "neutral",
            "examples": data["examples"][:3],
        }

    return formatted


def _pick_example_phrase(answers: List[str]) -> str:
    for answer in answers:
        sentences = re.split(r"[.!?]", answer)
        for sentence in sentences:
            cleaned = sentence.strip()
            if 20 <= len(cleaned) <= 160:
                return cleaned
    for answer in answers:
        cleaned = answer.strip()
        if cleaned:
            return cleaned[:160]
    return ""


def summarize_topics(interviews: List[Dict[str, object]]) -> Dict[str, Dict[str, object]]:
    """
    Build short, topic-specific summaries from interviewee answers.
    """
    summaries: Dict[str, Dict[str, object]] = {}
    for interview in interviews:
        topic = str(interview.get("topic", "Unknown")).strip() or "Unknown"
        qa_pairs = interview.get("qa_pairs", []) or []
        answers = [str(qa.get("answer", "")).strip() for qa in qa_pairs if qa.get("answer")]
        filtered = _filter_answers(answers)

        if topic not in summaries:
            summaries[topic] = {"answers": [], "insufficient": 0}

        if not filtered:
            summaries[topic]["insufficient"] += 1
        else:
            summaries[topic]["answers"].extend(filtered)

    output: Dict[str, Dict[str, object]] = {}
    for topic, data in summaries.items():
        combined = " ".join(data["answers"])
        tokens = set(_tokenize(combined))
        if not combined:
            output[topic] = {
                "summary": "Not enough interviewee detail to summarize this topic.",
                "insufficient": data["insufficient"],
            }
            continue

        output[topic] = {
            "summary": _build_topic_summary(topic, tokens),
            "insufficient": data["insufficient"],
        }

    return output


def _build_topic_summary(topic: str, tokens: set) -> str:
    if topic.lower() == "ai in the workplace":
        productivity = _has_any(tokens, {"automate", "automation", "routine", "repetitive", "productivity", "efficient", "efficiency", "streamline", "faster"})
        concerns = _has_any(tokens, {"job", "jobs", "displacement", "replace", "replaced", "privacy", "ethical", "ethics", "bias", "risk", "risks", "governance"})
        skill = _has_any(tokens, {"skill", "skills", "competence", "supervise", "oversight"})
        parts = []
        if productivity:
            parts.append("Most interviewees see AI automating routine tasks and boosting productivity, freeing people for more creative or strategic work.")
        if concerns:
            parts.append("There is consistent concern about job displacement, privacy, and ethical risks.")
        if skill:
            parts.append("Some mention worries about losing deep technical skills or over-reliance on AI outputs.")
        if not parts:
            parts.append("Responses are mixed, with both perceived benefits and risks discussed.")
        return " ".join(parts)

    if topic.lower() == "leadership and team culture":
        care = _has_any(tokens, {"care", "caring", "trust", "communication", "communicate", "belonging", "support", "present"})
        collaboration = _has_any(tokens, {"collaboration", "collaborate", "team", "together", "mentorship"})
        inconsistent = _has_any(tokens, {"limited", "weak", "inconsistent", "missing", "lack"})
        parts = []
        if care:
            parts.append("Responses emphasize leadership tied to care, trust, and clear communication.")
        if collaboration:
            parts.append("Belonging and collaboration show up as recurring goals.")
        if inconsistent:
            parts.append("A minority suggest weaker alignment between leadership and culture or limited impact from culture-building efforts.")
        if not parts:
            parts.append("Responses focus on the interpersonal aspects of leadership and culture.")
        return " ".join(parts)

    if topic.lower() == "career growth and learning":
        learning = _has_any(tokens, {"learning", "learn", "upskill", "skills", "continuous", "consistent", "self", "development"})
        motivation = _has_any(tokens, {"motivation", "motivated", "career", "growth", "advancement", "financial", "salary"})
        challenge = _has_any(tokens, {"challenge", "hard", "difficult", "time", "consistency"})
        parts = []
        if learning:
            parts.append("The dominant idea is continuous learning as the engine of growth—staying current, building new skills, and proactive self-development.")
        if motivation:
            parts.append("Motivation often comes from career advancement and financial upside.")
        if challenge:
            parts.append("A common challenge is sustaining consistent learning habits over time.")
        if not parts:
            parts.append("Responses center on learning habits and professional development.")
        return " ".join(parts)

    return "Responses touch on both benefits and challenges within this topic."


def _filter_answers(answers: List[str]) -> List[str]:
    filtered = []
    for answer in answers:
        if not answer:
            continue
        if answer.strip().lower() == "[no answer provided]":
            continue
        if len(answer.split()) < 5:
            continue
        filtered.append(answer)
    return filtered


def _has_any(tokens: set, words: set) -> bool:
    return any(word in tokens for word in words)
