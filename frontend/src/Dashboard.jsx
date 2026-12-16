import { useEffect, useMemo, useState } from "react";
import axios from "axios";
import "./Dashboard.css";

const API_URL = "http://127.0.0.1:8000";

const DEFAULT_REVIEW = {
  status: "Pending",
  notes: [],
  supportPathway: "Not selected",
  history: [],
};

function Dashboard({ onStartAssessment, onOpenSupport }) {
  const [apiStatus, setApiStatus] = useState("Checking...");
  const [cases, setCases] = useState([]);
  const [activePage, setActivePage] = useState("Overview");
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);

  const [statusFilter, setStatusFilter] = useState("All");
  const [languageFilter, setLanguageFilter] = useState("All");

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

  // LOAD DASHBOARD DATA
  const loadDashboard = async () => {
    setLoading(true);

    try {
      const healthResponse = await axios.get(
        `${API_URL}/health`
      );

      setApiStatus(
        healthResponse.data.status === "ok"
          ? "Online"
          : "Unavailable"
      );
    } catch {
      setApiStatus("Offline");
    }

    try {
      const response = await axios.get(
        `${API_URL}/api/v1/assessments/synthetic-cases`
      );

      const data = response.data;

      const caseList = Array.isArray(data)
        ? data
        : data.cases ||
          data.items ||
          data.synthetic_cases ||
          data.results ||
          [];

      setCases(Array.isArray(caseList) ? caseList : []);
    } catch (error) {
      console.error("Case loading error:", error);
      setCases([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDashboard();
  }, []);

  // NAVIGATION
  const navigation = [
    { name: "Overview", icon: "▦" },
    { name: "Case Explorer", icon: "▤" },
    { name: "AI Analysis", icon: "✧" },
    { name: "Human Review", icon: "♙" },
    { name: "Analytics", icon: "▥" },
    { name: "Settings", icon: "⚙" },
  ];

  // CASE HELPERS
  const getCaseId = (item, index) =>
    String(item.case_id || item.id || `synthetic-${index + 1}`);

  const getCaseTitle = (item, index) =>
    item.title ||
    item.case_id ||
    item.id ||
    `Synthetic Case ${index + 1}`;

  const getReview = (id) => ({
    ...DEFAULT_REVIEW,
    ...(reviewData[id] || {}),
    notes: reviewData[id]?.notes || [],
    history: reviewData[id]?.history || [],
  });

  const getLanguage = (item) => {
    const value =
      item.language ||
      item.lang ||
      item.locale ||
      "";

    const normalized = String(value).toLowerCase();

    if (
      normalized.includes("hi") ||
      normalized.includes("hindi")
    ) {
      return "Hindi";
    }

    if (
      normalized.includes("en") ||
      normalized.includes("english")
    ) {
      return "English";
    }

    return "Unknown";
  };

  // REVIEW MANAGEMENT
  const saveReview = (id, updatedData, action) => {
    setReviewData((current) => {
      const previous = {
        ...DEFAULT_REVIEW,
        ...(current[id] || {}),
      };

      const updated = {
        ...previous,
        ...updatedData,
        history: [
          {
            action,
            timestamp: new Date().toLocaleString(),
          },
          ...(previous.history || []),
        ],
      };

      const next = {
        ...current,
        [id]: updated,
      };

      try {
        localStorage.setItem(
          "trauma_review_data",
          JSON.stringify(next)
        );
      } catch (error) {
        console.error("Could not save review data:", error);
      }

      return next;
    });
  };

  const updateReviewStatus = (id, status) => {
    saveReview(
      id,
      { status },
      `Status changed to ${status}`
    );
  };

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

  const updateSupportPathway = (id, pathway) => {
    saveReview(
      id,
      { supportPathway: pathway },
      `Support pathway updated: ${pathway}`
    );
  };

  const openReviewCase = (item, index) => {
    const id = item.reviewId || getCaseId(item, index);

    setSelectedCase({
      ...item,
      reviewId: id,
    });

    setReviewNote("");
  };

  // REVIEW STATISTICS
  const reviewCases = useMemo(
    () =>
      cases.map((item, index) => {
        const id = getCaseId(item, index);

        return {
          ...item,
          reviewId: id,
          review: getReview(id),
          language: getLanguage(item),
        };
      }),
    [cases, reviewData]
  );

  const pendingCount = reviewCases.filter(
    (item) => item.review.status === "Pending"
  ).length;

  const inReviewCount = reviewCases.filter(
    (item) => item.review.status === "In Review"
  ).length;

  const reviewedCount = reviewCases.filter(
    (item) => item.review.status === "Reviewed"
  ).length;

  const completionPercentage =
    cases.length > 0
      ? Math.round((reviewedCount / cases.length) * 100)
      : 0;

  // FILTERS
  const filteredCases = reviewCases.filter((item) => {
    const searchableText = JSON.stringify(item).toLowerCase();

    const matchesSearch = searchableText.includes(
      search.toLowerCase()
    );

    const matchesStatus =
      statusFilter === "All" ||
      item.review.status === statusFilter;

    const matchesLanguage =
      languageFilter === "All" ||
      item.language === languageFilter;

    return (
      matchesSearch &&
      matchesStatus &&
      matchesLanguage
    );
  });

  const clearFilters = () => {
    setSearch("");
    setStatusFilter("All");
    setLanguageFilter("All");
  };

  // CSV EXPORT
  const exportCSV = () => {
    const headers = [
      "Case ID",
      "Title",
      "Description",
      "Language",
      "Review Status",
      "Support Pathway",
      "Reviewer Notes",
    ];

    const escapeCSV = (value) => {
      const text = String(value ?? "");
      return `"${text.replace(/"/g, '""')}"`;
    };

    const rows = reviewCases.map((item) => [
      item.reviewId,
      getCaseTitle(item),
      item.description || "",
      item.language,
      item.review.status,
      item.review.supportPathway,
      item.review.notes
        .map((note) => note.text)
        .join(" | "),
    ]);

    const csvContent = [headers, ...rows]
      .map((row) => row.map(escapeCSV).join(","))
      .join("\n");

    const blob = new Blob(
      ["\uFEFF" + csvContent],
      { type: "text/csv;charset=utf-8;" }
    );

    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");

    link.href = url;
    link.download = "synthetic-case-review-report.csv";

    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);

    URL.revokeObjectURL(url);
  };

  // OVERVIEW
  const renderOverview = () => (
    <>
      <div className="dashboard-heading">
        <div>
          <h1>Dashboard Overview</h1>
          <p>Monitor your synthetic assessment environment.</p>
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
          <h2>{apiStatus}</h2>
          <span>API connection</span>
        </div>

        <div className="stat-card">
          <div className="stat-icon">♙</div>
          <p>Pending Reviews</p>
          <h2>{pendingCount}</h2>
          <span>Awaiting human review</span>
        </div>

        <div className="stat-card">
          <div className="stat-icon">✓</div>
          <p>Review Completion</p>
          <h2>{completionPercentage}%</h2>
          <span>Reviewed cases</span>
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
            onClick={() => setActivePage("Case Explorer")}
          >
            <span>▤</span>
            <div>
              <strong>Explore Cases</strong>
              <small>Search synthetic cases</small>
            </div>
            <span>→</span>
          </button>

          <button
            className="quick-action"
            onClick={() => setActivePage("Human Review")}
          >
            <span>♙</span>
            <div>
              <strong>Human Review</strong>
              <small>Manage review information</small>
            </div>
            <span>→</span>
          </button>

          <button
            className="quick-action"
            onClick={() => setActivePage("Analytics")}
          >
            <span>▥</span>
            <div>
              <strong>View Analytics</strong>
              <small>Review dashboard statistics</small>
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
              <small>Explore support pathways</small>
            </div>
            <span>→</span>
          </button>
        </div>
      </div>

      <div className="dashboard-panel">
        <div className="panel-header">
          <div>
            <h3>Recent Synthetic Cases</h3>
            <p>Fictional demonstration cases</p>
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
            {reviewCases.slice(0, 5).map((item, index) => (
              <div className="case-row" key={item.reviewId}>
                <div>
                  <strong>{getCaseTitle(item, index)}</strong>
                  <small>
                    {item.description || "Synthetic demonstration case"}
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

  // CASE EXPLORER
  const renderCaseExplorer = () => (
    <>
      <div className="dashboard-heading">
        <div>
          <h1>Case Explorer</h1>
          <p>Search and filter fictional demonstration cases.</p>
        </div>

        <button
          className="secondary-button"
          onClick={loadDashboard}
          disabled={loading}
        >
          ↻ Refresh Data
        </button>
      </div>

      <div className="dashboard-panel">
        <div className="filter-grid">
          <input
            className="search-input"
            placeholder="Search by case ID or description..."
            value={search}
            onChange={(event) => setSearch(event.target.value)}
          />

          <select
            className="search-input"
            value={statusFilter}
            onChange={(event) => setStatusFilter(event.target.value)}
          >
            <option value="All">All statuses</option>
            <option value="Pending">Pending</option>
            <option value="In Review">In Review</option>
            <option value="Reviewed">Reviewed</option>
          </select>

          <select
            className="search-input"
            value={languageFilter}
            onChange={(event) => setLanguageFilter(event.target.value)}
          >
            <option value="All">All languages</option>
            <option value="English">English</option>
            <option value="Hindi">Hindi</option>
            <option value="Unknown">Unknown</option>
          </select>

          <button
            className="secondary-button"
            onClick={clearFilters}
          >
            Clear Filters
          </button>
        </div>

        <div className="filter-summary">
          Showing {filteredCases.length} of {cases.length} cases
        </div>

        {loading ? (
          <p>Loading cases...</p>
        ) : filteredCases.length === 0 ? (
          <div className="empty-state">
            No matching synthetic cases found.
          </div>
        ) : (
          <div className="case-list">
            {filteredCases.map((item, index) => (
              <div className="review-case-row" key={item.reviewId}>
                <div>
                  <strong>{getCaseTitle(item, index)}</strong>

                  <small>
                    {item.description || "Fictional demonstration case"}
                  </small>

                  <span
                    className={`review-status ${item.review.status
                      .toLowerCase()
                      .replace(" ", "-")}`}
                  >
                    {item.review.status}
                  </span>

                  <small>Language: {item.language}</small>
                </div>

                <button
                  className="primary-button"
                  onClick={() => openReviewCase(item, index)}
                >
                  View Details →
                </button>
              </div>
            ))}
          </div>
        )}
      </div>

      {selectedCase && renderCaseDetails()}
    </>
  );

  // CASE DETAILS
  const renderCaseDetails = () => {
    const review = getReview(selectedCase.reviewId);

    return (
      <div className="dashboard-panel review-details">
        <div className="panel-header">
          <div>
            <h3>Case Details</h3>
            <p>{selectedCase.reviewId}</p>
          </div>

          <button
            className="text-button"
            onClick={() => setSelectedCase(null)}
          >
            Close ✕
          </button>
        </div>

        <div className="review-detail-box">
          <p>
            <strong>Title:</strong>{" "}
            {selectedCase.title || "Not available"}
          </p>

          <p>
            <strong>Description:</strong>{" "}
            {selectedCase.description || "Not available"}
          </p>

          <p>
            <strong>Language:</strong>{" "}
            {getLanguage(selectedCase)}
          </p>

          <p>
            <strong>Data Type:</strong> Synthetic / Fictional
          </p>

          <p>
            <strong>Review Status:</strong> {review.status}
          </p>
        </div>

        <button
          className="primary-button"
          onClick={() => setActivePage("Human Review")}
        >
          Open Human Review →
        </button>
      </div>
    );
  };

  // HUMAN REVIEW
  const renderHumanReview = () => {
    const selectedReview = selectedCase
      ? getReview(selectedCase.reviewId)
      : null;

    return (
      <>
        <div className="dashboard-heading">
          <div>
            <h1>Human Review & Case Management</h1>
            <p>Organize synthetic cases for human review.</p>
          </div>

          <button
            className="secondary-button"
            onClick={exportCSV}
          >
            ↓ Export CSV
          </button>
        </div>

        <div className="stats-grid">
          <div className="stat-card">
            <p>Pending Reviews</p>
            <h2>{pendingCount}</h2>
          </div>

          <div className="stat-card">
            <p>In Review</p>
            <h2>{inReviewCount}</h2>
          </div>

          <div className="stat-card">
            <p>Reviewed</p>
            <h2>{reviewedCount}</h2>
          </div>

          <div className="stat-card">
            <p>Total Cases</p>
            <h2>{cases.length}</h2>
          </div>
        </div>

        <div className="dashboard-panel">
          <div className="panel-header">
            <div>
              <h3>Review Queue</h3>
              <p>Select a synthetic case to review.</p>
            </div>
          </div>

          {loading ? (
            <p>Loading cases...</p>
          ) : reviewCases.length === 0 ? (
            <div className="empty-state">
              No synthetic cases available.
            </div>
          ) : (
            <div className="case-list">
              {reviewCases.map((item, index) => (
                <div className="review-case-row" key={item.reviewId}>
                  <div>
                    <strong>{getCaseTitle(item, index)}</strong>

                    <small>
                      {item.description || "Synthetic case"}
                    </small>

                    <span
                      className={`review-status ${item.review.status
                        .toLowerCase()
                        .replace(" ", "-")}`}
                    >
                      {item.review.status}
                    </span>
                  </div>

                  <button
                    className="primary-button"
                    onClick={() => openReviewCase(item, index)}
                  >
                    Review Case →
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>

        {selectedCase && selectedReview && (
          <div className="dashboard-panel review-details">
            <div className="panel-header">
              <div>
                <h3>Case Review Details</h3>
                <p>{selectedCase.reviewId}</p>
              </div>

              <button
                className="text-button"
                onClick={() => setSelectedCase(null)}
              >
                Close ✕
              </button>
            </div>

            <div className="review-detail-box">
              <h3>Case Information</h3>

              <p>
                <strong>Title:</strong>{" "}
                {selectedCase.title || "Synthetic Case"}
              </p>

              <p>
                <strong>Description:</strong>{" "}
                {selectedCase.description || "Not available"}
              </p>

              <p>
                <strong>Data Type:</strong> Synthetic
              </p>
            </div>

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
              <option>Pending</option>
              <option>In Review</option>
              <option>Reviewed</option>
            </select>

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
              <option>Not selected</option>
              <option>Counselling</option>
              <option>Legal Aid</option>
              <option>Medical Assistance</option>
              <option>Trusted Person</option>
              <option>Emergency Support</option>
            </select>

            <label className="review-label">
              Reviewer Notes
            </label>

            <textarea
              className="review-textarea"
              placeholder="Enter synthetic demonstration review notes..."
              value={reviewNote}
              maxLength={500}
              onChange={(event) => setReviewNote(event.target.value)}
            />

            <small>{reviewNote.length}/500 characters</small>

            <button
              className="primary-button"
              disabled={!reviewNote.trim()}
              onClick={() => addReviewerNote(selectedCase.reviewId)}
            >
              Save Reviewer Note
            </button>

            <div className="review-history">
              <h3>Reviewer Notes History</h3>

              {selectedReview.notes.length === 0 ? (
                <p>No reviewer notes added yet.</p>
              ) : (
                selectedReview.notes.map((note, index) => (
                  <div className="review-history-item" key={index}>
                    <p>{note.text}</p>
                    <small>{note.timestamp}</small>
                  </div>
                ))
              )}
            </div>

            <div className="review-history">
              <h3>Review Activity History</h3>

              {selectedReview.history.length === 0 ? (
                <p>No review activity yet.</p>
              ) : (
                selectedReview.history.map((event, index) => (
                  <div className="review-history-item" key={index}>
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
          This interface does not make clinical diagnoses
          or automated safety decisions.
        </p>
      </>
    );
  };

  // ANALYTICS
  const renderAnalytics = () => {
    const getPercentage = (count) =>
      cases.length
        ? Math.round((count / cases.length) * 100)
        : 0;

    const analytics = [
      {
        label: "Pending",
        count: pendingCount,
        percentage: getPercentage(pendingCount),
      },
      {
        label: "In Review",
        count: inReviewCount,
        percentage: getPercentage(inReviewCount),
      },
      {
        label: "Reviewed",
        count: reviewedCount,
        percentage: getPercentage(reviewedCount),
      },
    ];

    return (
      <>
        <div className="dashboard-heading">
          <div>
            <h1>Dashboard Analytics</h1>
            <p>Overview of synthetic case review activity.</p>
          </div>

          <button
            className="secondary-button"
            onClick={exportCSV}
          >
            ↓ Export Report
          </button>
        </div>

        <div className="stats-grid">
          <div className="stat-card">
            <p>Total Cases</p>
            <h2>{cases.length}</h2>
          </div>

          <div className="stat-card">
            <p>Pending</p>
            <h2>{pendingCount}</h2>
          </div>

          <div className="stat-card">
            <p>In Review</p>
            <h2>{inReviewCount}</h2>
          </div>

          <div className="stat-card">
            <p>Reviewed</p>
            <h2>{reviewedCount}</h2>
          </div>
        </div>

        <div className="dashboard-panel">
          <div className="panel-header">
            <div>
              <h3>Review Status Distribution</h3>
              <p>Distribution of review statuses</p>
            </div>
          </div>

          {analytics.map((item) => (
            <div className="analytics-item" key={item.label}>
              <div className="analytics-info">
                <strong>{item.label}</strong>
                <span>
                  {item.count} cases ({item.percentage}%)
                </span>
              </div>

              <div className="analytics-track">
                <div
                  className="analytics-fill"
                  style={{ width: `${item.percentage}%` }}
                />
              </div>
            </div>
          ))}

          <div className="analytics-completion">
            <h3>Review Completion</h3>
            <strong>{completionPercentage}%</strong>

            <p>
              {reviewedCount} of {cases.length} synthetic cases
              marked as reviewed.
            </p>
          </div>
        </div>

        <div className="dashboard-panel">
          <h3>Language Distribution</h3>

          <div className="system-row">
            <span>English</span>
            <strong>
              {reviewCases.filter(
                (item) => item.language === "English"
              ).length}
            </strong>
          </div>

          <div className="system-row">
            <span>Hindi</span>
            <strong>
              {reviewCases.filter(
                (item) => item.language === "Hindi"
              ).length}
            </strong>
          </div>

          <div className="system-row">
            <span>Unknown</span>
            <strong>
              {reviewCases.filter(
                (item) => item.language === "Unknown"
              ).length}
            </strong>
          </div>
        </div>

        <p className="review-disclaimer">
          These are descriptive counts of synthetic demonstration
          data, not clinical statistics or model-performance metrics.
        </p>
      </>
    );
  };

  // AI ANALYSIS - transparent project information
  const renderAIAnalysis = () => (
    <>
      <div className="dashboard-heading">
        <div>
          <h1>AI Analysis</h1>
          <p>
            Understand the project's explainable NLP and speech-analysis
            components.
          </p>
        </div>
      </div>

      <div className="dashboard-panel">
        <h3>Text Indicator Analysis</h3>
        <p>
          The NLP component identifies predefined language indicators
          in synthetic text examples and provides matched evidence.
        </p>

        <div className="system-row">
          <span>Supported languages</span>
          <strong>English, Hindi and Roman Hindi</strong>
        </div>

        <div className="system-row">
          <span>Analysis approach</span>
          <strong>Rule-based language indicators</strong>
        </div>

        <div className="system-row">
          <span>Explainability</span>
          <strong>Matched text evidence</strong>
        </div>
      </div>

      <div className="dashboard-panel">
        <h3>Speech Feature Analysis</h3>
        <p>
          The speech component can extract acoustic measurements
          from supported synthetic audio examples.
        </p>

        <div className="system-row">
          <span>Pause measurements</span>
          <strong>Experimental</strong>
        </div>

        <div className="system-row">
          <span>Speech rate</span>
          <strong>Experimental</strong>
        </div>

        <div className="system-row">
          <span>Pitch measurements</span>
          <strong>Experimental</strong>
        </div>
      </div>

      <div className="notice-card">
        <div>
          <h3>Important limitations</h3>
          <p>
            These indicators are not a diagnosis of trauma, stress,
            emotional state, truthfulness or personal safety.
            They can be inaccurate and require human interpretation.
            No automated emergency or clinical decisions are made.
          </p>
        </div>
      </div>
    </>
  );

  // SETTINGS
  const renderSettings = () => (
    <>
      <div className="dashboard-heading">
        <div>
          <h1>Settings</h1>
          <p>Application environment information.</p>
        </div>
      </div>

      <div className="dashboard-panel">
        <h3>System Configuration</h3>

        <div className="system-row">
          <span>Backend API</span>
          <strong>{apiStatus}</strong>
        </div>

        <div className="system-row">
          <span>Data Environment</span>
          <strong>Synthetic Only</strong>
        </div>

        <div className="system-row">
          <span>Review Storage</span>
          <strong>Browser localStorage</strong>
        </div>

        <div className="system-row">
          <span>Clinical Validation</span>
          <strong>Not Validated</strong>
        </div>

        <button
          className="secondary-button"
          onClick={loadDashboard}
          disabled={loading}
        >
          Refresh Connection
        </button>
      </div>

      <div className="notice-card">
        <div>
          <h3>Privacy notice</h3>
          <p>
            This academic prototype is intended for fictional
            demonstration data. Do not enter real personal or
            trauma-related information.
          </p>
        </div>
      </div>
    </>
  );

  // MAIN DASHBOARD
  return (
    <div className="dashboard-layout">
      <aside className="dashboard-sidebar">
        <div className="sidebar-brand">
          <div className="brand-logo">✧</div>

          <div>
            <h2>Sahaara</h2>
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

          <p>Academic Prototype · v1.1</p>
        </div>
      </aside>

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
          {activePage === "Overview" && renderOverview()}

          {activePage === "Case Explorer" && renderCaseExplorer()}

          {activePage === "AI Analysis" && renderAIAnalysis()}

          {activePage === "Human Review" && renderHumanReview()}

          {activePage === "Analytics" && renderAnalytics()}

          {activePage === "Settings" && renderSettings()}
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