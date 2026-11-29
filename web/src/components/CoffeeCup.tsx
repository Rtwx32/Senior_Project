import { motion } from "framer-motion";
import { useId } from "react";

/** Line-art cup. `fill` 0..1 is the coffee level; `brewing` adds a drip stream and loops the pour. */
export default function CoffeeCup({ fill = 0.72, brewing = false, steam = true, stroke = "var(--ink)", coffee = "#6B3A22" }: { fill?: number; brewing?: boolean; steam?: boolean; stroke?: string; coffee?: string }) {
  const id = useId().replace(/:/g, "");
  const top = 92, bottom = 168; // inner cup y-range
  const level = bottom - (bottom - top) * fill;
  return (
    <svg viewBox="0 0 240 230" fill="none" aria-hidden>
      <defs>
        <clipPath id={`cup-${id}`}>
          <path d="M52 88h124v34c0 36-27.8 52-62 52s-62-16-62-52V88Z" />
        </clipPath>
        <linearGradient id={`cof-${id}`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#B07A4F" />
          <stop offset=".18" stopColor={coffee} />
          <stop offset="1" stopColor="#3B1E10" />
        </linearGradient>
      </defs>

      {steam && [0, 1, 2].map((i) => (
        <motion.path
          key={i}
          d={`M${92 + i * 22} 74c-10-12 10-18 0-32s8-20 2-30`}
          stroke={stroke} strokeWidth="2.4" strokeLinecap="round" opacity={0.55}
          initial={{ pathLength: 0, opacity: 0, y: 6 } as never}
          animate={{ pathLength: [0, 1, 1], opacity: [0, 0.55, 0], y: [6, -4, -14] } as never}
          transition={{ duration: 3.2, repeat: Infinity, delay: i * 0.8, ease: "easeInOut" }}
        />
      ))}

      {brewing && (
        <motion.rect x="112" width="4" rx="2" fill={coffee}
          initial={{ y: 0, height: 0 }} animate={{ y: [0, 0, 88], height: [0, 96, 0] }}
          transition={{ duration: 2.4, repeat: Infinity, ease: "easeInOut" }} />
      )}

      <g clipPath={`url(#cup-${id})`}>
        <motion.g
          initial={{ y: bottom - top + 10 }}
          animate={brewing ? { y: [bottom - top + 10, level - top, level - top, bottom - top + 10] } : { y: level - top }}
          transition={brewing ? { duration: 4.8, times: [0, .55, .85, 1], repeat: Infinity, ease: "easeInOut" } : { duration: 1.8, ease: [0.22, 1, 0.36, 1], delay: 0.3 }}
        >
          <motion.path
            d="M0 92c20 0 20-6 40-6s20 6 40 6 20-6 40-6 20 6 40 6 20-6 40-6 20 6 40 6 20-6 40-6v120H0Z"
            fill={`url(#cof-${id})`}
            animate={{ x: [0, -80] }} transition={{ duration: 3, repeat: Infinity, ease: "linear" }}
          />
          <ellipse cx="114" cy="96" rx="20" ry="3" fill="#E9C9A6" opacity=".35" />
        </motion.g>
      </g>

      <path d="M52 88h124v34c0 36-27.8 52-62 52s-62-16-62-52V88Z" stroke={stroke} strokeWidth="4" strokeLinejoin="round" />
      <path d="M176 100h10a18 18 0 0 1 0 36h-14" stroke={stroke} strokeWidth="4" strokeLinecap="round" />
      <path d="M30 192c20 10 148 10 168 0" stroke={stroke} strokeWidth="4" strokeLinecap="round" />
      <path d="M58 186h112" stroke={stroke} strokeWidth="4" strokeLinecap="round" opacity=".35" />
    </svg>
  );
}
