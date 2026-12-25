import { Siren, TriangleAlert } from "lucide-react";
import { Link } from "react-router";

import ModelPredictions from "./ModelPredictions.jsx";
import { humanize } from "./ui.jsx";
import { SUPPORT_RESOURCES } from "../supportResources.js";

const URGENT_CONTACTS = SUPPORT_RESOURCES.filter((item) =>
  ["emergency", "telemanas"].includes(item.id)
);

/**
 * Shown whenever self-harm wording matched, even if a rule set it aside:
 * the rule can be wrong. It names no score, risk level or method.
 */
function SelfHarmNotice() {
  return (
    <div className="callout unreliable column" role="alert">
      <strong>
        <Siren size={18} aria-hidden /> Self-harm wording was found. A person must read
        this text now.
      </strong>
      <span>
        Do not wait for the review queue. Follow your helpline&apos;s own procedures. This
        notice is about the words only; it is not a diagnosis or a risk level.
      </span>
      <span>
        {URGENT_CONTACTS.map((item) => (
          <span key={item.id}>
            {item.name.en}: <a href={`tel:${item.phone}`}>{item.phone}</a>.{" "}
          </span>
        ))}
        <Link to="/support">All support resources</Link>
      </span>
    </div>
  );
}

const CUE_LABELS = {
  distress_related: "Distress-related words",
  supportive: "Supportive words",
};

const SET_ASIDE = {
  negated: "Probably negated",
  everyday_meaning: "Probably everyday language",
  unclear: "Unclear: check this",
};

/** The text with every matched phrase marked where it occurs. */
export function MarkedText({ text, evidence }) {
  // Positions count characters as Python does, so emoji must count as one.
  const letters = Array.from(text.trim());
  const parts = [];
  let position = 0;
  for (const item of [...evidence].sort((a, b) => a.start - b.start)) {
    const phrase = letters.slice(item.start, item.end).join("");
    // Results of engine version 1 have no positions. Never mark the wrong words.
    if (item.start < position || phrase.toLowerCase() !== item.phrase?.toLowerCase()) {
      continue;
    }
    parts.push(
      letters.slice(position, item.start).join(""),
      <mark
        key={item.start}
        className={item.status}
        title={`${humanize(item.indicator)}${
          SET_ASIDE[item.status] ? `: ${SET_ASIDE[item.status].toLowerCase()}` : ""
        }`}
      >
        {phrase}
      </mark>
    );
    position = item.end;
  }
  if (position === 0) return null;
  return (
    <p className="prose marked">
      {parts}
      {letters.slice(position).join("")}
    </p>
  );
}

function Evidence({ item }) {
  return (
    <li>
      <mark className={item.status}>{item.phrase}</mark> in “{item.sentence}”
      {item.listed_phrase && item.listed_phrase.toLowerCase() !== item.phrase.toLowerCase() && (
        <small> matches the listed phrase “{item.listed_phrase}”</small>
      )}
      {SET_ASIDE[item.status] && (
        <span className="badge further_review">{SET_ASIDE[item.status]}</span>
      )}
      {!item.status && item.possibly_negated && (
        <span className="badge further_review">Possibly negated</span>
      )}
      {item.note && <small className="block">{item.note}</small>}
    </li>
  );
}

/** Render one engine result. `actions(indicator)` adds the reviewer's view. */
export default function AnalysisView({ result, text, actions }) {
  const { evidence, emotional_language: emotion, language } = result;
  const names = Object.keys(result.indicators);
  const setAside = evidence.filter((item) => SET_ASIDE[item.status]);
  const selfHarm = evidence.some((item) => item.indicator === "self_harm_wording");

  return (
    <div className="analysis">
      {selfHarm && <SelfHarmNotice />}
      <p className="callout">
        <TriangleAlert size={18} aria-hidden />
        <span>
          <strong>Suggestion for a human reviewer.</strong> {result.summary}
        </span>
      </p>

      <MarkedText text={text} evidence={evidence} />

      <h3>Indicators and evidence</h3>
      <p className="hint">Source: phrase rules. Every match is shown with its sentence.</p>
      {names.length === 0 && (
        <p className="hint">
          No listed phrase counts as evidence. That does not mean there is no distress.
        </p>
      )}
      {names.map((name) => (
        <div className="indicator" key={name}>
          <div className="indicator-head">
            <strong>{humanize(name)}</strong>
            {actions?.(name)}
          </div>
          <ul>
            {evidence
              .filter((item) => item.indicator === name && !SET_ASIDE[item.status])
              .map((item, index) => (
                <Evidence key={index} item={item} />
              ))}
          </ul>
        </div>
      ))}

      {setAside.length > 0 && (
        <>
          <h3>Set aside by a rule</h3>
          <p className="hint">Not counted as evidence. The rule can be wrong, so check these.</p>
          <ul>
            {setAside.map((item, index) => (
              <Evidence key={index} item={item} />
            ))}
          </ul>
        </>
      )}

      <h3>Emotion-related words</h3>
      <p className="hint">A literal word list, kept apart from the indicators above.</p>
      {emotion.cues.length === 0 ? (
        <p className="hint">No listed words matched.</p>
      ) : (
        <ul>
          {emotion.cues.map((cue) => (
            <li key={cue.category}>
              {CUE_LABELS[cue.category]}: {cue.evidence.join(", ")}
            </li>
          ))}
        </ul>
      )}

      <ModelPredictions key={text} text={text} evidence={evidence} />

      <h3>Uncertainty</h3>
      <ul>
        {result.uncertainty.map((reason) => (
          <li key={reason}>{reason}</li>
        ))}
      </ul>

      <details>
        <summary>How this was produced</summary>
        <dl className="facts">
          <dt>Method</dt>
          <dd>Phrase rules (not a trained model)</dd>
          <dt>Engine</dt>
          <dd>
            {result.engine_name} {result.engine_version}
          </dd>
          <dt>Language identified</dt>
          <dd>{language.language}, by script and common words</dd>
          <dt>Text processed</dt>
          <dd>
            {result.sentence_count} sentences, {result.token_count} words
          </dd>
          <dt>Indicator types matched</dt>
          <dd>
            {selfHarm
              ? "No count is shown when self-harm wording matched. Self-harm wording is never counted."
              : `${result.score} of ${result.maximum_possible_score} (a count, not a risk score)`}
          </dd>
        </dl>
      </details>

      <details>
        <summary>Limitations</summary>
        <ul>
          {result.limitations.map((item) => (
            <li key={item}>{item}</li>
          ))}
          <li>{emotion.limitations}</li>
        </ul>
      </details>
    </div>
  );
}
