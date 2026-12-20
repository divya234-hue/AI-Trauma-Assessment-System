import { useState } from "react";
import { Link } from "react-router";
import { HeartHandshake } from "lucide-react";

import { api, errorMessage } from "../api.js";
import { useAuth } from "../auth.jsx";
import PreferenceButtons from "../components/PreferenceButtons.jsx";
import { Field } from "../components/ui.jsx";
import { usePreferences } from "../preferences.jsx";

/** Sign in, or create the first administrator on a new installation. */
export default function SignIn() {
  const { language, t } = usePreferences();
  const { status, expired, signedIn, refresh } = useAuth();
  const setup = status === "setup";
  const [form, setForm] = useState({ username: "", display_name: "", password: "" });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const input = (name, props) => (
    <input
      value={form[name]}
      required
      onChange={(event) =>
        setForm((previous) => ({ ...previous, [name]: event.target.value }))
      }
      {...props}
    />
  );

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const { username, password } = form;
      signedIn(
        setup ? await api.setUp(form) : await api.signIn({ username, password })
      );
    } catch (failure) {
      setBusy(false);
      // Somebody else finished the setup in the meantime.
      if (setup && failure.response?.status === 409) await refresh();
      const wrong = !setup && failure.response?.status === 401;
      setError(wrong ? t("signInWrong") : errorMessage(failure, language));
    }
  }

  return (
    <div className="sign-in">
      <section className="sign-in-story" aria-hidden>
        <span className="brand-mark">
          <HeartHandshake size={26} />
        </span>
        <p lang="en">
          I feel <mark>scared</mark> when the lane is dark.
        </p>
        <p lang="hi">
          मुझे उस गली में जाने से <mark>डर लगता है</mark>।
        </p>
        <p lang="hi-Latn">
          Mujhe wahan jaane se <mark>darr lagta hai</mark>.
        </p>
      </section>
      <main className="sign-in-form">
        <div className="actions sign-in-tools">
          <PreferenceButtons />
        </div>
        <h1>{t("appName")}</h1>
        <p>{t("signInIntro")}</p>
        <form className="stack" onSubmit={submit}>
          <h2>{t(setup ? "setUpTitle" : "signIn")}</h2>
          {setup && <p className="hint">{t("setUpIntro")}</p>}
          {expired && !error && (
            <p className="callout" role="status">
              {t("signedOutNotice")}
            </p>
          )}
          {error && (
            <p className="field-error" role="alert">
              {error}
            </p>
          )}
          <Field label={t("username")} hint={setup && t("usernameHint")}>
            {input("username", {
              autoComplete: "username",
              autoCapitalize: "none",
              minLength: setup ? 3 : undefined,
              maxLength: 32,
              pattern: setup ? "[A-Za-z0-9._\\-]+" : undefined,
            })}
          </Field>
          {setup && (
            <Field label={t("displayName")} hint={t("displayNameHint")}>
              {input("display_name", { maxLength: 80, autoComplete: "off" })}
            </Field>
          )}
          <Field label={t("password")} hint={setup && t("passwordHint")}>
            {input("password", {
              type: "password",
              minLength: setup ? 10 : undefined,
              maxLength: 128,
              autoComplete: setup ? "new-password" : "current-password",
            })}
          </Field>
          <button className="button primary" disabled={busy}>
            {busy ? t("working") : t(setup ? "createAccount" : "signIn")}
          </button>
        </form>
        <p className="hint">
          {t("safetyNotice")} <Link to="/support">{t("emergencyNotice")}</Link>{" "}
          <Link to="/privacy">{t("privacy")}</Link>
        </p>
      </main>
    </div>
  );
}
