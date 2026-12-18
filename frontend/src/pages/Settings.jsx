import { Link } from "react-router";

import { api, useApi } from "../api.js";
import { Card, Field, Loadable, PageHeader } from "../components/ui.jsx";
import { usePreferences } from "../preferences.jsx";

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
            <p className="hint">
              Profiles and notifications are not available because this
              prototype has no user accounts.
            </p>
          </div>
        </Card>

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
                <dt>Login and roles</dt>
                <dd>Not implemented</dd>
              </dl>
            )}
          </Loadable>
        </Card>
      </div>
    </>
  );
}
