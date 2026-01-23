"""
FastAPI backend for the Interviewer UI.
"""

from datetime import datetime
import os
from typing import Dict, List, Optional
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

try:
    from backend.analysis import analyze_summary, analyze_all_summaries
    from backend.analysis import analyze_interviews_by_topic
    from backend.llm import get_llm_provider
    from backend.storage import InterviewStorage
except ImportError:
    from analysis import analyze_summary, analyze_all_summaries
    from analysis import analyze_interviews_by_topic
    from llm import get_llm_provider
    from storage import InterviewStorage


app = FastAPI(title="Interviewer API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

TOPICS = [
    "AI in the workplace",
    "Leadership and team culture",
    "Career growth and learning",
]
_EXCLUDED_TOPICS = {
    "ai tools and agents",
    "productivity tools",
}


def _normalize_topic(text: str) -> str:
    cleaned = text.replace("\u00A0", " ")
    cleaned = " ".join(cleaned.split()).strip().lower()
    return cleaned

_llm_provider = get_llm_provider("ollama")
_storage = InterviewStorage(
    storage_dir=os.path.join(os.path.dirname(__file__), "interviews")
)
_sessions: Dict[str, Dict] = {}


class CreateInterviewRequest(BaseModel):
    topic: str = Field(..., min_length=3)
    num_questions: int = Field(5, ge=3, le=5)


class CreateInterviewResponse(BaseModel):
    interview_id: str
    question: str
    question_num: int
    total_questions: int


class AnswerRequest(BaseModel):
    answer: str = Field(..., min_length=1)


class AnswerResponse(BaseModel):
    done: bool
    question: Optional[str] = None
    question_num: Optional[int] = None
    total_questions: int
    summary: Optional[str] = None
    summary_analysis: Optional[Dict[str, object]] = None


class InterviewStatusResponse(BaseModel):
    interview_id: str
    topic: str
    completed: bool
    question_num: int
    total_questions: int
    qa_pairs: List[Dict[str, str]]
    summary: Optional[str] = None
    summary_analysis: Optional[Dict[str, object]] = None


@app.get("/api/health")
def health_check() -> Dict[str, str]:
    return {"status": "ok"}


@app.get("/api/topics")
def get_topics() -> Dict[str, List[str]]:
    filtered = [
        topic for topic in TOPICS if _normalize_topic(topic) not in _EXCLUDED_TOPICS
    ]
    return {"topics": filtered}


@app.post("/api/interviews", response_model=CreateInterviewResponse)
def create_interview(payload: CreateInterviewRequest) -> CreateInterviewResponse:
    questions = _llm_provider.generate_questions(payload.topic, payload.num_questions)
    if not questions:
        raise HTTPException(status_code=500, detail="Failed to generate questions.")

    interview_id = str(uuid4())
    _sessions[interview_id] = {
        "topic": payload.topic,
        "timestamp": datetime.now().isoformat(),
        "num_questions": payload.num_questions,
        "questions": questions,
        "qa_pairs": [],
        "current_index": 0,
        "summary": None,
        "summary_analysis": None,
        "completed": False,
    }

    return CreateInterviewResponse(
        interview_id=interview_id,
        question=questions[0],
        question_num=1,
        total_questions=payload.num_questions,
    )


@app.post("/api/interviews/{interview_id}/answer", response_model=AnswerResponse)
def submit_answer(interview_id: str, payload: AnswerRequest) -> AnswerResponse:
    session = _sessions.get(interview_id)
    if not session:
        raise HTTPException(status_code=404, detail="Interview not found.")

    if session["completed"]:
        return AnswerResponse(
            done=True,
            total_questions=session["num_questions"],
            summary=session.get("summary"),
            summary_analysis=session.get("summary_analysis"),
        )

    current_index = session["current_index"]
    questions = session["questions"]
    if current_index >= len(questions):
        raise HTTPException(status_code=400, detail="Interview already completed.")

    answer_text = payload.answer.strip() or "[No answer provided]"
    current_question = questions[current_index]

    session["qa_pairs"].append(
        {"question": current_question, "answer": answer_text}
    )

    session["current_index"] += 1

    if session["current_index"] >= session["num_questions"]:
        summary = _llm_provider.generate_summary(session["topic"], session["qa_pairs"])
        summary_analysis = analyze_summary(summary)
        session["summary"] = summary
        session["summary_analysis"] = summary_analysis
        session["completed"] = True

        interview_data = {
            "topic": session["topic"],
            "timestamp": session["timestamp"],
            "num_questions": session["num_questions"],
            "questions": session["questions"],
            "qa_pairs": session["qa_pairs"],
            "summary": summary,
            "summary_analysis": summary_analysis,
            "completed": True,
        }
        _storage.save_interview(interview_data)
        _storage.export_to_text(interview_data)

        return AnswerResponse(
            done=True,
            total_questions=session["num_questions"],
            summary=summary,
            summary_analysis=summary_analysis,
        )

    next_question = session["questions"][session["current_index"]]
    return AnswerResponse(
        done=False,
        question=next_question,
        question_num=session["current_index"] + 1,
        total_questions=session["num_questions"],
    )


@app.get("/api/interviews/{interview_id}", response_model=InterviewStatusResponse)
def get_interview(interview_id: str) -> InterviewStatusResponse:
    session = _sessions.get(interview_id)
    if not session:
        raise HTTPException(status_code=404, detail="Interview not found.")

    return InterviewStatusResponse(
        interview_id=interview_id,
        topic=session["topic"],
        completed=session["completed"],
        question_num=min(session["current_index"] + 1, session["num_questions"]),
        total_questions=session["num_questions"],
        qa_pairs=session["qa_pairs"],
        summary=session.get("summary"),
        summary_analysis=session.get("summary_analysis"),
    )


@app.get("/api/analysis/all")
def analyze_all() -> Dict[str, object]:
    interviews = _storage.list_interviews()
    answer_texts: List[str] = []
    for item in interviews:
        data = _storage.load_interview(item["filepath"])
        qa_pairs = data.get("qa_pairs", [])
        answers = [qa.get("answer", "") for qa in qa_pairs if qa.get("answer")]
        if answers:
            answer_texts.append("\n".join(answers))

    return analyze_all_summaries(answer_texts)


@app.get("/api/analysis/topics")
def analyze_topics() -> Dict[str, Dict[str, object]]:
    interviews = _storage.list_interviews()
    records: List[Dict[str, object]] = []
    for item in interviews:
        data = _storage.load_interview(item["filepath"])
        records.append(data)

    results = analyze_interviews_by_topic(records)
    return {
        topic: data
        for topic, data in results.items()
        if _normalize_topic(topic) not in _EXCLUDED_TOPICS
    }
