import { Component } from "react";

import { usePreferences } from "../preferences.jsx";
import { ErrorState } from "./ui.jsx";

function PageError() {
  const { t } = usePreferences();
  // A page file that failed to load is only fetched again after a reload.
  return (
    <ErrorState
      message={t("errorPage")}
      onRetry={() => window.location.reload()}
    />
  );
}

/** Show an error in place of a page that crashes, instead of a blank screen. */
export default class ErrorBoundary extends Component {
  state = { failed: false };

  static getDerivedStateFromError() {
    return { failed: true };
  }

  render() {
    return this.state.failed ? <PageError /> : this.props.children;
  }
}
