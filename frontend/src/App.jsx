import { useEffect, useMemo, useState } from "react";

const API_BASE = "http://localhost:8000/api";

const statusCopy = {
  idle: "Ready when you are.",
  loading: "Warming up the interview engine...",
  inProgress: "Keep it honest.",
  complete: "Interview complete. Summary below.",
  error: "Something went sideways. Try again.",
};

export default function App() {
  const [topics, setTopics] = useState([]);
  const [topic, setTopic] = useState("");
  const [numQuestions, setNumQuestions] = useState(5);
  const [interviewId, setInterviewId] = useState(null);
  const [question, setQuestion] = useState("");
  const [questionNum, setQuestionNum] = useState(1);
  const [totalQuestions, setTotalQuestions] = useState(5);
  const [answer, setAnswer] = useState("");
  const [qaPairs, setQaPairs] = useState([]);
  const [summary, setSummary] = useState("");
  const [summaryAnalysis, setSummaryAnalysis] = useState(null);
  const [status, setStatus] = useState("idle");
  const [error, setError] = useState("");
  const [slideIndex, setSlideIndex] = useState(0);
  const [activePanel, setActivePanel] = useState("chat");

  useEffect(() => {
    fetch(`${API_BASE}/topics`)
      .then((res) => res.json())
      .then((data) => {
        setTopics(data.topics || []);
        if (data.topics?.length) {
          setTopic(data.topics[0]);
        }
      })
      .catch(() => {
        setError("Failed to load topics.");
        setStatus("error");
      });
  }, []);

  useEffect(() => {
    if (qaPairs.length === 0 && slideIndex !== 0) {
      setSlideIndex(0);
      return;
    }
    if (qaPairs.length > 0 && slideIndex > qaPairs.length - 1) {
      setSlideIndex(qaPairs.length - 1);
    }
  }, [qaPairs.length, slideIndex]);

  const progress = useMemo(() => {
    if (!totalQuestions) return 0;
    return Math.min(100, Math.round(((questionNum - 1) / totalQuestions) * 100));
  }, [questionNum, totalQuestions]);

  const startInterview = async () => {
    setStatus("loading");
    setError("");
    setQaPairs([]);
    setSummary("");
    setSummaryAnalysis(null);

    try {
      const res = await fetch(`${API_BASE}/interviews`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          topic,
          num_questions: Number(numQuestions),
        }),
      });
      if (!res.ok) {
        throw new Error("Failed to start interview.");
      }
      const data = await res.json();
      setInterviewId(data.interview_id);
      setQuestion(data.question);
      setQuestionNum(data.question_num);
      setTotalQuestions(data.total_questions);
      setStatus("inProgress");
    } catch (err) {
      setError(err.message || "Failed to start interview.");
      setStatus("error");
    }
  };

  const submitAnswer = async (event) => {
    event.preventDefault();
    if (!answer.trim() || !interviewId) return;

    const previousQuestion = question;
    const previousAnswer = answer.trim();
    setAnswer("");

    try {
      const res = await fetch(`${API_BASE}/interviews/${interviewId}/answer`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ answer: previousAnswer }),
      });
      if (!res.ok) {
        throw new Error("Failed to submit answer.");
      }
      const data = await res.json();
      setQaPairs((prev) => [
        ...prev,
        { question: previousQuestion, answer: previousAnswer },
      ]);
      setSlideIndex((prev) => prev + 1);

      if (data.done) {
        setSummary(data.summary || "");
        setSummaryAnalysis(data.summary_analysis || null);
        setStatus("complete");
        return;
      }

      setQuestion(data.question);
      setQuestionNum(data.question_num);
    } catch (err) {
      setError(err.message || "Failed to submit answer.");
      setStatus("error");
    }
  };

  const resetInterview = () => {
    setInterviewId(null);
    setQuestion("");
    setQuestionNum(1);
    setTotalQuestions(numQuestions);
    setQaPairs([]);
    setSummary("");
    setSummaryAnalysis(null);
    setStatus("idle");
    setError("");
    setSlideIndex(0);
    setActivePanel("chat");
  };

  const chatMessages = useMemo(() => {
    const items = [];
    qaPairs.forEach((pair) => {
      items.push({ role: "assistant", content: pair.question });
      items.push({ role: "user", content: pair.answer });
    });
    if (status === "inProgress" && question) {
      items.push({ role: "assistant", content: question });
    }
    if (status === "complete" && summary) {
      items.push({ role: "assistant", content: `Summary:\n${summary}` });
      if (summaryAnalysis) {
        const label = summaryAnalysis.sentiment_label || "neutral";
        const score = summaryAnalysis.sentiment_score?.toFixed(2);
        items.push({
          role: "assistant",
          content: `Summary analysis:\nSentiment: ${label} (${score})`,
        });
      }
    }
    return items;
  }, [qaPairs, question, status, summary, summaryAnalysis]);

  return (
    <div className="app">
      <header className="topbar">
        <div className="brand">
          <span className="brand-title">AI interviewer </span>
          <span className="brand-subtitle">Local Llama 2</span>
        </div>
        <div className="controls">
          <select
            value={topic}
            onChange={(event) => setTopic(event.target.value)}
            disabled={status === "loading"}
          >
            {topics.map((option) => (
              <option key={option} value={option}>
                {option}
              </option>
            ))}
          </select>
          <div className="stepper">
            <button
              type="button"
              onClick={() => setNumQuestions((value) => Math.max(3, value - 1))}
              disabled={status === "loading"}
            >
              -
            </button>
            <span>{numQuestions}</span>
            <button
              type="button"
              onClick={() => setNumQuestions((value) => Math.min(5, value + 1))}
              disabled={status === "loading"}
            >
              +
            </button>
          </div>
          <button
            className="primary"
            onClick={startInterview}
            disabled={!topic || status === "loading"}
          >
            Start interview
          </button>
          {status === "complete" ? (
            <button className="ghost" onClick={resetInterview}>
              New interview
            </button>
          ) : null}
        </div>
        <div className="status">
          <span>{statusCopy[status]}</span>
          {error ? <span className="status-error">{error}</span> : null}
        </div>
      </header>

      <main className="layout">
        <aside className="menu">
          <button
            type="button"
            className={`menu-btn ${activePanel === "chat" ? "active" : ""}`}
            onClick={() => setActivePanel("chat")}
          >
            Chat
          </button>
          <button
            type="button"
            className={`menu-btn ${activePanel === "transcript" ? "active" : ""}`}
            onClick={() => setActivePanel("transcript")}
          >
            Transcript
          </button>
          <button
            type="button"
            className={`menu-btn ${activePanel === "summary" ? "active" : ""}`}
            onClick={() => setActivePanel("summary")}
          >
            Summary
          </button>
        </aside>

        <section className="panel-view">
          {activePanel === "chat" ? (
            <div className="chat">
          <div className="progress">
            <div className="progress-bar">
              <span style={{ width: `${progress}%` }} />
            </div>
            <span>
              Question {questionNum} of {totalQuestions}
            </span>
          </div>
          <div className="messages">
            {chatMessages.length === 0 ? (
              <div className="empty">
                Start an interview to see the first question.
              </div>
            ) : (
              chatMessages.map((item, index) => (
                <div key={`${item.role}-${index}`} className={`bubble ${item.role}`}>
                  {item.content}
                </div>
              ))
            )}
          </div>
          <form onSubmit={submitAnswer} className="composer">
            <textarea
              placeholder="Type your answer..."
              value={answer}
              onChange={(event) => setAnswer(event.target.value)}
              disabled={status !== "inProgress"}
            />
            <button
              className="primary"
              type="submit"
              disabled={status !== "inProgress" || !answer.trim()}
            >
              Send
            </button>
          </form>
            </div>
          ) : null}

          {activePanel === "transcript" ? (
            <div className="panel transcript-panel">
              <div className="panel-head">
                <h2>Transcript</h2>
                <div className="carousel-controls">
                  <button
                    type="button"
                    className="ghost"
                    onClick={() => setSlideIndex((prev) => Math.max(0, prev - 1))}
                    disabled={qaPairs.length === 0 || slideIndex === 0}
                  >
                    Prev
                  </button>
                  <span className="carousel-count">
                    {qaPairs.length ? slideIndex + 1 : 0}/{qaPairs.length}
                  </span>
                  <button
                    type="button"
                    className="ghost"
                    onClick={() =>
                      setSlideIndex((prev) =>
                        Math.min(qaPairs.length - 1, prev + 1)
                      )
                    }
                    disabled={
                      qaPairs.length === 0 || slideIndex >= qaPairs.length - 1
                    }
                  >
                    Next
                  </button>
                </div>
              </div>
              {qaPairs.length === 0 ? (
                <p className="muted">Your interview notes will appear here.</p>
              ) : (
                <div className="carousel">
                  {(() => {
                    const safeIndex = Math.min(slideIndex, qaPairs.length - 1);
                    const current = qaPairs[safeIndex];
                    return (
                      <div className="qa">
                        <span className="tag">Q{safeIndex + 1}</span>
                        <h4>{current.question}</h4>
                        <p>{current.answer}</p>
                      </div>
                    );
                  })()}
                </div>
              )}
            </div>
          ) : null}

          {activePanel === "summary" ? (
            <div className="panel summary-panel">
              <h2>Summary</h2>
              {summary ? (
                <>
                  <p className="summary-text">{summary}</p>
                  {summaryAnalysis ? (
                    <div className="summary-meta">
                      <span>
                        Sentiment: {summaryAnalysis.sentiment_label} (
                        {summaryAnalysis.sentiment_score?.toFixed(2)})
                      </span>
                    </div>
                  ) : null}
                </>
              ) : (
                <p className="muted">
                  The summary appears after the final answer is submitted.
                </p>
              )}
            </div>
          ) : null}
        </section>
      </main>
    </div>
  );
}
