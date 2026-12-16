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

  // Load backend health and synthetic cases
  useEffect(() => {
    const loadDashboard = async () => {
      try {
        const healthResponse = await axios.get(`${API_URL}/health`);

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

  const navigation = [
    { name: "Overview", icon: "▦" },
    { name: "Case Explorer", icon: "▤" },
    { name: "AI Analysis", icon: "✧" },
    { name: "Human Review", icon: "♙" },
    { name: "Analytics", icon: "▥" },
    { name: "Settings", icon: "⚙" },
  ];

  const filteredCases = cases.filter((item) =>
    JSON.stringify(item).toLowerCase().includes(search.toLowerCase())
  );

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
          <h2 className={apiStatus === "Online" ? "status-online" : "status-offline"}>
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
              <div className="case-row" key={item.id || index}>
                <div>
                  <strong>
                    {item.title ||
                      item.case_id ||
                      item.id ||
                      `Synthetic Case ${index + 1}`}
                  </strong>
                  <small>
                    {item.description || "Fictional demonstration case"}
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
          onChange={(event) => setSearch(event.target.value)}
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
              <div className="case-row" key={item.id || index}>
                <div>
                  <strong>
                    {item.title ||
                      item.case_id ||
                      item.id ||
                      `Synthetic Case ${index + 1}`}
                  </strong>
                  <small>
                    {item.description || "Fictional demonstration case"}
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
              onClick={() => setActivePage(item.name)}
            >
              <span>{item.icon}</span>
              {item.name}
            </button>
          ))}
        </div>

        <div className="sidebar-bottom">
          <div className="sidebar-status">
            <span className={apiStatus === "Online" ? "status-dot" : "status-dot offline"}></span>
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
          {activePage === "Overview" && renderOverview()}

          {activePage === "Case Explorer" && renderCaseExplorer()}

          {!["Overview", "Case Explorer"].includes(activePage) &&
            renderPlaceholder()}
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