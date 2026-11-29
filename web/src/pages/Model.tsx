import { AnimatePresence, motion } from "framer-motion";
import { useEffect, useState } from "react";
import { useLocation } from "react-router-dom";
import { Loader, useApp } from "../App";
import { Counter, HBars, Reveal } from "../components/ui";
import { aspect, feat, SENT, TYPE_AR, useI18n } from "../lib/i18n";
import { analyze, type Analysis } from "../lib/nlp";
import { topicSummary, topicName } from "../lib/recommend";

const ease = [0.22, 1, 0.36, 1] as const;

function Analyzer() {
  const { live } = useApp();
  const { t, lang, L } = useI18n();
  const samples = ["القهوة لذيذة بس الأسعار مرتفعة جدا", "الموظفين تعاملهم سيء والطلب تأخر", "جلسات رايقة ومكان هادي للمذاكرة", "الكيك طازج والكرواسون ممتاز"];
  const [text, setText] = useState(samples[0]);
  const [res, setRes] = useState<Analysis | null>(null);
  const [busy, setBusy] = useState(false);
  const run = async (s = text) => { if (!s.trim()) return; setBusy(true); setRes(await analyze(s, live)); setBusy(false); };
  useEffect(() => { run(); }, [live]); // eslint-disable-line react-hooks/exhaustive-deps

  const label = (task: "aspect" | "sentiment", l: string) => (task === "aspect" ? aspect(l, lang) : SENT[l]?.[lang === "ar" ? 0 : 1] ?? l);
  const col = (l: string) => (l === "ايجابي" ? "var(--pos)" : l === "سلبي" ? "var(--neg)" : l === "محايد" ? "var(--neu)" : "var(--ink)");
  return (
    <div id="analyzer" className="card analyzer" style={{ padding: 28, display: "grid", gap: 18 }}>
      <div className="toolbar" style={{ justifyContent: "space-between" }}>
        <h3 className="h3">{t("analyzer_title")}</h3>
        <span className={"chip " + (res?.engine === "marbert" ? "badge-live" : "")}>{res?.engine === "marbert" ? <><span className="pulse" />{t("engine_marbert")}</> : t("engine_tfidf")}</span>
      </div>
      <textarea dir="rtl" value={text} onChange={(e) => setText(e.target.value)} placeholder={t("analyzer_ph")} onKeyDown={(e) => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) run(); }} />
      <div className="toolbar">
        <button className="btn btn-accent" onClick={() => run()} disabled={busy}>{busy ? "…" : t("analyze")}</button>
        {samples.slice(1).map((s) => <button key={s} className="preset" style={{ fontSize: ".85rem" }} onClick={() => { setText(s); run(s); }}>{s}</button>)}
      </div>
      <AnimatePresence mode="wait">
        {res && (
          <motion.div key={JSON.stringify(res.sentiment[0])+JSON.stringify(res.aspect[0])} className="split" style={{ gap: 26 }} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }} transition={{ duration: .35, ease }}>
            {(["aspect", "sentiment"] as const).map((task) => (
              <div key={task} style={{ display: "grid", gap: 9 }}>
                <div className="mono muted">{task === "aspect" ? t("topic") : t("tone")}</div>
                <b style={{ fontFamily: "var(--f-display)", fontSize: "1.6rem", color: task === "sentiment" ? col(res[task][0].label) : undefined }}>{label(task, res[task][0].label)}</b>
                {res[task].map((p) => (
                  <div className="prob" key={p.label}>
                    <span>{label(task, p.label)}</span>
                    <span className="track"><i style={{ width: `${p.p * 100}%`, background: task === "sentiment" ? col(p.label) : undefined }} /></span>
                    <span className="num muted">{Math.round(p.p * 100)}%</span>
                  </div>
                ))}
              </div>
            ))}
          </motion.div>
        )}
      </AnimatePresence>
      <p className="muted" style={{ fontSize: ".8rem", margin: 0 }}>
        {res?.engine === "marbert"
          ? L("يعمل الآن نموذج MARBERT المدرّب في المشروع على الخادم.", "The project's fine-tuned MARBERT is running on the server.")
          : L("الخادم غير متصل، فيعمل نموذج TF-IDF المحفوظ من المشروع داخل متصفحك — أخف وأقل دقة من MARBERT.", "Server offline: the project's saved TF-IDF model runs inside your browser — lighter and less accurate than MARBERT.")}
      </p>
    </div>
  );
}

function TopicsSection() {
  const { data } = useApp();
  const { t, lang, L, fmt } = useI18n();
  if (!data || !data.topicInfo.length) return null;
  const city = topicSummary(data, null, "any");
  const realN = data.aspects.filter((a) => !a.is_synthetic).reduce((s, a) => s + a.n, 0);
  const info = [...data.topicInfo].filter((x) => x.topic_precision != null).sort((a, b) => (b.topic_precision ?? 0) - (a.topic_precision ?? 0));
  const checked = info.reduce((s, x) => s + (x.checked ?? 0), 0);
  const wavg = (k: "topic_precision" | "polarity_accuracy") => info.reduce((s, x) => s + (x[k] ?? 0) * (x.checked ?? 0), 0) / Math.max(1, checked);
  return (
    <div className="split" style={{ gap: 40 }}>
      <Reveal>
        <h2 className="h3">{t("mp_topics")}</h2>
        <p className="muted" style={{ margin: "6px 0 20px" }}>{t("mp_topics_sub")}</p>
        <HBars rows={city.stats.map((x) => ({ label: topicName(data, x.topic, lang), value: x.n / realN, note: L(`${Math.round(x.negShare * 100)}% سلبية`, `${Math.round(x.negShare * 100)}% negative`) }))}
          max={Math.max(...city.stats.map((x) => x.n / realN)) * 1.1} color="var(--seq-3)" fmt={(v) => `${(v * 100).toFixed(1)}%`} />
        <p className="muted mono" style={{ fontSize: ".72rem", marginTop: 10 }}>{L(`النسبة = حصة المراجعات الحقيقية (${fmt(realN)}) التي تذكر الموضوع`, `share of the ${fmt(realN)} real reviews that mention the topic`)}</p>
      </Reveal>
      <Reveal delay={.1}>
        <h2 className="h3">{L("دقة التحديد", "How accurate it is")}</h2>
        <p className="muted" style={{ margin: "6px 0 20px" }}>{L(`عينة اختبار جديدة (${checked} جملة) لم تُستخدم في كتابة القواعد. الموضوع صحيح في ${Math.round(wavg("topic_precision") * 100)}٪، والنبرة صحيحة في ${Math.round(wavg("polarity_accuracy") * 100)}٪.`, `A fresh test sample (${checked} clauses) not used to write the rules: topic right ${Math.round(wavg("topic_precision") * 100)}%, tone right ${Math.round(wavg("polarity_accuracy") * 100)}%.`)}</p>
        <HBars rows={info.map((x) => ({ label: lang === "ar" ? x.name_ar : x.name_en, value: x.topic_precision ?? 0, note: `${L("النبرة", "tone")} ${Math.round((x.polarity_accuracy ?? 0) * 100)}% · n=${x.checked}${x.note ? " · " + L("عينة صغيرة", "small sample") : ""}` }))}
          min={0.5} max={1} color="var(--pos)" fmt={(v) => v.toFixed(2)} />
        <p className="muted mono" style={{ fontSize: ".72rem", marginTop: 10 }}>{L("فحص يدوي أولي — يُستحسن أن يراجعه أحد أعضاء الفريق", "first hand check — to be confirmed by a team member")}</p>
      </Reveal>
    </div>
  );
}

export default function Model() {
  const { data } = useApp();
  const { t, lang, L } = useI18n();
  const loc = useLocation();
  useEffect(() => { if (loc.hash === "#analyzer" && data) setTimeout(() => document.getElementById("analyzer")?.scrollIntoView({ behavior: "smooth", block: "center" }), 500); }, [loc.hash, data]);
  if (!data) return <div className="page"><Loader /></div>;
  const m = data.metrics;
  const spatial = m.model_comparison.filter((r) => r.cv.startsWith("spatial")).sort((a, b) => b.roc_auc - a.roc_auc);
  const random = new Map(m.model_comparison.filter((r) => r.cv === "random").map((r) => [r.model, r.roc_auc]));
  const tempNames: Record<string, [string, string]> = {
    P: ["درجة الملاءمة (النموذج)", "Suitability (model)"], cafe_density: ["كثافة الكافيهات الحالية", "Current café density"],
    pop_tradearea: ["السكان في نطاق الوصول", "Population within reach"], gap: ["فجوة العرض", "Supply gap"], SI_inv: ["عكس التشبع", "Inverse saturation"],
    O_zhao: ["مؤشر Zhao للفرص", "Zhao opportunity index"], huff: ["حصة Huff", "Huff share"],
  };
  const temporal = m.temporal.filter((r) => tempNames[r.score]).sort((a, b) => b.auc - a.auc);
  const sent = m.nlp.find((x) => x.task === "sentiment"), asp = m.nlp.find((x) => x.task === "aspect");
  const pipeline: [string, string][] = lang === "ar"
    ? [["البيانات", "Google · WorldPop · Overture · REGA"], ["الشبكة", "H3 r9 · 35 مؤشر"], ["النموذج", "XGBoost + معايرة isotonic"], ["التحقق", "مكاني ٤ كم · زمني · إغلاق"], ["التفسير", "SHAP · MARBERT"]]
    : [["Data", "Google · WorldPop · Overture · REGA"], ["Grid", "H3 r9 · 35 indicators"], ["Model", "XGBoost + isotonic"], ["Validation", "spatial 4 km · temporal · closure"], ["Explain", "SHAP · MARBERT"]];

  return (
    <div className="page">
      <div className="wrap" style={{ display: "grid", gap: 90, paddingBottom: 90 }}>
        <Reveal className="section-head" >
          <div className="eyebrow">{t("mp_eyebrow")}</div>
          <h1 className="h2">{t("mp_title")}</h1>
          <p className="lede">{t("mp_sub")}</p>
        </Reveal>

        <div className="metric-grid">
          <Reveal className="card metric"><span className="mono muted">{t("m_auc")}</span><span className="v"><Counter to={+(data.meta.spatial_auc_xgboost ?? 0)} decimals={3} /></span><span className="muted">{t("s_auc_sub")}</span></Reveal>
          <Reveal className="card metric" delay={.08}><span className="mono muted">{t("m_temporal")}</span><span className="v"><Counter to={+(data.meta.temporal_auc_suitability ?? 0)} decimals={3} /></span><span className="muted">{t("s_temporal_sub")}</span></Reveal>
          <Reveal className="card metric" delay={.16}><span className="mono muted">MARBERT · {L("إيجابي/سلبي", "pos/neg")} F1</span><span className="v"><Counter to={sent?.posneg_macro_f1 ?? 0} decimals={3} /></span><span className="muted">{L(`الموضوع: Macro-F1 ${asp?.macro_f1}`, `topic: macro-F1 ${asp?.macro_f1}`)}</span></Reveal>
        </div>

        <Reveal>
          <div className="eyebrow" style={{ marginBottom: 16 }}>{t("pipeline")}</div>
          <div className="pipeline">{pipeline.map(([a, b], i) => <motion.div key={a} initial={{ opacity: 0, y: 14 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true }} transition={{ delay: i * .08, duration: .6, ease }}><span className="mono muted">0{i + 1}</span><b>{a}</b>{b}</motion.div>)}</div>
        </Reveal>

        <div className="split" style={{ gap: 40 }}>
          <Reveal>
            <h2 className="h3">{t("mp_compare")}</h2>
            <p className="muted" style={{ margin: "6px 0 20px" }}>{t("mp_compare_sub")}</p>
            <HBars rows={spatial.map((r) => ({ label: r.model, value: r.roc_auc, note: L(`عشوائي ${random.get(r.model)?.toFixed(3)}`, `random CV ${random.get(r.model)?.toFixed(3)}`) }))} min={0.5} max={1} color="var(--accent)" highlight={(i) => i === 0} />
            <p className="muted mono" style={{ fontSize: ".72rem", marginTop: 10 }}>{L("المحور من 0.5 (تخمين) إلى 1", "axis 0.5 (chance) → 1")}</p>
          </Reveal>
          <Reveal delay={.1}>
            <h2 className="h3">{t("mp_shap")}</h2>
            <p className="muted" style={{ margin: "6px 0 20px" }}>{t("mp_shap_sub")}</p>
            <HBars rows={m.shap.filter((r) => !["elev_m", "water_ta"].includes(r.feature)).slice(0, 9).map((r) => ({ label: feat(r.feature, lang), value: r.mean_abs_shap }))} max={Math.max(...m.shap.map((r) => r.mean_abs_shap)) * 1.05} color="var(--seq-4)" fmt={(v) => v.toFixed(2)} />
          </Reveal>
        </div>

        <div className="split" style={{ gap: 40 }}>
          <Reveal>
            <h2 className="h3">{t("mp_temporal")}</h2>
            <p className="muted" style={{ margin: "6px 0 20px" }}>{t("mp_temporal_sub")}</p>
            <HBars rows={temporal.map((r) => ({ label: tempNames[r.score][lang === "ar" ? 0 : 1], value: r.auc, lo: r.ci_low, hi: r.ci_high }))} min={0} max={1} color="var(--accent)" highlight={(i) => temporal[i].score === "P"} />
            <p className="muted mono" style={{ fontSize: ".72rem", marginTop: 10 }}>{L("الخط = فترة ثقة ٩٥٪ · 0.5 = تخمين", "whisker = 95% CI · 0.5 = chance")}</p>
          </Reveal>
          <Reveal delay={.1}>
            <h2 className="h3">{t("mp_types")}</h2>
            <p className="muted" style={{ margin: "6px 0 20px" }}>{t("mp_types_sub")}</p>
            <HBars rows={m.by_type.map((r) => ({ label: TYPE_AR[r.type]?.[lang === "ar" ? 0 : 1] ?? r.type, value: r.spatial_auc, lo: r.ci_low, hi: r.ci_high }))} min={0.5} max={1} color="var(--ink-2)" />
          </Reveal>
        </div>

        <TopicsSection />

        <Reveal className="card" >
          <div style={{ padding: 30, display: "grid", gap: 14 }}>
            <div className="eyebrow">{t("mp_honest")}</div>
            {(["mp_honest_1", "mp_honest_2", "mp_honest_3"] as const).map((k, i) => (
              <div key={k} style={{ display: "flex", gap: 14 }}><span className="mono" style={{ color: "var(--accent)" }}>0{i + 1}</span><span>{t(k)}</span></div>
            ))}
          </div>
        </Reveal>

        <Reveal>
          <div className="section-head" style={{ marginBottom: 24 }}>
            <div className="eyebrow">{t("mp_nlp")}</div>
            <h2 className="h2" style={{ fontSize: "clamp(1.7rem,3.4vw,2.6rem)" }}>{t("reviews_title")}</h2>
          </div>
          <Analyzer />
        </Reveal>
      </div>
    </div>
  );
}
