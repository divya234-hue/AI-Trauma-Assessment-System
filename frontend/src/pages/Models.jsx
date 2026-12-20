import { useState } from "react";

import { api, useApi } from "../api.js";
import { GroupedChart, ReliabilityChart } from "../components/ModelCharts.jsx";
import { Card, EmptyState, Loadable, PageHeader } from "../components/ui.jsx";

const LANGUAGES = ["English", "Hindi", "Hinglish"];
const CLASS_LABELS = {
  no_distress_indicator: "No distress",
  distress_indicator: "Distress",
};
// The small addition makes 0.5135 round up, as in the written reports.
const score = (value) =>
  value === null ? "None" : (value + 1e-9).toFixed(3);
const percent = (value) => `${Math.round(value * 100)}%`;

function ScoreTable({ models }) {
  const rows = [
    ["Accuracy", (m) => score(m.accuracy)],
    ["95% range", (m) => `${m.accuracy_low.toFixed(2)} to ${m.accuracy_high.toFixed(2)}`],
    ["Macro precision", (m) => score(m.macro_precision)],
    ["Macro recall", (m) => score(m.macro_recall)],
    ["Macro F1", (m) => score(m.macro_f1)],
    ["False alarms", (m) => m.false_positives],
    ["Missed distress", (m) => m.false_negatives],
    [
      "Contrast pairs, both right",
      (m) => `${m.contrast_pairs.both_correct} of ${m.contrast_pairs.pairs}`,
    ],
  ];
  return (
    <div className="table-scroll">
      <table>
        <thead>
          <tr>
            <th>Measure</th>
            {models.map(([id, model]) => (
              <th key={id}>{model.title}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map(([label, pick]) => (
            <tr key={label}>
              <th scope="row">{label}</th>
              {models.map(([id, model]) => (
                <td key={id}>{pick(model)}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function ConfusionMatrix({ title, matrix }) {
  const largest = Math.max(...matrix.counts.flat());
  return (
    <div className="table-scroll">
      <table className="confusion">
        <caption>{title}</caption>
        <thead>
          <tr>
            <th>Actual label</th>
            {matrix.labels.map((label) => (
              <th key={label}>Predicted: {CLASS_LABELS[label].toLowerCase()}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {matrix.labels.map((label, row) => (
            <tr key={label}>
              <th scope="row">{CLASS_LABELS[label]}</th>
              {matrix.counts[row].map((count, column) => (
                <td
                  key={column}
                  style={{ "--share": `${Math.round((count / largest) * 45)}%` }}
                >
                  <strong>{count}</strong> {row === column ? "right" : "wrong"}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Calibration({ models }) {
  return (
    <>
      <Card
        title="Do the probabilities mean anything?"
        hint="Points on the dashed line would be perfectly calibrated. Larger points hold more sentences."
      >
        <ReliabilityChart models={models} />
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>Lower is better</th>
                <th>Method</th>
                <th>Log loss, before to after</th>
                <th>Calibration error, before to after</th>
              </tr>
            </thead>
            <tbody>
              {models.map(([id, { title, calibration }]) => (
                <tr key={id}>
                  <th scope="row">{title}</th>
                  <td>{calibration.method}</td>
                  {["log_loss", "expected_calibration_error"].map((key) => (
                    <td key={key}>
                      {score(calibration.before[key])} to {score(calibration.after[key])}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
      <Card
        title="When a model says “uncertain”"
        hint="Below its threshold a model gives no label. The threshold was chosen before this test."
      >
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>Model</th>
                <th>Threshold</th>
                <th>Sentences labelled</th>
                <th>Accuracy when labelled</th>
                <th>Accuracy if it had guessed</th>
              </tr>
            </thead>
            <tbody>
              {models.map(([id, { title, abstention }]) => (
                <tr key={id}>
                  <th scope="row">{title}</th>
                  <td>{percent(abstention.All.threshold)}</td>
                  <td>
                    {abstention.All.kept_rows} ({percent(abstention.All.coverage)})
                  </td>
                  <td>{score(abstention.All.accuracy_when_kept)}</td>
                  <td>{score(abstention.All.accuracy_when_uncertain)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </>
  );
}

function Evaluations({ registry }) {
  const { evaluations } = registry;
  const [selected, setSelected] = useState(evaluations.length - 1);
  const evaluation = evaluations[selected];
  const models = Object.entries(evaluation.models);
  return (
    <>
      <div className="tabs" role="group" aria-label="Test set">
        {evaluations.map((item, index) => (
          <button
            key={item.dataset}
            aria-pressed={index === selected}
            onClick={() => setSelected(index)}
          >
            {item.title}
          </button>
        ))}
      </div>
      <p className="hint tabs-note">
        {evaluation.rows} sentences, {evaluation.dataset_version}. Scores from
        different test sets cannot be compared. This set has been used, so it must
        not choose or judge another model.
      </p>
      <div className="grid two">
        <Card title="Macro F1 by language" hint="1 is perfect; guessing gives about 0.5">
          <GroupedChart
            groups={LANGUAGES.map((language) => ({
              label: language,
              ...Object.fromEntries(
                models.map(([id, model]) => [id, model.languages[language].macro_f1])
              ),
            }))}
            models={models}
          />
        </Card>
        <Card title="Scores on the same sentences">
          <ScoreTable models={models} />
        </Card>
        <Card title="Confusion matrices">
          <div className="stack">
            {models.map(([id, model]) => (
              <ConfusionMatrix key={id} title={model.title} matrix={model.confusion_matrix} />
            ))}
          </div>
        </Card>
        {models.every(([, model]) => model.calibration) && <Calibration models={models} />}
      </div>
    </>
  );
}

function Versions({ registry }) {
  return (
    <div className="grid two">
      <Card title="Model versions">
        {registry.models.map((model) => (
          <details key={model.id}>
            <summary>{model.title}</summary>
            <dl className="facts">
              <dt>Model</dt>
              <dd>{model.model_name}</dd>
              <dt>Trained on</dt>
              <dd>
                {model.dataset_version} ({model.dataset_fingerprint})
              </dd>
              <dt>Seed</dt>
              <dd>{model.seed}</dd>
              <dt>Trained</dt>
              <dd>{model.trained_at.slice(0, 10)}</dd>
              <dt>Checksum</dt>
              <dd>{model.sha256.slice(0, 16)}…</dd>
            </dl>
          </details>
        ))}
      </Card>
      <Card title="Experiment runs" hint="Recorded by the training and evaluation commands">
        {registry.runs.length === 0 ? (
          <EmptyState title="No runs recorded" />
        ) : (
          <ol className="timeline">
            {registry.runs.map((run) => (
              <li key={run.finished_at}>
                <strong>{run.run.replaceAll("_", " ")}</strong>, seed {run.seed}
                <time dateTime={run.finished_at}>
                  {new Date(run.finished_at).toLocaleString()}
                </time>
              </li>
            ))}
          </ol>
        )}
      </Card>
    </div>
  );
}

export default function Models() {
  const overview = useApi(api.models);
  return (
    <>
      <PageHeader title="Model Evaluation">
        Results on fictional sentences written by an AI assistant and not checked
        by experts. They say nothing about clinical or real-world accuracy.
      </PageHeader>
      <Loadable state={overview} rows={6}>
        {({ registry, available }) => (
          <>
            <Card title="Models on this computer" className="spaced">
              <dl className="facts">
                {available.map((model) => (
                  <div className="contents" key={model.id}>
                    <dt>{model.title}</dt>
                    <dd>
                      <span className={`dot ${model.reason ? "" : "good"}`} />
                      {model.reason ?? "Ready"}
                    </dd>
                  </div>
                ))}
              </dl>
            </Card>
            {registry?.evaluations.length ? (
              <>
                <Evaluations registry={registry} />
                <Versions registry={registry} />
              </>
            ) : (
              <Card>
                <EmptyState title="No evaluation results yet">
                  Run python -m ml.evaluation.build_registry after training and
                  evaluating the models.
                </EmptyState>
              </Card>
            )}
          </>
        )}
      </Loadable>
    </>
  );
}
