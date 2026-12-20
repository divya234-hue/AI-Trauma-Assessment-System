import { useState } from "react";
import { Link } from "react-router";

import { api, errorMessage, useApi } from "../api.js";
import { ROLES, useAuth } from "../auth.jsx";
import { Card, Field, Loadable, PageHeader } from "../components/ui.jsx";
import { usePreferences } from "../preferences.jsx";
import { useToast } from "../toast.jsx";

function Account() {
  const toast = useToast();
  const { user } = useAuth();
  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");
  const [busy, setBusy] = useState(false);

  async function change(event) {
    event.preventDefault();
    setBusy(true);
    try {
      await api.changePassword({ current_password: current, new_password: next });
      toast("Password changed; your other sessions were ended");
      setCurrent("");
      setNext("");
    } catch (error) {
      toast(errorMessage(error), "error");
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card
      title="Your account"
      hint={`${user.display_name} (${user.username}), ${ROLES[user.role].label}`}
    >
      <form className="stack" onSubmit={change}>
        <Field label="Current password">
          <input
            type="password"
            value={current}
            required
            maxLength={128}
            autoComplete="current-password"
            onChange={(event) => setCurrent(event.target.value)}
          />
        </Field>
        <Field label="New password" hint="At least 10 characters">
          <input
            type="password"
            value={next}
            required
            minLength={10}
            maxLength={128}
            autoComplete="new-password"
            onChange={(event) => setNext(event.target.value)}
          />
        </Field>
        <div>
          <button className="button" disabled={busy}>
            Change password
          </button>
        </div>
      </form>
    </Card>
  );
}

export default function Settings() {
  const { language, theme, setPreference } = usePreferences();
  const system = useApi(api.system);

  return (
    <>
      <PageHeader title="Settings">
        Preferences are stored only in this browser.
      </PageHeader>
      <div className="grid two">
        <Card title="Preferences">
          <div className="stack">
            <Field
              label="Language"
              hint="Applies to the menu, check-in and support pages. Reviewer pages are in English."
            >
              <select
                value={language}
                onChange={(event) =>
                  setPreference("language", event.target.value)
                }
              >
                <option value="en">English</option>
                <option value="hi">हिन्दी</option>
              </select>
            </Field>
            <Field label="Theme">
              <select
                value={theme}
                onChange={(event) => setPreference("theme", event.target.value)}
              >
                <option value="system">Match device</option>
                <option value="light">Light</option>
                <option value="dark">Dark</option>
              </select>
            </Field>
          </div>
        </Card>

        <Account />

        <Card title="Privacy">
          <ul>
            <li>Use fictional content only. Never enter a real person’s story.</li>
            <li>
              Saved text is encrypted in a database file on this computer.
            </li>
            <li>You can delete cases and transcripts at any time.</li>
          </ul>
          <Link to="/privacy">Read the full privacy notice</Link>
        </Card>

        <Card title="Application and models">
          <Loadable state={system} rows={4}>
            {(data) => (
              <dl className="facts">
                <dt>Version</dt>
                <dd>{data.app_version}</dd>
                <dt>Text engine</dt>
                <dd>
                  {data.engine_name} {data.engine_version}, keyword rules with no
                  training or clinical validation
                </dd>
                <dt>Speech model</dt>
                <dd>
                  {data.speech_model} on the {data.speech_device},{" "}
                  {data.speech_model_downloaded
                    ? "downloaded"
                    : "downloads on first use"}
                </dd>
                <dt>Database</dt>
                <dd>{data.database === "ok" ? "Working" : "Unavailable"}</dd>
                <dt>Stored text</dt>
                <dd>Encrypted with {data.encryption}</dd>
                <dt>Automatic deletion</dt>
                <dd>
                  {data.retention_days
                    ? `After ${data.retention_days} unchanged days`
                    : "Off"}
                </dd>
                <dt>Accounts</dt>
                <dd>Stored on this computer only</dd>
              </dl>
            )}
          </Loadable>
        </Card>
      </div>
    </>
  );
}
