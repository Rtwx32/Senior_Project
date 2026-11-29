# CAFÉ.md — website

The project's public site: https://jeddah-cafes.netlify.app (React + Vite + TypeScript, Arabic/English, light/dark).

- **Data:** reads the Supabase tables live with the anon key (read-only, RLS); falls back to `public/data/*.json`,
  which `python db/build_web_layer.py` exports from the same tables.
- **Models:** the recommender in `src/lib/recommend.ts` follows `pilot/08_recommend.py`; SHAP reasons, per-type scores
  and review topics are pre-computed by the pipeline. The saved TF-IDF review models run in the browser
  (`src/lib/nlp.ts`); MARBERT and live SHAP come from `api/main.py` when the site runs locally.

```bash
npm install
# .env.local (not committed): VITE_SUPABASE_URL=https://<project>.supabase.co  VITE_SUPABASE_ANON_KEY=<anon key>
npm run dev        # http://localhost:5173 (start the API too for the live badge)
npm run build      # dist/ -> Netlify (project jeddah-cafes, deployed by uploading a zip of dist)
```
