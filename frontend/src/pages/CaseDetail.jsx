import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router";
import { ArrowLeft, Check, Plus, RefreshCw, ScanText, Trash2, X } from "lucide-react";

import { api, errorMessage, useApi } from "../api.js";
import AnalysisView from "../components/AnalysisView.jsx";
import ConfirmDialog from "../components/ConfirmDialog.jsx";
import { ActivityList, SOURCE_LABELS } from "../components/CaseParts.jsx";
import {
  Card,
  Checkbox,
  EmptyState,
  Field,
  Loadable,
  StatusBadge,
  formatDateTime,
  humanize,
} from "../components/ui.jsx";
import { CATEGORY_LABELS } from "../supportResources.js";
import { useToast } from "../toast.jsx";

const PATHWAYS = [
  "counselling",
  "legal",
  "medical",
  "police",
  "witness_protection",
  "emergency",
];

const DECISIONS = {
  confirmed: "Reviewer agrees",
  rejected: "Reviewer disagrees",
  added: "Added by reviewer",
};

function CorrectionPanel({ detail, indicatorNames, run, busy }) {
  const [reason, setReason] = useState("");
  const [missed, setMissed] = useState("");
  const editable =
    detail.permissions.review && detail.review.status === "in_review";
  const detected = Object.keys(
    detail.latest_assessment?.result.indicators ?? {}
  );
  const addable = indicatorNames.filter((name) => !detected.includes(name));

  const correct = (indicator, decision) =>
    run(
      () =>
        api.correctIndicator(detail.case_id, indicator, { decision, reason }),
      "Correction saved"
    ).then((saved) => {
      if (saved) {
        setReason("");
        setMissed("");
      }
    });

  return (
    <>
      <h3>Corrections to the AI output</h3>
      {detail.review.corrections.length === 0 && (
        <p className="hint">No corrections recorded.</p>
      )}
      <ul>
        {detail.review.corrections.map((item) => (
          <li key={item.indicator}>
            <strong>{humanize(item.indicator)}</strong>:{" "}
            {DECISIONS[item.decision].toLowerCase()}
            {item.reason && `, “${item.reason}”`}
            <small className="block">
              {item.author ?? "Unknown person"}, {formatDateTime(item.updated_at)}
            </small>
          </li>
        ))}
      </ul>
      {editable && (
        <>
          <Field label="Reason for the next correction (optional)">
            <input
              value={reason}
              maxLength={2000}
              onChange={(event) => setReason(event.target.value)}
            />
          </Field>
          {detected.map((name) => (
            <div className="indicator-head" key={name}>
              <span>{humanize(name)}</span>
              <span className="actions">
                <button
                  className="button small"
                  disabled={busy}
                  onClick={() => correct(name, "confirmed")}
                  aria-label={`Agree with ${humanize(name)}`}
                >
                  <Check size={14} aria-hidden /> Agree
                </button>
                <button
                  className="button small"
                  disabled={busy}
                  onClick={() => correct(name, "rejected")}
                  aria-label={`Disagree with ${humanize(name)}`}
                >
                  <X size={14} aria-hidden /> Disagree
                </button>
              </span>
            </div>
          ))}
          <div className="inline-form">
            <Field label="Add an indicator the AI missed">
              <select
                value={missed}
                onChange={(event) => setMissed(event.target.value)}
              >
                <option value="">Choose…</option>
                {addable.map((name) => (
                  <option key={name} value={name}>
                    {humanize(name)}
                  </option>
                ))}
              </select>
            </Field>
            <button
              className="button"
              disabled={busy || !missed}
              onClick={() => correct(missed, "added")}
            >
              <Plus size={16} aria-hidden /> Add
            </button>
          </div>
        </>
      )}
    </>
  );
}

function ReviewPanel({ detail, indicatorNames, run, busy }) {
  const { review, allowed_statuses: allowed } = detail;
  const [conclusion, setConclusion] = useState(review.conclusion);
  const [pathways, setPathways] = useState(review.support_pathways);
  const [note, setNote] = useState("");
  const mayReview = detail.permissions.review;
  const editable = mayReview && review.status === "in_review";

  const update = (data, message) =>
    run(() => api.updateReview(detail.case_id, data), message);
  const draft = { conclusion, support_pathways: pathways };

  return (
    <Card
      title="Human review"
      hint="Kept separate from the AI output"
      actions={<StatusBadge status={review.status} />}
      className="human"
    >
      {!mayReview && (
        <p className="hint">Only a reviewer can change this part.</p>
      )}
      {mayReview && review.status === "pending" && (
        <p className="hint">
          Read the case text and form your own view before you compare it with
          the AI output.
        </p>
      )}
      {mayReview && !editable && (
        <button
          className="button primary"
          disabled={busy}
          onClick={() => update({ status: "in_review" }, "Review opened")}
        >
          {review.status === "pending" ? "Start review" : "Reopen review"}
        </button>
      )}

      <CorrectionPanel
        detail={detail}
        indicatorNames={indicatorNames}
        run={run}
        busy={busy}
      />

      <h3>Human conclusion</h3>
      {editable ? (
        <>
          <Field
            label="Conclusion in your own words"
            hint="Required to complete the review"
          >
            <textarea
              value={conclusion}
              maxLength={2000}
              onChange={(event) => setConclusion(event.target.value)}
            />
          </Field>
          <fieldset>
            <legend>Support options to discuss (your choice, not AI)</legend>
            {PATHWAYS.map((value) => (
              <Checkbox
                key={value}
                checked={pathways.includes(value)}
                onChange={(checked) =>
                  setPathways((list) =>
                    checked
                      ? [...list, value]
                      : list.filter((item) => item !== value)
                  )
                }
              >
                {CATEGORY_LABELS[value].en}
              </Checkbox>
            ))}
          </fieldset>
          <div className="actions">
            <button
              className="button"
              disabled={busy}
              onClick={() => update(draft, "Draft saved")}
            >
              Save draft
            </button>
            <button
              className="button"
              disabled={busy || !allowed.includes("further_review")}
              onClick={() =>
                update(
                  { ...draft, status: "further_review" },
                  "Further review requested"
                )
              }
            >
              Request further review
            </button>
            <button
              className="button primary"
              disabled={busy || !conclusion.trim()}
              onClick={() =>
                update({ ...draft, status: "reviewed" }, "Review completed")
              }
            >
              Approve and complete
            </button>
          </div>
        </>
      ) : (
        <>
          <p className="prose">{review.conclusion || "Not written yet."}</p>
          {review.support_pathways.length > 0 && (
            <p className="hint">
              Support options:{" "}
              {review.support_pathways
                .map((value) => CATEGORY_LABELS[value].en)
                .join(", ")}{" "}
              (<Link to="/support">see contacts</Link>)
            </p>
          )}
          {review.completed_at && (
            <p className="hint">
              Completed by {review.reviewer ?? "an unknown person"},{" "}
              {formatDateTime(review.completed_at)}
            </p>
          )}
        </>
      )}

      <h3>Reviewer notes</h3>
      {review.notes.length === 0 && <p className="hint">No notes yet.</p>}
      <ul>
        {review.notes.map((item) => (
          <li key={item.id}>
            {item.text}
            <small className="block">
              {item.author ?? "Unknown person"}, {formatDateTime(item.created_at)}
            </small>
          </li>
        ))}
      </ul>
      {mayReview && (
        <form
          className="inline-form"
          onSubmit={(event) => {
            event.preventDefault();
            run(() => api.addNote(detail.case_id, note), "Note added").then(
              (saved) => saved && setNote("")
            );
          }}
        >
          <Field label="Add a note">
            <input
              value={note}
              maxLength={2000}
              onChange={(event) => setNote(event.target.value)}
            />
          </Field>
          <button className="button" disabled={busy || !note.trim()}>
            Add note
          </button>
        </form>
      )}
    </Card>
  );
}

function DecisionBadge({ review, indicator }) {
  const correction = review.corrections.find((item) => item.indicator === indicator);
  if (!correction) return null;
  const tone = correction.decision === "rejected" ? "further_review" : "reviewed";
  return <span className={`badge ${tone}`}>{DECISIONS[correction.decision]}</span>;
}

function DeleteCaseDialog({ detail, onClose }) {
  const toast = useToast();
  const navigate = useNavigate();

  async function remove() {
    await api.deleteCase(detail.case_id);
    toast(`${detail.case_id} was deleted`);
    navigate("/cases", { replace: true });
  }

  return (
    <ConfirmDialog
      title={`Delete ${detail.case_id}?`}
      confirmLabel="Delete permanently"
      typeToConfirm={detail.case_id}
      onConfirm={remove}
      onClose={onClose}
    >
      <p>This cannot be undone in the app. It deletes:</p>
      <ul>
        <li>the case text</li>
        <li>all AI analyses ({detail.assessment_count})</li>
        <li>
          the review, its conclusion, {detail.review.notes.length} notes and{" "}
          {detail.review.corrections.length} corrections
        </li>
        <li>this case’s history</li>
      </ul>
      <p>
        These stay: one history entry with the case ID and deletion time,
        existing backups, and any transcript you saved separately.
        {detail.source === "bundled" &&
          " This sample also stays in the project’s sample file, but it will not be loaded again."}
      </p>
    </ConfirmDialog>
  );
}

export default function CaseDetail() {
  const { caseId } = useParams();
  const state = useApi(() => api.case(caseId), caseId);
  const system = useApi(api.system);
  const toast = useToast();
  const [busy, setBusy] = useState(false);
  const [deleting, setDeleting] = useState(false);

  // Run a change, show its outcome, and use the case it returns.
  async function run(action, message) {
    setBusy(true);
    try {
      state.setData(await action());
      toast(message);
      return true;
    } catch (error) {
      toast(errorMessage(error), "error");
      return false;
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <Link className="back" to="/cases">
        <ArrowLeft size={16} aria-hidden /> Case Explorer
      </Link>
      <Loadable state={state} rows={6}>
        {(detail) => (
          <>
            <div className="page-header">
              <div>
                <h1>{detail.case_id}</h1>
                <p>
                  {detail.language}, {detail.data_label} data.{" "}
                  {detail.submitted_by
                    ? `Added by ${detail.submitted_by}`
                    : SOURCE_LABELS[detail.source]}
                  , {formatDateTime(detail.created_at)}
                </p>
              </div>
              <div className="actions">
                <StatusBadge status={detail.review_status} />
                {detail.permissions.delete && (
                  <button
                    className="button"
                    disabled={busy}
                    onClick={() => setDeleting(true)}
                  >
                    <Trash2 size={16} aria-hidden /> Delete case
                  </button>
                )}
              </div>
            </div>
            {deleting && (
              <DeleteCaseDialog
                detail={detail}
                onClose={() => setDeleting(false)}
              />
            )}
            <div className="grid two">
              <div className="stack">
                <Card title="Case text" hint="Fictional demonstration data">
                  <p className="prose">{detail.text}</p>
                </Card>
                <Card
                  title="AI observations"
                  className="ai"
                  hint={
                    detail.latest_assessment
                      ? `Analysis ${detail.assessment_count}, run ${formatDateTime(
                          detail.latest_assessment.created_at
                        )}`
                      : "Not run yet"
                  }
                  actions={
                    detail.permissions.analyze && (
                      <button
                        className={`button ${detail.latest_assessment ? "" : "primary"}`}
                        disabled={busy}
                        onClick={() =>
                          run(() => api.assessCase(caseId), "Analysis saved")
                        }
                      >
                        {detail.latest_assessment ? (
                          <RefreshCw size={16} aria-hidden />
                        ) : (
                          <ScanText size={16} aria-hidden />
                        )}
                        {detail.latest_assessment ? "Run again" : "Run analysis"}
                      </button>
                    )
                  }
                >
                  {detail.latest_assessment ? (
                    <AnalysisView
                      result={detail.latest_assessment.result}
                      text={detail.text}
                      actions={(name) => (
                        <DecisionBadge review={detail.review} indicator={name} />
                      )}
                    />
                  ) : (
                    <EmptyState title="No analysis yet">
                      Run the rule-based analysis to see possible indicators
                      with their evidence.
                    </EmptyState>
                  )}
                </Card>
              </div>
              <div className="stack">
                <ReviewPanel
                  key={detail.case_id}
                  detail={detail}
                  indicatorNames={system.data?.indicator_names ?? []}
                  run={run}
                  busy={busy}
                />
                <Card title="History" hint="Stored audit trail, newest first">
                  <ActivityList items={detail.history} />
                </Card>
              </div>
            </div>
          </>
        )}
      </Loadable>
    </>
  );
}
