import { useState } from "react";
import { Link } from "react-router";
import { BrainCircuit } from "lucide-react";

import { api, errorMessage } from "../api.js";
import { ErrorState, Skeleton, humanize } from "./ui.jsx";

export const PREDICTION_LABELS = {
  distress_wording: "Distress wording",
  no_distress_wording: "No distress wording",
  uncertain: "Uncertain",
  not_recognized: "Text not recognized",
};

const AGREEMENT = {
  agree: "The models agree",
  disagree: "The models disagree",
  uncertain: "At least one model is uncertain",
};

// A model is never completely sure, so rounding must not say so.
const percent = (value) =>
  value > 0.99 ? "over 99%" : value < 0.01 ? "under 1%" : `${Math.round(value * 100)}%`;

function Prediction({ title, item }) {
  return (
    <div>
      <dt>{title}</dt>
      <dd>
        <span className={`badge prediction ${item.label}`}>
          {PREDICTION_LABELS[item.label]}
        </span>
        {item.probability !== null && (
          <small> estimated {percent(item.probability)} distress wording</small>
        )}
        {item.explained && (
          <small className="block">
            {item.words.length === 0
              ? "Removing any single word hardly changes this."
              : "Most influential: "}
            {item.words
              .map(
                ({ word, effect }) =>
                  `“${word}” ${effect > 0 ? "raises" : "lowers"} it by ${Math.round(
                    Math.abs(effect) * 100
                  )} points`
              )
              .join(", ")}
          </small>
        )}
      </dd>
    </div>
  );
}

/**
 * Trained-model output, requested on purpose and kept apart from the phrase
 * rules. Give it a `key` that changes with the text.
 */
export default function ModelPredictions({ text, evidence }) {
  const [state, setState] = useState({ status: "idle" });

  async function run() {
    setState({ status: "loading" });
    try {
      const data = await api.predictModels({ confirm_synthetic: true, text });
      setState({ status: "done", data });
    } catch (error) {
      setState({ status: "error", message: errorMessage(error) });
    }
  }

  const rules = (sentence) => [
    ...new Set(
      evidence
        .filter((item) => item.sentence === sentence && (item.status ?? "evidence") === "evidence")
        .map((item) => humanize(item.indicator))
    ),
  ];
  const working = state.data?.models.filter((model) => model.sentences) ?? [];

  return (
    <section className="predictions">
      <h3>Trained models (experimental)</h3>
      <p className="hint">
        Two models guess, sentence by sentence, whether the wording resembles
        distress sentences in synthetic training data. They are separate from the
        phrase rules and are not stored. Read the text yourself first.{" "}
        <Link to="/models">How well do they work?</Link>
      </p>
      {state.status !== "done" && (
        <button className="button" disabled={state.status === "loading"} onClick={run}>
          <BrainCircuit size={16} aria-hidden />
          {state.status === "loading" ? "Asking the models…" : "Ask the models"}
        </button>
      )}
      {state.status === "loading" && (
        <>
          <p className="hint">The first request can take about 20 seconds.</p>
          <Skeleton rows={2} />
        </>
      )}
      {state.status === "error" && <ErrorState message={state.message} />}
      {state.status === "done" && (
        <>
          {state.data.models
            .filter((model) => model.reason)
            .map((model) => (
              <p className="callout" key={model.id}>
                {model.title} is not available. {model.reason}
              </p>
            ))}
          {working.length > 0 && (
            <ol className="sentences">
              {working[0].sentences.map(({ sentence }, index) => {
                const agreement = state.data.agreement[index];
                const found = rules(sentence);
                return (
                  <li key={index}>
                    <p className="prose">{sentence}</p>
                    <dl>
                      <div>
                        <dt>Phrase rules</dt>
                        <dd>{found.length ? found.join(", ") : "Nothing matched"}</dd>
                      </div>
                      {working.map((model) => (
                        <Prediction
                          key={model.id}
                          title={model.title}
                          item={model.sentences[index]}
                        />
                      ))}
                    </dl>
                    {agreement && (
                      <small className={agreement === "agree" ? undefined : "attention"}>
                        {AGREEMENT[agreement]}
                      </small>
                    )}
                  </li>
                );
              })}
            </ol>
          )}
          {state.data.sentences_not_checked > 0 && (
            <p className="hint">
              {state.data.sentences_not_checked} more sentences were not checked.
            </p>
          )}
          <p className="hint">
            A prediction is about wording only. It is not proof of trauma or abuse,
            and “no distress wording” does not mean that someone is well or safe.
          </p>
        </>
      )}
    </section>
  );
}
