import { useEffect, useRef, useState } from "react";
import { useLocation, useNavigate } from "react-router";
import { Save, ScanText } from "lucide-react";

import { api, errorMessage } from "../api.js";
import { useAuth } from "../auth.jsx";
import AnalysisView from "../components/AnalysisView.jsx";
import {
  Card,
  Checkbox,
  EmptyState,
  ErrorState,
  Field,
  PageHeader,
  Skeleton,
} from "../components/ui.jsx";
import { useToast } from "../toast.jsx";

const LANGUAGES = ["English", "Hindi", "Hinglish"];
const MAX_LENGTH = 5000;

export default function Analysis() {
  const toast = useToast();
  const maySave = useAuth().hasRole("administrator", "operator");
  const navigate = useNavigate();
  const location = useLocation();
  const [text, setText] = useState(location.state?.text ?? "");
  const [language, setLanguage] = useState("auto");
  const [confirmed, setConfirmed] = useState(false);
  const [analysis, setAnalysis] = useState({ status: "idle" });
  const [saving, setSaving] = useState(false);
  const latestRun = useRef(0);

  // A transcript arrives through the browser history; do not leave it there.
  useEffect(() => {
    if (location.state) navigate(".", { replace: true, state: null });
  }, [location.state, navigate]);

  // A result always belongs to the exact text it was made from.
  const edit = (setter) => (value) => {
    setter(value);
    latestRun.current += 1; // Ignore an answer that is still on its way.
    setAnalysis({ status: "idle" });
  };

  async function analyze(event) {
    event?.preventDefault();
    const run = ++latestRun.current;
    setAnalysis({ status: "loading" });
    try {
      const result = await api.analyzeText({
        confirm_synthetic: confirmed,
        text,
        language,
      });
      if (run === latestRun.current) setAnalysis({ status: "done", result });
    } catch (error) {
      if (run === latestRun.current) {
        setAnalysis({ status: "error", message: errorMessage(error) });
      }
    }
  }

  const detected = analysis.result?.language.language;
  const caseLanguage = language === "auto" ? detected : language;
  const ready = confirmed && text.trim() && analysis.status !== "loading";
  const savable = ready && LANGUAGES.includes(caseLanguage);

  async function saveCase() {
    setSaving(true);
    try {
      const created = await api.createCase({
        confirm_synthetic: confirmed,
        language: caseLanguage,
        text,
        run_analysis: true,
      });
      toast(`Saved as ${created.case_id}`);
      navigate(`/cases/${created.case_id}`);
    } catch (error) {
      toast(errorMessage(error), "error");
      setSaving(false);
    }
  }

  return (
    <>
      <PageHeader title="AI Analysis">
        Finds listed words and phrases and shows where they occur. It cannot
        tell whether someone is traumatized, unwell or safe.
      </PageHeader>
      <div className="grid two">
        <Card title="Text to analyze">
          <form className="stack" onSubmit={analyze}>
            <Field
              label="Fictional text"
              hint={`${text.length} of ${MAX_LENGTH} characters`}
            >
              <textarea
                rows={8}
                value={text}
                maxLength={MAX_LENGTH}
                placeholder="Example: I feel worried about going home alone."
                onChange={(event) => edit(setText)(event.target.value)}
              />
            </Field>
            <Field label="Language">
              <select
                value={language}
                onChange={(event) => edit(setLanguage)(event.target.value)}
              >
                <option value="auto">Identify automatically</option>
                {LANGUAGES.map((name) => (
                  <option key={name}>{name}</option>
                ))}
              </select>
            </Field>
            <Checkbox checked={confirmed} onChange={setConfirmed}>
              This text is fictional and describes no real person.
            </Checkbox>
            <div className="actions">
              <button className="button primary" disabled={!ready}>
                <ScanText size={16} aria-hidden />
                {analysis.status === "loading" ? "Analyzing…" : "Analyze"}
              </button>
              {maySave && (
                <button
                  type="button"
                  className="button"
                  disabled={!savable || saving}
                  onClick={saveCase}
                >
                  <Save size={16} aria-hidden /> Save as case
                </button>
              )}
            </div>
            <p className="hint">
              Analyzing stores nothing.
              {maySave &&
                ` “Save as case” stores the text and its analysis for a reviewer${
                  language === "auto"
                    ? "; analyze first or choose a language"
                    : ""
                }.`}
            </p>
          </form>
        </Card>
        <Card title="Result" className="ai">
          {analysis.status === "idle" && (
            <EmptyState title="No result yet">
              Enter fictional text and select Analyze.
            </EmptyState>
          )}
          {analysis.status === "loading" && <Skeleton rows={5} />}
          {analysis.status === "error" && (
            <ErrorState
              message={analysis.message}
              onRetry={ready ? analyze : undefined}
            />
          )}
          {analysis.status === "done" && (
            <AnalysisView result={analysis.result} text={text} />
          )}
        </Card>
      </div>
    </>
  );
}
