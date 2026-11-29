import { districtEn } from "./names";

// Data layer: reads Supabase live (public, read-only tables) and falls back to the snapshot in /data,
// which db/build_web_layer.py exports from the same tables.

export type Reason = { f: string; v: number };
export type Cell = {
  h3: string; district: string; lat: number; lon: number; suitability: number; rank_pct: number;
  p_drive: number; p_study: number; p_seating: number; cafes: number; pop: number; pos: Reason[]; neg: Reason[];
};
export type Cafe = { id: number; name: string; district: string; lat: number; lon: number; place_id: string | null; types: string[]; rating: number | null; reviews: number | null };
export type District = {
  name: string; name_en: string | null; km2: number | null;
  scored: boolean; cells?: number; suitability?: number; suitability_pct?: number; cafes?: number; saturation?: string;
  saturation_si?: number; lat?: number; lon?: number; rent_sar_m2_year?: number; rent_source?: string;
  pos: Reason[]; neg: Reason[]; pct_drive?: number; pct_study?: number; pct_seating?: number;
  n_drive?: number; n_study?: number; n_seating?: number; n_quick?: number; n_typed?: number;
  rating_mean?: number; rating_n?: number;
};
export type AspectRow = { district: string; aspect: string; is_synthetic: boolean; n: number; positive: number; negative: number; neutral: number };
export type TopicRow = { district: string; topic: string; is_synthetic: boolean; n: number; positive: number; negative: number; neutral: number };
export type TopicInfo = { topic: string; name_ar: string; name_en: string; checked: number | null; topic_precision: number | null; polarity_accuracy: number | null; shown_in_app: boolean; note: string | null };
export type Quote = { district: string; cafe: string; stars: number; aspect?: string | null; sentiment: string; text: string; topic?: string | null; kind?: "like" | "complaint" | null };
export type InsightRow = { district: string; kind: "like" | "complaint"; rank: number; topic: string; n: number; positive: number; negative: number; is_synthetic: boolean };
export type Metrics = {
  model_comparison: { model: string; cv: string; roc_auc: number; pr_auc: number }[];
  temporal: { score: string; auc: number; ci_low: number; ci_high: number }[];
  by_type: { type: string; spatial_auc: number; ci_low: number; ci_high: number }[];
  shap: { feature: string; mean_abs_shap: number }[];
  nlp: { task: string; config: string; macro_f1: number; accuracy: number; posneg_macro_f1: number | null }[];
  closure?: { score: string; auc_open_vs_closed: number }[];
};
export type Data = {
  source: "live" | "snapshot";
  geo: GeoJSON.FeatureCollection;
  districts: Map<string, District>;
  cells: Cell[];
  cafes: Cafe[];
  aspects: AspectRow[];
  quotes: Quote[];
  topics: TopicRow[];
  topicInfo: TopicInfo[];
  insights: InsightRow[];
  meta: Record<string, string>;
  metrics: Metrics;
};

const URL_ = import.meta.env.VITE_SUPABASE_URL as string | undefined;
const KEY = import.meta.env.VITE_SUPABASE_ANON_KEY as string | undefined;

export const parseReasons = (s: string | null | undefined): Reason[] =>
  !s ? [] : s.split("|").filter(Boolean).map((x) => { const [f, v] = x.split(":"); return { f, v: +v }; });

async function json<T>(path: string): Promise<T> {
  const r = await fetch(path);
  if (!r.ok) throw new Error(path + " " + r.status);
  return r.json();
}

async function rest(table: string, select = "*", total?: number): Promise<Record<string, unknown>[]> {
  const page = 1000;
  const get = async (off: number) => {
    const r = await fetch(`${URL_}/rest/v1/${table}?select=${select}&limit=${page}&offset=${off}`, {
      headers: { apikey: KEY!, Authorization: `Bearer ${KEY}` },
    });
    if (!r.ok) throw new Error(table + " " + r.status);
    return (await r.json()) as Record<string, unknown>[];
  };
  if (!total) {
    const out: Record<string, unknown>[] = [];
    for (let off = 0; ; off += page) { const b = await get(off); out.push(...b); if (b.length < page) break; }
    return out;
  }
  const parts = await Promise.all(Array.from({ length: Math.ceil(total / page) + 1 }, (_, i) => get(i * page)));
  return parts.flat();
}

const withTimeout = <T,>(p: Promise<T>, ms: number) =>
  Promise.race([p, new Promise<T>((_, rej) => setTimeout(() => rej(new Error("timeout")), ms))]);

type Packed = { cols: string[]; rows: unknown[][] };
const unpack = (p: Packed) => p.rows.map((r) => Object.fromEntries(p.cols.map((c, i) => [c, r[i]])));

function toCell(o: Record<string, unknown>): Cell {
  return {
    h3: o.h3 as string, district: (o.district as string) ?? "", lat: +(o.lat as number), lon: +(o.lon as number),
    suitability: +(o.suitability as number) || 0, rank_pct: +(o.rank_pct as number) || 0,
    p_drive: +(o.p_drive as number) || 0, p_study: +(o.p_study as number) || 0, p_seating: +(o.p_seating as number) || 0,
    cafes: +(o.cafes as number) || 0, pop: +(o.pop as number) || 0,
    pos: parseReasons(o.reasons_pos as string), neg: parseReasons(o.reasons_neg as string),
  };
}
function toCafe(o: Record<string, unknown>): Cafe {
  return {
    id: o.cafe_id as number, name: (o.name as string) ?? "", district: (o.district as string) ?? "", lat: +(o.lat as number), lon: +(o.lon as number),
    place_id: (o.place_id as string) ?? null, types: ((o.types as string) || "").split(",").filter(Boolean),
    rating: o.rating == null ? null : +(o.rating as number), reviews: o.reviews_count == null ? null : +(o.reviews_count as number),
  };
}

function buildDistricts(geo: GeoJSON.FeatureCollection, overview: Record<string, unknown>[], web: Record<string, unknown>[]) {
  const ov = new Map(overview.map((r) => [r.name as string, r]));
  const wd = new Map(web.map((r) => [r.name as string, r]));
  const out = new Map<string, District>();
  for (const f of geo.features) {
    const p = f.properties as Record<string, unknown>;
    const name = p.name as string;
    const o = ov.get(name) ?? {};
    const w = wd.get(name) ?? {};
    const num = (v: unknown) => (v == null ? undefined : +(v as number));
    const d: District = {
      name, name_en: (p.name_en as string) || districtEn(name), km2: num(p.km2) ?? null, scored: ov.has(name),
      cells: num(o.cells), suitability: num(o.suitability), suitability_pct: num(o.suitability_pct), cafes: num(o.cafes),
      saturation: o.saturation as string, saturation_si: num(o.saturation_si), lat: num(o.lat), lon: num(o.lon),
      rent_sar_m2_year: num(o.rent_sar_m2_year), rent_source: o.rent_source as string,
      pos: parseReasons(w.reasons_pos as string), neg: parseReasons(w.reasons_neg as string),
      pct_drive: num(w.pct_drive), pct_study: num(w.pct_study), pct_seating: num(w.pct_seating),
      n_drive: num(w.n_drive), n_study: num(w.n_study), n_seating: num(w.n_seating), n_quick: num(w.n_quick), n_typed: num(w.n_typed),
      rating_mean: num(w.rating_mean), rating_n: num(w.rating_n),
    };
    out.set(name, d);
    f.properties = { ...p, scored: d.scored, pct: d.suitability_pct ?? null };
  }
  return out;
}

async function loadLive(geo: GeoJSON.FeatureCollection, metaSnap: { metrics: Metrics }) {
  if (!URL_ || !KEY) throw new Error("no supabase config");
  const [overview, web, cells, cafes, aspects, quotes, meta, topics, topicInfo, insights] = await Promise.all([
    rest("v_district_overview"), rest("web_districts"), rest("web_cells", "*", 7900), rest("web_cafes", "*", 4300),
    rest("web_review_aspects"), rest("web_review_quotes", "district,cafe,stars,sentiment,text,topic,kind"), rest("pipeline_meta"),
    rest("web_review_topics"), rest("web_topic_info"), rest("web_review_insights"),
  ]);
  if (cells.length < 1000) throw new Error("web layer not loaded");
  return {
    source: "live" as const, geo, districts: buildDistricts(geo, overview, web),
    cells: cells.map(toCell), cafes: cafes.map(toCafe),
    aspects: aspects as unknown as AspectRow[], quotes: quotes as unknown as Quote[],
    topics: topics as unknown as TopicRow[], topicInfo: topicInfo as unknown as TopicInfo[], insights: insights as unknown as InsightRow[],
    meta: Object.fromEntries(meta.map((r) => [r.key as string, r.value as string])), metrics: metaSnap.metrics,
  };
}

async function loadSnapshot(geo: GeoJSON.FeatureCollection, metaSnap: { meta: Record<string, string>; metrics: Metrics }) {
  const [cells, cafes, reviews] = await Promise.all([
    json<Packed>("/data/cells.json"), json<Packed>("/data/cafes.json"), json<{ aspects: AspectRow[]; quotes: Quote[]; topics: TopicRow[]; topic_info: TopicInfo[]; insights: InsightRow[] }>("/data/reviews.json"),
  ]);
  const props = geo.features.map((f) => f.properties as Record<string, unknown>);
  return {
    source: "snapshot" as const, geo, districts: buildDistricts(geo, props.filter((p) => p.cells != null), props),
    cells: unpack(cells).map(toCell), cafes: unpack(cafes).map(toCafe),
    aspects: reviews.aspects, quotes: reviews.quotes, topics: reviews.topics ?? [], topicInfo: reviews.topic_info ?? [], insights: reviews.insights ?? [],
    meta: metaSnap.meta, metrics: metaSnap.metrics,
  };
}

let cache: Promise<Data> | null = null;
export function loadData(): Promise<Data> {
  if (cache) return cache;
  cache = (async () => {
    const [geo, metaSnap] = await Promise.all([
      json<GeoJSON.FeatureCollection>("/data/districts.geojson"), json<{ meta: Record<string, string>; metrics: Metrics }>("/data/meta.json"),
    ]);
    try {
      return await withTimeout(loadLive(structuredClone(geo), metaSnap), 9000);
    } catch (e) {
      console.info("[data] using snapshot:", (e as Error).message);
      return loadSnapshot(geo, metaSnap);
    }
  })();
  return cache;
}

// ---- helpers ----
export function haversine(a: { lat: number; lon: number }, b: { lat: number; lon: number }) {
  const R = 6371000, toR = Math.PI / 180;
  const dLat = (b.lat - a.lat) * toR, dLon = (b.lon - a.lon) * toR;
  const s = Math.sin(dLat / 2) ** 2 + Math.cos(a.lat * toR) * Math.cos(b.lat * toR) * Math.sin(dLon / 2) ** 2;
  return 2 * R * Math.asin(Math.sqrt(s));
}
export const mapsLink = (lat: number, lon: number) => `https://www.google.com/maps/search/?api=1&query=${lat.toFixed(6)},${lon.toFixed(6)}`;
export const cafeLink = (c: Cafe) => c.place_id
  ? `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(c.name)}&query_place_id=${c.place_id}`
  : mapsLink(c.lat, c.lon);
