import { Link } from "react-router";
import {
  Activity,
  ClipboardCheck,
  ClipboardList,
  Database,
  FolderSearch,
  RefreshCw,
  ScanText,
} from "lucide-react";

import { api, useApi } from "../api.js";
import { useAuth } from "../auth.jsx";
import { ActivityList, CaseTable } from "../components/CaseParts.jsx";
import { CategoryChart } from "../components/Charts.jsx";
import { Card, Loadable, PageHeader } from "../components/ui.jsx";

function StatCard({ to, icon: Icon, label, value, hint }) {
  return (
    <Link to={to} className="card stat">
      <Icon size={20} aria-hidden />
      <span>{label}</span>
      <strong>{value}</strong>
      <small>{hint}</small>
    </Link>
  );
}

function SystemHealth({ system }) {
  const { data, error, loading } = system;
  const backend = error ? "Offline" : data ? "Connected" : "Checking…";
  const unknown = loading ? "Checking…" : "Unknown";
  return (
    <Card title="System health">
      <dl className="facts">
        <dt>Backend</dt>
        <dd>
          <span className={`dot ${error ? "bad" : data ? "good" : ""}`} />
          {backend}
        </dd>
        <dt>Database</dt>
        <dd>
          {data && (
            <span className={`dot ${data.database === "ok" ? "good" : "bad"}`} />
          )}
          {data ? (data.database === "ok" ? "Working" : "Unavailable") : unknown}
        </dd>
        <dt>Assessment mode</dt>
        <dd>{data ? "Non-diagnostic, rules only" : unknown}</dd>
        <dt>Text languages</dt>
        <dd>{data?.languages.join(", ") ?? unknown}</dd>
        <dt>Speech model</dt>
        <dd>
          {data
            ? data.speech_model_downloaded
              ? "Ready"
              : "Downloads on first use"
            : unknown}
        </dd>
      </dl>
    </Card>
  );
}

export default function Overview() {
  const dashboard = useApi(api.dashboard);
  const system = useApi(api.system);
  const mayReview = useAuth().hasRole("administrator", "reviewer");

  return (
    <>
      <PageHeader
        title="Overview"
        actions={
          <>
            <Link className="button primary" to="/analysis">
              <ScanText size={16} aria-hidden /> Analyze text
            </Link>
            {mayReview && (
              <Link className="button" to="/reviews">
                <ClipboardCheck size={16} aria-hidden /> Open review queue
              </Link>
            )}
            <button
              className="button"
              disabled={dashboard.loading}
              onClick={() => {
                dashboard.reload();
                system.reload();
              }}
            >
              <RefreshCw size={16} aria-hidden /> Refresh
            </button>
          </>
        }
      >
        Live counts from the local database of fictional cases.
      </PageHeader>

      <Loadable state={dashboard} rows={5}>
        {(data) => (
          <>
            <div className="grid stats">
              <StatCard
                to="/cases"
                icon={FolderSearch}
                label="Synthetic cases"
                value={data.total_cases}
                hint="Open the case explorer"
              />
              <StatCard
                to="/cases?status=pending"
                icon={ClipboardList}
                label="Pending review"
                value={data.pending}
                hint={`${data.awaiting_review} not completed in total`}
              />
              <StatCard
                to="/cases?status=reviewed"
                icon={ClipboardCheck}
                label="Completed reviews"
                value={data.reviewed}
                hint="Closed by a reviewer"
              />
              <StatCard
                to="/analytics"
                icon={Activity}
                label="Cases analyzed"
                value={data.analyzed}
                hint="At least one AI analysis"
              />
            </div>
            <div className="grid two">
              <Card
                title="Recent cases"
                hint="Most recently updated first"
                actions={<Link to="/cases">View all</Link>}
              >
                <CaseTable cases={data.recent_cases} />
              </Card>
              <Card title="Recent activity">
                <ActivityList items={data.recent_activity} showCase />
              </Card>
              <Card
                title="Cases by language"
                hint="Demonstration data, not real-world statistics"
              >
                <CategoryChart data={data.cases_by_language} heading="Language" />
              </Card>
              <Card
                title="Indicators matched"
                hint="Cases with each indicator in their latest analysis"
                actions={<Link to="/analytics">All analytics</Link>}
              >
                <CategoryChart data={data.indicators} heading="Indicator" />
              </Card>
              <SystemHealth system={system} />
            </div>
          </>
        )}
      </Loadable>
      {dashboard.error && (
        <>
          <p className="hint center">
            <Database size={14} aria-hidden /> No figures are shown because they
            could not be loaded.
          </p>
          <SystemHealth system={system} />
        </>
      )}
    </>
  );
}
