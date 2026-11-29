import { cellToBoundary } from "h3-js";
import { useEffect, useRef } from "react";
import type { Cell } from "../lib/data";

const css = (v: string) => getComputedStyle(document.documentElement).getPropertyValue(v).trim();

/** Jeddah drawn from the model's own cells: every built-up hexagon, coloured by suitability, revealed as a ripple. */
export default function HexCity({ cells, highlight = [], labels = [] }: { cells: Cell[]; highlight?: string[]; labels?: { name: string; lat: number; lon: number }[] }) {
  const ref = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const cv = ref.current;
    if (!cv || !cells.length) return;
    const ctx = cv.getContext("2d")!;
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    let raf = 0, t0 = 0, w = 0, h = 0, dpr = 1;
    const polys = cells.map((c) => ({ c, b: cellToBoundary(c.h3) }));
    const lats = cells.map((c) => c.lat), lons = cells.map((c) => c.lon);
    const [minLa, maxLa, minLo, maxLo] = [Math.min(...lats), Math.max(...lats), Math.min(...lons), Math.max(...lons)];
    const kx = Math.cos((21.55 * Math.PI) / 180);
    const cLat = 21.53, cLon = 39.18;
    const maxD = Math.max(...cells.map((c) => Math.hypot(c.lat - cLat, (c.lon - cLon) * kx)));
    const hi = new Set(highlight);
    let colors: string[] = [], line = "", ink = "", accent = "", paper = "";
    let cache: HTMLCanvasElement | null = null, cacheKey = "";

    const readTheme = () => {
      colors = ["--seq-0", "--seq-1", "--seq-2", "--seq-3", "--seq-4", "--seq-5"].map(css);
      line = css("--line-2"); ink = css("--ink"); accent = css("--accent"); paper = css("--paper");
    };
    const size = () => {
      const r = cv.getBoundingClientRect(); dpr = Math.min(2, window.devicePixelRatio || 1);
      w = r.width; h = r.height; cv.width = w * dpr; cv.height = h * dpr;
    };
    readTheme(); size();

    const proj = () => {
      const spanX = (maxLo - minLo) * kx, spanY = maxLa - minLa;
      const s = Math.min((w * 0.9) / spanX, (h * 0.94) / spanY);
      const ox = (w - spanX * s) / 2, oy = (h - spanY * s) / 2;
      return (la: number, lo: number) => [ox + (lo - minLo) * kx * s, oy + (maxLa - la) * s] as const;
    };
    const color = (p: number) => colors[Math.min(5, Math.floor(Math.pow(p, 0.7) * 6))];

    const draw = (now: number) => {
      if (!t0) t0 = now;
      const t = reduce ? 99 : (now - t0) / 1000;
      const P = proj();
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, w, h);
      const done = t > 2.6;
      if (done && cache && cacheKey === `${w}x${h}|${colors[3]}`) {
        ctx.drawImage(cache, 0, 0, w, h);
      } else for (const { c, b } of polys) {
        const d = Math.hypot(c.lat - cLat, (c.lon - cLon) * kx) / maxD;
        const k = Math.max(0, Math.min(1, (t * 0.75 - d * 1.4) * 2.2));
        if (k <= 0) continue;
        ctx.beginPath();
        b.forEach(([la, lo], i) => { const [x, y] = P(la, lo); if (i) ctx.lineTo(x, y); else ctx.moveTo(x, y); });
        ctx.closePath();
        ctx.globalAlpha = k;
        ctx.fillStyle = k < 1 ? line : color(c.suitability);
        ctx.fill();
      }
      ctx.globalAlpha = 1;
      if (done && cacheKey !== `${w}x${h}|${colors[3]}`) {
        cache = document.createElement("canvas"); cache.width = cv.width; cache.height = cv.height;
        cache.getContext("2d")!.drawImage(cv, 0, 0);
        cacheKey = `${w}x${h}|${colors[3]}`;
      }
      // highlighted cells: the best spots, with a soft breathing ring
      const pulse = (Math.sin(t * 2.2) + 1) / 2;
      for (const { c } of polys) {
        if (!hi.has(c.h3) || t < 2.2) continue;
        const [x, y] = P(c.lat, c.lon);
        ctx.beginPath(); ctx.arc(x, y, 6 + pulse * 6, 0, Math.PI * 2);
        ctx.strokeStyle = accent; ctx.globalAlpha = 0.9 - pulse * 0.6; ctx.lineWidth = 1.6; ctx.stroke();
        ctx.globalAlpha = 1; ctx.beginPath(); ctx.arc(x, y, 3, 0, Math.PI * 2); ctx.fillStyle = accent; ctx.fill();
      }
      if (t > 2.4) {
        ctx.globalAlpha = Math.min(1, (t - 2.4) * 1.5);
        ctx.font = `500 11px "IBM Plex Mono", monospace`; ctx.fillStyle = ink; ctx.textAlign = "left";
        // labels stacked in a column east of the city (the sea is west), each with a leader line
        const pts = labels.map((l) => P(l.lat, l.lon));
        const colX = Math.min(w - 120, Math.max(...pts.map((p) => p[0])) + 70);
        const order = pts.map((p, i) => ({ p, i })).sort((a, b) => a.p[1] - b.p[1]);
        const y0 = Math.min(...pts.map((p) => p[1])) - 40;
        ctx.font = `600 12px "IBM Plex Sans Arabic", "Inter", sans-serif`;
        order.forEach(({ p: [x, y], i }, k) => {
          const ly = y0 + k * 30;
          ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(colX - 10, ly); ctx.lineTo(colX - 2, ly);
          ctx.strokeStyle = ink; ctx.globalAlpha = Math.min(1, (t - 2.4) * 1.5) * 0.6; ctx.lineWidth = 0.8; ctx.stroke();
          ctx.globalAlpha = Math.min(1, (t - 2.4) * 1.5);
          ctx.lineWidth = 5; ctx.strokeStyle = paper; ctx.lineJoin = "round";
          ctx.strokeText(labels[i].name, colX + 2, ly + 4);
          ctx.fillStyle = ink; ctx.fillText(labels[i].name, colX + 2, ly + 4);
        });
        ctx.globalAlpha = 1;
      }
      if (!reduce) raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    const onResize = () => size();
    const onTheme = () => readTheme();
    window.addEventListener("resize", onResize);
    window.addEventListener("themechange", onTheme);
    const mq = window.matchMedia("(prefers-color-scheme: dark)"); mq.addEventListener("change", onTheme);
    return () => { cancelAnimationFrame(raf); window.removeEventListener("resize", onResize); window.removeEventListener("themechange", onTheme); mq.removeEventListener("change", onTheme); };
  }, [cells, highlight, labels]);

  return <canvas ref={ref} aria-label="Jeddah suitability map" role="img" />;
}
