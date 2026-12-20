import { lazy } from "react";
import { Route, Routes } from "react-router";

import { AuthProvider, RequireSignIn } from "./auth.jsx";
import Layout from "./components/Layout.jsx";
import { PreferencesProvider } from "./preferences.jsx";
import { ToastProvider } from "./toast.jsx";
import Analysis from "./pages/Analysis.jsx";
import Audio from "./pages/Audio.jsx";
import CaseDetail from "./pages/CaseDetail.jsx";
import Cases from "./pages/Cases.jsx";
import CheckIn from "./pages/CheckIn.jsx";
import NotFound from "./pages/NotFound.jsx";
import Privacy from "./pages/Privacy.jsx";
import Reviews from "./pages/Reviews.jsx";
import Settings from "./pages/Settings.jsx";
import Support from "./pages/Support.jsx";
import Team from "./pages/Team.jsx";

// These pages pull in the chart library, so load them on demand.
const Overview = lazy(() => import("./pages/Overview.jsx"));
const Analytics = lazy(() => import("./pages/Analytics.jsx"));
const Models = lazy(() => import("./pages/Models.jsx"));

export default function App() {
  return (
    <PreferencesProvider>
      <ToastProvider>
        <AuthProvider>
          <Routes>
            {/* Help and privacy information never need an account. */}
            <Route element={<Layout />}>
              <Route path="support" element={<Support />} />
              <Route path="privacy" element={<Privacy />} />
            </Route>
            <Route element={<RequireSignIn />}>
              <Route element={<Layout />}>
                <Route index element={<Overview />} />
                <Route path="cases" element={<Cases />} />
                <Route path="cases/:caseId" element={<CaseDetail />} />
                <Route path="analysis" element={<Analysis />} />
                <Route path="reviews" element={<Reviews />} />
                <Route path="check-in" element={<CheckIn />} />
                <Route path="audio" element={<Audio />} />
                <Route path="analytics" element={<Analytics />} />
                <Route path="models" element={<Models />} />
                <Route path="team" element={<Team />} />
                <Route path="settings" element={<Settings />} />
                <Route path="*" element={<NotFound />} />
              </Route>
            </Route>
          </Routes>
        </AuthProvider>
      </ToastProvider>
    </PreferencesProvider>
  );
}
