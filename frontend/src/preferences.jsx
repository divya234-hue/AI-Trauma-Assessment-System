import { createContext, useContext, useEffect, useState } from "react";

import { translate } from "./i18n.js";

const STORAGE_KEY = "sahaara_preferences";
const DEFAULTS = { language: "en", theme: "system" };
const ALLOWED = {
  language: ["en", "hi"],
  theme: ["system", "light", "dark"],
};

function readStored() {
  try {
    const stored = JSON.parse(localStorage.getItem(STORAGE_KEY)) || {};
    return Object.fromEntries(
      Object.entries(DEFAULTS).map(([key, fallback]) => [
        key,
        ALLOWED[key].includes(stored[key]) ? stored[key] : fallback,
      ])
    );
  } catch {
    return DEFAULTS;
  }
}

const PreferencesContext = createContext(null);

export function PreferencesProvider({ children }) {
  const [preferences, setPreferences] = useState(readStored);
  const { language, theme } = preferences;

  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(preferences));
    } catch {
      // Storage can be blocked; preferences then last for this visit only.
    }
    document.documentElement.lang = language;
    document.documentElement.dataset.theme = theme;
  }, [preferences, language, theme]);

  const value = {
    language,
    theme,
    t: (key) => translate(language, key),
    setPreference: (key, next) =>
      setPreferences((previous) => ({ ...previous, [key]: next })),
  };

  return (
    <PreferencesContext.Provider value={value}>
      {children}
    </PreferencesContext.Provider>
  );
}

export const usePreferences = () => useContext(PreferencesContext);
