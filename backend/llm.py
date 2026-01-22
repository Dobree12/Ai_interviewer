"""
LLM integration module for generating interview questions and summaries.
Uses Ollama local models (Llama 2 by default).
"""

import os
from typing import Dict, List, Optional


class LLMProvider:
    """Base class for LLM providers."""

    def generate_questions(self, topic: str, num_questions: int = 5) -> List[str]:
        """Generate interview questions for a given topic."""
        raise NotImplementedError

    def generate_followup_question(self, topic: str, previous_qa: Dict[str, str]) -> str:
        """Generate a follow-up interview question based on previous Q&A."""
        raise NotImplementedError

    def generate_summary(self, topic: str, qa_pairs: List[Dict[str, str]]) -> str:
        """Generate a summary of the interview responses."""
        raise NotImplementedError


class OllamaProvider(LLMProvider):
    """Ollama local model provider (Llama 2 by default)."""

    def __init__(
        self,
        model: str = "llama2",
        host: Optional[str] = None,
        max_new_tokens: int = 512,
        temperature: float = 0.5,
    ):
        try:
            import ollama
        except ImportError as exc:
            raise ImportError(
                "Ollama package not installed. Install it with: pip install ollama"
            ) from exc

        self.ollama = ollama
        self.model = model
        self.host = host or os.getenv("OLLAMA_HOST")
        self.max_new_tokens = max_new_tokens
        self.temperature = temperature

    def _chat(
        self,
        messages: List[Dict[str, str]],
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
    ) -> str:
        options = {
            "temperature": self.temperature if temperature is None else temperature,
            "num_predict": self.max_new_tokens if max_tokens is None else max_tokens,
        }
        kwargs = {"model": self.model, "messages": messages, "options": options}
        if self.host:
            kwargs["host"] = self.host
        response = self.ollama.chat(**kwargs)
        return response["message"]["content"].strip()

    def generate_questions(self, topic: str, num_questions: int = 5) -> List[str]:
        """Generate sequential interview questions for a topic."""
        prompt = f"""Generate exactly {num_questions} sequential interview questions about the topic: "{topic}".

Rules (must follow):
- Output EXACTLY {num_questions} lines.
- Each line must contain EXACTLY ONE question.
- Each question must be a SINGLE sentence
- Do NOT include follow-up questions like "Can you give an example...".
- Do NOT use multiple question marks or multiple sentences per line.
- No numbering, no bullets, no extra text.

Return ONLY the questions, one per line, without numbering or bullet points."""

        questions_text = self._chat(
            [
                {
                    "role": "system",
                    "content": "You are an expert interviewer who creates thoughtful, engaging questions.",
                },
                {"role": "user", "content": prompt},
            ],
            max_tokens=400,
            temperature=0.7,
        )

        preamble_markers = (
            "here are",
            "questions about",
            "sequential interview questions",
        )

        questions: List[str] = []
        for line in questions_text.splitlines():
            cleaned = line.strip()
            if not cleaned:
                continue
            if cleaned[0].isdigit():
                cleaned = cleaned.lstrip("0123456789.:-) ").strip()
            lowered = cleaned.lower()
            if any(marker in lowered for marker in preamble_markers):
                continue
            if cleaned:
                questions.append(cleaned)
            if len(questions) >= num_questions:
                break

        fallback_questions = [
            f"What motivates your interest in {topic}?",
            f"What is the biggest challenge you see with {topic}?",
            f"How do you think {topic} will change over the next few years?",
            f"What risks or downsides of {topic} concern you most?",
            f"What would a successful outcome look like for {topic}?",
        ]
        fallback_index = 0
        while len(questions) < num_questions:
            questions.append(fallback_questions[fallback_index % len(fallback_questions)])
            fallback_index += 1

        return questions[:num_questions]

    def generate_followup_question(self, topic: str, previous_qa: Dict[str, str]) -> str:
        """Generate a follow-up interview question based on previous Q&A."""
        prior_question = previous_qa.get("question", "").strip()
        prior_answer = previous_qa.get("answer", "").strip()

        prompt = f"""Generate the next interview question about "{topic}" based on the previous Q&A.

Previous question: "{prior_question}"
Previous answer: "{prior_answer}"

Rules (must follow):
- Output EXACTLY one line with a SINGLE sentence question.
- Do NOT include follow-up phrases like "Can you give an example...".
- Do NOT repeat the previous question.
- No numbering, no bullets, no extra text."""

        response = self._chat(
            [
                {
                    "role": "system",
                    "content": "You are an expert interviewer who creates thoughtful, engaging questions.",
                },
                {"role": "user", "content": prompt},
            ],
            max_tokens=120,
            temperature=0.7,
        )

        cleaned = ""
        for line in response.splitlines():
            line = line.strip()
            if not line:
                continue
            if line[0].isdigit():
                line = line.lstrip("0123456789.:-) ").strip()
            cleaned = line
            break

        if not cleaned:
            cleaned = f"How does that experience shape your perspective on {topic}?"

        return cleaned

    def generate_summary(self, topic: str, qa_pairs: List[Dict[str, str]]) -> str:
        """Generate a summary of interview responses."""
        answers = [qa.get("answer", "").strip() for qa in qa_pairs]
        combined_answers = " ".join(a for a in answers if a)
        word_count = len(combined_answers.split())
        if not combined_answers or word_count < 30:
            return "Insufficient interview answers to generate a summary."

        qa_text = "\n\n".join(
            [f"Q: {qa['question']}\nA: {qa['answer']}" for qa in qa_pairs]
        )

        prompt = f"""You are summarizing an interview about "{topic}".
Focus ONLY on the interviewee's answers. Do not restate the questions.
Use details and point out themes, sentiment, key points.
Do NOT add facts that are not explicitly mentioned in the answers.

Interview (Q/A):
{qa_text}

Output format:
1) Summary (4-6 sentences) grounded in the answers.
2) Overall sentiments (2-3 bullets). For each bullet, include:
   

Avoid repetition. Do not include duplicate points."""

        return self._chat(
            [{"role": "user", "content": prompt}],
            max_tokens=500,
            temperature=0.5,
        )


def get_llm_provider(provider: str = "ollama", **kwargs) -> LLMProvider:
    """Factory function to get an LLM provider."""
    if provider.lower() != "ollama":
        raise ValueError("Only 'ollama' provider is supported.")
    return OllamaProvider(**kwargs)
