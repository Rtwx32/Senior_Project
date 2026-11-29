// The recommender, same rules as pilot/08_recommend.py:
//   annual rent = REGA shop rent (SAR/m²/yr) × area  → keep districts within the budget
//   rank        = percentile of the district suitability (mean raw score of its best 20 % cells)
//   with a type = 0.6 × general rank + 0.4 × rank of the type model's district percentile (12_cafe_types.py)
// Spots: the best cells inside each district, at least 450 m apart, by the same mix at cell level.
import { haversine, type Cafe, type Cell, type Data, type District, type Quote } from "./data";

export type CafeType = "any" | "seating" | "study" | "drive";
export type Region = "any" | "north" | "central" | "south";
export type Inputs = { budget: number; area: number; type: CafeType; region: Region };
export type Spot = Cell & { score: number; competitors: number; nearby: Cafe[] };
export type Rec = { d: District; score: number; annualRent: number; spots: Spot[]; typeCounts: Record<string, number> };

const pctRank = (vals: number[]) => {
  const sorted = [...vals].sort((a, b) => a - b);
  return (v: number) => {
    let lo = 0, hi = sorted.length;
    while (lo < hi) { const m = (lo + hi) >> 1; if (sorted[m] <= v) lo = m + 1; else hi = m; }
    return lo / sorted.length;
  };
};

export const inRegion = (lat: number | undefined, r: Region) =>
  lat == null ? false : r === "north" ? lat >= 21.6 : r === "south" ? lat < 21.48 : r === "central" ? lat >= 21.48 && lat < 21.6 : true;

export function cityRent(data: Data) {
  const v = [...data.districts.values()].filter((d) => d.rent_source?.startsWith("تقدير: متوسط")).map((d) => d.rent_sar_m2_year!);
  return v[0];
}

export function recommend(data: Data, inp: Inputs, k = 5): { recs: Rec[]; minBudget: number | null } {
  const scored = [...data.districts.values()].filter((d) => d.scored && d.rent_sar_m2_year != null && inRegion(d.lat, inp.region));
  const fits = scored.filter((d) => d.rent_sar_m2_year! * inp.area <= inp.budget);
  if (!fits.length) {
    const m = scored.length ? Math.min(...scored.map((d) => d.rent_sar_m2_year! * inp.area)) : null;
    return { recs: [], minBudget: m ? Math.ceil(m / 5000) * 5000 : null };
  }
  const gen = pctRank(fits.map((d) => d.suitability!));
  const tkey = inp.type === "any" ? null : (`pct_${inp.type}` as const);
  const typ = tkey ? pctRank(fits.map((d) => d[tkey] ?? 0)) : null;
  const ranked = fits
    .map((d) => ({ d, score: typ && tkey ? 0.6 * gen(d.suitability!) + 0.4 * typ(d[tkey] ?? 0) : gen(d.suitability!) }))
    .sort((a, b) => b.score - a.score)
    .slice(0, k);
  return { recs: ranked.map(({ d, score }) => ({ d, score, annualRent: d.rent_sar_m2_year! * inp.area, spots: spotsFor(data, d.name, inp.type), typeCounts: typeCounts(d) })), minBudget: null };
}

export function typeCounts(d: District) {
  return { seating: d.n_seating ?? 0, study: d.n_study ?? 0, drive: d.n_drive ?? 0, quick: d.n_quick ?? 0 };
}

export function cellScore(c: Cell, type: CafeType, typeRank?: (v: number) => number) {
  if (type === "any" || !typeRank) return c.rank_pct;
  const p = type === "seating" ? c.p_seating : type === "study" ? c.p_study : c.p_drive;
  return 0.6 * c.rank_pct + 0.4 * typeRank(p);
}

const typeRankers = new Map<string, (v: number) => number>();
function rankerFor(data: Data, type: CafeType) {
  if (type === "any") return undefined;
  if (!typeRankers.has(type)) {
    const key = type === "seating" ? "p_seating" : type === "study" ? "p_study" : "p_drive";
    typeRankers.set(type, pctRank(data.cells.map((c) => c[key])));
  }
  return typeRankers.get(type);
}

export function spotsFor(data: Data, district: string, type: CafeType, n = 3): Spot[] {
  const rk = rankerFor(data, type);
  const cells = data.cells.filter((c) => c.district === district).map((c) => ({ c, s: cellScore(c, type, rk) })).sort((a, b) => b.s - a.s);
  const picked: { c: Cell; s: number }[] = [];
  for (const x of cells) {
    if (picked.every((p) => haversine(p.c, x.c) > 450)) picked.push(x);
    if (picked.length === n) break;
  }
  return picked.map(({ c, s }) => {
    const near = data.cafes.map((k) => ({ k, dist: haversine(c, k) })).filter((x) => x.dist <= 1000);
    return {
      ...c, score: s,
      competitors: near.filter((x) => x.dist <= 500).length,
      nearby: near.filter((x) => x.k.rating != null && (x.k.reviews ?? 0) >= 20).sort((a, b) => (b.k.rating! - a.k.rating!) || ((b.k.reviews ?? 0) - (a.k.reviews ?? 0))).slice(0, 4).map((x) => x.k),
    };
  });
}

// ---- reviews: strengths and weaknesses without contradictions ----
export type AspectStat = { aspect: string; n: number; pos: number; neg: number; neu: number; posShare: number; negShare: number };
export function reviewSummary(data: Data, district: string) {
  const real = data.aspects.filter((a) => a.district === district && !a.is_synthetic);
  const realN = real.reduce((s, a) => s + a.n, 0);
  const synthetic = realN < 40;
  const rows = synthetic ? data.aspects.filter((a) => a.district === district && a.is_synthetic) : real;
  const total = rows.reduce((s, a) => s + a.n, 0);
  const stats: AspectStat[] = rows.map((a) => ({
    aspect: a.aspect, n: a.n, pos: a.positive, neg: a.negative, neu: a.neutral,
    posShare: a.positive / Math.max(1, a.n), negShare: a.negative / Math.max(1, a.n),
  })).sort((a, b) => b.n - a.n);
  // an aspect counts only if it has enough mentions; praise = highest positive share,
  // complaint = highest negative share among the *other* aspects, so the two never name the same thing
  const minN = Math.max(8, Math.round(total * 0.05));
  const eligible = stats.filter((s) => s.n >= minN);
  const praise = [...eligible].sort((a, b) => b.posShare - a.posShare)[0];
  const complaint = [...eligible].filter((s) => s.aspect !== praise?.aspect).sort((a, b) => b.negShare - a.negShare)[0];
  const quotes = synthetic ? [] : data.quotes.filter((q) => q.district === district);
  return { synthetic, total, stats, praise, complaint, quotes, realN };
}

// ---- detailed topics (pilot/27_review_topics.py): noise, parking, cleanliness, waiting, ... ----
export type TopicStat = { topic: string; n: number; pos: number; neg: number; posShare: number; negShare: number; relevant: boolean };
// which detailed topics matter most for each café type (shown first and marked)
export const TYPE_TOPICS: Record<CafeType, string[]> = {
  study: ["noise", "wifi", "music", "space", "crowd"],
  seating: ["family", "view", "space", "smoke", "ac", "noise"],
  drive: ["parking", "wait", "crowd"],
  any: [],
};
export function topicSummary(data: Data, district: string | null, type: CafeType = "any") {
  const shown = new Set(data.topicInfo.filter((t) => t.shown_in_app).map((t) => t.topic));
  const pick = (synthetic: boolean) => data.topics.filter((t) => (district ? t.district === district : true) && t.is_synthetic === synthetic && shown.has(t.topic));
  const realReviews = data.aspects.filter((a) => (district ? a.district === district : true) && !a.is_synthetic).reduce((s, a) => s + a.n, 0);
  const synthetic = realReviews < 40;
  const rows = pick(synthetic);
  const agg = new Map<string, { n: number; pos: number; neg: number }>();
  for (const r of rows) {
    const o = agg.get(r.topic) ?? { n: 0, pos: 0, neg: 0 };
    o.n += r.n; o.pos += r.positive; o.neg += r.negative; agg.set(r.topic, o);
  }
  const rel = new Set(TYPE_TOPICS[type]);
  const stats: TopicStat[] = [...agg.entries()].map(([topic, o]) => ({ topic, ...o, posShare: o.pos / o.n, negShare: o.neg / o.n, relevant: rel.has(topic) }))
    .sort((a, b) => Number(b.relevant) - Number(a.relevant) || b.n - a.n);
  // a topic is a strength when most mentions are positive, a complaint when at least 40 % are negative; never both
  const complaints = stats.filter((s) => s.neg >= 2 && s.negShare >= 0.4).sort((a, b) => Number(b.relevant) - Number(a.relevant) || b.neg - a.neg).slice(0, 3);
  const cset = new Set(complaints.map((c) => c.topic));
  const praises = stats.filter((s) => !cset.has(s.topic) && s.pos >= 3 && s.posShare >= 0.6).sort((a, b) => Number(b.relevant) - Number(a.relevant) || b.pos - a.pos).slice(0, 3);
  return { synthetic, stats, complaints, praises };
}
export const topicName = (data: Data, key: string, lang: "ar" | "en") => {
  const t = data.topicInfo.find((x) => x.topic === key);
  return t ? (lang === "ar" ? t.name_ar : t.name_en) : key;
};

// short names when a topic is a like or a complaint ("الهدوء" vs "الإزعاج")
const MODE_NAMES: Record<string, { praise: [string, string]; complain: [string, string] }> = {
  drinks: { praise: ["القهوة والمشروبات", "Coffee & drinks"], complain: ["جودة القهوة والمشروبات", "Coffee & drink quality"] },
  food: { praise: ["الأكل والحلا", "Food & desserts"], complain: ["جودة الأكل والحلا", "Food quality"] },
  service: { praise: ["الخدمة والتعامل", "Service & staff"], complain: ["سوء الخدمة والتعامل", "Poor service"] },
  prices: { praise: ["الأسعار المناسبة", "Fair prices"], complain: ["الأسعار المرتفعة", "High prices"] },
  seating: { praise: ["الجلسات والمساحة", "Seating & space"], complain: ["ضيق الجلسات أو عدم راحتها", "Cramped / uncomfortable seating"] },
  noise: { praise: ["الهدوء", "Quiet"], complain: ["الإزعاج", "Noise"] },
  wait: { praise: ["سرعة الخدمة", "Fast service"], complain: ["الانتظار والتأخير", "Waiting"] },
  crowd: { praise: ["قلة الزحمة", "Not crowded"], complain: ["الزحمة", "Crowding"] },
  parking: { praise: ["توفر المواقف", "Easy parking"], complain: ["قلة المواقف", "Parking"] },
  clean: { praise: ["النظافة", "Cleanliness"], complain: ["قلة النظافة", "Cleanliness"] },
  wifi: { praise: ["مناسب للشغل والمذاكرة", "Good for work & study"], complain: ["الإنترنت والشغل", "Wi-Fi & work"] },
  music: { praise: ["الموسيقى المناسبة", "Music"], complain: ["الموسيقى العالية", "Loud music"] },
  ac: { praise: ["التكييف", "Air conditioning"], complain: ["الحرارة والتكييف", "Heat / AC"] },
  space: { praise: ["المكان الواسع", "Roomy"], complain: ["ضيق المكان", "Cramped"] },
  family: { praise: ["مناسب للعائلات", "Family-friendly"], complain: ["عدم مناسبته للعائلات", "Not family-friendly"] },
  view: { praise: ["الإطلالة والديكور", "View & decor"], complain: ["الديكور", "Decor"] },
  smoke: { praise: ["الشيشة", "Shisha"], complain: ["الدخان أو جودة الشيشة", "Smoke / shisha quality"] },
};
export const topicLabel = (data: Data, key: string, lang: "ar" | "en", mode: "praise" | "complain") =>
  MODE_NAMES[key]?.[mode][lang === "ar" ? 0 : 1] ?? topicName(data, key, lang);

// ---- what customers say about a district: the likes and complaints decided by db/build_web_layer.py
// (likes: >= 8 mentions and >= 65 % positive; complaints: >= 4 negative mentions and >= 35 % negative)
export type Claim = { topic: string; n: number; share: number; relevant: boolean; rank: number };
export function districtInsights(data: Data, district: string, type: CafeType = "any", k = 3) {
  const realN = data.aspects.filter((a) => a.district === district && !a.is_synthetic).reduce((s, a) => s + a.n, 0);
  const synthetic = realN < 40;
  const rel = new Set(TYPE_TOPICS[type]);
  const pick = (kind: "like" | "complaint"): Claim[] => data.insights
    .filter((r) => r.district === district && r.kind === kind && r.is_synthetic === synthetic)
    .map((r) => ({ topic: r.topic, n: r.n, share: (kind === "like" ? r.positive : r.negative) / Math.max(1, r.n), relevant: rel.has(r.topic), rank: r.rank }))
    .sort((a, b) => Number(b.relevant) - Number(a.relevant) || a.rank - b.rank)
    .slice(0, k);
  const likes = pick("like"), complaints = pick("complaint");
  // one quote per shown claim, complaints and likes alternating, at most 3
  const shown: [string, string][] = [];
  for (let i = 0; i < 3; i++) {
    if (complaints[i]) shown.push(["complaint", complaints[i].topic]);
    if (likes[i]) shown.push(["like", likes[i].topic]);
  }
  const quotes: Quote[] = [];
  for (const [kind, topic] of shown) {
    const q = data.quotes.find((x) => x.district === district && x.kind === kind && x.topic === topic && !quotes.includes(x));
    if (q) quotes.push(q);
    if (quotes.length === 3) break;
  }
  return { synthetic, realN, likes, complaints, quotes: synthetic ? [] : quotes };
}
