import { useSearchParams } from "react-router";

import { api, useApi } from "../api.js";
import { CaseTable } from "../components/CaseParts.jsx";
import {
  Card,
  EmptyState,
  Loadable,
  PageHeader,
  REVIEW_STATUS,
} from "../components/ui.jsx";

const QUEUE_LIMIT = 100;

export default function Reviews() {
  const [params, setParams] = useSearchParams();
  const requested = params.get("status");
  const status = requested in REVIEW_STATUS ? requested : "pending";
  const queue = useApi(
    async () => {
      const [cases, analytics] = await Promise.all([
        // Cases with self-harm wording come first, across every page.
        api.cases({ status, page_size: QUEUE_LIMIT, read_now_first: true }),
        api.analytics(),
      ]);
      return { cases, counts: analytics.cases_by_status };
    },
    status
  );

  return (
    <>
      <PageHeader title="Human Review">
        Open a case to compare the AI suggestions with the text and record your
        own conclusion.
      </PageHeader>

      <div className="tabs" role="group" aria-label="Review status">
        {Object.entries(REVIEW_STATUS).map(([value, { label }]) => {
          const count = queue.data?.counts.find((item) => item.label === value);
          return (
            <button
              key={value}
              aria-pressed={value === status}
              onClick={() => setParams({ status: value }, { replace: true })}
            >
              {label}
              {count && <span> ({count.count})</span>}
            </button>
          );
        })}
      </div>

      <Card>
        <Loadable state={queue} rows={5}>
          {({ cases }) =>
            cases.items.length === 0 ? (
              <EmptyState title="No cases with this status" />
            ) : (
              <>
                <CaseTable cases={cases.items} />
                {cases.total > QUEUE_LIMIT && (
                  <p className="hint">
                    Showing the first {QUEUE_LIMIT} of {cases.total}. Use the
                    Case Explorer to see the rest.
                  </p>
                )}
              </>
            )
          }
        </Loadable>
      </Card>
    </>
  );
}
