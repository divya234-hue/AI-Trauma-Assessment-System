import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { Outlet } from "react-router";

import { api, errorMessage, onSignedOut } from "./api.js";
import { ErrorState, Skeleton } from "./components/ui.jsx";
import { usePreferences } from "./preferences.jsx";
import SignIn from "./pages/SignIn.jsx";

export const ROLES = {
  administrator: {
    label: "Administrator",
    description: "Manages accounts and can do everything",
  },
  operator: {
    label: "Operator",
    description: "Adds fictional cases and transcripts; cannot review",
  },
  reviewer: {
    label: "Reviewer",
    description: "Reads every case and records the human review",
  },
};

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const { language } = usePreferences();
  const [state, setState] = useState({ status: "loading", user: null });

  const refresh = useCallback(async () => {
    setState({ status: "loading", user: null });
    try {
      const { setup_required: setup, user } = await api.authStatus();
      setState({ status: user ? "in" : setup ? "setup" : "out", user });
    } catch (error) {
      setState({ status: "error", user: null, error });
    }
  }, []);

  useEffect(() => {
    refresh();
    // Any request can find that the session has ended.
    return onSignedOut(() => setState({ status: "out", user: null, expired: true }));
  }, [refresh]);

  const value = {
    ...state,
    message: state.error && errorMessage(state.error, language),
    refresh,
    signedIn: (user) => setState({ status: "in", user }),
    signOut: async () => {
      await api.signOut();
      setState({ status: "out", user: null });
    },
    hasRole: (...roles) => roles.includes(state.user?.role),
  };
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export const useAuth = () => useContext(AuthContext);

/** Show the page only to a signed-in person. The address stays the same. */
export function RequireSignIn() {
  const { status, message, refresh } = useAuth();
  if (status === "in") return <Outlet />;
  if (status === "loading") {
    return (
      <main className="narrow">
        <Skeleton rows={3} />
      </main>
    );
  }
  if (status === "error") {
    return (
      <main className="narrow">
        <ErrorState message={message} onRetry={refresh} />
      </main>
    );
  }
  return <SignIn />;
}
