// Review models.
//  1. Live: MARBERT on the project's API (api/main.py) when it is reachable.
//  2. In the browser: the project's saved TF-IDF + logistic-regression models (data/models/nlp_*/tfidf.joblib),
//     exported to /data/nlp_tfidf.json and reproduced exactly here (sklearn char_wb n-grams, sublinear tf, L2, softmax).

export type Pred = { label: string; p: number }[];
export type Analysis = { engine: "marbert" | "tfidf"; aspect: Pred; sentiment: Pred };

// The live API is used when VITE_API_URL is set, or when the site itself runs on this computer. A public site never
// probes localhost (browsers would ask visitors for local-network access).
const LOCAL = ["localhost", "127.0.0.1"].includes(location.hostname);
export const API = ((import.meta.env.VITE_API_URL as string | undefined) || (LOCAL ? "http://localhost:8000" : "")).replace(/\/$/, "");

export function normalize(s: string) {
  s = s.replace(/<br\s*\/?>/g, " ").replace(/[إأآ]/g, "ا").replace(/ة/g, "ه").replace(/ى/g, "ي");
  return s.replace(/(.)\1{2,}/gu, "$1").replace(/\s+/g, " ").trim();
}

type TfModel = { classes: string[]; ngram: [number, number]; sublinear: boolean; terms: string[]; idf: number[]; coef: number[][]; intercept: number[]; index?: Map<string, number> };
let models: Promise<Record<"aspect" | "sentiment", TfModel>> | null = null;

function charWb(text: string, lo: number, hi: number) {
  const out: string[] = [];
  for (const raw of text.toLowerCase().replace(/\s+/g, " ").split(" ")) {
    if (!raw) continue;
    const w = Array.from(" " + raw + " ");
    for (let n = lo; n <= hi; n++) {
      let off = 0;
      out.push(w.slice(off, off + n).join(""));
      while (off + n < w.length) { off++; out.push(w.slice(off, off + n).join("")); }
      if (off === 0) break;
    }
  }
  return out;
}

function predict(m: TfModel, text: string): Pred {
  if (!m.index) m.index = new Map(m.terms.map((t, i) => [t, i]));
  const counts = new Map<number, number>();
  for (const g of charWb(text, m.ngram[0], m.ngram[1])) {
    const i = m.index.get(g);
    if (i != null) counts.set(i, (counts.get(i) ?? 0) + 1);
  }
  let norm = 0;
  const x = new Map<number, number>();
  for (const [i, c] of counts) { const v = (m.sublinear ? 1 + Math.log(c) : c) * m.idf[i]; x.set(i, v); norm += v * v; }
  norm = Math.sqrt(norm) || 1;
  const z = m.coef.map((row, k) => { let s = m.intercept[k]; for (const [i, v] of x) s += row[i] * (v / norm); return s; });
  const mx = Math.max(...z); const e = z.map((v) => Math.exp(v - mx)); const sum = e.reduce((a, b) => a + b, 0);
  return m.classes.map((label, k) => ({ label, p: e[k] / sum })).sort((a, b) => b.p - a.p);
}

export async function analyzeLocal(text: string): Promise<Analysis> {
  models ??= fetch("/data/nlp_tfidf.json").then((r) => r.json());
  const m = await models;
  const t = normalize(text);
  return { engine: "tfidf", aspect: predict(m.aspect, t), sentiment: predict(m.sentiment, t) };
}

export async function apiHealth(): Promise<boolean> {
  if (!API) return false;
  try {
    const ctl = new AbortController(); const id = setTimeout(() => ctl.abort(), 1500);
    const r = await fetch(API + "/health", { signal: ctl.signal }); clearTimeout(id);
    return r.ok;
  } catch { return false; }
}

export async function analyze(text: string, live: boolean): Promise<Analysis> {
  if (live) {
    try {
      const r = await fetch(API + "/analyze", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text }) });
      if (r.ok) return r.json();
    } catch { /* fall back */ }
  }
  return analyzeLocal(text);
}

export type Explain = { h3: string; district: string; candidate: boolean; p_raw: number; p_cal: number; contributions: { feature: string; value: number; shap: number }[] };
export async function explainPoint(lat: number, lon: number): Promise<Explain | null> {
  try {
    const r = await fetch(`${API}/point?lat=${lat}&lon=${lon}`);
    return r.ok ? r.json() : null;
  } catch { return null; }
}
