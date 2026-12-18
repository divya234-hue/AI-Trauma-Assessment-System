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

  return (
    <>
      <PageHeader
        title="Overview"
        actions={
          <>
            <Link className="button primary" to="/analysis">
              <ScanText size={16} aria-hidden /> Analyze text
            </Link>
            <Link className="button" to="/reviews">
              <ClipboardCheck size={16} aria-hidden /> Open review queue
            </Link>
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
                to="/reviews"
                icon={ClipboardList}
                label="Awaiting human review"
                value={data.awaiting_review}
                hint="Not yet marked reviewed"
              />
              <StatCard
                to="/reviews?status=reviewed"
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
