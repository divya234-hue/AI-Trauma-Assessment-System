import { useState } from "react";

import { api, useApi } from "../api.js";
import { SOURCE_LABELS } from "../components/CaseParts.jsx";
import { CategoryChart, DailyChart } from "../components/Charts.jsx";
import {
  Card,
  Field,
  Loadable,
  PageHeader,
  REVIEW_STATUS,
} from "../components/ui.jsx";

const PRESETS = [
  ["All time", null],
  ["Last 7 days", 7],
  ["Last 30 days", 30],
];

function daysAgo(days) {
  return new Date(Date.now() - (days - 1) * 86_400_000)
    .toISOString()
    .slice(0, 10);
}

export default function Analytics() {
  const [range, setRange] = useState({ date_from: "", date_to: "" });
  const query = Object.fromEntries(
    Object.entries(range).filter(([, value]) => value)
  );
  const analytics = useApi(() => api.analytics(query), JSON.stringify(query));

  return (
    <>
      <PageHeader title="Analytics">
        Counts of this app’s own synthetic records. They say nothing about
        real people or populations.
      </PageHeader>

      <div className="card filters">
        <div className="tabs" role="group" aria-label="Quick ranges">
          {PRESETS.map(([label, days]) => {
            const from = days ? daysAgo(days) : "";
            return (
              <button
                key={label}
                aria-pressed={range.date_from === from && !range.date_to}
                onClick={() => setRange({ date_from: from, date_to: "" })}
              >
                {label}
              </button>
            );
          })}
        </div>
        {[
          ["date_from", "From (UTC)"],
          ["date_to", "To (UTC)"],
        ].map(([name, label]) => (
          <Field key={name} label={label}>
            <input
              type="date"
              value={range[name]}
              onChange={(event) =>
                setRange((previous) => ({
                  ...previous,
                  [name]: event.target.value,
                }))
              }
            />
          </Field>
        ))}
      </div>

      <Loadable state={analytics} rows={6}>
        {(data) => (
          <>
            <div className="grid stats">
              {[
                ["Cases added", data.total_cases],
                ["Of these, analyzed", data.analyzed_cases],
                ["Of these, reviewed", data.reviewed_cases],
                [
                  "Review completion",
                  data.completion_percent === null
                    ? "—"
                    : `${data.completion_percent}%`,
                ],
              ].map(([label, value]) => (
                <div className="card stat" key={label}>
                  <span>{label}</span>
                  <strong>{value}</strong>
                </div>
              ))}
            </div>
            <div className="grid two">
              <Card title="Cases by language">
                <CategoryChart data={data.cases_by_language} heading="Language" />
              </Card>
              <Card title="Cases by review status">
                <CategoryChart
                  heading="Status"
                  data={data.cases_by_status.map((item) => ({
                    ...item,
                    label: REVIEW_STATUS[item.label].label,
                  }))}
                />
              </Card>
              <Card
                title="Indicators matched"
                hint="Cases with each indicator in their latest analysis"
              >
                <CategoryChart data={data.indicators} heading="Indicator" />
              </Card>
              <Card title="Cases by source">
                <CategoryChart
                  heading="Source"
                  data={data.cases_by_source.map((item) => ({
                    ...item,
                    label: SOURCE_LABELS[item.label],
                  }))}
                />
              </Card>
              <Card title="Analyses per day" hint="By the day each was run">
                <DailyChart days={data.analyses_per_day} />
              </Card>
              <Card
                title="Reviews completed per day"
                hint="Reopened reviews are not counted"
              >
                <DailyChart days={data.reviews_completed_per_day} />
              </Card>
            </div>
          </>
        )}
      </Loadable>
    </>
  );
}
