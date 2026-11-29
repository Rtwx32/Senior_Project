import { cellToBoundary } from "h3-js";
import maplibregl, { type GeoJSONSource, type Map as MLMap } from "maplibre-gl";
import { forwardRef, useEffect, useImperativeHandle, useMemo, useRef, useState } from "react";
import { cafeLink, type Cafe, type Cell, type Data } from "../lib/data";
import { useI18n } from "../lib/i18n";

export type SpotPin = { lat: number; lon: number; label: string; title: string; href: string };
export type MapHandle = { image: () => string | null; flyTo: (lat: number, lon: number, zoom?: number) => void };
type Props = {
  data: Data;
  layers: { suit: boolean; cafes: boolean; districts: boolean };
  ranked?: string[];               // districts to outline, in rank order
  selected?: string | null;
  spots?: SpotPin[];
  typeFilter?: string | null;      // colour cafés of this type only
  onPick?: (lat: number, lon: number) => void;
  onDistrict?: (name: string) => void;
  fitTo?: string[] | null;
};

const css = (v: string) => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
const isDark = () => document.documentElement.dataset.theme === "dark" || (!document.documentElement.dataset.theme && matchMedia("(prefers-color-scheme: dark)").matches);
const STYLE = (dark: boolean) => `https://basemaps.cartocdn.com/gl/${dark ? "dark-matter" : "positron"}-gl-style/style.json`;

function bboxOf(geo: GeoJSON.FeatureCollection, names: string[]) {
  let b: [number, number, number, number] | null = null;
  const walk = (c: unknown): void => {
    if (typeof (c as number[])[0] === "number") {
      const [x, y] = c as number[];
      b = b ? [Math.min(b[0], x), Math.min(b[1], y), Math.max(b[2], x), Math.max(b[3], y)] : [x, y, x, y];
    } else (c as unknown[]).forEach(walk);
  };
  for (const f of geo.features) if (names.includes((f.properties as { name: string }).name)) walk((f.geometry as GeoJSON.Polygon).coordinates);
  return b;
}

export default forwardRef<MapHandle, Props>(function MapView({ data, layers, ranked = [], selected, spots = [], typeFilter, onPick, onDistrict, fitTo }, ref) {
  const el = useRef<HTMLDivElement>(null);
  const map = useRef<MLMap | null>(null);
  const markers = useRef<maplibregl.Marker[]>([]);
  const { lang } = useI18n();
  const [ready, setReady] = useState(0);
  const cb = useRef({ onPick, onDistrict });
  cb.current = { onPick, onDistrict };

  const cellsGeo = useMemo<GeoJSON.FeatureCollection>(() => ({
    type: "FeatureCollection",
    features: data.cells.map((c: Cell) => ({ type: "Feature", properties: { s: c.suitability, h3: c.h3, d: c.district }, geometry: { type: "Polygon", coordinates: [cellToBoundary(c.h3, true)] } })),
  }), [data.cells]);
  const cafesGeo = useMemo<GeoJSON.FeatureCollection>(() => ({
    type: "FeatureCollection",
    features: data.cafes.map((c: Cafe, i) => ({ type: "Feature", id: i, properties: { i, n: c.name, r: c.rating ?? 0, t: c.types[0]?.replace("?", "") ?? "none", all: c.types.join(",") }, geometry: { type: "Point", coordinates: [c.lon, c.lat] } })),
  }), [data.cafes]);

  useImperativeHandle(ref, () => ({
    image: () => { try { return map.current?.getCanvas().toDataURL("image/png") ?? null; } catch { return null; } },
    flyTo: (lat, lon, zoom = 14) => map.current?.flyTo({ center: [lon, lat], zoom, speed: 1.2, essential: true }),
  }));

  // create the map once; rebuild the style on theme change
  useEffect(() => {
    if (!el.current) return;
    const m = new maplibregl.Map({
      container: el.current, style: STYLE(isDark()), center: [39.18, 21.55], zoom: 10.2, minZoom: 9, maxZoom: 17,
      attributionControl: { compact: true }, preserveDrawingBuffer: true, dragRotate: false, pitchWithRotate: false,
    } as maplibregl.MapOptions);
    m.addControl(new maplibregl.NavigationControl({ showCompass: false }), "bottom-right");
    map.current = m;
    const onStyle = () => setReady((r) => r + 1);
    m.on("style.load", onStyle);
    m.on("click", (e) => {
      const hit = m.queryRenderedFeatures(e.point, { layers: m.getLayer("cafes") ? ["cafes"] : [] });
      if (hit.length) return;
      cb.current.onPick?.(e.lngLat.lat, e.lngLat.lng);
      const d = m.queryRenderedFeatures(e.point, { layers: m.getLayer("d-fill") ? ["d-fill"] : [] })[0];
      if (d) cb.current.onDistrict?.((d.properties as { name: string }).name);
    });
    const theme = () => m.setStyle(STYLE(isDark()));
    window.addEventListener("themechange", theme);
    const mq = matchMedia("(prefers-color-scheme: dark)"); mq.addEventListener("change", theme);
    return () => { window.removeEventListener("themechange", theme); mq.removeEventListener("change", theme); m.remove(); map.current = null; };
  }, []);

  // data layers (re-added on every style load)
  useEffect(() => {
    const m = map.current;
    if (!m || !ready) return;
    if (!m.isStyleLoaded()) { m.once("idle", () => setReady((r) => r + 1)); return; }
    const seq = ["--seq-0", "--seq-1", "--seq-2", "--seq-3", "--seq-4", "--seq-5"].map(css);
    const ink = css("--ink"), accent = css("--accent"), surface = css("--surface");
    // basemap labels: show the chosen language where the tiles have it
    for (const l of m.getStyle().layers ?? []) {
      if (l.type === "symbol" && (l.layout as Record<string, unknown>)?.["text-field"]) {
        m.setLayoutProperty(l.id, "text-field", ["coalesce", ["get", lang === "ar" ? "name:ar" : "name:en"], ["get", "name"]]);
      }
    }
    const firstSymbol = m.getStyle().layers?.find((l) => l.type === "symbol")?.id;
    if (!m.getSource("cells")) m.addSource("cells", { type: "geojson", data: cellsGeo });
    if (!m.getSource("districts")) m.addSource("districts", { type: "geojson", data: data.geo });
    if (!m.getSource("cafes")) m.addSource("cafes", { type: "geojson", data: cafesGeo });
    if (!m.getLayer("cells")) m.addLayer({
      id: "cells", type: "fill", source: "cells",
      paint: {
        "fill-color": ["interpolate", ["linear"], ["^", ["get", "s"], 0.7], 0, seq[0], 0.25, seq[1], 0.45, seq[2], 0.65, seq[3], 0.85, seq[4], 1, seq[5]],
        "fill-opacity": ["interpolate", ["linear"], ["zoom"], 9, 0.8, 12, 0.62, 14, 0.42, 16, 0.28],
        "fill-outline-color": "rgba(0,0,0,0)",
      },
    }, firstSymbol);
    if (!m.getLayer("d-fill")) m.addLayer({ id: "d-fill", type: "fill", source: "districts", paint: { "fill-color": accent, "fill-opacity": ["case", ["==", ["get", "name"], selected ?? ""], 0.08, 0] } }, firstSymbol);
    if (!m.getLayer("d-line")) m.addLayer({ id: "d-line", type: "line", source: "districts", paint: { "line-color": ink, "line-opacity": 0.28, "line-width": 0.7 } }, firstSymbol);
    if (!m.getLayer("d-rank")) m.addLayer({ id: "d-rank", type: "line", source: "districts", filter: ["in", ["get", "name"], ["literal", ranked]], paint: { "line-color": accent, "line-width": ["case", ["==", ["get", "name"], selected ?? ""], 3.4, 2], "line-opacity": 0.95 } });
    if (!m.getLayer("cafes")) m.addLayer({
      id: "cafes", type: "circle", source: "cafes", minzoom: 10,
      paint: {
        "circle-radius": ["interpolate", ["linear"], ["zoom"], 10, 1.8, 13, 3.6, 16, 6.5],
        "circle-color": ["match", ["get", "t"], "drive", css("--t-drive"), "study", css("--t-study"), "seating", css("--t-seating"), "quick", css("--t-quick"), css("--muted")],
        "circle-stroke-color": surface, "circle-stroke-width": ["interpolate", ["linear"], ["zoom"], 10, 0.4, 14, 1.4],
        "circle-opacity": 0.92,
      },
    });
    m.setLayoutProperty("cells", "visibility", layers.suit ? "visible" : "none");
    m.setLayoutProperty("cafes", "visibility", layers.cafes ? "visible" : "none");
    m.setLayoutProperty("d-line", "visibility", layers.districts ? "visible" : "none");
    m.setFilter("d-rank", ["in", ["get", "name"], ["literal", ranked]]);
    m.setPaintProperty("d-rank", "line-width", ["case", ["==", ["get", "name"], selected ?? ""], 3.4, 2]);
    m.setPaintProperty("d-fill", "fill-opacity", ["case", ["==", ["get", "name"], selected ?? ""], 0.1, 0]);
    m.setFilter("cafes", typeFilter ? ["in", typeFilter, ["get", "all"]] : null);
    (m.getSource("cells") as GeoJSONSource).setData(cellsGeo);
  }, [ready, layers.suit, layers.cafes, layers.districts, ranked, selected, typeFilter, cellsGeo, cafesGeo, data.geo, lang]);

  // café popups
  useEffect(() => {
    const m = map.current; if (!m || !ready) return;
    const enter = () => (m.getCanvas().style.cursor = "pointer");
    const leave = () => (m.getCanvas().style.cursor = "");
    const click = (e: maplibregl.MapLayerMouseEvent) => {
      const f = e.features?.[0]; if (!f) return;
      const c = data.cafes[(f.properties as { i: number }).i];
      const html = `<div style="min-width:180px"><b style="font-family:var(--f-display)">${c.name.replace(/</g, "&lt;")}</b><div style="font-size:.82rem;color:var(--muted);margin:2px 0 6px">${c.district}</div>${c.rating ? `<div><span class="stars">★</span> <b>${c.rating.toFixed(1)}</b> <span style="color:var(--muted);font-size:.8rem">(${c.reviews ?? 0})</span></div>` : ""}<a href="${cafeLink(c)}" target="_blank" rel="noopener" style="font-size:.82rem;color:var(--accent-ink)">Google Maps ↗</a></div>`;
      new maplibregl.Popup({ offset: 8, closeButton: false }).setLngLat([c.lon, c.lat]).setHTML(html).addTo(m);
    };
    m.on("mouseenter", "cafes", enter); m.on("mouseleave", "cafes", leave); m.on("click", "cafes", click);
    return () => { m.off("mouseenter", "cafes", enter); m.off("mouseleave", "cafes", leave); m.off("click", "cafes", click); };
  }, [ready, data.cafes]);

  // spot + district label markers
  useEffect(() => {
    const m = map.current; if (!m) return;
    markers.current.forEach((x) => x.remove()); markers.current = [];
    ranked.forEach((name, i) => {
      const d = data.districts.get(name); if (!d?.lat || !d.lon) return;
      const node = document.createElement("div"); node.className = "district-label";
      node.textContent = `${i + 1} · ${lang === "en" && d.name_en ? d.name_en : d.name}`;
      node.style.opacity = selected && selected !== name ? ".55" : "1";
      node.onclick = () => cb.current.onDistrict?.(name);
      markers.current.push(new maplibregl.Marker({ element: node, anchor: "bottom", offset: [0, -6] }).setLngLat([d.lon, d.lat]).addTo(m));
    });
    spots.forEach((s) => {
      const node = document.createElement("a"); node.className = "spot-marker"; node.textContent = s.label;
      node.href = s.href; node.target = "_blank"; node.rel = "noopener"; node.title = s.title;
      markers.current.push(new maplibregl.Marker({ element: node }).setLngLat([s.lon, s.lat]).addTo(m));
    });
  }, [ranked, spots, selected, data.districts, lang]);

  // camera
  useEffect(() => {
    const m = map.current; if (!m || !fitTo?.length) return;
    const b = bboxOf(data.geo, fitTo);
    if (b) m.fitBounds([[b[0], b[1]], [b[2], b[3]]], { padding: { top: 70, bottom: 70, left: 60, right: 60 }, maxZoom: 13.4, duration: 1400 });
  }, [fitTo, data.geo]);

  return <div ref={el} className="map" />;
});
