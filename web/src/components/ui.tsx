import { animate, motion, useInView, type Variants } from "framer-motion";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { useI18n } from "../lib/i18n";

const ease = [0.22, 1, 0.36, 1] as const;

export function Reveal({ children, delay = 0, y = 26, className, as = "div" }: { children: ReactNode; delay?: number; y?: number; className?: string; as?: "div" | "section" | "li" }) {
  const M = motion[as];
  return (
    <M className={className} initial={{ opacity: 0, y }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true, margin: "-60px" }} transition={{ duration: 0.9, ease, delay }}>
      {children}
    </M>
  );
}

const lineV: Variants = { hidden: { y: "105%" }, show: (i: number) => ({ y: "0%", transition: { duration: 1.05, ease, delay: 0.08 * i } }) };
/** Headline whose lines slide up from a mask, the editorial way. */
export function SplitLines({ lines, className }: { lines: ReactNode[]; className?: string }) {
  return (
    <span className={className} style={{ display: "block" }}>
      {lines.map((l, i) => (
        <span key={i} style={{ display: "block", overflow: "hidden", paddingBottom: ".08em" }}>
          <motion.span style={{ display: "block" }} variants={lineV} custom={i} initial="hidden" animate="show">{l}</motion.span>
        </span>
      ))}
    </span>
  );
}

export function Counter({ to, decimals = 0, duration = 1.8, prefix = "", suffix = "" }: { to: number; decimals?: number; duration?: number; prefix?: string; suffix?: string }) {
  const ref = useRef<HTMLSpanElement>(null);
  const inView = useInView(ref, { once: true, margin: "-40px" });
  const { fmt } = useI18n();
  const [v, setV] = useState(0);
  useEffect(() => {
    if (!inView) return;
    const c = animate(0, to, { duration, ease: [0.16, 1, 0.3, 1], onUpdate: setV });
    return () => c.stop();
  }, [inView, to, duration]);
  return <span ref={ref} className="num">{prefix}{fmt(v, decimals)}{suffix}</span>;
}

export function ScoreRing({ value, size = 58 }: { value: number; size?: number }) {
  const r = size / 2 - 5, C = 2 * Math.PI * r;
  return (
    <div className="score-ring" style={{ width: size, height: size }}>
      <svg width={size} height={size}>
        <circle cx={size / 2} cy={size / 2} r={r} stroke="var(--line)" strokeWidth="5" fill="none" />
        <motion.circle cx={size / 2} cy={size / 2} r={r} stroke="var(--accent)" strokeWidth="5" fill="none" strokeLinecap="round"
          strokeDasharray={C} initial={{ strokeDashoffset: C }} animate={{ strokeDashoffset: C * (1 - value) }} transition={{ duration: 1.4, ease, delay: 0.2 }} />
      </svg>
      <b>{Math.round(value * 100)}</b>
    </div>
  );
}

export function Stars({ v }: { v: number }) {
  const full = Math.round(v);
  return <span className="stars" aria-label={`${v} / 5`}>{"★".repeat(full)}<span style={{ opacity: .25 }}>{"★".repeat(5 - full)}</span></span>;
}

/** Horizontal bars with optional CI whiskers and a hover tooltip. One measure, one axis. */
export function HBars({ rows, max = 1, min = 0, color = "var(--ink)", fmt = (v: number) => v.toFixed(3), highlight }: {
  rows: { label: string; value: number; lo?: number; hi?: number; note?: string }[]; max?: number; min?: number; color?: string; fmt?: (v: number) => string; highlight?: (i: number) => boolean;
}) {
  const [tip, setTip] = useState<{ x: number; y: number; text: string } | null>(null);
  const pos = (v: number) => `${Math.max(0, Math.min(100, ((v - min) / (max - min)) * 100))}%`;
  return (
    <div className="chart" onMouseLeave={() => setTip(null)}>
      {rows.map((r, i) => (
        <motion.div key={r.label} className="hbar" initial={{ opacity: 0, x: 12 }} whileInView={{ opacity: 1, x: 0 }} viewport={{ once: true }} transition={{ duration: .6, ease, delay: i * .05 }}
          onMouseMove={(e) => setTip({ x: e.clientX + 14, y: e.clientY + 14, text: `${r.label}: ${fmt(r.value)}${r.lo != null ? ` (95% CI ${fmt(r.lo)}–${fmt(r.hi!)})` : ""}${r.note ? ` · ${r.note}` : ""}` })}>
          <span style={{ fontWeight: highlight?.(i) ? 700 : 400 }}>{r.label}</span>
          <div className="track">
            <motion.i style={{ background: highlight && !highlight(i) ? "var(--line-2)" : color }} initial={{ width: 0 }} whileInView={{ width: pos(r.value) }} viewport={{ once: true }} transition={{ duration: 1.1, ease, delay: .15 + i * .05 }} />
            {r.lo != null && <span className="ci" style={{ insetInlineStart: pos(r.lo), width: `calc(${pos(r.hi!)} - ${pos(r.lo)})` }} />}
          </div>
          <b className="num" style={{ fontSize: ".86rem" }}>{fmt(r.value)}</b>
        </motion.div>
      ))}
      {tip && <div className="tip" style={{ left: tip.x, top: tip.y }}>{tip.text}</div>}
    </div>
  );
}
