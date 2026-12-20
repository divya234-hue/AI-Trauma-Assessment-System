import { Suspense, useEffect, useState } from "react";
import { Link, NavLink, Outlet, useLocation } from "react-router";
import {
  AudioLines,
  BrainCircuit,
  ChartColumn,
  ClipboardCheck,
  FolderSearch,
  HeartHandshake,
  LayoutDashboard,
  LifeBuoy,
  LogOut,
  Menu,
  MessageCircleHeart,
  ScanText,
  Settings,
  Users,
  X,
} from "lucide-react";

import { errorMessage } from "../api.js";
import { ROLES, useAuth } from "../auth.jsx";
import { usePreferences } from "../preferences.jsx";
import { useToast } from "../toast.jsx";
import ErrorBoundary from "./ErrorBoundary.jsx";
import PreferenceButtons from "./PreferenceButtons.jsx";
import { Skeleton } from "./ui.jsx";

const EVERYONE = Object.keys(ROLES);
// The last value lists the roles that can use the page; null means no account
// is needed. The server checks every request again.
const NAVIGATION = [
  ["/", "overview", LayoutDashboard, EVERYONE],
  ["/cases", "cases", FolderSearch, EVERYONE],
  ["/analysis", "analysis", ScanText, EVERYONE],
  ["/reviews", "reviews", ClipboardCheck, ["administrator", "reviewer"]],
  ["/audio", "audio", AudioLines, ["administrator", "operator"]],
  ["/analytics", "analytics", ChartColumn, EVERYONE],
  ["/models", "models", BrainCircuit, EVERYONE],
  ["/check-in", "checkIn", MessageCircleHeart, EVERYONE],
  ["/support", "support", LifeBuoy, null],
  ["/team", "team", Users, ["administrator"]],
  ["/settings", "settings", Settings, EVERYONE],
];

export default function Layout() {
  const { language, t } = usePreferences();
  const { user, signOut } = useAuth();
  const toast = useToast();
  const [menuOpen, setMenuOpen] = useState(false);
  const { pathname } = useLocation();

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

  const visible = NAVIGATION.filter(
    ([, , , roles]) => !roles || roles.includes(user?.role)
  );

  async function leave() {
    try {
      await signOut();
    } catch (error) {
      toast(errorMessage(error, language), "error");
    }
  }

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
          {visible.map(([path, key, Icon]) => (
            <NavLink key={path} to={path} end={path === "/"}>
              <Icon size={18} aria-hidden /> {t(key)}
            </NavLink>
          ))}
        </nav>
      </aside>
      {menuOpen && (
        // A shortcut for the mouse; the close button and Escape do the same.
        // oxlint-disable-next-line jsx-a11y/click-events-have-key-events, jsx-a11y/no-static-element-interactions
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
            {user ? (
              <>
                <span className="who">
                  {user.display_name}
                  <small>{ROLES[user.role].label}</small>
                </span>
                <button className="button" onClick={leave}>
                  <LogOut size={16} aria-hidden /> {t("signOut")}
                </button>
              </>
            ) : (
              <Link className="button primary" to="/">
                {t("signIn")}
              </Link>
            )}
            <PreferenceButtons />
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
