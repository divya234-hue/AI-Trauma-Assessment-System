import { Suspense, useEffect, useState } from "react";
import { Link, NavLink, Outlet, useLocation } from "react-router";
import {
  AudioLines,
  ChartColumn,
  ClipboardCheck,
  FolderSearch,
  HeartHandshake,
  Languages,
  LayoutDashboard,
  LifeBuoy,
  Menu,
  MessageCircleHeart,
  Moon,
  ScanText,
  Settings,
  Sun,
  X,
} from "lucide-react";

import { usePreferences } from "../preferences.jsx";
import ErrorBoundary from "./ErrorBoundary.jsx";
import { Skeleton } from "./ui.jsx";

const NAVIGATION = [
  ["/", "overview", LayoutDashboard],
  ["/cases", "cases", FolderSearch],
  ["/analysis", "analysis", ScanText],
  ["/reviews", "reviews", ClipboardCheck],
  ["/audio", "audio", AudioLines],
  ["/analytics", "analytics", ChartColumn],
  ["/check-in", "checkIn", MessageCircleHeart],
  ["/support", "support", LifeBuoy],
  ["/settings", "settings", Settings],
];

function isDark(theme) {
  return theme === "system"
    ? window.matchMedia("(prefers-color-scheme: dark)").matches
    : theme === "dark";
}

export default function Layout() {
  const { language, theme, t, setPreference } = usePreferences();
  const [menuOpen, setMenuOpen] = useState(false);
  const { pathname } = useLocation();
  const dark = isDark(theme);

  useEffect(() => {
    setMenuOpen(false);
    window.scrollTo(0, 0);
  }, [pathname]);

  useEffect(() => {
    if (!menuOpen) return undefined;
    const close = (event) => event.key === "Escape" && setMenuOpen(false);
    window.addEventListener("keydown", close);
    return () => window.removeEventListener("keydown", close);
  }, [menuOpen]);

  return (
    <div className="layout">
      <a className="skip-link" href="#content">
        {t("skipToContent")}
      </a>

      <aside className={`sidebar ${menuOpen ? "open" : ""}`}>
        <div className="brand">
          <span className="brand-mark">
            <HeartHandshake size={22} aria-hidden />
          </span>
          <div>
            <strong>{t("appName")}</strong>
            <small>{t("tagline")}</small>
          </div>
          <button
            className="icon-button menu-button"
            onClick={() => setMenuOpen(false)}
            aria-label={t("closeMenu")}
          >
            <X size={20} />
          </button>
        </div>
        <nav aria-label="Main">
          {NAVIGATION.map(([path, key, Icon]) => (
            <NavLink key={path} to={path} end={path === "/"}>
              <Icon size={18} aria-hidden /> {t(key)}
            </NavLink>
          ))}
        </nav>
      </aside>
      {menuOpen && (
        <div className="backdrop" onClick={() => setMenuOpen(false)} />
      )}

      <div className="main">
        <header className="topbar">
          <button
            className="icon-button menu-button"
            onClick={() => setMenuOpen(true)}
            aria-label={t("openMenu")}
            aria-expanded={menuOpen}
          >
            <Menu size={20} />
          </button>
          <span className="badge synthetic">{t("syntheticOnly")}</span>
          <div className="topbar-end">
            <button
              className="button ghost"
              onClick={() =>
                setPreference("language", language === "en" ? "hi" : "en")
              }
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
          </div>
        </header>

        <main id="content" tabIndex={-1}>
          {/* Inside the layout, so the menu stays usable; the key clears an
              error when another page is opened. */}
          <ErrorBoundary key={pathname}>
            <Suspense fallback={<Skeleton rows={4} />}>
              <Outlet />
            </Suspense>
          </ErrorBoundary>
        </main>

        <footer>
          {t("safetyNotice")} <Link to="/support">{t("emergencyNotice")}</Link>{" "}
          <Link to="/privacy">{t("privacy")}</Link>
        </footer>
      </div>
    </div>
  );
}
