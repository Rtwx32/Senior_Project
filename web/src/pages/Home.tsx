import { AnimatePresence, motion } from "framer-motion";
import { useEffect, useMemo, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { useApp } from "../App";
import CoffeeCup from "../components/CoffeeCup";
import HexCity from "../components/HexCity";
import { Counter, Reveal, SplitLines } from "../components/ui";
import { aspect, feat, useI18n, type Key } from "../lib/i18n";
import { topicName, topicSummary } from "../lib/recommend";

const ease = [0.22, 1, 0.36, 1] as const;

function Arrow() {
  return <svg className="arrow flip-x" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M19 12H5M11 6l-6 6 6 6" /></svg>;
}

function Hero() {
  const { data } = useApp();
  const { t, lang } = useI18n();
  const top = useMemo(() => {
    if (!data) return { cells: [] as string[], labels: [] as { name: string; lat: number; lon: number }[] };
    const ds = [...data.districts.values()].filter((d) => d.scored && d.lat).sort((a, b) => b.suitability! - a.suitability!).slice(0, 3);
    const cells = ds.map((d) => data.cells.filter((c) => c.district === d.name).sort((a, b) => b.rank_pct - a.rank_pct)[0]).filter(Boolean);
    return { cells: cells.map((c) => c.h3), labels: cells.map((c, i) => ({ name: `0${i + 1} ${lang === "en" ? ds[i].name_en ?? ds[i].name : ds[i].name}`, lat: c.lat, lon: c.lon })) };
  }, [data, lang]);

  return (
    <section className="hero">
      <div className="wrap hero-grid">
        <div>
          <motion.div className="eyebrow" initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: .1 }}>Jeddah · 2026 · XGBoost + SHAP + MARBERT</motion.div>
          <h1 className="display" style={{ marginTop: 22 }}>
            <SplitLines lines={[t("hero_title_1"), <span className="accent-word" key="w">{t("hero_title_2")}</span>]} />
          </h1>
          <motion.div className="hero-lines" initial="h" animate="s" variants={{ s: { transition: { staggerChildren: .12, delayChildren: .55 } } }}>
            {(["hero_l1", "hero_l2", "hero_l3"] as Key[]).map((k) => (
              <motion.div key={k} variants={{ h: { opacity: 0, y: 8 }, s: { opacity: 1, y: 0, transition: { duration: .7, ease } } }}>{t(k)}</motion.div>
            ))}
          </motion.div>
          <motion.div className="hero-cta" initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: .9, duration: .8, ease }}>
            <Link to="/analyze" className="btn btn-accent">{t("cta_start")} <Arrow /></Link>
            <Link to="/explore" className="btn btn-ghost">{t("cta_explore")}</Link>
          </motion.div>
        </div>
        <motion.div className="hero-visual" initial={{ opacity: 0, scale: .96 }} animate={{ opacity: 1, scale: 1 }} transition={{ duration: 1.2, ease }}>
          {data && <HexCity cells={data.cells} highlight={top.cells} labels={top.labels} />}
          <span className="mono muted" style={{ position: "absolute", top: "52%", left: "4%", direction: "ltr" }}>← {lang === "ar" ? "البحر الأحمر" : "Red Sea"}</span>
          <div className="hero-cup"><CoffeeCup /></div>
        </motion.div>
      </div>
      <div className="hero-foot">
        <div className="wrap">
          <span className="mono muted">SP2 · {lang === "ar" ? "جامعة جدة" : "University of Jeddah"}</span>
          <div className="scroll-cue mono muted"><span />{t("scroll")}</div>
          <span className="mono muted num">7,841 cells · H3 r9</span>
        </div>
      </div>
    </section>
  );
}

function Marquee() {
  const { data } = useApp();
  const { t, fmt } = useI18n();
  const real = data ? data.aspects.filter((a) => !a.is_synthetic).reduce((s, a) => s + a.n, 0) : 5019;
  const items: [string, string][] = [
    [fmt(+(data?.meta.cafes_open ?? 4258)), t("m_cafes")], [fmt(data?.cells.length ?? 7841), t("m_cells")],
    [String(data?.meta.spatial_auc_xgboost ?? "0.893"), t("m_auc")], [fmt(real), t("m_reviews")],
    [String(data?.meta.temporal_auc_suitability ?? "0.901"), t("m_temporal")], [fmt(data ? [...data.districts.values()].filter((d) => d.scored).length : 109), t("m_districts")],
  ];
  const row = [...items, ...items];
  return (
    <div className="marquee" aria-hidden>
      <div className="marquee-track">
        {row.map(([v, l], i) => <div className="marquee-item" key={i}><span className="num">{v}</span><span className="ink2">{l}</span><span className="dot" /></div>)}
      </div>
    </div>
  );
}

function Stats() {
  const { data } = useApp();
  const { t } = useI18n();
  return (
    <section className="section">
      <div className="wrap">
        <Reveal className="section-head">
          <div className="eyebrow">{t("stats_eyebrow")}</div>
          <h2 className="h2">{t("stats_title")}</h2>
          <p className="lede">{t("stats_sub")}</p>
        </Reveal>
        <Reveal className="stats" delay={.1}>
          <div className="stat"><span className="v"><Counter to={+(data?.meta.cafes_open ?? 4258)} /></span><span className="l">{t("m_cafes")}</span><span className="s">{t("s_cafes_sub")}</span></div>
          <div className="stat"><span className="v"><Counter to={data?.cells.length ?? 7841} /></span><span className="l">{t("m_cells")}</span><span className="s">{t("s_cells_sub")}</span></div>
          <div className="stat"><span className="v"><Counter to={+(data?.meta.spatial_auc_xgboost ?? .893)} decimals={3} /></span><span className="l">{t("m_auc")}</span><span className="s">{t("s_auc_sub")}</span></div>
          <div className="stat"><span className="v"><Counter to={+(data?.meta.temporal_auc_suitability ?? .901)} decimals={3} /></span><span className="l">{t("m_temporal")}</span><span className="s">{t("s_temporal_sub")}</span></div>
        </Reveal>
      </div>
    </section>
  );
}

/* --- how it works: sticky stage --- */
function StageVisual({ i }: { i: number }) {
  const { data } = useApp();
  const { lang } = useI18n();
  if (i === 0) {
    const src = [["Google Maps", "4,258"], ["WorldPop", "100 m"], ["Overture", "roads · POI"], ["REGA", "rents"], ["OSM", "tags"], [lang === "ar" ? "مراجعات" : "Reviews", "5,019"]];
    return (
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 14, padding: 34, height: "100%", alignContent: "center" }}>
        {src.map(([a, b], k) => (
          <motion.div key={a} className="card" style={{ padding: 18, boxShadow: "none" }} initial={{ opacity: 0, y: 20, rotate: k % 2 ? 2 : -2 }} animate={{ opacity: 1, y: 0, rotate: 0 }} transition={{ delay: k * .08, duration: .7, ease }}>
            <b style={{ fontFamily: "var(--f-display)" }}>{a}</b><div className="mono muted">{b}</div>
          </motion.div>
        ))}
      </div>
    );
  }
  if (i === 1) {
    return (
      <svg viewBox="0 0 400 400" style={{ width: "100%", height: "100%" }}>
        {Array.from({ length: 9 }, (_, r) => Array.from({ length: 8 }, (_, c) => {
          const x = 52 + c * 42 + (r % 2) * 21, y = 40 + r * 37, k = (r * 8 + c) * 0.012;
          const v = Math.abs(Math.sin(r * 1.3 + c * .7));
          return (
            <motion.polygon key={`${r}-${c}`} points={[0, 1, 2, 3, 4, 5].map((j) => `${x + 20 * Math.cos(Math.PI / 3 * j + Math.PI / 6)},${y + 20 * Math.sin(Math.PI / 3 * j + Math.PI / 6)}`).join(" ")}
              fill={`var(--seq-${Math.min(5, Math.floor(v * 6))})`} stroke="var(--surface)" strokeWidth="2"
              initial={{ opacity: 0, scale: .4 }} animate={{ opacity: 1, scale: 1 }} transition={{ delay: k, duration: .5, ease }} style={{ transformOrigin: `${x}px ${y}px` }} />
          );
        }))}
      </svg>
    );
  }
  if (i === 2) {
    const rows = data?.metrics.model_comparison.filter((m) => m.cv.startsWith("spatial")) ?? [];
    return (
      <div style={{ padding: 34, display: "grid", gap: 16, height: "100%", alignContent: "center" }}>
        <div className="mono muted">ROC-AUC · spatial CV (4 km)</div>
        {rows.map((r, k) => (
          <div key={r.model} style={{ display: "grid", gridTemplateColumns: "110px 1fr 50px", gap: 12, alignItems: "center" }}>
            <span style={{ fontWeight: r.model === "XGBoost" ? 700 : 400 }}>{r.model}</span>
            <div style={{ height: 14, background: "var(--line)", borderRadius: 4, overflow: "hidden" }}>
              <motion.div style={{ height: "100%", background: r.model === "XGBoost" ? "var(--accent)" : "var(--ink-2)", borderRadius: 4 }} initial={{ width: 0 }} animate={{ width: `${(r.roc_auc - .5) / .5 * 100}%` }} transition={{ delay: .1 + k * .1, duration: 1, ease }} />
            </div>
            <b className="num">{r.roc_auc.toFixed(3)}</b>
          </div>
        ))}
        <div className="mono muted" style={{ fontSize: ".72rem" }}>{lang === "ar" ? "المحور يبدأ من 0.5 (تخمين عشوائي)" : "axis starts at 0.5 (random guess)"}</div>
      </div>
    );
  }
  const top = data ? [...data.districts.values()].filter((d) => d.scored).sort((a, b) => b.suitability! - a.suitability!).slice(0, 3) : [];
  return (
    <div style={{ padding: 30, display: "grid", gap: 12, height: "100%", alignContent: "center" }}>
      {top.map((d, k) => (
        <motion.div key={d.name} className="card" style={{ padding: 16, display: "flex", alignItems: "center", gap: 14, boxShadow: "none" }} initial={{ opacity: 0, x: 30 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: k * .12, duration: .7, ease }}>
          <span className="rank" style={k ? { background: "var(--paper-2)", color: "var(--ink)" } : undefined}>{k + 1}</span>
          <div><b style={{ fontFamily: "var(--f-display)", fontSize: "1.1rem" }}>{lang === "en" ? d.name_en ?? d.name : d.name}</b>
            <div className="muted" style={{ fontSize: ".82rem" }}>↑ {d.pos.slice(0, 2).map((r) => feat(r.f, lang)).join(" · ")}</div>
          </div>
        </motion.div>
      ))}
    </div>
  );
}

function How() {
  const { t } = useI18n();
  const [on, setOn] = useState(0);
  const refs = useRef<(HTMLDivElement | null)[]>([]);
  useEffect(() => {
    const io = new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) setOn(+(e.target as HTMLElement).dataset.i!); }), { rootMargin: "-45% 0px -45% 0px" });
    refs.current.forEach((r) => r && io.observe(r));
    return () => io.disconnect();
  }, []);
  const steps: [Key, Key][] = [["how1_t", "how1_d"], ["how2_t", "how2_d"], ["how3_t", "how3_d"], ["how4_t", "how4_d"]];
  return (
    <section className="section" style={{ background: "var(--paper-2)", borderBlock: "1px solid var(--line)" }}>
      <div className="wrap">
        <Reveal className="section-head">
          <div className="eyebrow">{t("how_eyebrow")}</div>
          <h2 className="h2">{t("how_title")}</h2>
        </Reveal>
        <div className="steps">
          <div className="steps-list">
            {steps.map(([a, b], i) => (
              <div key={a} data-i={i} ref={(el) => { refs.current[i] = el; }} className={"step-item" + (on === i ? " on" : "")} style={{ minHeight: "38vh" }}>
                <span className="n">0{i + 1}</span>
                <div><h3 className="h3">{t(a)}</h3><p>{t(b)}</p></div>
              </div>
            ))}
          </div>
          <div className="steps-stage">
            <AnimatePresence mode="wait">
              <motion.div key={on} style={{ position: "absolute", inset: 0 }} initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -16 }} transition={{ duration: .45, ease }}>
                <StageVisual i={on} />
              </motion.div>
            </AnimatePresence>
            <span className="mono muted" style={{ position: "absolute", bottom: 16, insetInlineStart: 20 }}>0{on + 1} / 04</span>
          </div>
        </div>
      </div>
    </section>
  );
}

function Voices() {
  const { data } = useApp();
  const { t, lang, fmt } = useI18n();
  const rows = useMemo(() => {
    if (!data) return [];
    const m = new Map<string, { n: number; p: number; g: number }>();
    for (const a of data.aspects.filter((x) => !x.is_synthetic)) {
      const o = m.get(a.aspect) ?? { n: 0, p: 0, g: 0 };
      o.n += a.n; o.p += a.positive; o.g += a.negative; m.set(a.aspect, o);
    }
    return [...m.entries()].map(([k, v]) => ({ k, ...v })).sort((a, b) => b.n - a.n);
  }, [data]);
  const total = rows.reduce((s, r) => s + r.n, 0);
  const quotes = data?.quotes.filter((q) => q.text.length < 120).slice(0, 40) ?? [];
  const pick = [quotes[1], quotes[8], quotes[15], quotes[27]].filter(Boolean);
  return (
    <section className="section">
      <div className="wrap split" style={{ alignItems: "center" }}>
        <Reveal className="section-head" >
          <div className="eyebrow">{t("reviews_eyebrow")}</div>
          <h2 className="h2">{t("reviews_title")}</h2>
          <p className="lede">{t("reviews_sub")}</p>
          <div><Link to="/model#analyzer" className="btn btn-ghost">{t("try_it")} <Arrow /></Link></div>
        </Reveal>
        <Reveal delay={.1} className="card" >
          <div style={{ padding: 26, display: "grid", gap: 14 }}>
            <div className="toolbar" style={{ justifyContent: "space-between" }}>
              <b style={{ fontFamily: "var(--f-display)" }}>{lang === "ar" ? "كل المراجعات الحقيقية" : "All real reviews"}</b>
              <span className="mono muted num">n = {fmt(total)}</span>
            </div>
            {rows.map((r) => (
              <div key={r.k} className="aspect-row" style={{ gridTemplateColumns: "110px 1fr 52px" }}>
                <span>{aspect(r.k, lang)}</span>
                <div className="aspect-bar" title={`${Math.round(r.p / r.n * 100)}% + · ${Math.round(r.g / r.n * 100)}% −`}>
                  <motion.i style={{ background: "var(--pos)", borderRadius: "5px 0 0 5px" }} initial={{ width: 0 }} whileInView={{ width: `${r.p / r.n * 100}%` }} viewport={{ once: true }} transition={{ duration: 1, ease }} />
                  <motion.i style={{ background: "var(--neu)" }} initial={{ width: 0 }} whileInView={{ width: `${(r.n - r.p - r.g) / r.n * 100}%` }} viewport={{ once: true }} transition={{ duration: 1, ease, delay: .1 }} />
                  <motion.i style={{ background: "var(--neg)", borderRadius: "0 5px 5px 0" }} initial={{ width: 0 }} whileInView={{ width: `${r.g / r.n * 100}%` }} viewport={{ once: true }} transition={{ duration: 1, ease, delay: .2 }} />
                </div>
                <span className="num muted" style={{ fontSize: ".8rem" }}>{Math.round(r.n / total * 100)}%</span>
              </div>
            ))}
            <div className="toolbar" style={{ fontSize: ".78rem" }}>
              <span className="chip"><i style={{ background: "var(--pos)" }} />{lang === "ar" ? "إيجابية" : "positive"}</span>
              <span className="chip"><i style={{ background: "var(--neu)" }} />{lang === "ar" ? "محايدة" : "neutral"}</span>
              <span className="chip"><i style={{ background: "var(--neg)" }} />{lang === "ar" ? "سلبية" : "negative"}</span>
              <span className="muted">{lang === "ar" ? "النسبة = حصة الموضوع من المراجعات" : "% = share of reviews on the topic"}</span>
            </div>
            {data && (() => { const ts = topicSummary(data, null, "any"); return ts.stats.length ? (
              <div style={{ display: "grid", gap: 8, marginTop: 4 }}>
                <b style={{ fontSize: ".9rem" }}>{lang === "ar" ? "وأدق من كذا" : "And in more detail"}</b>
                <div className="toolbar">
                  {ts.stats.slice(0, 10).map((x) => (
                    <span key={x.topic} className="chip" title={`${x.n}`}>
                      <i style={{ background: x.negShare >= 0.4 ? "var(--neg)" : "var(--pos)" }} />{topicName(data, x.topic, lang)} <span className="num muted">{x.n}</span>
                    </span>
                  ))}
                </div>
                <span className="muted" style={{ fontSize: ".74rem" }}>{lang === "ar" ? "النقطة: حمراء = غالبًا شكوى، خضراء = غالبًا مدح · الرقم = عدد المراجعات" : "dot: red = mostly complaints, green = mostly praise · number = reviews"}</span>
              </div>) : null; })()}
            <div style={{ display: "grid", gap: 8, marginTop: 6 }}>
              {pick.map((q, i) => (
                <motion.blockquote key={i} className={"quote " + (q.sentiment === "ايجابي" ? "pos" : "neg")} initial={{ opacity: 0, y: 10 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true }} transition={{ delay: .3 + i * .1, duration: .6, ease }}>
                  «{q.text}»<footer>{q.district} · {aspect(q.aspect, lang)}</footer>
                </motion.blockquote>
              ))}
            </div>
          </div>
        </Reveal>
      </div>
    </section>
  );
}

function Final() {
  const { t } = useI18n();
  return (
    <section className="section" style={{ paddingTop: 0 }}>
      <div className="wrap">
        <Reveal className="cta-band">
          <div className="eyebrow" style={{ color: "color-mix(in srgb, var(--paper) 60%, transparent)" }}>CAFÉ.md</div>
          <h2 className="h2">{t("final_title")}</h2>
          <p style={{ margin: 0, opacity: .75, fontSize: "1.1rem" }}>{t("final_sub")}</p>
          <Link to="/analyze" className="btn">{t("cta_start")} <Arrow /></Link>
          <div className="cta-steam"><CoffeeCup stroke="var(--paper)" /></div>
        </Reveal>
      </div>
    </section>
  );
}

export default function Home() {
  return (<><Hero /><Marquee /><Stats /><How /><Voices /><Final /></>);
}
