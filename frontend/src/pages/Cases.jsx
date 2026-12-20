import { useEffect, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router";
import { ChevronLeft, ChevronRight, Plus } from "lucide-react";

import { api, useApi } from "../api.js";
import { CaseTable } from "../components/CaseParts.jsx";
import {
  Card,
  EmptyState,
  Field,
  Loadable,
  PageHeader,
  REVIEW_STATUS,
} from "../components/ui.jsx";

const PAGE_SIZE = 8;
const FILTERS = ["search", "language", "status", "date_from", "date_to"];

export default function Cases() {
  const [params, setParams] = useSearchParams();
  const get = (name) => params.get(name) ?? "";
  const page = Math.max(1, Number.parseInt(get("page"), 10) || 1);
  const sort = get("sort") || "case_id:asc";

  const query = { page, page_size: PAGE_SIZE };
  [query.sort, query.order] = sort.split(":");
  for (const name of FILTERS) {
    if (get(name)) query[name] = get(name);
  }
  const cases = useApi(() => api.cases(query), JSON.stringify(query));

  const update = (name, value) =>
    setParams(
      (previous) => {
        const next = new URLSearchParams(previous);
        if (value) next.set(name, value);
        else next.delete(name);
        if (name !== "page") next.delete("page");
        return next;
      },
      { replace: true }
    );

  // Search after a short pause instead of on every key press.
  const urlSearch = get("search");
  const [search, setSearch] = useState(urlSearch);
  const ownSearch = useRef(urlSearch);
  useEffect(() => {
    // The address changed some other way, such as the menu or Back button.
    if (urlSearch !== ownSearch.current) {
      ownSearch.current = urlSearch;
      setSearch(urlSearch);
    }
  }, [urlSearch]);
  useEffect(() => {
    if (search === urlSearch) return undefined;
    const timer = setTimeout(() => {
      ownSearch.current = search;
      update("search", search);
    }, 250);
    return () => clearTimeout(timer);
    // `params` restarts the timer, so it cannot undo a filter just chosen.
    // oxlint-disable-next-line react-hooks/exhaustive-deps
  }, [search, params]);

  // Deleting cases or an old link can leave the address past the last page.
  useEffect(() => {
    const { data } = cases;
    if (!data || data.page !== page) return;
    const lastPage = Math.max(1, Math.ceil(data.total / PAGE_SIZE));
    if (page > lastPage) update("page", String(lastPage));
    // `update` changes on every render and only writes the address.
    // oxlint-disable-next-line react-hooks/exhaustive-deps
  }, [cases.data, page]);

  const filtered = FILTERS.some((name) => get(name));

  return (
    <>
      <PageHeader
        title="Case Explorer"
        actions={
          <Link className="button primary" to="/analysis">
            <Plus size={16} aria-hidden /> New fictional case
          </Link>
        }
      >
        Every case is fictional and labelled synthetic.
      </PageHeader>

      <div className="card filters">
        <Field label="Search by case ID">
          <input
            type="search"
            value={search}
            maxLength={32}
            placeholder="SYN-EN-001"
            onChange={(event) => setSearch(event.target.value)}
          />
        </Field>
        <Field label="Language">
          <select
            value={get("language")}
            onChange={(event) => update("language", event.target.value)}
          >
            <option value="">All</option>
            <option>English</option>
            <option>Hindi</option>
            <option>Hinglish</option>
          </select>
        </Field>
        <Field label="Review status">
          <select
            value={get("status")}
            onChange={(event) => update("status", event.target.value)}
          >
            <option value="">All</option>
            {Object.entries(REVIEW_STATUS).map(([value, { label }]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        </Field>
        <Field label="Added from (UTC)">
          <input
            type="date"
            value={get("date_from")}
            onChange={(event) => update("date_from", event.target.value)}
          />
        </Field>
        <Field label="Added to (UTC)">
          <input
            type="date"
            value={get("date_to")}
            onChange={(event) => update("date_to", event.target.value)}
          />
        </Field>
        <Field label="Sort by">
          <select
            value={sort}
            onChange={(event) => update("sort", event.target.value)}
          >
            <option value="case_id:asc">Case ID, A to Z</option>
            <option value="case_id:desc">Case ID, Z to A</option>
            <option value="created_at:desc">Newest first</option>
            <option value="created_at:asc">Oldest first</option>
            <option value="language:asc">Language</option>
            <option value="status:asc">Review status</option>
          </select>
        </Field>
      </div>

      <Card>
        <Loadable state={cases} rows={PAGE_SIZE}>
          {(data) => {
            const pages = Math.max(1, Math.ceil(data.total / PAGE_SIZE));
            return (
              <>
                {data.items.length === 0 ? (
                  <EmptyState title="No cases found">
                    {filtered && (
                      <button
                        className="button"
                        onClick={() => {
                          setSearch("");
                          setParams({}, { replace: true });
                        }}
                      >
                        Clear filters
                      </button>
                    )}
                  </EmptyState>
                ) : (
                  <CaseTable cases={data.items} />
                )}
                <div className="pagination">
                  <span>
                    {data.total} {data.total === 1 ? "case" : "cases"} · page{" "}
                    {data.page} of {pages}
                  </span>
                  <button
                    className="button"
                    disabled={page <= 1}
                    onClick={() => update("page", String(page - 1))}
                  >
                    <ChevronLeft size={16} aria-hidden /> Previous
                  </button>
                  <button
                    className="button"
                    disabled={page >= pages}
                    onClick={() => update("page", String(page + 1))}
                  >
                    Next <ChevronRight size={16} aria-hidden />
                  </button>
                </div>
              </>
            );
          }}
        </Loadable>
      </Card>
    </>
  );
}
