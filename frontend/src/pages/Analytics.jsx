import { useState } from "react";

import { api, useApi } from "../api.js";
import { SOURCE_LABELS } from "../components/CaseParts.jsx";
import { CategoryChart, DailyChart } from "../components/Charts.jsx";
import {
  Card,
  EmptyState,
  Field,
  Loadable,
  PageHeader,
  REVIEW_STATUS,
} from "../components/ui.jsx";
import { QUALITY, languageName } from "./Audio.jsx";

const PRESETS = [
  ["All time", null],
  ["Last 7 days", 7],
  ["Last 30 days", 30],
];

const DECISIONS = {
  confirmed: "Agreed",
  rejected: "Disagreed",
  added: "Added",
};
const OUTCOMES = {
  completed: "Transcribed",
  no_speech_detected: "No speech found",
  rejected: "File refused",
  failed: "Failed",
};

const relabel = (items, names) =>
  items.map((item) => ({ ...item, label: names[item.label] ?? item.label }));

function AudioStatistics({ audio }) {
  if (audio.attempts === 0) {
    return (
      <Card title="Audio processing">
        <EmptyState title="No audio processed in this period" />
      </Card>
    );
  }
  return (
    <>
      <Card title="Audio processing" hint="About the recordings, not the speakers">
        <dl className="facts">
          <dt>Attempts</dt>
          <dd>{audio.attempts}</dd>
          <dt>Audio transcribed</dt>
          <dd>{audio.audio_minutes} minutes</dd>
          <dt>Median processing time</dt>
          <dd>
            {audio.median_processing_seconds === null
              ? "Not measured"
              : `${audio.median_processing_seconds} seconds`}
          </dd>
        </dl>
        <h3>Outcome</h3>
        <CategoryChart heading="Outcome" data={relabel(audio.by_outcome, OUTCOMES)} />
      </Card>
      <Card title="Transcripts">
        <h3>Quality check</h3>
        <CategoryChart heading="Result" data={relabel(audio.by_quality, QUALITY)} />
        <h3>Spoken language</h3>
        <CategoryChart
          heading="Language"
          data={audio.by_language.map((item) => ({
            ...item,
            label: languageName(item.label),
          }))}
        />
      </Card>
    </>
  );
}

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
              <Card
                title="Review actions per day"
                hint="Status changes, conclusions, notes and corrections"
              >
                <DailyChart days={data.review_actions_per_day} />
              </Card>
              <Card title="Review actions by person">
                <CategoryChart
                  data={data.review_actions_by_person}
                  heading="Person"
                />
              </Card>
              <Card
                title="Reviewers and the AI output"
                hint="How reviewers judged single indicators. Not a measure of accuracy."
              >
                <CategoryChart
                  heading="Decision"
                  data={relabel(data.corrections_by_decision, DECISIONS)}
                />
              </Card>
              <AudioStatistics audio={data.audio} />
            </div>
          </>
        )}
      </Loadable>
    </>
  );
}
