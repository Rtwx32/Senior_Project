import { AnimatePresence, motion } from "framer-motion";
import { latLngToCell } from "h3-js";
import { useMemo, useState } from "react";
import { Loader, useApp } from "../App";
import MapView from "../components/MapView";
import { ScoreRing } from "../components/ui";
import { feat, useI18n } from "../lib/i18n";
import { explainPoint, type Explain } from "../lib/nlp";
import { districtInsights, topicLabel } from "../lib/recommend";
import { MapLegend } from "./Analyze";
import { SourceBadges } from "../components/Footer";

const ease = [0.22, 1, 0.36, 1] as const;

export default function Explore() {
  const { data, live } = useApp();
  const { t, lang, fmt, L } = useI18n();
  const [q, setQ] = useState("");
  const [sel, setSel] = useState<string | null>(null);
  const [pick, setPick] = useState<{ lat: number; lon: number } | null>(null);
  const [liveX, setLiveX] = useState<Explain | null>(null);
  const [layers, setLayers] = useState({ suit: true, cafes: true, districts: true });
  const cellIndex = useMemo(() => new Map(data?.cells.map((c) => [c.h3, c]) ?? []), [data]);

  const list = useMemo(() => {
    if (!data) return [];
    return [...data.districts.values()].filter((d) => d.scored).filter((d) => !q || d.name.includes(q) || (d.name_en ?? "").toLowerCase().includes(q.toLowerCase())).sort((a, b) => b.suitability! - a.suitability!);
  }, [data, q]);

  if (!data) return <div className="page"><Loader /></div>;
  const d = sel ? data.districts.get(sel) : null;
  const cell = pick ? cellIndex.get(latLngToCell(pick.lat, pick.lon, 9)) : undefined;
  const rs = d ? districtInsights(data, d.name) : null;

  const onPick = async (lat: number, lon: number) => {
    setPick({ lat, lon }); setLiveX(null);
    if (live) setLiveX(await explainPoint(lat, lon));
  };

  return (
    <div className="explore" data-lenis-prevent>
      <MapView data={data} layers={layers} ranked={sel ? [sel] : []} selected={sel} fitTo={sel ? [sel] : null}
        spots={pick ? [{ lat: pick.lat, lon: pick.lon, label: "•", title: "", href: `https://www.google.com/maps/search/?api=1&query=${pick.lat},${pick.lon}` }] : []}
        onPick={onPick} onDistrict={(n) => data.districts.get(n)?.scored && setSel(n)} />
      <div className="map-tools">
        {(["suit", "cafes", "districts"] as const).map((k) => (
          <button key={k} className={"map-toggle" + (layers[k] ? " on" : "")} onClick={() => setLayers((l) => ({ ...l, [k]: !l[k] }))}>{t(k === "suit" ? "layer_suit" : k === "cafes" ? "layer_cafes" : "layer_districts")}</button>
        ))}
      </div>
      <MapLegend />
      <motion.aside className="card explore-panel" initial={{ opacity: 0, x: lang === "ar" ? -30 : 30 }} animate={{ opacity: 1, x: 0 }} transition={{ duration: .6, ease }}>
        <div>
          <h1 className="h3">{t("ex_title")}</h1>
          <p className="muted" style={{ margin: "6px 0 0", fontSize: ".9rem" }}>{t("ex_sub")}</p>
        </div>
        <AnimatePresence mode="wait">
          {pick && (
            <motion.div key={`${pick.lat}${pick.lon}`} className="card" style={{ padding: 16, boxShadow: "none", background: "var(--paper)" }} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }} transition={{ duration: .35, ease }}>
              {cell ? (
                <div style={{ display: "grid", gap: 12 }}>
                  <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
                    <div style={{ flex: 1 }}>
                      <div className="mono muted">{t("cell")} · {cell.h3.slice(0, 9)}…</div>
                      <b style={{ fontFamily: "var(--f-display)", fontSize: "1.1rem" }}>{cell.district}</b>
                      <div className="muted num" style={{ fontSize: ".8rem" }}>{t("pop_cell")}: {fmt(cell.pop)} · {t("cafes_now")}: {cell.cafes}</div>
                    </div>
                    <ScoreRing value={liveX ? liveX.p_cal : cell.suitability} />
                  </div>
                  <div>
                    <span className={"chip " + (liveX ? "badge-live" : "")} style={{ marginBottom: 8 }}>{liveX ? <><span className="pulse" />{t("live_explain")}</> : t("saved_explain")}</span>
                    <div className="reasons" style={{ marginTop: 8 }}>
                      {(liveX ? liveX.contributions.filter((c) => !["elev_m", "water_ta"].includes(c.feature)).slice(0, 6).map((c) => ({ f: c.feature, v: c.shap })) : [...cell.pos, ...cell.neg]).map((r) => (
                        <div className="reason" key={r.f} style={{ gridTemplateColumns: "1fr 80px" }}>
                          <span style={{ fontSize: ".86rem" }}>{r.v > 0 ? "↑" : "↓"} {feat(r.f, lang)}</span>
                          <span className="bar"><i style={{ width: `${Math.min(100, Math.abs(r.v) * 120)}%`, background: r.v > 0 ? "var(--pos)" : "var(--neg)" }} /></span>
                        </div>
                      ))}
                    </div>
                  </div>
                  <a className="btn btn-ghost btn-sm" href={`https://www.google.com/maps/search/?api=1&query=${cell.lat},${cell.lon}`} target="_blank" rel="noopener">{t("open_maps")} ↗</a>
                </div>
              ) : <span className="muted">{t("outside")}</span>}
            </motion.div>
          )}
        </AnimatePresence>
        {d && (
          <motion.div key={d.name} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: .4, ease }} style={{ display: "grid", gap: 12 }}>
            <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
              <div style={{ flex: 1 }}>
                <b style={{ fontFamily: "var(--f-display)", fontSize: "1.4rem" }}>{lang === "en" && d.name_en ? d.name_en : d.name}</b>
                <div className="muted num" style={{ fontSize: ".82rem" }}>{d.cafes} {L("كافيه", "cafés")} · {d.rating_mean ? `★ ${d.rating_mean.toFixed(2)}` : ""} · {fmt(d.rent_sar_m2_year ?? 0)} {t("sar")}/{t("m2")}</div>
              </div>
              <ScoreRing value={d.suitability_pct ?? 0} />
            </div>
            <div className="reasons">{d.pos.map((r) => <div key={r.f} style={{ fontSize: ".88rem" }}>↑ {feat(r.f, lang)}</div>)}</div>
            {rs && (rs.likes.length > 0 || rs.complaints.length > 0) && (
              <div className="verdict">
                <div className="good"><small>{t("topics_praise")}</small><b style={{ fontSize: ".9rem" }}>{rs.likes.map((c) => topicLabel(data, c.topic, lang, "praise")).join("، ") || "—"}</b></div>
                <div className="bad"><small>{t("topics_complain")}</small><b style={{ fontSize: ".9rem" }}>{rs.complaints.map((c) => topicLabel(data, c.topic, lang, "complain")).join("، ") || "—"}</b></div>
              </div>
            )}
            <a className="btn btn-sm" href={`/analyze`}>{t("cta_start")}</a>
          </motion.div>
        )}
        <input className="search" placeholder={t("ex_search")} value={q} onChange={(e) => setQ(e.target.value)} />
        <div className="dlist">
          {list.map((x, i) => (
            <button key={x.name} onClick={() => setSel(x.name)} style={{ background: sel === x.name ? "var(--paper-2)" : undefined }}>
              <span><span className="num muted" style={{ display: "inline-block", width: 28 }}>{i + 1}</span>{lang === "en" && x.name_en ? x.name_en : x.name}</span>
              <b className="num">{Math.round((x.suitability_pct ?? 0) * 100)}</b>
            </button>
          ))}
        </div>
        <SourceBadges />
      </motion.aside>
    </div>
  );
}
