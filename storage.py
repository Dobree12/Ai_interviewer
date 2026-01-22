"""
Storage module for saving and loading interview transcripts and summaries.
"""

import json
import os
from datetime import datetime
from typing import Dict, List, Optional
from pathlib import Path


class InterviewStorage:
    """Handles storage and retrieval of interview data."""
    
    def __init__(self, storage_dir: str = "interviews"):
        """Initialize storage with a directory for interview files."""
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(exist_ok=True)
    
    def save_interview(self, interview_data: Dict) -> str:
        """
        Save an interview to a JSON file.
        
        Args:
            interview_data: Dictionary containing interview information:
                - topic: str
                - timestamp: str
                - questions: List[str]
                - qa_pairs: List[Dict[str, str]]
                - summary: str
        
        Returns:
            Path to the saved file
        """
        # Generate filename with timestamp
        timestamp = interview_data.get('timestamp', datetime.now().isoformat())
        safe_topic = "".join(c for c in interview_data.get('topic', 'interview') if c.isalnum() or c in (' ', '-', '_')).strip()[:50]
        safe_topic = safe_topic.replace(' ', '_')
        
        filename = f"{timestamp.replace(':', '-').split('.')[0]}_{safe_topic}.json"
        filepath = self.storage_dir / filename
        
        # Ensure unique filename
        counter = 1
        while filepath.exists():
            name_part = filepath.stem
            filepath = self.storage_dir / f"{name_part}_{counter}.json"
            counter += 1
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(interview_data, f, indent=2, ensure_ascii=False)
        
        return str(filepath)
    
    def load_interview(self, filepath: str) -> Dict:
        """Load an interview from a JSON file."""
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def list_interviews(self) -> List[Dict]:
        """List all saved interviews with metadata."""
        interviews = []
        
        for filepath in sorted(self.storage_dir.glob("*.json"), reverse=True):
            try:
                data = self.load_interview(str(filepath))
                interviews.append({
                    'filepath': str(filepath),
                    'filename': filepath.name,
                    'topic': data.get('topic', 'Unknown'),
                    'timestamp': data.get('timestamp', 'Unknown'),
                    'num_questions': len(data.get('qa_pairs', []))
                })
            except Exception as e:
                print(f"Error loading {filepath}: {e}")
        
        return interviews
    
    def export_to_text(self, interview_data: Dict, filepath: Optional[str] = None) -> str:
        """
        Export interview to a human-readable text file.
        
        Args:
            interview_data: Interview data dictionary
            filepath: Optional custom filepath, otherwise auto-generated
        
        Returns:
            Path to the saved text file
        """
        if filepath is None:
            timestamp = interview_data.get('timestamp', datetime.now().isoformat())
            safe_topic = "".join(c for c in interview_data.get('topic', 'interview') if c.isalnum() or c in (' ', '-', '_')).strip()[:50]
            safe_topic = safe_topic.replace(' ', '_')
            filename = f"{timestamp.replace(':', '-').split('.')[0]}_{safe_topic}.txt"
            filepath = self.storage_dir / filename
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write("=" * 80 + "\n")
            f.write(f"INTERVIEW TRANSCRIPT\n")
            f.write("=" * 80 + "\n\n")
            f.write(f"Topic: {interview_data.get('topic', 'N/A')}\n")
            f.write(f"Date: {interview_data.get('timestamp', 'N/A')}\n\n")
            f.write("-" * 80 + "\n\n")
            
            # Write Q&A pairs
            for i, qa in enumerate(interview_data.get('qa_pairs', []), 1):
                f.write(f"Question {i}:\n")
                f.write(f"{qa.get('question', 'N/A')}\n\n")
                f.write(f"Answer {i}:\n")
                f.write(f"{qa.get('answer', 'N/A')}\n\n")
                f.write("-" * 80 + "\n\n")
            
            # Write summary
            f.write("\n" + "=" * 80 + "\n")
            f.write("SUMMARY\n")
            f.write("=" * 80 + "\n\n")
            f.write(interview_data.get('summary', 'No summary available.') + "\n")

            # Write summary analysis (if present)
            analysis = interview_data.get("summary_analysis")
            if analysis:
                f.write("\n" + "=" * 80 + "\n")
                f.write("SUMMARY ANALYSIS\n")
                f.write("=" * 80 + "\n\n")
                f.write(f"Sentiment: {analysis.get('sentiment_label', 'neutral')} ({analysis.get('sentiment_score', 0.0):.2f})\n")
                keywords = analysis.get("keywords", [])
                if keywords:
                    f.write(f"Keywords: {', '.join(keywords)}\n")
        
        return str(filepath)
