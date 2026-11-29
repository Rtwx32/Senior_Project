import { useEffect, useState } from "react";
import { NavLink, Link, useLocation } from "react-router-dom";
import { useI18n } from "../lib/i18n";

export function Brand() {
  return (
    <Link to="/" className="brand" aria-label="CAFÉ.md">
      <span className="brand-mark" aria-hidden>
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none">
          <path d="M4 9h12v4a6 6 0 0 1-12 0V9Z" fill="currentColor" />
          <path d="M16 10.5h1.5a2.5 2.5 0 0 1 0 5H16" stroke="currentColor" strokeWidth="1.8" />
          <circle cx="18.5" cy="4.5" r="2" fill="var(--accent)" />
        </svg>
      </span>
      <span>CAF<span style={{ letterSpacing: 0 }}>É</span><b>.</b>md</span>
    </Link>
  );
}

export default function Nav() {
  const { t, lang, setLang } = useI18n();
  const [scrolled, setScrolled] = useState(false);
  const [open, setOpen] = useState(false);
  const [theme, setTheme] = useState<string | null>(() => { try { return localStorage.getItem("theme"); } catch { return null; } });
  const loc = useLocation();

  useEffect(() => {
    const on = () => setScrolled(window.scrollY > 12);
    on(); window.addEventListener("scroll", on, { passive: true });
    return () => window.removeEventListener("scroll", on);
  }, []);
  useEffect(() => setOpen(false), [loc.pathname]);
  useEffect(() => {
    if (theme) document.documentElement.dataset.theme = theme; else delete document.documentElement.dataset.theme;
    try { if (theme) localStorage.setItem("theme", theme); else localStorage.removeItem("theme"); } catch { /* ignore */ }
    window.dispatchEvent(new Event("themechange"));
  }, [theme]);

  const dark = theme === "dark" || (!theme && window.matchMedia("(prefers-color-scheme: dark)").matches);
  return (
    <header className={"nav" + (scrolled || loc.pathname !== "/" ? " scrolled" : "")}>
      <div className="wrap">
        <Brand />
        <nav className={"nav-links" + (open ? " open" : "")} aria-label="main">
          <NavLink to="/" end>{t("nav_home")}</NavLink>
          <NavLink to="/explore">{t("nav_explore")}</NavLink>
          <NavLink to="/model">{t("nav_model")}</NavLink>
          <NavLink to="/analyze">{t("nav_analyze")}</NavLink>
        </nav>
        <div className="nav-tools">
          <button className="icon-btn lang-btn" onClick={() => setLang(lang === "ar" ? "en" : "ar")} aria-label="language">
            {lang === "ar" ? "EN" : "ع"}
          </button>
          <button className="icon-btn" onClick={() => setTheme(dark ? "light" : "dark")} aria-label="theme">
            {dark ? (
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8"><circle cx="12" cy="12" r="4.5" /><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" /></svg>
            ) : (
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8"><path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5Z" /></svg>
            )}
          </button>
          <button className="icon-btn menu-btn" onClick={() => setOpen(!open)} aria-label="menu" aria-expanded={open}>
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8"><path d={open ? "M6 6l12 12M18 6 6 18" : "M4 8h16M4 16h16"} /></svg>
          </button>
        </div>
      </div>
    </header>
  );
}
