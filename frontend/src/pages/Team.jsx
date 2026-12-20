import { useState } from "react";
import { ChevronLeft, ChevronRight, UserPlus } from "lucide-react";

import { api, errorMessage, useApi } from "../api.js";
import { ROLES, useAuth } from "../auth.jsx";
import { ActivityList } from "../components/CaseParts.jsx";
import { Card, EmptyState, Field, Loadable, PageHeader } from "../components/ui.jsx";
import { useToast } from "../toast.jsx";

const PAGE_SIZE = 15;
const NEW_ACCOUNT = { username: "", display_name: "", password: "", role: "operator" };

function RoleSelect({ value, onChange, disabled, label = "Role" }) {
  return (
    <Field label={label} hint={ROLES[value].description}>
      <select
        value={value}
        disabled={disabled}
        onChange={(event) => onChange(event.target.value)}
      >
        {Object.entries(ROLES).map(([role, { label: name }]) => (
          <option key={role} value={role}>
            {name}
          </option>
        ))}
      </select>
    </Field>
  );
}

function NewAccount({ onCreated }) {
  const toast = useToast();
  const [form, setForm] = useState(NEW_ACCOUNT);
  const [busy, setBusy] = useState(false);
  const set = (name) => (event) =>
    setForm((previous) => ({ ...previous, [name]: event.target.value }));

  async function create(event) {
    event.preventDefault();
    setBusy(true);
    try {
      const user = await api.createUser(form);
      toast(`Account ${user.username} created`);
      setForm(NEW_ACCOUNT);
      onCreated();
    } catch (error) {
      toast(errorMessage(error), "error");
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card title="New account" hint="Use test names and passwords only">
      <form className="stack" onSubmit={create}>
        <Field label="Username" hint="3 to 32 letters, digits, dots, dashes or underscores">
          <input value={form.username} required minLength={3} maxLength={32} pattern="[A-Za-z0-9._\-]+" autoComplete="off" onChange={set("username")} />
        </Field>
        <Field label="Name shown in the history">
          <input value={form.display_name} required maxLength={80} autoComplete="off" onChange={set("display_name")} />
        </Field>
        <RoleSelect
          value={form.role}
          onChange={(role) => setForm((previous) => ({ ...previous, role }))}
        />
        <Field label="First password" hint="At least 10 characters">
          <input type="password" value={form.password} required minLength={10} maxLength={128} autoComplete="new-password" onChange={set("password")} />
        </Field>
        <button className="button primary" disabled={busy}>
          <UserPlus size={16} aria-hidden /> Create account
        </button>
      </form>
    </Card>
  );
}

function Account({ user, isSelf, onChanged }) {
  const toast = useToast();
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);

  async function change(data, message) {
    setBusy(true);
    try {
      await api.updateUser(user.id, data);
      toast(message);
      setPassword("");
      onChanged();
    } catch (error) {
      toast(errorMessage(error), "error");
    } finally {
      setBusy(false);
    }
  }

  return (
    <details className="account">
      <summary>
        {user.display_name} ({user.username}), {ROLES[user.role].label}
        {isSelf && ", you"}
        {!user.is_active && <span className="badge">Deactivated</span>}
      </summary>
      <div className="stack">
        <RoleSelect
          label={`Role of ${user.username}`}
          value={user.role}
          disabled={busy || isSelf}
          onChange={(role) => change({ role }, "Role changed")}
        />
        <form
          className="inline-form"
          onSubmit={(event) => {
            event.preventDefault();
            change({ password }, "Password changed; other sessions were ended");
          }}
        >
          <Field label={`New password for ${user.username}`}>
            <input type="password" value={password} minLength={10} maxLength={128} autoComplete="new-password" onChange={(event) => setPassword(event.target.value)} />
          </Field>
          <button className="button" disabled={busy || password.length < 10}>
            Set password
          </button>
        </form>
        {!isSelf && (
          <div>
            <button
              className="button small"
              disabled={busy}
              onClick={() =>
                change(
                  { is_active: !user.is_active },
                  user.is_active ? "Account deactivated" : "Account activated"
                )
              }
            >
              {user.is_active ? "Deactivate and sign out" : "Activate"}
            </button>
          </div>
        )}
      </div>
    </details>
  );
}

function ActivityLog() {
  const [page, setPage] = useState(1);
  const log = useApi(() => api.activity({ page, page_size: PAGE_SIZE }), page);
  return (
    <Card title="Activity log" hint="Who did what and when. Case text is never written here.">
      <Loadable state={log} rows={5}>
        {(data) => {
          const pages = Math.max(1, Math.ceil(data.total / PAGE_SIZE));
          return (
            <>
              <ActivityList items={data.items} showCase />
              <div className="pagination">
                <span>
                  {data.total} entries, page {data.page} of {pages}
                </span>
                <button className="button" disabled={page <= 1} onClick={() => setPage(page - 1)}>
                  <ChevronLeft size={16} aria-hidden /> Newer
                </button>
                <button className="button" disabled={page >= pages} onClick={() => setPage(page + 1)}>
                  Older <ChevronRight size={16} aria-hidden />
                </button>
              </div>
            </>
          );
        }}
      </Loadable>
    </Card>
  );
}

export default function Team() {
  const { user, hasRole } = useAuth();
  const allowed = hasRole("administrator");
  const users = useApi(async () => (allowed ? api.users() : []), allowed);
  if (!allowed) {
    return <EmptyState title="Only administrators can manage accounts" />;
  }
  return (
    <>
      <PageHeader title="Team">
        Accounts on this computer, and everything they have done.
      </PageHeader>
      <div className="grid two">
        <div className="stack">
          <Card title="Accounts">
            <Loadable state={users}>
              {(items) =>
                items.map((item) => (
                  <Account
                    key={item.id}
                    user={item}
                    isSelf={item.id === user.id}
                    onChanged={users.reload}
                  />
                ))
              }
            </Loadable>
          </Card>
          <NewAccount onCreated={users.reload} />
        </div>
        <ActivityLog />
      </div>
    </>
  );
}
