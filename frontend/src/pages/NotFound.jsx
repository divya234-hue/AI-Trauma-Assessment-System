import { Link } from "react-router";

import { EmptyState } from "../components/ui.jsx";

export default function NotFound() {
  return (
    <EmptyState title="Page not found">
      <Link to="/">Go to the overview</Link>
    </EmptyState>
  );
}
