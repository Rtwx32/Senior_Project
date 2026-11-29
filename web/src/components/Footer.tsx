import { useApp } from "../App";
import { useI18n } from "../lib/i18n";
import { Brand } from "./Nav";

export function SourceBadges() {
  const { data, live } = useApp();
  const { t } = useI18n();
  return (
    <div className="toolbar">
      {data && (
        <span className={"chip " + (data.source === "live" ? "badge-live" : "")}>
          <span className="pulse" style={{ color: data.source === "live" ? "var(--pos)" : "var(--muted)" }} />
          {data.source === "live" ? t("src_live") : t("src_snapshot")} · Supabase
        </span>
      )}
      {live && <span className="chip badge-live"><span className="pulse" />{t("api_live")}</span>}
    </div>
  );
}

export default function Footer() {
  const { t } = useI18n();
  return (
    <footer className="footer">
      <div className="wrap">
        <Brand />
        <span className="muted" style={{ fontSize: ".9rem" }}>{t("footer_note")}</span>
        <SourceBadges />
      </div>
    </footer>
  );
}
