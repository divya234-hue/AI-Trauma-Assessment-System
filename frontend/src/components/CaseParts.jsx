import { Link } from "react-router";

import { EmptyState, StatusBadge, formatDateTime, humanize } from "./ui.jsx";

export const SOURCE_LABELS = {
  bundled: "Bundled sample",
  user_created: "Entered in app",
};

export function CaseTable({ cases }) {
  return (
    <ul className="case-list">
      {cases.map((item) => (
        <li key={item.case_id}>
          <Link to={`/cases/${item.case_id}`}>
            <span className="case-main">
              <strong>{item.case_id}</strong>
              <small>
                {item.language}, {SOURCE_LABELS[item.source].toLowerCase()},{" "}
                {formatDateTime(item.created_at)}
              </small>
            </span>
            {item.read_now && (
              <span
                className="badge read_now"
                title="Self-harm wording matched. A person must read this case now."
              >
                Read now
              </span>
            )}
            <span className={item.self_harm_checked ? "badge" : "badge further_review"}>
              {!item.analyzed
                ? "Not analyzed: nothing checked"
                : item.self_harm_checked
                  ? "Analyzed"
                  : "Older analysis: self-harm wording not checked"}
            </span>
            <StatusBadge status={item.review_status} />
          </Link>
        </li>
      ))}
    </ul>
  );
}

const ACTIONS = {
  case_created: "Case created",
  case_deleted: "Case deleted",
  analysis_run: "AI analysis run",
  status_changed: "Review status changed",
  conclusion_saved: "Human conclusion saved",
  note_added: "Reviewer note added",
  indicator_corrected: "Indicator corrected",
  transcription_saved: "Transcription saved",
  transcription_deleted: "Transcript deleted",
  transcription_corrected: "Transcription corrected",
  user_created: "Account created",
  user_updated: "Account changed",
  password_changed: "Password changed",
  signed_in: "Signed in",
  sign_in_failed: "Failed sign-in",
};

export function ActivityList({ items, showCase = false }) {
  if (items.length === 0) {
    return (
      <EmptyState title="No activity yet">
        Analyses, reviews and corrections will appear here.
      </EmptyState>
    );
  }
  return (
    <ol className="timeline">
      {items.map((item) => (
        <li key={item.id}>
          <strong>{ACTIONS[item.action] ?? humanize(item.action)}</strong>
          {showCase && item.case_id && (
            <>
              {" "}
              <Link to={`/cases/${item.case_id}`}>{item.case_id}</Link>
            </>
          )}
          {item.detail && <span>: {humanize(item.detail)}</span>}
          <small className="block">
            {item.actor && `${item.actor}, `}
            <time dateTime={item.created_at}>
              {formatDateTime(item.created_at)}
            </time>
          </small>
        </li>
      ))}
    </ol>
  );
}
