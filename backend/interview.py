"""
Core interview logic for conducting AI-powered interviews.
"""

from typing import List, Dict, Optional
from datetime import datetime
try:
    from backend.llm import LLMProvider
except ImportError:
    from llm import LLMProvider


class Interview:
    """Manages the interview session."""
    
    def __init__(self, llm_provider: LLMProvider, topic: str, num_questions: int = 5):
        """
        Initialize an interview session.
        
        Args:
            llm_provider: LLM provider instance
            topic: Interview topic
            num_questions: Number of questions to generate (3-5)
        """
        self.llm_provider = llm_provider
        self.topic = topic
        self.num_questions = max(3, min(5, num_questions))  # Clamp between 3-5
        self.questions: List[str] = []
        self.qa_pairs: List[Dict[str, str]] = []
        self.summary: Optional[str] = None
        self.timestamp = datetime.now().isoformat()
        self.completed = False
    
    def generate_questions(self) -> List[str]:
        """Generate interview questions for the topic."""
        print(f"\n Generating {self.num_questions} questions about '{self.topic}'...")
        self.questions = self.llm_provider.generate_questions(
            self.topic, 
            self.num_questions
        )
        return self.questions
    
    def conduct_interview(self, answer_collector) -> List[Dict[str, str]]:
        """
        Conduct the interview by asking questions and collecting answers.
        
        Args:
            answer_collector: Function that takes (question: str, question_num: int) -> str
        
        Returns:
            List of Q&A pairs
        """
        if not self.questions:
            self.generate_questions()
        
        self.qa_pairs = []
        
        print(f"\n{'='*80}")
        print(f"INTERVIEW: {self.topic}")
        print(f"{'='*80}\n")
        
        for i, question in enumerate(self.questions, 1):
            print(f"\n[Question {i}/{len(self.questions)}]")
            answer = answer_collector(question, i)
            
            self.qa_pairs.append({
                'question': question,
                'answer': answer
            })
        
        return self.qa_pairs
    
    def generate_summary(self) -> str:
        """Generate a summary of the interview responses."""
        if not self.qa_pairs:
            raise ValueError("Cannot generate summary: no Q&A pairs collected yet.")
        
        print("\n Generating summary of your responses...")
        self.summary = self.llm_provider.generate_summary(self.topic, self.qa_pairs)
        return self.summary
    
    def get_interview_data(self) -> Dict:
        """Get complete interview data as a dictionary."""
        return {
            'topic': self.topic,
            'timestamp': self.timestamp,
            'num_questions': self.num_questions,
            'questions': self.questions,
            'qa_pairs': self.qa_pairs,
            'summary': self.summary,
            'completed': self.completed
        }
    
    def complete(self):
        """Mark the interview as completed."""
        self.completed = True
