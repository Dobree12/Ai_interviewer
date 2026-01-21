"""
LLM integration module for generating interview questions and summaries.
Supports multiple LLM providers (OpenAI, Anthropic, etc.)
"""

import os
from typing import List, Dict, Optional


class LLMProvider:
    """Base class for LLM providers."""
    
    def generate_questions(self, topic: str, num_questions: int = 5) -> List[str]:
        """Generate interview questions for a given topic."""
        raise NotImplementedError
    
    def generate_summary(self, topic: str, qa_pairs: List[Dict[str, str]]) -> str:
        """Generate a summary of the interview responses."""
        raise NotImplementedError

\nclass AnthropicProvider(LLMProvider):
    """Anthropic Claude API provider."""
    
    def __init__(self, model: str = "claude-3-5-sonnet-20241022", api_key: Optional[str] = None):
        try:
            from anthropic import Anthropic
        except ImportError:
            raise ImportError(
                "Anthropic package not installed. Install it with: pip install anthropic"
            )
        
        self.client = Anthropic(api_key=api_key or os.getenv("ANTHROPIC_API_KEY"))
        self.model = model
    
    def generate_questions(self, topic: str, num_questions: int = 5) -> List[str]:
        """Generate sequential interview questions for a topic."""
        prompt = f"""Generate exactly {num_questions} sequential interview questions about the topic: "{topic}".

The questions should:
- Be thoughtful and engaging
- Build upon each other progressively
- Cover different aspects of the topic
- Be suitable for a professional interview

Return ONLY the questions, one per line, without numbering or bullet points."""

        try:
            message = self.client.messages.create(
                model=self.model,
                max_tokens=500,
                temperature=0.7,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )
            
            questions_text = message.content[0].text.strip()
            questions = [q.strip() for q in questions_text.split('\n') if q.strip()]
            
            # Ensure we have the right number of questions
            if len(questions) > num_questions:
                questions = questions[:num_questions]
            elif len(questions) < num_questions:
                # If we got fewer, generate more
                additional = num_questions - len(questions)
                additional_prompt = f"""Generate {additional} more interview questions about "{topic}" that are different from these: {', '.join(questions[:3])}.
Return only the questions, one per line."""
                additional_message = self.client.messages.create(
                    model=self.model,
                    max_tokens=300,
                    temperature=0.7,
                    messages=[
                        {"role": "user", "content": additional_prompt}
                    ]
                )
                additional_questions = [q.strip() for q in additional_message.content[0].text.strip().split('\n') if q.strip()]
                questions.extend(additional_questions[:additional])
            
            return questions[:num_questions]
            
        except Exception as e:
            raise Exception(f"Error generating questions: {str(e)}")
    
    def generate_summary(self, topic: str, qa_pairs: List[Dict[str, str]]) -> str:
        """Generate a summary of interview responses."""
        qa_text = "\n\n".join([
            f"Q: {qa['question']}\nA: {qa['answer']}"
            for qa in qa_pairs
        ])
        
        prompt = f"""Analyze the following interview about "{topic}" and provide a brief summary.

Interview:
{qa_text}

Provide a summary that includes:
- Key themes and topics discussed
- Main points and insights from the responses
- Overall sentiment or tone
- Any notable patterns or perspectives

Keep the summary concise (2-3 paragraphs)."""

        try:
            message = self.client.messages.create(
                model=self.model,
                max_tokens=500,
                temperature=0.5,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )
            
            return message.content[0].text.strip()
            
        except Exception as e:
            raise Exception(f"Error generating summary: {str(e)}")


class OllamaProvider(LLMProvider):
    """Ollama local model provider (e.g., Llama 2)."""

    def __init__(
        self,
        model: str = "llama2",
        host: Optional[str] = None,
        max_new_tokens: int = 512,
        temperature: float = 0.7,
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

    def _chat(self, messages: List[Dict[str, str]], max_tokens: Optional[int] = None, temperature: Optional[float] = None) -> str:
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

The questions should:
- Be thoughtful and engaging
- Build upon each other progressively
- Cover different aspects of the topic
- Be suitable for a professional interview

Return ONLY the questions, one per line, without numbering or bullet points."""

        questions_text = self._chat(
            [
                {"role": "system", "content": "You are an expert interviewer who creates thoughtful, engaging questions."},
                {"role": "user", "content": prompt},
            ],
            max_tokens=400,
            temperature=0.7,
        )

        questions: List[str] = []
        for line in questions_text.splitlines():
            cleaned = line.strip()
            if not cleaned:
                continue
            if cleaned[0].isdigit():
                cleaned = cleaned.lstrip("0123456789.:-) ").strip()
            if cleaned:
                questions.append(cleaned)
            if len(questions) >= num_questions:
                break

        while len(questions) < num_questions:
            questions.append(f"Can you elaborate on aspect {len(questions)+1} of {topic}?")

        return questions[:num_questions]

    def generate_summary(self, topic: str, qa_pairs: List[Dict[str, str]]) -> str:
        """Generate a summary of interview responses."""
        qa_text = "\n\n".join(
            [f"Q: {qa['question']}\nA: {qa['answer']}" for qa in qa_pairs]
        )

        prompt = f"""You are summarizing an interview about "{topic}".
Focus ONLY on the interviewee's answers. Do not restate the questions.

Interview (Q/A):
{qa_text}

Output format:
1) Summary (4-6 sentences) grounded in the answers.
2) Overall sentiments (2-3 bullets). For each bullet, include:
   - Sentiment label (e.g., Optimistic, Cautious, Concerned)
   - Evidence: quote or paraphrase tied to specific answers

Avoid repetition. Do not include duplicate points."""

        return self._chat(
            [{"role": "user", "content": prompt}],
            max_tokens=500,
            temperature=0.5,
        )


class LocalTransformersProvider(LLMProvider):
    """
    Local model provider using Hugging Face Transformers.
    Tested with Llama-2 and Gemma 3 1B style checkpoints saved locally.
    """

    def __init__(
        self,
        model_path: str,
        device: str = "auto",
        max_new_tokens: int = 512,
        temperature: float = 0.7,
    ):
        """
        Args:
            model_path: Local path or model id to load.
            device: "auto", "cpu", "cuda", or GPU id.
            max_new_tokens: Default max tokens to generate.
            temperature: Sampling temperature.
        """
        try:
            from transformers import (
                AutoModelForCausalLM,
                AutoTokenizer,
                pipeline,
            )
        except ImportError as exc:
            raise ImportError(
                "Transformers package not installed. Install it with: pip install transformers torch"
            ) from exc

        self.model_path = model_path
        self.max_new_tokens = max_new_tokens
        self.temperature = temperature

        # Load model + tokenizer once and keep a text-generation pipeline.
        self.tokenizer = AutoTokenizer.from_pretrained(model_path)
        self.model = AutoModelForCausalLM.from_pretrained(
            model_path,
            device_map=device if device != "cpu" else None,
        )
        # pipeline will reuse the already-loaded model on the desired device
        self.generator = pipeline(
            "text-generation",
            model=self.model,
            tokenizer=self.tokenizer,
            device=0 if device not in ("cpu", "auto") and str(device).isdigit() else -1,
        )

    def _generate_text(self, prompt: str, max_tokens: Optional[int] = None, temperature: Optional[float] = None) -> str:
        """Generate raw text from the local model."""
        max_new = max_tokens or self.max_new_tokens
        temp = temperature if temperature is not None else self.temperature

        outputs = self.generator(
            prompt,
            max_new_tokens=max_new,
            do_sample=True,
            temperature=temp,
            eos_token_id=self.tokenizer.eos_token_id,
        )
        return outputs[0]["generated_text"][len(prompt):].strip()

    def generate_questions(self, topic: str, num_questions: int = 5) -> List[str]:
        """Generate sequential interview questions for a topic."""
        prompt = f"""You are an expert interviewer.
Generate exactly {num_questions} numbered interview questions about "{topic}".
Use short, clear sentences. Return only the questions, one per line."""

        raw = self._generate_text(prompt, max_tokens=128)

        # Split on newlines and strip common prefixes/numbers
        questions: List[str] = []
        for line in raw.splitlines():
            cleaned = line.strip()
            if not cleaned:
                continue
            # Remove leading numbering/bullets if present
            if cleaned[0].isdigit():
                cleaned = cleaned.lstrip("0123456789.:-) ").strip()
            if cleaned:
                questions.append(cleaned)
            if len(questions) >= num_questions:
                break

        # If we failed to get enough, pad with generic follow-ups
        while len(questions) < num_questions:
            questions.append(f"Can you elaborate on aspect {len(questions)+1} of {topic}?")

        return questions[:num_questions]

    def generate_summary(self, topic: str, qa_pairs: List[Dict[str, str]]) -> str:
        """Generate a summary of the interview responses."""
        qa_text = "\n\n".join([f"Q: {qa['question']}\nA: {qa['answer']}" for qa in qa_pairs])

        prompt = f"""You are summarizing an interview about "{topic}".
Focus ONLY on the interviewee's answers. Do not restate the questions.

Interview (Q/A):
{qa_text}

Output format:
1) Summary (4-6 sentences) grounded in the answers.
2) Overall sentiments (2-3 bullets). For each bullet, include:
   - Sentiment label (e.g., Optimistic, Cautious, Concerned)
   - Evidence: quote or paraphrase tied to specific answers

Avoid repetition. Do not include duplicate points.

Summary:"""

        summary = self._generate_text(prompt, max_tokens=256, temperature=0.4)
        return summary.strip()


def get_llm_provider(provider: str = "openai", **kwargs) -> LLMProvider:
    """Factory function to get an LLM provider."""
    provider = provider.lower()
    
    if provider == "openai":
        return OpenAIProvider(**kwargs)
    elif provider == "anthropic":
        return AnthropicProvider(**kwargs)
    elif provider == "ollama":
        if "model" not in kwargs:
            kwargs["model"] = os.getenv("OLLAMA_MODEL", "llama2")
        if "host" not in kwargs:
            kwargs["host"] = os.getenv("OLLAMA_HOST")
        return OllamaProvider(**kwargs)
    elif provider == "local":
        if "model_path" not in kwargs:
            model_path = os.getenv("LOCAL_MODEL_PATH")
            if not model_path:
                raise ValueError("LOCAL_MODEL_PATH is not set for local provider.")
            kwargs["model_path"] = model_path
        return LocalTransformersProvider(**kwargs)
    else:
        raise ValueError(
            f"Unknown provider: {provider}. Supported: 'openai', 'anthropic', 'ollama', 'local'"
        )





