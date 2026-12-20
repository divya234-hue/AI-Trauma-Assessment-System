import { Languages, Moon, Sun } from "lucide-react";

import { usePreferences } from "../preferences.jsx";

function isDark(theme) {
  return theme === "system"
    ? window.matchMedia("(prefers-color-scheme: dark)").matches
    : theme === "dark";
}

/** Switch the language and the theme. */
export default function PreferenceButtons() {
  const { language, theme, t, setPreference } = usePreferences();
  const dark = isDark(theme);
  return (
    <>
      <button
        className="button ghost"
        onClick={() => setPreference("language", language === "en" ? "hi" : "en")}
      >
        <Languages size={16} aria-hidden />
        {language === "en" ? "हिन्दी" : "English"}
      </button>
      <button
        className="icon-button"
        onClick={() => setPreference("theme", dark ? "light" : "dark")}
        aria-label={t(dark ? "useLight" : "useDark")}
      >
        {dark ? <Sun size={18} /> : <Moon size={18} />}
      </button>
    </>
  );
}
