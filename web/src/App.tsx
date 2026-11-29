import { AnimatePresence, motion } from "framer-motion";
import { createContext, lazy, Suspense, useContext, useEffect, useState } from "react";
import { Route, Routes, useLocation } from "react-router-dom";
import Footer from "./components/Footer";
import Nav from "./components/Nav";
import CoffeeCup from "./components/CoffeeCup";
import { loadData, type Data } from "./lib/data";
import { useI18n } from "./lib/i18n";
import { apiHealth } from "./lib/nlp";
import Home from "./pages/Home";

const Analyze = lazy(() => import("./pages/Analyze"));
const Explore = lazy(() => import("./pages/Explore"));
const Model = lazy(() => import("./pages/Model"));

type AppState = { data: Data | null; error: string | null; live: boolean };
const Ctx = createContext<AppState>({ data: null, error: null, live: false });
export const useApp = () => useContext(Ctx);

export function Loader({ label }: { label?: string }) {
  const { t } = useI18n();
  return (
    <div className="brewing" role="status">
      <div>
        <div className="cup"><CoffeeCup fill={0.7} brewing /></div>
        <p className="mono muted" style={{ marginTop: 14 }}>{label ?? t("loading")}</p>
      </div>
    </div>
  );
}

export default function App() {
  const loc = useLocation();
  const [state, setState] = useState<AppState>({ data: null, error: null, live: false });

  useEffect(() => {
    loadData().then((data) => setState((s) => ({ ...s, data }))).catch((e) => setState((s) => ({ ...s, error: String(e) })));
    apiHealth().then((live) => setState((s) => ({ ...s, live })));
  }, []);

  useEffect(() => { window.scrollTo({ top: 0, behavior: "instant" as ScrollBehavior }); }, [loc.pathname]);

  // smooth scrolling everywhere except the full-screen map
  useEffect(() => {
    if (loc.pathname.startsWith("/explore") || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    let lenis: { raf: (t: number) => void; destroy: () => void } | null = null, id = 0;
    import("lenis").then(({ default: Lenis }) => {
      lenis = new Lenis({ duration: 1.1, smoothWheel: true });
      const loop = (t: number) => { lenis?.raf(t); id = requestAnimationFrame(loop); };
      id = requestAnimationFrame(loop);
    });
    return () => { cancelAnimationFrame(id); lenis?.destroy(); };
  }, [loc.pathname]);

  const bare = loc.pathname.startsWith("/explore");
  return (
    <Ctx.Provider value={state}>
      <Nav />
      <AnimatePresence mode="wait">
        <motion.main
          key={loc.pathname}
          initial={{ opacity: 0, y: 14 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: -8 }}
          transition={{ duration: 0.45, ease: [0.22, 1, 0.36, 1] }}
        >
          <Suspense fallback={<Loader />}>
            <Routes location={loc}>
              <Route path="/" element={<Home />} />
              <Route path="/analyze" element={<Analyze />} />
              <Route path="/explore" element={<Explore />} />
              <Route path="/model" element={<Model />} />
              <Route path="*" element={<Home />} />
            </Routes>
          </Suspense>
        </motion.main>
      </AnimatePresence>
      {!bare && <Footer />}
    </Ctx.Provider>
  );
}
