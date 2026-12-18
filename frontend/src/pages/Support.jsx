import { ExternalLink, Phone, Siren } from "lucide-react";

import { PageHeader } from "../components/ui.jsx";
import { usePreferences } from "../preferences.jsx";
import { CATEGORY_LABELS, SUPPORT_RESOURCES } from "../supportResources.js";

function Resource({ item }) {
  const { language, t } = usePreferences();
  return (
    <article className={`card resource ${item.emergency ? "emergency" : ""}`}>
      <span className="badge">
        {item.emergency && <Siren size={14} aria-hidden />}
        {CATEGORY_LABELS[item.category][language]}
      </span>
      <h3>{item.name[language]}</h3>
      <p>{item.description[language]}</p>
      <dl className="facts">
        {item.phone && (
          <>
            <dt>{t("hours")}</dt>
            <dd>{t(item.open24Hours ? "hours24" : "hoursUnknown")}</dd>
          </>
        )}
        <dt>{t("area")}</dt>
        <dd>{item.area[language]}</dd>
        <dt>{t("lastChecked")}</dt>
        <dd>
          {item.checked
            ? new Date(item.checked).toLocaleDateString(
                language === "hi" ? "hi-IN" : "en-IN",
                { dateStyle: "long", timeZone: "UTC" }
              )
            : t("pendingCheck")}
        </dd>
      </dl>
      {item.caveat && <p className="hint">{item.caveat[language]}</p>}
      <div className="actions">
        {item.phone && (
          <a
            className={`button ${item.emergency ? "danger" : "primary"}`}
            href={`tel:${item.phone}`}
          >
            <Phone size={16} aria-hidden /> {t("call")} {item.phone}
          </a>
        )}
        <a
          className="button"
          href={item.source}
          target="_blank"
          rel="noreferrer"
        >
          <ExternalLink size={16} aria-hidden /> {t("source")}
        </a>
      </div>
    </article>
  );
}

export default function Support() {
  const { t } = usePreferences();
  return (
    <>
      <PageHeader title={t("support")}>{t("supportIntro")}</PageHeader>
      <h2>{t("emergencyTitle")}</h2>
      {SUPPORT_RESOURCES.filter((item) => item.emergency).map((item) => (
        <Resource key={item.id} item={item} />
      ))}
      <h2>{t("infoTitle")}</h2>
      <div className="grid two">
        {SUPPORT_RESOURCES.filter((item) => !item.emergency).map((item) => (
          <Resource key={item.id} item={item} />
        ))}
      </div>
      <p className="hint">{t("checkedOn")}</p>
    </>
  );
}
