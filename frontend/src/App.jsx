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
  const [overallAnalysis, setOverallAnalysis] = useState(null);
  const [analysisError, setAnalysisError] = useState("");
  const [analysisLoading, setAnalysisLoading] = useState(false);
  const [topicInsights, setTopicInsights] = useState(null);
  const [topicError, setTopicError] = useState("");
  const [topicLoading, setTopicLoading] = useState(false);
  const [activeTopic, setActiveTopic] = useState("");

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

  useEffect(() => {
    if (activePanel !== "insights" || overallAnalysis || analysisLoading) {
      return;
    }
    setAnalysisLoading(true);
    setAnalysisError("");
    fetch(`${API_BASE}/analysis/all`)
      .then((res) => res.json())
      .then((data) => {
        setOverallAnalysis(data);
        setAnalysisLoading(false);
      })
      .catch(() => {
        setAnalysisError("Failed to load analysis.");
        setAnalysisLoading(false);
      });
  }, [activePanel, overallAnalysis, analysisLoading]);

  useEffect(() => {
    if (activePanel !== "insights" || topicInsights || topicLoading) {
      return;
    }
    setTopicLoading(true);
    setTopicError("");
    fetch(`${API_BASE}/analysis/topics`)
      .then((res) => res.json())
      .then((data) => {
        setTopicInsights(data);
        setTopicLoading(false);
      })
      .catch(() => {
        setTopicError("Failed to load topic insights.");
        setTopicLoading(false);
      });
  }, [activePanel, topicInsights, topicLoading]);

  useEffect(() => {
    if (!topicInsights) return;
    if (!activeTopic || !topicInsights[activeTopic]) {
      const topics = Object.keys(topicInsights);
      setActiveTopic(topics[0] || "");
    }
  }, [topicInsights, activeTopic]);

  const progress = useMemo(() => {
    if (!totalQuestions) return 0;
    if (status === "complete") return 100;
    const answered = qaPairs.length;
    return Math.min(100, Math.round((answered / totalQuestions) * 100));
  }, [qaPairs.length, totalQuestions, status]);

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

  const submitAnswer = async (e) => {
    e.preventDefault();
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

  const summarySections = useMemo(() => parseSummary(summary), [summary]);

  return (
    <div className="app">
      <header className="topbar">
        <div className="brand">
          <span className="brand-title">AI interviewer </span>
          <span className="brand-subtitle">Local Llama 2</span>
        </div>
        <div className="controls">
          <div className="control-block">
            <span className="control-label">Choose topic</span>
            <select
              value={topic}
              onChange={(e) => setTopic(e.target.value)}
              disabled={status === "loading"}
            >
              {topics.map((opt) => (
                <option key={opt} value={opt}>
                  {opt}
                </option>
              ))}
            </select>
          </div>
          <div className="control-block">
            <span className="control-label">Questions</span>
            <div className="stepper">
              <button
                type="button"
                onClick={() => setNumQuestions((v) => Math.max(3, v - 1))}
                disabled={status === "loading"}
              >
                -
              </button>
              <span>{numQuestions}</span>
              <button
                type="button"
                onClick={() => setNumQuestions((v) => Math.min(5, v + 1))}
                disabled={status === "loading"}
              >
                +
              </button>
            </div>
          </div>
          <button
            className="primary"
            onClick={startInterview}
            disabled={!topic || status === "loading"}
          >
            Start interview
          </button>
          {status === "complete" && (
            <button className="ghost" onClick={resetInterview}>
              New interview
            </button>
          )}
        </div>
        <div className="status">
          <span>{statusCopy[status]}</span>
          {error && <span className="status-error">{error}</span>}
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
          <button
            type="button"
            className={`menu-btn ${activePanel === "insights" ? "active" : ""}`}
            onClick={() => setActivePanel("insights")}
          >
            Insights
          </button>
        </aside>

        <section className="panel-view">
          {activePanel === "chat" && (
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
                  chatMessages.map((item, i) => (
                    <div key={`${item.role}-${i}`} className={`bubble ${item.role}`}>
                      {item.content}
                    </div>
                  ))
                )}
              </div>
              <div className="composer">
                <textarea
                  placeholder="Type your answer..."
                  value={answer}
                  onChange={(e) => setAnswer(e.target.value)}
                  disabled={status !== "inProgress"}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' && !e.shiftKey) {
                      e.preventDefault();
                      submitAnswer(e);
                    }
                  }}
                />
                <button
                  className="primary"
                  type="button"
                  onClick={submitAnswer}
                  disabled={status !== "inProgress" || !answer.trim()}
                >
                  Send
                </button>
              </div>
            </div>
          )}

          {activePanel === "transcript" && (
            <div className="panel transcript-panel">
              <div className="panel-head">
                <h2>Transcript</h2>
                <div className="carousel-controls">
                  <button
                    type="button"
                    className="ghost"
                    onClick={() => setSlideIndex((p) => Math.max(0, p - 1))}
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
                    onClick={() => setSlideIndex((p) => Math.min(qaPairs.length - 1, p + 1))}
                    disabled={qaPairs.length === 0 || slideIndex >= qaPairs.length - 1}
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
                    const idx = Math.min(slideIndex, qaPairs.length - 1);
                    const curr = qaPairs[idx];
                    return (
                      <div className="qa">
                        <span className="tag">Q{idx + 1}</span>
                        <h4>{curr.question}</h4>
                        <p>{curr.answer}</p>
                      </div>
                    );
                  })()}
                </div>
              )}
            </div>
          )}

          {activePanel === "summary" && (
            <div className="panel summary-panel">
              <h2>Summary</h2>
              {summary ? (
                <>
                  <div className="summary-blocks">
                    {summarySections.map((section, idx) => (
                      <div key={`${section.title}-${idx}`} className="summary-block">
                        {section.title && <h3>{section.title}</h3>}
                        {section.lines.map((line, lineIdx) => (
                          <p key={`${section.title}-${lineIdx}`}>{line}</p>
                        ))}
                        {section.bullets.length > 0 && (
                          <ul className="summary-list">
                            {section.bullets.map((item, itemIdx) => (
                              <li key={`${section.title}-item-${itemIdx}`}>{item}</li>
                            ))}
                          </ul>
                        )}
                      </div>
                    ))}
                  </div>
                  {summaryAnalysis && (
                    <div className="summary-meta">
                      <span>
                        Sentiment: {summaryAnalysis.sentiment_label} (
                        {summaryAnalysis.sentiment_score?.toFixed(2)})
                      </span>
                    </div>
                  )}
                </>
              ) : (
                <p className="muted">
                  The summary appears after the final answer is submitted.
                </p>
              )}
            </div>
          )}

          {activePanel === "insights" && (
            <div className="panel insights-panel">
              <div className="panel-head">
                <h2>Analyze all summaries</h2>
                <button
                  type="button"
                  className="ghost"
                  onClick={() => {
                    setOverallAnalysis(null);
                    setAnalysisError("");
                    setTopicInsights(null);
                    setTopicError("");
                    setActiveTopic("");
                  }}
                  disabled={analysisLoading || topicLoading}
                >
                  Refresh
                </button>
              </div>
              {analysisLoading ? (
                <p className="muted">Loading insights...</p>
              ) : analysisError ? (
                <p className="status-error">{analysisError}</p>
              ) : overallAnalysis ? (
                <div className="insights">
                  <div className="chart">
                    {(() => {
                      const dist = overallAnalysis.sentiment_distribution || {};
                      const pos = Number(dist.positive ?? 0);
                      const neu = Number(dist.neutral ?? 0);
                      const neg = Number(dist.negative ?? 0);
                      
                      const tot = pos + neu + neg;
                      const normPos = tot > 0 ? Math.round((pos / tot) * 100) : 0;
                      const normNeu = tot > 0 ? Math.round((neu / tot) * 100) : 0;
                      const normNeg = tot > 0 ? (100 - normPos - normNeu) : 0;
                      
                      const posEnd = normPos;
                      const neuEnd = normPos + normNeu;
                      
                      const conicStyle = {
                        background: normPos + normNeu + normNeg > 0 
                          ? `conic-gradient(
                              var(--accent) 0% ${posEnd}%,
                              #facc15 ${posEnd}% ${neuEnd}%,
                              #f97316 ${neuEnd}% 100%
                            )`
                          : '#e5e7eb',
                      };
                      
                      return (
                        <div className="donut-wrap">
                          <div className="donut" style={conicStyle}>
                            <div className="donut-center">
                              <div className="donut-total">{tot > 0 ? tot : 0}</div>
                              <div className="donut-label">Total</div>
                            </div>
                          </div>
                          <div className="donut-legend">
                            <div className="legend-row">
                              <span className="legend-dot positive" />
                              <span>Optimistic</span>
                              <span className="legend-value">{normPos}%</span>
                            </div>
                            <div className="legend-row">
                              <span className="legend-dot neutral" />
                              <span>Neutral</span>
                              <span className="legend-value">{normNeu}%</span>
                            </div>
                            <div className="legend-row">
                              <span className="legend-dot negative" />
                              <span>Pessimistic</span>
                              <span className="legend-value">{normNeg}%</span>
                            </div>
                          </div>
                        </div>
                      );
                    })()}
                  </div>
                  <div className="insight-meta">
                    <span>Interviews analyzed: {overallAnalysis.count ?? 0}</span>
                  </div>
                </div>
              ) : (
                <p className="muted">No interviews analyzed yet.</p>
              )}

              <div className="topics-block">
                <h3>Topic radar</h3>
                {topicLoading ? (
                  <p className="muted">Loading topics...</p>
                ) : topicError ? (
                  <p className="status-error">{topicError}</p>
                ) : topicInsights ? (
                  <div className="topic-single">
                    <div className="topic-tabs">
                      {Object.keys(topicInsights).map((tn) => (
                        <button
                          key={tn}
                          type="button"
                          className={`tab-btn ${activeTopic === tn ? "active" : ""}`}
                          onClick={() => setActiveTopic(tn)}
                        >
                          {tn}
                        </button>
                      ))}
                    </div>
                    {activeTopic ? (
                      (() => {
                        const vals = topicInsights[activeTopic]?.feelings_percent || {};
                        const pts = buildRadarPoints(vals, 200, 70, 60);
                        return (
                          <div className="topic-card">
                            <h4>{activeTopic}</h4>
                            <svg viewBox="0 0 200 200" className="radar">
                              <circle cx="100" cy="100" r="70" className="radar-grid-circle" opacity="0.3" />
                              <circle cx="100" cy="100" r="52.5" className="radar-grid-circle" opacity="0.2" />
                              <circle cx="100" cy="100" r="35" className="radar-grid-circle" opacity="0.15" />
                              <circle cx="100" cy="100" r="17.5" className="radar-grid-circle" opacity="0.1" />
                              
                              {pts.axes.map((axis, i) => (
                                <line
                                  key={`${activeTopic}-axis-${i}`}
                                  x1="100"
                                  y1="100"
                                  x2={axis.x}
                                  y2={axis.y}
                                  className="radar-axis"
                                  strokeWidth="0.5"
                                  opacity="0.3"
                                />
                              ))}
                              
                              <polygon
                                points={pts.data}
                                className="radar-shape"
                                strokeWidth="2"
                              />
                              
                              {pts.dataPoints.map((pt, i) => (
                                <circle
                                  key={`${activeTopic}-point-${i}`}
                                  cx={pt.x}
                                  cy={pt.y}
                                  r="3"
                                  className="radar-point"
                                />
                              ))}
                              
                              {pts.labels.map((lbl, i) => {
                                const spot = pts.labelPoints[i];
                                return (
                                  <text
                                    key={`${activeTopic}-label-${lbl}`}
                                    x={spot.x}
                                    y={spot.y}
                                    textAnchor={spot.anchor}
                                    dominantBaseline={spot.baseline}
                                    className="radar-label"
                                    fontSize="10"
                                    fontWeight="500"
                                  >
                                    {lbl}
                                  </text>
                                );
                              })}
                            </svg>
                            <div className="radar-legend">
                              {pts.labels.map((lbl) => {
                                const val = vals[lbl] ?? 0;
                                return (
                                  <span key={`${activeTopic}-${lbl}`}>
                                    {lbl}: {Number(val).toFixed(1)}%
                                  </span>
                                );
                              })}
                            </div>
                          </div>
                        );
                      })()
                    ) : (
                      <p className="muted">Select a topic to view the radar.</p>
                    )}
                  </div>
                ) : (
                  <p className="muted">No topic data available yet.</p>
                )}
              </div>
            </div>
          )}
        </section>
      </main>

      <style jsx>{`
        .donut {
          position: relative;
          width: 160px;
          height: 160px;
          border-radius: 50%;
          display: flex;
          align-items: center;
          justify-content: center;
        }
        
        .donut-center {
          position: absolute;
          width: 100px;
          height: 100px;
          border-radius: 50%;
          background: white;
          display: flex;
          flex-direction: column;
          align-items: center;
          justify-content: center;
        }
        
        .donut-total {
          font-size: 28px;
          font-weight: bold;
          color: #1f2937;
        }
        
        .donut-label {
          font-size: 12px;
          color: #6b7280;
          text-transform: uppercase;
        }
        
        .radar-grid-circle {
          fill: none;
          stroke: #e5e7eb;
          stroke-width: 1;
        }
        
        .radar-point {
          fill: var(--accent);
          stroke: white;
          stroke-width: 2;
        }
        
        .radar-shape {
          fill: var(--accent);
          fill-opacity: 0.2;
          stroke: var(--accent);
        }
      `}</style>
    </div>
  );
}

function buildRadarPoints(values, size, radius, maxScale = 60) {
  const labels = [
    "satisfaction",
    "frustration",
    "trust",
    "hope",
    "doubt",
    "worry",
  ];
  const center = size / 2;
  const step = (Math.PI * 2) / labels.length;

  const axes = labels.map((_, i) => {
    const angle = -Math.PI / 2 + i * step;
    return {
      x: center + Math.cos(angle) * radius,
      y: center + Math.sin(angle) * radius,
    };
  });

  const labelRadius = radius + 20;
  const labelPoints = labels.map((_, i) => {
    const angle = -Math.PI / 2 + i * step;
    const cos = Math.cos(angle);
    const sin = Math.sin(angle);
    
    let anchor = "middle";
    if (cos > 0.2) anchor = "start";
    if (cos < -0.2) anchor = "end";
    
    let baseline = "middle";
    if (sin > 0.2) baseline = "hanging";
    if (sin < -0.2) baseline = "baseline";
    
    return {
      x: center + cos * labelRadius,
      y: center + sin * labelRadius,
      anchor,
      baseline,
    };
  });

  const dataPoints = labels.map((label, i) => {
    const angle = -Math.PI / 2 + i * step;
    const rawValue = values[label];
    const value = Math.max(0, Math.min(maxScale, Number(rawValue) || 0));
    const distance = (value / maxScale) * radius;
    
    return {
      x: center + Math.cos(angle) * distance,
      y: center + Math.sin(angle) * distance,
      value: value,
    };
  });

  const data = dataPoints
    .map((pt) => `${pt.x.toFixed(2)},${pt.y.toFixed(2)}`)
    .join(" ");

  return { 
    data, 
    axes, 
    labels, 
    labelPoints,
    dataPoints 
  };
}

function parseSummary(raw) {
  if (!raw) return [];
  const lines = raw
    .split(/\r?\n/)
    .map((line) => line.trim())
    .filter(Boolean);

  const sections = [];
  let current = { title: "", lines: [], bullets: [] };

  const push = () => {
    if (current.title || current.lines.length || current.bullets.length) {
      sections.push(current);
    }
    current = { title: "", lines: [], bullets: [] };
  };

  const headerMatch = (line) => {
    const match = line.match(
      /^(\d+[\).\s-]*)?(summary|overall sentiments?|sentiment)\b[:\-]?\s*(.*)$/i
    );
    if (!match) return null;
    return {
      title:
        match[2].toLowerCase().startsWith("summary")
          ? "Summary"
          : "Overall sentiments",
      rest: match[3]?.trim() || "",
    };
  };

  for (const line of lines) {
    const header = headerMatch(line);
    if (header) {
      push();
      current.title = header.title;
      if (header.rest) current.lines.push(header.rest);
      continue;
    }

    if (/^[-*]\s+/.test(line)) {
      current.bullets.push(line.replace(/^[-*]\s+/, ""));
      continue;
    }

    const cleaned = line.replace(/^\d+[\).\s]+/, "").trim();
    if (cleaned) current.lines.push(cleaned);
  }

  push();

  if (!sections.length) {
    return [{ title: "Summary", lines, bullets: [] }];
  }

  return sections;
}
