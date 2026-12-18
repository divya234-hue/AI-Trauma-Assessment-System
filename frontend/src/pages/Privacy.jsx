import { api, useApi } from "../api.js";
import { Card, PageHeader } from "../components/ui.jsx";
import { usePreferences } from "../preferences.jsx";

const SECTIONS = ["privacyDoNotEnter", "privacyStored", "privacyNotStored", "privacyDelete"];

export default function Privacy() {
  const { t } = usePreferences();
  const { data } = useApi(api.system);

  return (
    <div className="narrow stack">
      <PageHeader title={t("privacy")}>{t("privacyIntro")}</PageHeader>
      {SECTIONS.map((section) => (
        <Card key={section} title={t(section)}>
          <ul>
            {t(`${section}Items`).map((item) => (
              <li key={item}>{item}</li>
            ))}
            {section === "privacyDelete" && data && (
              <li>
                {data.retention_days
                  ? t("retentionOn").replace("{days}", data.retention_days)
                  : t("retentionOff")}
              </li>
            )}
          </ul>
        </Card>
      ))}
    </div>
  );
}
