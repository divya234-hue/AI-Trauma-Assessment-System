import { useEffect, useState } from "react";
import "./Dashboard.css";

const API_URL = "http://127.0.0.1:8000";

function Dashboard() {
  const [activeTab, setActiveTab] = useState("Overview");
  const [backendStatus, setBackendStatus] = useState("Checking...");
  const [cases, setCases] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  // Fetch backend health and synthetic cases
  useEffect(() => {
    checkBackend();
    fetchSyntheticCases();
  }, []);

  async function checkBackend() {
    try {
      const response = await fetch(`${API_URL}/health`);

      if (!response.ok) {
        throw new Error("Backend connection failed");
      }

      setBackendStatus("Connected");
    } catch (error) {
      setBackendStatus("Disconnected");
    }
  }

  async function fetchSyntheticCases() {
    try {
      setLoading(true);
      setError("");

      const response = await fetch(
        `${API_URL}/api/v1/assessments/synthetic-cases`
      );

      if (!response.ok) {
        throw new Error("Unable to fetch synthetic cases");
      }

      const data = await response.json();

      // Support both array and object API responses
      const caseList = Array.isArray(data)
        ? data
        : data.cases || data.items || data.results || [];

      setCases(caseList);
    } catch (error) {
      setError(error.message);
    } finally {
      setLoading(false);
    }
  }

  const navigationItems = [
    { name: "Overview", icon: "◫" },
    { name: "Case Explorer", icon: "▤" },
    { name: "AI Analysis", icon: "✧" },
    { name: "Human Review", icon: "◉" },
    { name: "Analytics", icon: "▥" },
    { name: "Settings", icon: "⚙" },
  ];

  function renderOverview() {
    return (
      <>
        <div className="welcome-section">
          <div>
            <h1>Dashboard Overview</h1>
            <p>
              Welcome to Sahaara. Your AI-assisted support and review
              workspace.
            </p>
          </div>

          <button className="refresh-btn" onClick={() => {
            checkBackend();
            fetchSyntheticCases();
          }}>
            ↻ Refresh Data
          </button>
        </div>

        <div className="stats-grid">
          <div className="stat-card">
            <div className="stat-icon purple">▤</div>
            <p>Total Synthetic Cases</p>
            <h2>{cases.length}</h2>
            <span>Demo dataset</span>
          </div>

          <div className="stat-card">
            <div className="stat-icon green">●</div>
            <p>Backend Status</p>
            <h2 className="status-value">{backendStatus}</h2>
            <span>API health check</span>
          </div>

          <div className="stat-card">
            <div className="stat-icon blue">✧</div>
            <p>Assessment Mode</p>
            <h2>Non-diagnostic</h2>
            <span>Academic prototype</span>
          </div>

          <div className="stat-card">
            <div className="stat-icon orange">◉</div>
            <p>Languages</p>
            <h2>3</h2>
            <span>English, Hindi, Hinglish</span>
          </div>
        </div>

        <div className="content-grid">
          <div className="panel">
            <div className="panel-heading">
              <div>
                <h2>Recent Synthetic Cases</h2>
                <p>Cases available in the demonstration dataset</p>
              </div>

              <button
                className="text-btn"
                onClick={() => setActiveTab("Case Explorer")}
              >
                View All →
              </button>
            </div>

            {loading ? (
              <p className="info-message">Loading cases...</p>
            ) : error ? (
              <p className="error-message">{error}</p>
            ) : cases.length === 0 ? (
              <p className="info-message">No cases available.</p>
            ) : (
              <div className="case-list">
                {cases.slice(0, 5).map((item, index) => (
                  <div className="case-row" key={item.case_id || item.id || index}>
                    <div className="case-avatar">S</div>

                    <div className="case-info">
                      <h4>
                        {item.case_id || item.id || `Synthetic Case ${index + 1}`}
                      </h4>
                      <p>
                        Language: {item.language || "Not specified"}
                      </p>
                    </div>

                    <span className="synthetic-badge">
                      Synthetic
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="panel">
            <div className="panel-heading">
              <div>
                <h2>System Information</h2>
                <p>Current application status</p>
              </div>
            </div>

            <div className="system-row">
              <span>Backend API</span>
              <strong>{backendStatus}</strong>
            </div>

            <div className="system-row">
              <span>Data Source</span>
              <strong>Synthetic</strong>
            </div>

            <div className="system-row">
              <span>Assessment Type</span>
              <strong>Non-diagnostic</strong>
            </div>

            <div className="system-row">
              <span>Human Review</span>
              <strong>Required</strong>
            </div>
          </div>
        </div>

        <div className="notice-box">
          <strong>Important Notice</strong>
          <p>
            Sahaara is an academic AI-assisted support prototype.
            It does not provide clinical diagnosis, psychological
            evaluation, or safety assessment. AI-generated observations
            must not replace qualified human review.
          </p>
        </div>
      </>
    );
  }

  function renderCaseExplorer() {
    return (
      <>
        <div className="welcome-section">
          <div>
            <h1>Case Explorer</h1>
            <p>Explore fictional cases from the synthetic dataset.</p>
          </div>

          <button className="refresh-btn" onClick={fetchSyntheticCases}>
            ↻ Refresh
          </button>
        </div>

        {loading ? (
          <div className="panel">Loading synthetic cases...</div>
        ) : error ? (
          <div className="panel error-message">{error}</div>
        ) : cases.length === 0 ? (
          <div className="panel">No synthetic cases found.</div>
        ) : (
          <div className="cases-grid">
            {cases.map((item, index) => (
              <div className="case-card" key={item.case_id || item.id || index}>
                <div className="case-card-top">
                  <span className="synthetic-badge">Synthetic</span>
                  <span className="case-number">#{index + 1}</span>
                </div>

                <h3>{item.case_id || item.id || `Case ${index + 1}`}</h3>

                <p>
                  Language: {item.language || "Not specified"}
                </p>

                <p>
                  Data label: {item.data_label || "synthetic"}
                </p>

                <div className="case-card-footer">
                  Fictional demonstration case
                </div>
              </div>
            ))}
          </div>
        )}
      </>
    );
  }

  function renderPlaceholder(title, description) {
    return (
      <div className="placeholder-panel">
        <div className="placeholder-icon">✧</div>
        <h1>{title}</h1>
        <p>{description}</p>
        <span>Module planned for the next development phase.</span>
      </div>
    );
  }

  function renderContent() {
    switch (activeTab) {
      case "Overview":
        return renderOverview();

      case "Case Explorer":
        return renderCaseExplorer();

      case "AI Analysis":
        return renderPlaceholder(
          "AI Analysis",
          "This module will display explainable NLP observations and experimental speech features."
        );

      case "Human Review":
        return renderPlaceholder(
          "Human Review",
          "This workspace will support authorized human review of synthetic assessment outputs."
        );

      case "Analytics":
        return renderPlaceholder(
          "Analytics",
          "This module will display aggregate analytics from the demonstration dataset."
        );

      case "Settings":
        return renderPlaceholder(
          "Settings",
          "Application configuration and system information."
        );

      default:
        return renderOverview();
    }
  }

  return (
    <div className="dashboard-layout">

      {/* SIDEBAR */}
      <aside className="sidebar">

        <div className="brand">
          <div className="brand-logo">S</div>

          <div>
            <h2>Sahaara</h2>
            <span>Support Intelligence</span>
          </div>
        </div>

        <div className="sidebar-label">MAIN MENU</div>

        <nav className="sidebar-nav">
          {navigationItems.map((item) => (
            <button
              key={item.name}
              className={`nav-item ${
                activeTab === item.name ? "active" : ""
              }`}
              onClick={() => setActiveTab(item.name)}
            >
              <span className="nav-icon">{item.icon}</span>
              {item.name}
            </button>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className="backend-indicator">
            <span
              className={`indicator-dot ${
                backendStatus === "Connected" ? "online" : "offline"
              }`}
            ></span>

            <div>
              <strong>Backend API</strong>
              <p>{backendStatus}</p>
            </div>
          </div>

          <p className="sidebar-version">SAHAARA · Academic Prototype</p>
        </div>
      </aside>

      {/* MAIN CONTENT */}
      <main className="main-content">

        <header className="topbar">
          <div>
            <span className="breadcrumb">Workspace / </span>
            <strong>{activeTab}</strong>
          </div>

          <div className="topbar-right">
            <span className="prototype-badge">DEMO ENVIRONMENT</span>
            <div className="profile-circle">S</div>
          </div>
        </header>

        <div className="page-content">
          {renderContent()}
        </div>

      </main>
    </div>
  );
}

export default Dashboard;