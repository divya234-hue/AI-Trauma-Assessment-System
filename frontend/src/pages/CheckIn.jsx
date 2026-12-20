import { useEffect, useRef, useState } from "react";
import { Link } from "react-router";
import { ArrowLeft, ArrowRight, CircleCheck } from "lucide-react";

import { api, errorMessage } from "../api.js";
import {
  Card,
  Checkbox,
  ErrorState,
  Field,
  PageHeader,
} from "../components/ui.jsx";
import { usePreferences } from "../preferences.jsx";

const REFLECTION_LIMIT = 500;

const EMPTY = {
  step: "intro", // "intro" | question index | "reflection" | "review" | "done"
  consent: false,
  questions: [],
  followUps: [],
  responses: {},
  followUpAnswers: {},
  reflection: "",
  result: null,
};

/** Keep only answers to follow-ups that the current responses prompt. */
export function keepPrompted(answers, followUps) {
  const prompted = new Set(followUps.map(({ id }) => id));
  return Object.fromEntries(
    Object.entries(answers).filter(([id]) => prompted.has(id))
  );
}

function payload(state, language, followUpAnswers = state.followUpAnswers) {
  return {
    consent_to_process: state.consent,
    language,
    responses: state.responses,
    follow_up_answers: followUpAnswers,
    reflection: state.reflection.trim() || null,
  };
}

/** Fetch everything on screen in the given language. */
async function loadTexts(state, language) {
  const [questionnaire, followUps, result] = await Promise.all([
    api.questionnaire(language),
    state.followUps.length ? api.followUps(payload(state, language, {})) : null,
    state.result ? api.submitQuestionnaire(payload(state, language)) : null,
  ]);
  return {
    questions: questionnaire.questions,
    followUps: followUps?.follow_up_questions ?? [],
    result,
  };
}

function Results({ result, t }) {
  const { cues } = result.emotional_language;
  return (
    <>
      <p>
        <strong>{t("completeness")}:</strong> {result.answered_questions}{" "}
        {t("of")} {result.total_questions}
      </p>
      <p className="hint">{result.completeness_notice}</p>
      <h3>{t("observations")}</h3>
      {result.observations.length === 0 ? (
        <p>{t("noObservations")}</p>
      ) : (
        <ul>
          {result.observations.map((item) => (
            <li key={item.question_id}>{item.explanation}</li>
          ))}
        </ul>
      )}
      <h3>{t("languageCues")}</h3>
      {cues.length === 0 ? (
        <p>{t("noCues")}</p>
      ) : (
        <ul>
          {cues.map((cue) => (
            <li key={cue.category}>
              {t(cue.category)}: {cue.evidence.join(", ")}
            </li>
          ))}
        </ul>
      )}
      <h3>{t("limitations")}</h3>
      <ul>
        {result.limitations.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
    </>
  );
}

export default function CheckIn() {
  const { language, t } = usePreferences();
  const [state, setState] = useState(EMPTY);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(null); // { message, retry }
  const loadedLanguage = useRef(null);
  const update = (change) => setState((previous) => ({ ...previous, ...change }));

  async function run(action) {
    setBusy(true);
    setFailed(null);
    try {
      await action();
    } catch (error) {
      setFailed({ message: errorMessage(error, language), retry: () => run(action) });
    } finally {
      setBusy(false);
    }
  }

  // Server text must follow the language switch, whatever step is open.
  useEffect(() => {
    if (state.step === "intro" || loadedLanguage.current === language) return;
    loadedLanguage.current = language;
    run(async () => {
      const texts = await loadTexts(state, language);
      if (loadedLanguage.current === language) update(texts);
    });
    // Only a language switch may load the texts again.
    // oxlint-disable-next-line react-hooks/exhaustive-deps
  }, [language]);

  const items = [...state.questions, ...state.followUps];
  const { step } = state;

  const start = () =>
    run(async () => {
      const texts = await loadTexts(state, language);
      loadedLanguage.current = language;
      update({ ...texts, step: 0 });
    });

  function next() {
    if (step === state.questions.length - 1) {
      run(async () => {
        const data = await api.followUps(payload(state, language, {}));
        const followUps = data.follow_up_questions;
        update({
          followUps,
          followUpAnswers: keepPrompted(state.followUpAnswers, followUps),
          step: followUps.length ? step + 1 : "reflection",
        });
      });
    } else {
      update({ step: step + 1 < items.length ? step + 1 : "reflection" });
    }
  }

  const submit = () =>
    run(async () => {
      const result = await api.submitQuestionnaire(payload(state, language));
      update({ result, step: "done" });
    });

  const question = typeof step === "number" ? items[step] : null;
  const isFollowUp = step >= state.questions.length;
  const answerKey = isFollowUp ? "followUpAnswers" : "responses";
  const answers = { ...state.responses, ...state.followUpAnswers };
  const progress = question
    ? step / (items.length + 1)
    : { intro: 0, reflection: 0.9 }[step] ?? 1;

  const optionLabel = (item) =>
    item.options.find(({ value }) => value === answers[item.id])?.label ??
    t("notAnswered");

  function choose(value) {
    const current = { ...state[answerKey] };
    // Choosing the selected option again clears it, as answers are optional.
    if (current[question.id] === value) delete current[question.id];
    else current[question.id] = value;
    update({ [answerKey]: current });
  }

  return (
    <div className="narrow">
      <PageHeader title={t("checkIn")}>{t("checkInWarning")}</PageHeader>
      {step !== "intro" && (
        <progress value={progress} max={1} aria-label={t("checkIn")} />
      )}
      {failed && (
        <ErrorState message={failed.message} onRetry={failed.retry} />
      )}

      {step === "intro" && (
        <Card>
          <p>
            {t("checkInIntro")} <Link to="/privacy">{t("privacy")}</Link>
          </p>
          <Checkbox
            checked={state.consent}
            onChange={(consent) => update({ consent })}
          >
            {t("consent")}
          </Checkbox>
          <button
            className="button primary"
            disabled={!state.consent || busy}
            onClick={start}
          >
            {busy ? t("working") : t("start")}
          </button>
        </Card>
      )}

      {question && (
        <Card>
          <p className="hint">
            {isFollowUp
              ? t("followUp")
              : `${t("question")} ${step + 1} ${t("of")} ${state.questions.length}`}
          </p>
          <fieldset className="options">
            <legend>{question.prompt}</legend>
            {question.options.map(({ value, label }) => (
              <button
                key={value}
                aria-pressed={answers[question.id] === value}
                onClick={() => choose(value)}
              >
                {label}
              </button>
            ))}
          </fieldset>
          <div className="actions spread">
            <button
              className="button"
              disabled={busy}
              onClick={() => update({ step: step === 0 ? "intro" : step - 1 })}
            >
              <ArrowLeft size={16} aria-hidden /> {t("back")}
            </button>
            <button className="button primary" disabled={busy} onClick={next}>
              {question.id in answers ? t("next") : t("skip")}
              <ArrowRight size={16} aria-hidden />
            </button>
          </div>
        </Card>
      )}

      {step === "reflection" && (
        <Card>
          <Field label={t("reflectionTitle")} hint={t("reflectionHint")}>
            <textarea
              value={state.reflection}
              maxLength={REFLECTION_LIMIT}
              onChange={(event) => update({ reflection: event.target.value })}
            />
          </Field>
          <div className="actions spread">
            <button
              className="button"
              onClick={() => update({ step: items.length - 1 })}
            >
              <ArrowLeft size={16} aria-hidden /> {t("back")}
            </button>
            <button
              className="button primary"
              onClick={() => update({ step: "review" })}
            >
              {t("next")} <ArrowRight size={16} aria-hidden />
            </button>
          </div>
        </Card>
      )}

      {step === "review" && (
        <Card title={t("reviewAnswers")}>
          <ul className="answers">
            {items.map((item, index) => (
              <li key={item.id}>
                <span>
                  {item.prompt}
                  <strong>{optionLabel(item)}</strong>
                </span>
                <button
                  className="button small"
                  onClick={() => update({ step: index })}
                >
                  {t("edit")}
                </button>
              </li>
            ))}
            <li>
              <span>
                {t("reflectionTitle")}
                <strong>{state.reflection.trim() || t("notAnswered")}</strong>
              </span>
              <button
                className="button small"
                onClick={() => update({ step: "reflection" })}
              >
                {t("edit")}
              </button>
            </li>
          </ul>
          <button className="button primary" disabled={busy} onClick={submit}>
            {busy ? t("working") : t("submit")}
          </button>
        </Card>
      )}

      {step === "done" && state.result && (
        <Card
          title={t("complete")}
          actions={<CircleCheck size={22} aria-hidden />}
        >
          <Results result={state.result} t={t} />
          <div className="actions">
            <Link className="button primary" to="/support">
              {t("support")}
            </Link>
            <button className="button" onClick={() => setState(EMPTY)}>
              {t("startAgain")}
            </button>
          </div>
        </Card>
      )}
    </div>
  );
}
