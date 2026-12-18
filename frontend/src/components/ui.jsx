import { useId } from "react";
import {
  CircleAlert,
  CircleCheck,
  CircleDashed,
  Eye,
  Inbox,
  RotateCcw,
  SearchCheck,
} from "lucide-react";

import { usePreferences } from "../preferences.jsx";

export function PageHeader({ title, children, actions }) {
  return (
    <div className="page-header">
      <div>
        <h1>{title}</h1>
        {children && <p>{children}</p>}
      </div>
      {actions && <div className="actions">{actions}</div>}
    </div>
  );
}

export function Card({ title, hint, actions, children, className = "" }) {
  const id = useId();
  return (
    <section className={`card ${className}`} aria-labelledby={title && id}>
      {title && (
        <div className="card-head">
          <div>
            <h2 id={id}>{title}</h2>
            {hint && <p className="hint">{hint}</p>}
          </div>
          {actions}
        </div>
      )}
      {children}
    </section>
  );
}

export function Skeleton({ rows = 3 }) {
  return (
    <div className="skeleton" role="status" aria-label="Loading">
      {Array.from({ length: rows }, (_, index) => (
        <div key={index} />
      ))}
    </div>
  );
}

export function EmptyState({ title, children }) {
  return (
    <div className="state">
      <Inbox size={28} aria-hidden />
      <strong>{title}</strong>
      {children && <p>{children}</p>}
    </div>
  );
}

export function ErrorState({ message, onRetry }) {
  const { t } = usePreferences();
  return (
    <div className="state error" role="alert">
      <CircleAlert size={28} aria-hidden />
      <strong>{t("errorTitle")}</strong>
      <p>{message}</p>
      {onRetry && (
        <button className="button" onClick={onRetry}>
          <RotateCcw size={16} aria-hidden /> {t("tryAgain")}
        </button>
      )}
    </div>
  );
}

/** Show the loading, error or loaded view for a `useApi` result. */
export function Loadable({ state, rows, children }) {
  if (state.error) {
    return <ErrorState message={state.error} onRetry={state.reload} />;
  }
  if (!state.data) return <Skeleton rows={rows} />;
  return (
    <div className={state.loading ? "refreshing" : undefined}>
      {children(state.data)}
    </div>
  );
}

export const REVIEW_STATUS = {
  pending: { label: "Pending", icon: CircleDashed },
  in_review: { label: "In review", icon: Eye },
  further_review: { label: "Further review", icon: SearchCheck },
  reviewed: { label: "Reviewed", icon: CircleCheck },
};

export function StatusBadge({ status }) {
  const { label, icon: Icon } = REVIEW_STATUS[status];
  return (
    <span className={`badge ${status}`}>
      <Icon size={14} aria-hidden /> {label}
    </span>
  );
}

export function Field({ label, hint, children }) {
  return (
    <label className="field">
      <span>{label}</span>
      {children}
      {hint && <small>{hint}</small>}
    </label>
  );
}

export function Checkbox({ checked, onChange, children }) {
  return (
    <label className="checkbox">
      <input
        type="checkbox"
        checked={checked}
        onChange={(event) => onChange(event.target.checked)}
      />
      <span>{children}</span>
    </label>
  );
}

export function formatDateTime(value) {
  return new Date(value).toLocaleString(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

export const humanize = (name) => name.replaceAll("_", " ");
