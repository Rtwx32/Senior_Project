import { AnimatePresence, motion } from "framer-motion";
import { useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { createPortal } from "react-dom";
import { useSearchParams } from "react-router-dom";
import { Loader, useApp } from "../App";
import CoffeeCup from "../components/CoffeeCup";
import MapView, { type MapHandle } from "../components/MapView";
import { ScoreRing, Stars } from "../components/ui";
import { cafeLink, mapsLink, type Data, type District } from "../lib/data";
import { aspect, feat, SENT, useI18n, type Key } from "../lib/i18n";
import { recommend, reviewSummary, topicLabel, topicName, topicSummary, type CafeType, type Inputs, type Rec, type Region } from "../lib/recommend";

const ease = [0.22, 1, 0.36, 1] as const;
const BUDGET = { min: 20000, max: 1500000 };
const AREA = { min: 30, max: 400 };
const logPos = (v: number) => Math.log(v / BUDGET.min) / Math.log(BUDGET.max / BUDGET.min);
const logVal = (p: number) => Math.round((BUDGET.min * Math.pow(BUDGET.max / BUDGET.min, p)) / 5000) * 5000;

const TYPE_IC: Record<CafeType, ReactNode> = {
  any: <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7"><circle cx="12" cy="12" r="8" /><path d="M12 8v8M8 12h8" /></svg>,
  seating: <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="var(--t-seating)" strokeWidth="1.8"><path d="M5 11V7a3 3 0 0 1 3-3h8a3 3 0 0 1 3 3v4" /><path d="M3 11h18v4H3zM6 15v4M18 15v4" /></svg>,
  study: <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="var(--t-study)" strokeWidth="1.8"><rect x="4" y="5" width="16" height="11" rx="2" /><path d="M2 19h20" /></svg>,
  drive: <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="var(--t-drive)" strokeWidth="1.8"><path d="M5 16V11l2-5h10l2 5v5" /><path d="M3 16h18v2H3zM7 11h10" /><circle cx="7.5" cy="18.5" r="1.5" /><circle cx="16.5" cy="18.5" r="1.5" /></svg>,
};

function Arrow({ back = false }: { back?: boolean }) {
  return <svg className={"arrow" + (back ? "" : " flip-x")} width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d={back ? "M5 12h14M13 6l6 6-6 6" : "M19 12H5M11 6l-6 6 6 6"} /></svg>;
}

/* ------------------------------------------------------------------ wizard */
function Wizard({ init, onDone }: { init: Inputs; onDone: (i: Inputs) => void }) {
  const { t, fmt } = useI18n();
  const [step, setStep] = useState(0);
  const [inp, setInp] = useState<Inputs>(init);
  const [dir, setDir] = useState(1);
  const go = (s: number) => { setDir(s > step ? 1 : -1); setStep(s); };
  const set = <K extends keyof Inputs>(k: K, v: Inputs[K]) => setInp((x) => ({ ...x, [k]: v }));

  useEffect(() => {
    const on = (e: KeyboardEvent) => { if (e.key === "Enter") { if (step < 3) go(step + 1); else onDone(inp); } };
    window.addEventListener("keydown", on); return () => window.removeEventListener("keydown", on);
  });

  const titles: [Key, Key][] = [["q_budget", "q_budget_hint"], ["q_area", "q_area_hint"], ["q_type", "q_type_hint"], ["q_region", "q_region_hint"]];
  const body = [
    <div key="b">
      <div className="big-value"><span className="num">{fmt(inp.budget)}</span><small>{t("sar_year")}</small></div>
      <input className="range" type="range" min={0} max={1} step={0.001} value={logPos(inp.budget)} aria-label={t("q_budget")}
        style={{ ["--fill" as string]: `${logPos(inp.budget) * 100}%` }} onChange={(e) => set("budget", logVal(+e.target.value))} />
      <div className="range-scale num"><span>{fmt(BUDGET.min)}</span><span>{fmt(BUDGET.max)}</span></div>
      <div className="presets">{[60000, 100000, 150000, 250000, 500000].map((v) => <button key={v} className={"preset num" + (inp.budget === v ? " on" : "")} onClick={() => set("budget", v)}>{fmt(v / 1000)}K</button>)}</div>
    </div>,
    <div key="a">
      <div className="big-value"><span className="num">{fmt(inp.area)}</span><small>{t("m2")}</small></div>
      <input className="range" type="range" min={AREA.min} max={AREA.max} step={5} value={inp.area} aria-label={t("q_area")}
        style={{ ["--fill" as string]: `${((inp.area - AREA.min) / (AREA.max - AREA.min)) * 100}%` }} onChange={(e) => set("area", +e.target.value)} />
      <div className="range-scale num"><span>{AREA.min}</span><span>{AREA.max}</span></div>
      <div className="presets">{[50, 80, 120, 200, 300].map((v) => <button key={v} className={"preset num" + (inp.area === v ? " on" : "")} onClick={() => set("area", v)}>{v} {t("m2")}</button>)}</div>
    </div>,
    <div key="t" className="options">
      {(["seating", "study", "drive", "any"] as CafeType[]).map((k) => (
        <button key={k} className={"option" + (inp.type === k ? " on" : "")} onClick={() => set("type", k)}>
          <span className="ic">{TYPE_IC[k]}</span><b>{t(`t_${k}` as Key)}</b><span>{t(`t_${k}_d` as Key)}</span>
        </button>
      ))}
    </div>,
    <div key="r" className="options">
      {(["any", "north", "central", "south"] as Region[]).map((k) => (
        <button key={k} className={"option" + (inp.region === k ? " on" : "")} onClick={() => set("region", k)}>
          <span className="ic"><RegionIcon r={k} /></span><b>{t(`r_${k}` as Key)}</b><span>{t(`r_${k}_d` as Key)}</span>
        </button>
      ))}
    </div>,
  ];

  return (
    <div className="wizard">
      <div className="progress" aria-hidden>{[0, 1, 2, 3].map((i) => <span key={i} style={{ ["--p" as string]: i <= step ? 1 : 0 }} />)}</div>
      <AnimatePresence mode="wait" custom={dir}>
        <motion.div key={step} custom={dir} initial={{ opacity: 0, x: dir * -40 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: dir * 40 }} transition={{ duration: .45, ease }}>
          <span className="q-label num">{t("step")} {step + 1} {t("of")} 4</span>
          <h1 className="q-title">{t(titles[step][0])}</h1>
          <p className="q-hint">{t(titles[step][1])}</p>
          {body[step]}
        </motion.div>
      </AnimatePresence>
      <div className="wizard-nav">
        {step > 0 ? <button className="btn btn-ghost" onClick={() => go(step - 1)}><Arrow back /> {t("back")}</button> : <span />}
        {step < 3
          ? <button className="btn" onClick={() => go(step + 1)}>{t("next")} <Arrow /></button>
          : <button className="btn btn-accent" onClick={() => onDone(inp)}>{t("show_results")} <Arrow /></button>}
      </div>
    </div>
  );
}

function RegionIcon({ r }: { r: Region }) {
  const y = r === "north" ? 3 : r === "central" ? 9 : r === "south" ? 15 : -1;
  return (
    <svg width="22" height="26" viewBox="0 0 22 26" fill="none">
      <path d="M8 1c3 3 9 6 10 12s-2 10-6 12c-3-3-7-6-9-12S6 4 8 1Z" stroke="var(--ink)" strokeWidth="1.4" />
      {y >= 0 ? <rect x="2" y={y} width="18" height="7" fill="var(--accent)" opacity=".45" /> : <path d="M8 1c3 3 9 6 10 12s-2 10-6 12c-3-3-7-6-9-12S6 4 8 1Z" fill="var(--accent)" opacity=".35" />}
    </svg>
  );
}

function Brewing() {
  const { t } = useI18n();
  return (
    <div className="brewing">
      <div>
        <div className="cup"><CoffeeCup brewing fill={0.75} /></div>
        <motion.h2 className="h3" style={{ marginTop: 18 }} initial={{ opacity: 0 }} animate={{ opacity: 1 }}>{t("brewing")}</motion.h2>
        <p className="muted" style={{ maxWidth: 380, margin: "8px auto 0" }}>{t("brewing_sub")}</p>
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------ results */
const dname = (d: District, lang: string) => (lang === "en" && d.name_en ? d.name_en : d.name);

function Reasons({ items, color, max }: { items: { f: string; v: number }[]; color: string; max: number }) {
  const { lang } = useI18n();
  return (
    <div className="reasons">
      {items.map((r) => (
        <div className="reason" key={r.f}>
          <span>{feat(r.f, lang)}</span>
          <span className="bar"><motion.i style={{ background: color }} initial={{ width: 0 }} animate={{ width: `${Math.min(100, (Math.abs(r.v) / max) * 100)}%` }} transition={{ duration: .9, ease }} /></span>
        </div>
      ))}
    </div>
  );
}

/** Detailed topics (noise, parking, cleanliness, waiting ...): what customers praise and complain about beyond the 5 aspects. */
export function TopicsBlock({ data, district, type }: { data: Data; district: string; type: CafeType }) {
  const { t, lang, L } = useI18n();
  const ts = useMemo(() => topicSummary(data, district, type), [data, district, type]);
  if (!ts.stats.length) return null;
  const name = (k: string) => topicName(data, k, lang);
  return (
    <div style={{ marginTop: 16, display: "grid", gap: 10 }}>
      <div className="toolbar" style={{ justifyContent: "space-between" }}>
        <b style={{ fontSize: ".9rem" }}>{t("topics_title")} {ts.synthetic && <span className="chip badge-demo">{t("demo_badge")}</span>}</b>
        <span className="muted" style={{ fontSize: ".72rem" }}>{t("topics_hint")}</span>
      </div>
      {(ts.complaints.length > 0 || ts.praises.length > 0) && (
        <div className="verdict">
          <div className="bad"><small>{t("topics_complain")}</small><b style={{ fontSize: ".95rem" }}>{ts.complaints.length ? ts.complaints.map((c) => topicLabel(data, c.topic, lang, "complain")).join("، ") : "—"}</b></div>
          <div className="good"><small>{t("topics_praise")}</small><b style={{ fontSize: ".95rem" }}>{ts.praises.length ? ts.praises.map((c) => topicLabel(data, c.topic, lang, "praise")).join("، ") : "—"}</b></div>
        </div>
      )}
      <div className="topic-grid">
        {ts.stats.map((x) => (
          <div key={x.topic} className={"topic-chip" + (x.relevant ? " rel" : "")} title={`${x.n} · +${x.pos} / −${x.neg}`}>
            <span>{name(x.topic)}{x.relevant && <em> · {L("مهم لنوعك", "matters for your type")}</em>}</span>
            <span className="aspect-bar" style={{ height: 6 }}>
              <i style={{ width: `${x.posShare * 100}%`, background: "var(--pos)" }} />
              <i style={{ width: `${(1 - x.posShare - x.negShare) * 100}%`, background: "var(--neu)" }} />
              <i style={{ width: `${x.negShare * 100}%`, background: "var(--neg)" }} />
            </span>
            <span className="num muted" style={{ fontSize: ".72rem" }}>{x.n}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

function ReviewsBlock({ data, d, type }: { data: Data; d: District; type: CafeType }) {
  const { t, lang, fmt } = useI18n();
  const s = useMemo(() => reviewSummary(data, d.name), [data, d.name]);
  if (!s.total) return null;
  return (
    <div>
      <h4>{t("reviews_say")} {s.synthetic ? <span className="chip badge-demo">{t("demo_badge")}</span> : <span className="chip num">{fmt(s.realN)} {t("real_reviews")}</span>}</h4>
      {(s.praise || s.complaint) && (
        <div className="verdict" style={{ marginBottom: 12 }}>
          {s.praise && <div className="good"><small>{t("praise")}</small><b>{aspect(s.praise.aspect, lang)}</b><small className="num">{Math.round(s.praise.posShare * 100)}% {lang === "ar" ? "من مراجعاتها إيجابية" : "of its reviews positive"}</small></div>}
          {s.complaint && <div className="bad"><small>{t("complain")}</small><b>{aspect(s.complaint.aspect, lang)}</b><small className="num">{Math.round(s.complaint.negShare * 100)}% {lang === "ar" ? "من مراجعاتها سلبية" : "of its reviews negative"}</small></div>}
        </div>
      )}
      <div style={{ display: "grid", gap: 7 }}>
        {s.stats.map((a) => (
          <div className="aspect-row" key={a.aspect} title={`${a.n} · +${a.pos} / −${a.neg}`}>
            <span>{aspect(a.aspect, lang)}</span>
            <div className="aspect-bar">
              <i style={{ width: `${a.posShare * 100}%`, background: "var(--pos)" }} />
              <i style={{ width: `${(a.neu / a.n) * 100}%`, background: "var(--neu)" }} />
              <i style={{ width: `${a.negShare * 100}%`, background: "var(--neg)" }} />
            </div>
            <span className="num muted" style={{ fontSize: ".78rem" }}>{a.n}</span>
          </div>
        ))}
      </div>
      <TopicsBlock data={data} district={d.name} type={type} />
      {s.synthetic && <p className="muted" style={{ fontSize: ".8rem", margin: "10px 0 0" }}>{t("demo_note")}</p>}
      {s.quotes.length > 0 && (
        <div style={{ display: "grid", gap: 8, marginTop: 12 }}>
          {s.quotes.slice(0, 4).map((q, i) => (
            <blockquote key={i} className={"quote " + (q.sentiment === "ايجابي" ? "pos" : q.sentiment === "سلبي" ? "neg" : "")}>
              «{q.text}»<footer>{q.cafe} · <Stars v={q.stars} /> · {aspect(q.aspect, lang)} · {SENT[q.sentiment]?.[lang === "ar" ? 0 : 1]}</footer>
            </blockquote>
          ))}
        </div>
      )}
    </div>
  );
}

function Detail({ data, rec, inp }: { data: Data; rec: Rec; inp: Inputs }) {
  const { t, lang, fmt, L } = useI18n();
  const d = rec.d;
  const maxR = Math.max(...[...d.pos, ...d.neg].map((r) => Math.abs(r.v)), 0.01);
  const sat = d.saturation === "منخفض" ? t("sat_low") : d.saturation === "مرتفع" ? t("sat_high") : t("sat_bal");
  const tc = rec.typeCounts;
  const typeRows: [CafeType | "quick", Key | null, string, number, number | undefined][] = [
    ["seating", "t_seating", "var(--t-seating)", tc.seating, d.pct_seating], ["study", "t_study", "var(--t-study)", tc.study, d.pct_study],
    ["drive", "t_drive", "var(--t-drive)", tc.drive, d.pct_drive],
  ];
  return (
    <motion.div className="detail" initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: "auto" }} exit={{ opacity: 0, height: 0 }} transition={{ duration: .5, ease }} onClick={(e) => e.stopPropagation()}>
      <div>
        <h4>{t("why")}</h4>
        <Reasons items={d.pos} color="var(--pos)" max={maxR} />
        {d.neg.length > 0 && <><h4 style={{ marginTop: 14 }}>{t("against")}</h4><Reasons items={d.neg.slice(0, 2)} color="var(--neg)" max={maxR} /></>}
        <p className="muted mono" style={{ fontSize: ".7rem", margin: "8px 0 0" }}>SHAP · XGBoost · {L("متوسط أفضل ٢٠٪ من خلايا الحي", "mean over the district's best 20 % cells")}</p>
      </div>
      <div>
        <h4>{t("best_spots")}</h4>
        <div className="spots">
          {rec.spots.map((s, i) => (
            <a key={s.h3} className="spot" href={mapsLink(s.lat, s.lon)} target="_blank" rel="noopener">
              <span className="pin">{i + 1}</span>
              <div style={{ flex: 1, minWidth: 0 }}>
                <b className="num" style={{ fontSize: ".92rem" }}>{L("ضمن أفضل", "Top")} {fmt(Math.max(0.1, (1 - s.score) * 100), 1)}% {L("في جدة", "in Jeddah")}</b>
                <div className="muted" style={{ fontSize: ".78rem" }}>{s.competitors} {t("competitors")} · {feat(s.pos[0]?.f ?? "", lang)}</div>
              </div>
              <span className="mono" style={{ color: "var(--accent-ink)", fontSize: ".75rem" }}>{t("open_maps")} ↗</span>
            </a>
          ))}
        </div>
      </div>
      {rec.spots[0]?.nearby.length > 0 && (
        <div>
          <h4>{t("nearby")} <span className="muted" style={{ fontWeight: 400, fontSize: ".8rem" }}>· {t("within")}</span></h4>
          {rec.spots[0].nearby.map((c) => (
            <div className="cafe-row" key={c.id}>
              <a href={cafeLink(c)} target="_blank" rel="noopener" style={{ flex: 1, textDecoration: "none", fontWeight: 500 }}>{c.name}</a>
              <span className="stars">★</span><b className="num">{c.rating!.toFixed(1)}</b><span className="muted num" style={{ fontSize: ".78rem" }}>({fmt(c.reviews ?? 0)})</span>
            </div>
          ))}
        </div>
      )}
      <div>
        <h4>{t("type_fit")}</h4>
        <div className="type-bars">
          {typeRows.map(([k, label, col, n, pct]) => (
            <div className="type-row" key={k}>
              <span style={{ fontWeight: inp.type === k ? 700 : 400 }}>{label ? t(label) : k}</span>
              <span className="bar" style={{ height: 8, borderRadius: 4, background: "var(--line)", overflow: "hidden" }}><motion.i style={{ display: "block", height: "100%", background: col, borderRadius: 4 }} initial={{ width: 0 }} animate={{ width: `${(pct ?? 0) * 100}%` }} transition={{ duration: .9, ease }} /></span>
              <span className="num muted" style={{ fontSize: ".78rem" }} title={t("types_here")}>{n}☕</span>
            </div>
          ))}
        </div>
        <p className="muted" style={{ fontSize: ".76rem", margin: "8px 0 0" }}>{L("الشريط = ترتيب الحي عند نموذج النوع · ☕ = عدد الكافيهات من النوع الآن", "bar = district rank under the type model · ☕ = cafés of that type now")}</p>
      </div>
      <ReviewsBlock data={data} d={d} type={inp.type} />
      <div className="toolbar" style={{ fontSize: ".8rem" }}>
        <span className="chip" title={t("sat_note")}>{t("saturation")}: {sat} ⓘ</span>
        <span className="chip">{t("rent_src")}: {d.rent_source?.startsWith("REGA") ? "REGA" : L(d.rent_source ?? "", "estimate")}</span>
        <span className="chip num">{fmt(d.rent_sar_m2_year ?? 0)} {t("sar")}/{t("m2")}</span>
      </div>
    </motion.div>
  );
}

function ResultCard({ data, rec, i, sel, onSel, inp, checked, onCheck }: { data: Data; rec: Rec; i: number; sel: boolean; onSel: () => void; inp: Inputs; checked: boolean; onCheck: () => void }) {
  const { t, lang, fmt } = useI18n();
  const d = rec.d;
  return (
    <motion.article layout className={"card res-card" + (sel ? " sel" : "")} onClick={onSel} initial={{ opacity: 0, y: 24 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: .6, ease, delay: i * .08 }}>
      <div className="res-top">
        <span className="rank">{i + 1}</span>
        <div style={{ minWidth: 0 }}>
          <div className="res-name">{dname(d, lang)}</div>
          <div className="muted" style={{ fontSize: ".8rem" }}>{lang === "ar" ? d.name_en : d.name}</div>
        </div>
        <ScoreRing value={rec.score} />
        <span className={"check no-print" + (checked ? " on" : "")} role="checkbox" aria-checked={checked} aria-label={t("compare")} onClick={(e) => { e.stopPropagation(); onCheck(); }}>{checked ? "✓" : ""}</span>
      </div>
      <div className="kv">
        <div><small>{t("rent_year")}</small><b className="num">{fmt(Math.round(rec.annualRent / 1000))}K</b></div>
        <div><small>{t("cafes_now")}</small><b className="num">{d.cafes ?? 0}</b></div>
        <div><small>{t("rating")}</small><b className="num">{d.rating_mean ? `★ ${d.rating_mean.toFixed(2)}` : "—"}</b></div>
      </div>
      <AnimatePresence initial={false}>{sel && <Detail data={data} rec={rec} inp={inp} />}</AnimatePresence>
    </motion.article>
  );
}

function CompareModal({ recs, inp, onClose }: { recs: Rec[]; inp: Inputs; onClose: () => void }) {
  const { t, lang, fmt, L } = useI18n();
  const data = useApp().data!;
  const best = (vals: number[], hi = true) => vals.indexOf(hi ? Math.max(...vals) : Math.min(...vals));
  const rows: { label: string; vals: (string | number)[]; b?: number }[] = [
    { label: t("suitability"), vals: recs.map((r) => `${Math.round(r.score * 100)}`), b: best(recs.map((r) => r.score)) },
    { label: t("rent_year"), vals: recs.map((r) => `${fmt(r.annualRent)} ${t("sar")}`), b: best(recs.map((r) => r.annualRent), false) },
    { label: t("cafes_now"), vals: recs.map((r) => r.d.cafes ?? 0) },
    { label: t("rating"), vals: recs.map((r) => r.d.rating_mean?.toFixed(2) ?? "—"), b: best(recs.map((r) => r.d.rating_mean ?? 0)) },
    { label: t("why"), vals: recs.map((r) => r.d.pos.map((x) => feat(x.f, lang)).join("، ")) },
    { label: t("praise"), vals: recs.map((r) => { const s = reviewSummary(data, r.d.name); return s.praise ? aspect(s.praise.aspect, lang) + (s.synthetic ? ` (${t("demo_badge")})` : "") : "—"; }) },
    { label: t("complain"), vals: recs.map((r) => { const s = reviewSummary(data, r.d.name); return s.complaint ? aspect(s.complaint.aspect, lang) : "—"; }) },
    { label: t("topics_complain"), vals: recs.map((r) => { const s = topicSummary(data, r.d.name, inp.type); return (s.complaints.map((c) => topicLabel(data, c.topic, lang, "complain")).join("، ") || "—") + (s.synthetic ? ` (${t("demo_badge")})` : ""); }) },
    { label: t("topics_praise"), vals: recs.map((r) => { const s = topicSummary(data, r.d.name, inp.type); return (s.praises.map((c) => topicLabel(data, c.topic, lang, "praise")).join("، ") || "—") + (s.synthetic ? ` (${t("demo_badge")})` : ""); }) },
    { label: t("t_seating"), vals: recs.map((r) => `${Math.round((r.d.pct_seating ?? 0) * 100)} · ${r.typeCounts.seating}☕`) },
    { label: t("t_study"), vals: recs.map((r) => `${Math.round((r.d.pct_study ?? 0) * 100)} · ${r.typeCounts.study}☕`) },
    { label: t("t_drive"), vals: recs.map((r) => `${Math.round((r.d.pct_drive ?? 0) * 100)} · ${r.typeCounts.drive}☕`) },
    { label: t("best_spots"), vals: recs.map((r) => `${r.spots[0]?.competitors ?? 0} ${t("competitors")}`) },
  ];
  return (
    <motion.div className="modal-bg" data-lenis-prevent initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} onClick={onClose}>
      <motion.div className="card modal" initial={{ y: 30, scale: .98 }} animate={{ y: 0, scale: 1 }} exit={{ y: 20, opacity: 0 }} transition={{ duration: .45, ease }} onClick={(e) => e.stopPropagation()}>
        <div className="toolbar" style={{ justifyContent: "space-between", marginBottom: 16 }}>
          <h2 className="h3">{t("compare")}</h2>
          <button className="btn btn-ghost btn-sm" onClick={onClose}>{t("close")}</button>
        </div>
        <div style={{ overflowX: "auto" }}>
          <table className="ctable">
            <thead><tr><th />{recs.map((r) => <th key={r.d.name}>{dname(r.d, lang)}</th>)}</tr></thead>
            <tbody>{rows.map((row) => (
              <tr key={row.label}><td>{row.label}</td>{row.vals.map((v, i) => <td key={i} className={row.b === i ? "best" : "num"}>{v}{row.b === i ? ` · ${t("best_in_row")}` : ""}</td>)}</tr>
            ))}</tbody>
          </table>
        </div>
        <p className="muted" style={{ fontSize: ".78rem", marginTop: 12 }}>{L("☕ = عدد الكافيهات من النوع · الرقم الأول = ترتيب الحي عند نموذج النوع (من 100)", "☕ = cafés of that type · first number = district rank under the type model (of 100)")}</p>
      </motion.div>
    </motion.div>
  );
}

function Report({ recs, inp, mapImg }: { recs: Rec[]; inp: Inputs; mapImg: string | null }) {
  const { t, lang, fmt } = useI18n();
  const data = useApp().data!;
  return (
    <div className="print-only report">
      <h1>CAFÉ.md — {t("report_title")}</h1>
      <p>{t("report_generated")}: {new Date().toLocaleDateString(lang === "ar" ? "ar-SA-u-nu-latn" : "en-GB")} · {data.source === "live" ? t("src_live") : t("src_snapshot")}</p>
      <h2>{t("report_inputs")}</h2>
      <table><tbody>
        <tr><td>{t("budget")}</td><td>{fmt(inp.budget)} {t("sar_year")}</td><td>{t("area")}</td><td>{inp.area} {t("m2")}</td></tr>
        <tr><td>{t("type")}</td><td>{t(`t_${inp.type}` as Key)}</td><td>{t("region")}</td><td>{t(`r_${inp.region}` as Key)}</td></tr>
      </tbody></table>
      {mapImg && <><h2>{t("ex_title")}</h2><img src={mapImg} alt="" /></>}
      <h2>{t("res_title")}</h2>
      {recs.map((r, i) => {
        const s = reviewSummary(data, r.d.name);
        return (
          <div className="rp-card" key={r.d.name}>
            <b>{i + 1}. {dname(r.d, lang)}</b> — {t("suitability")} {Math.round(r.score * 100)} · {t("rent_year")} {fmt(r.annualRent)} {t("sar")} · {t("cafes_now")} {r.d.cafes} · {t("rating")} {r.d.rating_mean?.toFixed(2) ?? "—"}
            <div>{t("why")}: {r.d.pos.map((x) => feat(x.f, lang)).join("، ")}</div>
            {s.praise && <div>{t("praise")}: {aspect(s.praise.aspect, lang)} · {t("complain")}: {s.complaint ? aspect(s.complaint.aspect, lang) : "—"}{s.synthetic ? ` (${t("demo_badge")})` : ""}</div>}
            {(() => { const ts = topicSummary(data, r.d.name, inp.type); return ts.stats.length ? <div>{t("topics_complain")}: {ts.complaints.map((c) => topicLabel(data, c.topic, lang, "complain")).join("، ") || "—"} · {t("topics_praise")}: {ts.praises.map((c) => topicLabel(data, c.topic, lang, "praise")).join("، ") || "—"}{ts.synthetic ? ` (${t("demo_badge")})` : ""}</div> : null; })()}
            <div>{t("best_spots")}: {r.spots.map((p, k) => `${k + 1}) ${p.lat.toFixed(5)}, ${p.lon.toFixed(5)} (${Math.round(p.score * 100)}%)`).join("  ")}</div>
          </div>
        );
      })}
      <p style={{ fontSize: "9pt", color: "#666" }}>{t("sat_note")} · {t("footer_note")}</p>
    </div>
  );
}

function Results({ data, inp, onEdit }: { data: Data; inp: Inputs; onEdit: () => void }) {
  const { t, fmt, lang } = useI18n();
  const { recs, minBudget } = useMemo(() => recommend(data, inp), [data, inp]);
  const [sel, setSel] = useState<string | null>(recs[0]?.d.name ?? null);
  const [cmp, setCmp] = useState<string[]>([]);
  const [showCmp, setShowCmp] = useState(false);
  const [mapImg, setMapImg] = useState<string | null>(null);
  const [layers, setLayers] = useState({ suit: true, cafes: true, districts: true });
  const mapRef = useRef<MapHandle>(null);
  const ranked = useMemo(() => recs.map((r) => r.d.name), [recs]);
  const cur = recs.find((r) => r.d.name === sel);
  const spots = useMemo(() => (cur ? cur.spots.map((s, i) => ({ lat: s.lat, lon: s.lon, label: String(i + 1), title: `${t("spot")} ${i + 1}`, href: mapsLink(s.lat, s.lon) })) : []), [cur, t]);
  const fitTo = useMemo(() => (sel ? [sel] : ranked), [sel, ranked]);

  const printPdf = () => {
    setMapImg(mapRef.current?.image() ?? null);
    setTimeout(() => window.print(), 350);
  };

  if (!recs.length) {
    return (
      <div className="wizard" style={{ textAlign: "center" }}>
        <div style={{ width: 140, margin: "0 auto 20px" }}><CoffeeCup fill={0.12} steam={false} /></div>
        <h1 className="q-title">{t("res_none")}</h1>
        {minBudget && <p className="lede" style={{ margin: "0 auto 28px" }}>{t("res_none_hint")} <b className="num">{fmt(minBudget)} {t("sar_year")}</b></p>}
        <button className="btn" onClick={onEdit}>{t("edit")}</button>
      </div>
    );
  }
  const typeFilter = inp.type === "any" ? null : inp.type;
  return (
    <>
      <div className="results">
        <div>
          <div className="res-head">
            <div className="eyebrow">{t("res_title")}</div>
            <h1 className="h2" style={{ fontSize: "clamp(1.8rem,3.4vw,2.6rem)" }}>{dname(recs[0].d, lang)} <span className="muted serif" style={{ fontWeight: 400 }}>{lang === "ar" ? "في الصدارة" : "leads"}</span></h1>
            <div className="summary-row">
              <span className="chip num">{fmt(inp.budget)} {t("sar_year")}</span>
              <span className="chip num">{inp.area} {t("m2")}</span>
              <span className="chip">{t(`t_${inp.type}` as Key)}</span>
              <span className="chip">{t(`r_${inp.region}` as Key)}</span>
            </div>
            <div className="toolbar no-print">
              <button className="btn btn-ghost btn-sm" onClick={onEdit}>{t("edit")}</button>
              <button className="btn btn-ghost btn-sm" onClick={printPdf}>
                <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M12 3v12M6 11l6 6 6-6M4 21h16" /></svg>{t("pdf")}
              </button>
            </div>
          </div>
          <div style={{ display: "grid", gap: 12 }}>
            {recs.map((r, i) => (
              <ResultCard key={r.d.name} data={data} rec={r} i={i} inp={inp} sel={sel === r.d.name} onSel={() => setSel(sel === r.d.name ? null : r.d.name)}
                checked={cmp.includes(r.d.name)} onCheck={() => setCmp((c) => (c.includes(r.d.name) ? c.filter((x) => x !== r.d.name) : c.length >= 3 ? [...c.slice(1), r.d.name] : [...c, r.d.name]))} />
            ))}
          </div>
        </div>
        <div className="results-map" data-lenis-prevent>
          <MapView ref={mapRef} data={data} layers={layers} ranked={ranked} selected={sel} spots={spots} fitTo={fitTo} typeFilter={typeFilter} onDistrict={(n) => ranked.includes(n) && setSel(n)} />
          <div className="map-tools">
            {(["suit", "cafes", "districts"] as const).map((k) => (
              <button key={k} className={"map-toggle" + (layers[k] ? " on" : "")} onClick={() => setLayers((l) => ({ ...l, [k]: !l[k] }))}>{t(k === "suit" ? "layer_suit" : k === "cafes" ? "layer_cafes" : "layer_districts")}</button>
            ))}
          </div>
          <MapLegend typeFilter={typeFilter} />
        </div>
      </div>
      {createPortal(<AnimatePresence>{cmp.length >= 2 && !showCmp && (
          <motion.div className="compare-bar no-print" initial={{ y: 80 }} animate={{ y: 0 }} exit={{ y: 80 }} transition={{ duration: .4, ease }}>
            <div className="inner"><span className="num">{cmp.length} {t("compare_n")}</span><button className="btn btn-sm" onClick={() => setShowCmp(true)}>{t("compare")}</button></div>
          </motion.div>
        )}
        {showCmp && <CompareModal recs={recs.filter((r) => cmp.includes(r.d.name))} inp={inp} onClose={() => setShowCmp(false)} />}</AnimatePresence>, document.body)}
      <Report recs={recs} inp={inp} mapImg={mapImg} />
    </>
  );
}

export function MapLegend({ typeFilter }: { typeFilter?: string | null }) {
  const { t, lang } = useI18n();
  const types: [string, string][] = [["seating", "--t-seating"], ["study", "--t-study"], ["drive", "--t-drive"], ["quick", "--t-quick"]];
  return (
    <div className="map-legend">
      <b style={{ fontSize: ".8rem" }}>{t("layer_suit")}</b>
      <div className="seq-ramp" />
      <div style={{ display: "flex", justifyContent: "space-between" }} className="muted"><span>{t("low")}</span><span>{t("high")}</span></div>
      <div style={{ display: "flex", flexWrap: "wrap", gap: "4px 10px" }}>
        {types.filter(([k]) => !typeFilter || k === typeFilter).map(([k, v]) => (
          <span key={k} style={{ display: "inline-flex", alignItems: "center", gap: 5 }}><i style={{ width: 8, height: 8, borderRadius: 4, background: `var(${v})`, display: "inline-block" }} />{k === "quick" ? (lang === "ar" ? "سريع" : "Quick") : t(`t_${k}` as Key)}</span>
        ))}
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------ page */
export default function Analyze() {
  const { data } = useApp();
  const [params, setParams] = useSearchParams();
  const fromUrl = (): Inputs | null => {
    const b = +(params.get("b") ?? 0), a = +(params.get("a") ?? 0);
    if (!b || !a) return null;
    return { budget: b, area: a, type: (params.get("t") as CafeType) || "any", region: (params.get("r") as Region) || "any" };
  };
  const [inp, setInp] = useState<Inputs | null>(fromUrl);
  const [phase, setPhase] = useState<"wizard" | "brew" | "results">(inp ? "results" : "wizard");

  const done = (i: Inputs) => {
    setInp(i); setPhase("brew");
    setParams({ b: String(i.budget), a: String(i.area), t: i.type, r: i.region }, { replace: true });
    setTimeout(() => setPhase("results"), 2300);
  };

  return (
    <div className="page">
      <div className="wrap">
        <AnimatePresence mode="wait">
          {phase === "wizard" && <motion.div key="w" exit={{ opacity: 0 }}><Wizard init={inp ?? { budget: 100000, area: 100, type: "seating", region: "any" }} onDone={done} /></motion.div>}
          {phase === "brew" && <motion.div key="b" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}><Brewing /></motion.div>}
          {phase === "results" && inp && (
            <motion.div key="r" initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
              {data ? <Results data={data} inp={inp} onEdit={() => setPhase("wizard")} /> : <Loader />}
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </div>
  );
}
