import { useEffect, useState } from "react";
import axios from "axios";
import "./Dashboard.css";

const API_URL = "http://127.0.0.1:8000";

function Dashboard({ onStartAssessment, onOpenSupport }) {
  const [apiStatus, setApiStatus] = useState("Checking...");
  const [cases, setCases] = useState([]);
  const [activePage, setActivePage] = useState("Overview");
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);

  // Human Review States
  const [reviewData, setReviewData] = useState(() => {
    try {
      return JSON.parse(
        localStorage.getItem("trauma_review_data") || "{}"
      );
    } catch {
      return {};
    }
  });

  const [selectedCase, setSelectedCase] = useState(null);
  const [reviewNote, setReviewNote] = useState("");
  const [supportPathway, setSupportPathway] = useState(
    "Not selected"
  );

  // Load backend health and synthetic cases
  useEffect(() => {
    const loadDashboard = async () => {
      try {
        const healthResponse = await axios.get(
          `${API_URL}/health`
        );

        if (healthResponse.data.status === "ok") {
          setApiStatus("Online");
        } else {
          setApiStatus("Unavailable");
        }

        const casesResponse = await axios.get(
          `${API_URL}/api/v1/assessments/synthetic-cases`
        );

        const data = casesResponse.data;

        if (Array.isArray(data)) {
          setCases(data);
        } else {
          setCases(
            data.cases ||
              data.items ||
              data.synthetic_cases ||
              data.results ||
              []
          );
        }
      } catch (error) {
        console.error("Dashboard API Error:", error);
        setApiStatus("Offline");
      } finally {
        setLoading(false);
      }
    };

    loadDashboard();
  }, []);

  // Navigation
  const navigation = [
    { name: "Overview", icon: "▦" },
    { name: "Case Explorer", icon: "▤" },
    { name: "AI Analysis", icon: "✧" },
    { name: "Human Review", icon: "♙" },
    { name: "Analytics", icon: "▥" },
    { name: "Settings", icon: "⚙" },
  ];

  // Search cases
  const filteredCases = cases.filter((item) =>
    JSON.stringify(item)
      .toLowerCase()
      .includes(search.toLowerCase())
  );

  // Generate stable case identifier
  const getCaseId = (item, index) =>
    String(item.case_id || item.id || `synthetic-${index}`);

  // Get review information
  const getReview = (id) =>
    reviewData[id] || {
      status: "Pending",
      notes: [],
      supportPathway: "Not selected",
      history: [],
    };

  // Save review information
  const saveReview = (id, updatedData, action) => {
    const previous = getReview(id);

    const updated = {
      ...previous,
      ...updatedData,
      history: [
        {
          action,
          timestamp: new Date().toLocaleString(),
        },
        ...previous.history,
      ],
    };

    setReviewData((current) => {
      const next = {
        ...current,
        [id]: updated,
      };

      localStorage.setItem(
        "trauma_review_data",
        JSON.stringify(next)
      );

      return next;
    });
  };

  // Update review status
  const updateReviewStatus = (id, status) => {
    saveReview(
      id,
      { status },
      `Status changed to ${status}`
    );
  };

  // Add reviewer note
  const addReviewerNote = (id) => {
    const note = reviewNote.trim();

    if (!note) return;

    const previous = getReview(id);

    saveReview(
      id,
      {
        notes: [
          {
            text: note,
            timestamp: new Date().toLocaleString(),
          },
          ...previous.notes,
        ],
      },
      "Reviewer note added"
    );

    setReviewNote("");
  };

  // Update support pathway
  const updateSupportPathway = (id, pathway) => {
    setSupportPathway(pathway);

    saveReview(
      id,
      { supportPathway: pathway },
      `Support pathway updated: ${pathway}`
    );
  };

  // Open selected case
  const openReviewCase = (item, index) => {
    const id = getCaseId(item, index);
    const review = getReview(id);

    setSelectedCase({
      ...item,
      reviewId: id,
    });

    setReviewNote("");
    setSupportPathway(review.supportPathway);
  };

  // =========================
  // OVERVIEW
  // =========================

  const renderOverview = () => (
    <>
      <div className="dashboard-heading">
        <div>
          <h1>Dashboard Overview</h1>
          <p>
            Welcome to AI Trauma Assessment System.
            Monitor your synthetic assessment environment.
          </p>
        </div>

        <button
          className="primary-button"
          onClick={onStartAssessment}
        >
          + Start Check-in
        </button>
      </div>

      <div className="stats-grid">
        <div className="stat-card">
          <div className="stat-icon">▤</div>
          <p>Synthetic Cases</p>
          <h2>{loading ? "..." : cases.length}</h2>
          <span>Demo dataset</span>
        </div>

        <div className="stat-card">
          <div className="stat-icon">◉</div>
          <p>Backend Status</p>

          <h2
            className={
              apiStatus === "Online"
                ? "status-online"
                : "status-offline"
            }
          >
            {apiStatus}
          </h2>

          <span>API connection</span>
        </div>

        <div className="stat-card">
          <div className="stat-icon">♙</div>
          <p>Human Review</p>
          <h2>Required</h2>
          <span>For all assessment outputs</span>
        </div>

        <div className="stat-card">
          <div className="stat-icon">◈</div>
          <p>Data Mode</p>
          <h2>Synthetic</h2>
          <span>Fictional demonstration data</span>
        </div>
      </div>

      <div className="dashboard-panels">
        <div className="dashboard-panel">
          <div className="panel-header">
            <div>
              <h3>System Information</h3>
              <p>Current application environment</p>
            </div>
          </div>

          <div className="system-row">
            <span>Backend API</span>
            <strong>{apiStatus}</strong>
          </div>

          <div className="system-row">
            <span>Data Source</span>
            <strong>Synthetic Only</strong>
          </div>

          <div className="system-row">
            <span>Clinical Validation</span>
            <strong>Not Validated</strong>
          </div>

          <div className="system-row">
            <span>Human Review</span>
            <strong>Required</strong>
          </div>
        </div>

        <div className="dashboard-panel">
          <div className="panel-header">
            <div>
              <h3>Quick Actions</h3>
              <p>Access important modules</p>
            </div>
          </div>

          <button
            className="quick-action"
            onClick={onStartAssessment}
          >
            <span>✧</span>
            <div>
              <strong>Start Wellbeing Check-in</strong>
              <small>Open the questionnaire</small>
            </div>
            <span>→</span>
          </button>

          <button
            className="quick-action"
            onClick={() => setActivePage("Case Explorer")}
          >
            <span>▤</span>
            <div>
              <strong>Explore Synthetic Cases</strong>
              <small>View fictional demonstration cases</small>
            </div>
            <span>→</span>
          </button>

          <button
            className="quick-action"
            onClick={onOpenSupport}
          >
            <span>♡</span>
            <div>
              <strong>Support Resources</strong>
              <small>Explore available support pathways</small>
            </div>
            <span>→</span>
          </button>
        </div>
      </div>

      <div className="dashboard-panel">
        <div className="panel-header">
          <div>
            <h3>Recent Synthetic Cases</h3>
            <p>Fictional cases available in the backend</p>
          </div>

          <button
            className="text-button"
            onClick={() => setActivePage("Case Explorer")}
          >
            View All →
          </button>
        </div>

        {loading ? (
          <p>Loading cases...</p>
        ) : cases.length === 0 ? (
          <div className="empty-state">
            No synthetic cases available.
          </div>
        ) : (
          <div className="case-list">
            {cases.slice(0, 5).map((item, index) => (
              <div
                className="case-row"
                key={getCaseId(item, index)}
              >
                <div>
                  <strong>
                    {item.title ||
                      item.case_id ||
                      item.id ||
                      `Synthetic Case ${index + 1}`}
                  </strong>

                  <small>
                    {item.description ||
                      "Fictional demonstration case"}
                  </small>
                </div>

                <span className="case-label">Synthetic</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </>
  );

  // =========================
  // CASE EXPLORER
  // =========================

  const renderCaseExplorer = () => (
    <>
      <div className="dashboard-heading">
        <div>
          <h1>Case Explorer</h1>
          <p>Explore fictional demonstration cases.</p>
        </div>
      </div>

      <div className="dashboard-panel">
        <input
          className="search-input"
          type="text"
          placeholder="Search synthetic cases..."
          value={search}
          onChange={(event) =>
            setSearch(event.target.value)
          }
        />

        {loading ? (
          <p>Loading cases...</p>
        ) : filteredCases.length === 0 ? (
          <div className="empty-state">
            No matching synthetic cases found.
          </div>
        ) : (
          <div className="case-list">
            {filteredCases.map((item, index) => (
              <div
                className="case-row"
                key={getCaseId(item, index)}
              >
                <div>
                  <strong>
                    {item.title ||
                      item.case_id ||
                      item.id ||
                      `Synthetic Case ${index + 1}`}
                  </strong>

                  <small>
                    {item.description ||
                      "Fictional demonstration case"}
                  </small>
                </div>

                <span className="case-label">Synthetic</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </>
  );

  // =========================
  // HUMAN REVIEW
  // =========================

  const renderHumanReview = () => {
    const reviewCases = cases.map((item, index) => {
      const id = getCaseId(item, index);

      return {
        ...item,
        reviewId: id,
        review: getReview(id),
      };
    });

    const pendingCount = reviewCases.filter(
      (item) => item.review.status === "Pending"
    ).length;

    const inReviewCount = reviewCases.filter(
      (item) => item.review.status === "In Review"
    ).length;

    const reviewedCount = reviewCases.filter(
      (item) => item.review.status === "Reviewed"
    ).length;

    const selectedReview = selectedCase
      ? getReview(selectedCase.reviewId)
      : null;

    return (
      <>
        <div className="dashboard-heading">
          <div>
            <h1>Human Review & Case Management</h1>
            <p>
              Review synthetic assessment cases and manage
              support pathways.
            </p>
          </div>
        </div>

        {/* Review Statistics */}

        <div className="stats-grid">
          <div className="stat-card">
            <div className="stat-icon">◷</div>
            <p>Pending Reviews</p>
            <h2>{pendingCount}</h2>
            <span>Awaiting review</span>
          </div>

          <div className="stat-card">
            <div className="stat-icon">◉</div>
            <p>In Review</p>
            <h2>{inReviewCount}</h2>
            <span>Currently being reviewed</span>
          </div>

          <div className="stat-card">
            <div className="stat-icon">✓</div>
            <p>Reviewed</p>
            <h2>{reviewedCount}</h2>
            <span>Review marked complete</span>
          </div>

          <div className="stat-card">
            <div className="stat-icon">▤</div>
            <p>Total Cases</p>
            <h2>{cases.length}</h2>
            <span>Synthetic dataset</span>
          </div>
        </div>

        {/* Review Queue */}

        <div className="dashboard-panel">
          <div className="panel-header">
            <div>
              <h3>Review Queue</h3>
              <p>
                Select a case to open its review details.
              </p>
            </div>
          </div>

          {loading ? (
            <p>Loading cases...</p>
          ) : reviewCases.length === 0 ? (
            <div className="empty-state">
              No synthetic cases available for review.
              <br />
              Check your backend connection.
            </div>
          ) : (
            <div className="case-list">
              {reviewCases.map((item, index) => (
                <div
                  className="review-case-row"
                  key={item.reviewId}
                >
                  <div>
                    <strong>
                      {item.title ||
                        item.case_id ||
                        item.id ||
                        `Synthetic Case ${index + 1}`}
                    </strong>

                    <small>
                      {item.description ||
                        "Fictional demonstration case"}
                    </small>

                    <span
                      className={`review-status ${
                        item.review.status
                          .toLowerCase()
                          .replace(" ", "-")
                      }`}
                    >
                      {item.review.status}
                    </span>
                  </div>

                  <button
                    className="primary-button"
                    onClick={() =>
                      openReviewCase(item, index)
                    }
                  >
                    Review Case →
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Selected Case Details */}

        {selectedCase && selectedReview && (
          <div className="dashboard-panel review-details">
            <div className="panel-header">
              <div>
                <h3>Case Review Details</h3>
                <p>
                  {selectedCase.title ||
                    selectedCase.case_id ||
                    selectedCase.id ||
                    "Synthetic Case"}
                </p>
              </div>

              <button
                className="text-button"
                onClick={() => setSelectedCase(null)}
              >
                Close ✕
              </button>
            </div>

            {/* Case Information */}

            <div className="review-detail-box">
              <h3>Case Information</h3>

              <p>
                <strong>Case ID: </strong>
                {selectedCase.reviewId}
              </p>

              <p>
                <strong>Description: </strong>
                {selectedCase.description ||
                  "No description available."}
              </p>

              <p>
                <strong>Data Type: </strong>
                Synthetic / Fictional
              </p>
            </div>

            {/* Review Status */}

            <label className="review-label">
              Review Status
            </label>

            <select
              className="search-input"
              value={selectedReview.status}
              onChange={(event) =>
                updateReviewStatus(
                  selectedCase.reviewId,
                  event.target.value
                )
              }
            >
              <option value="Pending">Pending</option>
              <option value="In Review">In Review</option>
              <option value="Reviewed">Reviewed</option>
            </select>

            {/* Support Pathway */}

            <label className="review-label">
              Support Pathway
            </label>

            <select
              className="search-input"
              value={selectedReview.supportPathway}
              onChange={(event) =>
                updateSupportPathway(
                  selectedCase.reviewId,
                  event.target.value
                )
              }
            >
              <option value="Not selected">
                Not selected
              </option>

              <option value="Counselling">
                Counselling
              </option>

              <option value="Legal Aid">
                Legal Aid
              </option>

              <option value="Medical Assistance">
                Medical Assistance
              </option>

              <option value="Trusted Person">
                Trusted Person
              </option>

              <option value="Emergency Support">
                Emergency Support
              </option>
            </select>

            {/* Reviewer Notes */}

            <label className="review-label">
              Reviewer Notes
            </label>

            <textarea
              className="review-textarea"
              placeholder="Enter review observations..."
              value={reviewNote}
              onChange={(event) =>
                setReviewNote(event.target.value)
              }
            />

            <button
              className="primary-button"
              onClick={() =>
                addReviewerNote(selectedCase.reviewId)
              }
              disabled={!reviewNote.trim()}
            >
              Save Reviewer Note
            </button>

            {/* Previous Notes */}

            <div className="review-history">
              <h3>Reviewer Notes History</h3>

              {selectedReview.notes.length === 0 ? (
                <p>No reviewer notes added yet.</p>
              ) : (
                selectedReview.notes.map((note, index) => (
                  <div
                    className="review-history-item"
                    key={index}
                  >
                    <p>{note.text}</p>
                    <small>{note.timestamp}</small>
                  </div>
                ))
              )}
            </div>

            {/* Audit History */}

            <div className="review-history">
              <h3>Review Activity History</h3>

              {selectedReview.history.length === 0 ? (
                <p>No review activity yet.</p>
              ) : (
                selectedReview.history.map((event, index) => (
                  <div
                    className="review-history-item"
                    key={index}
                  >
                    <p>{event.action}</p>
                    <small>{event.timestamp}</small>
                  </div>
                ))
              )}
            </div>
          </div>
        )}

        <p className="review-disclaimer">
          Academic prototype using synthetic data only.
          Human review is required. This system does not
          provide clinical diagnosis or automated safety decisions.
        </p>
      </>
    );
  };

  // =========================
  // PLACEHOLDER
  // =========================

  const renderPlaceholder = () => (
    <div className="dashboard-panel placeholder-panel">
      <div className="placeholder-icon">⚙</div>

      <h2>{activePage}</h2>

      <p>
        This module is planned but is not active yet.
        It will be implemented in a future development phase.
      </p>

      <button
        className="primary-button"
        onClick={() => setActivePage("Overview")}
      >
        Back to Overview
      </button>
    </div>
  );

  // =========================
  // MAIN DASHBOARD
  // =========================

  return (
    <div className="dashboard-layout">

      {/* Sidebar */}

      <aside className="dashboard-sidebar">
        <div className="sidebar-brand">
          <div className="brand-logo">✧</div>

          <div>
            <h2>TraumaCare AI</h2>
            <small>Support & Assessment</small>
          </div>
        </div>

        <div className="sidebar-section">
          <p className="sidebar-label">MAIN MENU</p>

          {navigation.map((item) => (
            <button
              key={item.name}
              className={`sidebar-link ${
                activePage === item.name ? "active" : ""
              }`}
              onClick={() => {
                setActivePage(item.name);
                setSelectedCase(null);
              }}
            >
              <span>{item.icon}</span>
              {item.name}
            </button>
          ))}
        </div>

        <div className="sidebar-bottom">
          <div className="sidebar-status">
            <span
              className={
                apiStatus === "Online"
                  ? "status-dot"
                  : "status-dot offline"
              }
            />

            <div>
              <strong>System Status</strong>
              <small>{apiStatus}</small>
            </div>
          </div>

          <p>Academic Prototype · v1.0</p>
        </div>
      </aside>

      {/* Main Content */}

      <main className="dashboard-main">
        <header className="dashboard-topbar">
          <div>
            <span>Workspace</span>
            <strong> / {activePage}</strong>
          </div>

          <div className="topbar-right">
            <span className="environment-badge">
              Synthetic Environment
            </span>

            <div className="profile-avatar">D</div>
          </div>
        </header>

        <div className="dashboard-content">
          {activePage === "Overview" &&
            renderOverview()}

          {activePage === "Case Explorer" &&
            renderCaseExplorer()}

          {activePage === "Human Review" &&
            renderHumanReview()}

          {![
            "Overview",
            "Case Explorer",
            "Human Review",
          ].includes(activePage) && renderPlaceholder()}
        </div>

        <footer className="dashboard-footer">
          <p>
            AI Trauma Assessment System · Academic Prototype
          </p>

          <p>
            Not a clinical diagnosis or safety assessment tool.
          </p>
        </footer>
      </main>
    </div>
  );
}

export default Dashboard;