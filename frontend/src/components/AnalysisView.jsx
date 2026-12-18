import { TriangleAlert } from "lucide-react";

import { humanize } from "./ui.jsx";

const CUE_LABELS = {
  distress_related: "Distress-related words",
  supportive: "Supportive words",
};

/** Render one engine result. `actions(indicator)` adds reviewer controls. */
export default function AnalysisView({ result, actions }) {
  const { evidence, emotional_language: emotion, language } = result;
  const names = Object.keys(result.indicators);

  return (
    <div className="analysis">
      <p className="callout">
        <TriangleAlert size={18} aria-hidden />
        <span>
          <strong>Suggestion for a human reviewer.</strong> {result.summary}
        </span>
      </p>

      <h3>Indicators and evidence</h3>
      {names.length === 0 && <p className="hint">No listed phrases matched.</p>}
      {names.map((name) => (
        <div className="indicator" key={name}>
          <div className="indicator-head">
            <strong>{humanize(name)}</strong>
            {actions?.(name)}
          </div>
          <ul>
            {evidence
              .filter((item) => item.indicator === name)
              .map((item, index) => (
                <li key={index}>
                  <mark>{item.phrase}</mark> in “{item.sentence}”
                  {item.possibly_negated && (
                    <span className="badge further_review">
                      Possibly negated
                    </span>
                  )}
                </li>
              ))}
          </ul>
        </div>
      ))}

      <h3>Experimental emotion-related words</h3>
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

      <h3>Confidence and uncertainty</h3>
      <ul>
        {result.uncertainty.map((reason) => (
          <li key={reason}>{reason}</li>
        ))}
      </ul>

      <details>
        <summary>How this was produced</summary>
        <dl className="facts">
          <dt>Method</dt>
          <dd>Keyword rules (not a trained model)</dd>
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
            {result.score} of {result.maximum_possible_score} (a count, not a
            risk score)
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
