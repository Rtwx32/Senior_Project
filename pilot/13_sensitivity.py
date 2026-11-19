"""Step 13 - sensitivity of the v3 results to the grid resolution and the trade-area σ (plan step 6.2).

Settings (the base is v3 at H3 resolution 9, σ = 1 km):
  σ = 0.75 km and 1.5 km at resolution 9      -> reruns 04, 05, 06
  H3 resolution 8 (~0.74 km² cells), σ = 1 km  -> reruns 03, 04, 05, 06
The trade-area truncation radius follows σ (3σ). Each setting writes to its own folders
(e.g. outputs/tables_v3_sigma750, data/processed_v3_res8), chosen by config.py from H3_RES / TRADE_SIGMA_M.

Compared with the base run:
  spatial AUC of the main model (XGBoost, surroundings only, 4 km blocks)
  district suitability ranking (S_d = mean raw score of the district's best 20% candidate cells, as 08_recommend):
  Spearman correlation and overlap of the top 10 districts. Criterion in the plan: overlap >= 7.
At resolution 8 a district has about 7 times fewer cells, so districts need >= 3 candidate cells instead of 10.

Run from pilot/:  python 13_sensitivity.py [--rerun]
Output: outputs/tables_v3/sensitivity.csv
"""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[1]
EXCLUDE = ("مطار", "ميناء", "صناعي", "صناعية", "حكومي", "عسكري", "المستودعات", "الخمرة")
SETTINGS = [  # name, H3 resolution, σ (m), steps to run
    ("base (res 9, σ 1 km)", 9, 1000, []),
    ("σ 0.75 km", 9, 750, ["04_features.py", "05_model.py", "06_opportunity.py"]),
    ("σ 1.5 km", 9, 1500, ["04_features.py", "05_model.py", "06_opportunity.py"]),
    ("res 8, σ 1 km", 8, 1000, ["03_grid.py", "04_features.py", "05_model.py", "06_opportunity.py"]),
]


def suffix(res, sigma):
    return "_v3" + ("" if res == 9 else f"_res{res}") + ("" if sigma == 1000 else f"_sigma{sigma}")


def run(res, sigma, steps, rerun):
    out = ROOT / "data" / f"processed{suffix(res, sigma)}" / "opportunity.parquet"
    if out.exists() and not rerun:
        return
    env = dict(os.environ, PIPELINE_VERSION="v3", H3_RES=str(res), TRADE_SIGMA_M=str(sigma),
               PYTHONIOENCODING="utf-8")
    # every setting uses the base run's tuned XGBoost parameters (23_model_tuning.py), so only res / σ differ
    base_params = ROOT / "data" / "processed_v3" / "xgb_params.json"
    dest = ROOT / "data" / f"processed{suffix(res, sigma)}"
    if base_params.exists() and dest.name != "processed_v3":
        dest.mkdir(parents=True, exist_ok=True)
        shutil.copy(base_params, dest / "xgb_params.json")
    grid = ROOT / "data" / "processed" / ("grid.parquet" if res == 9 else f"grid_res{res}.parquet")
    for s in steps:
        if s == "03_grid.py" and grid.exists() and not rerun:
            continue
        print(f"  running {s} (res {res}, σ {sigma} m)", flush=True)
        subprocess.run([sys.executable, s], cwd=Path(__file__).parent, env=env, check=True,
                       stdout=subprocess.DEVNULL)


def district_scores(res, sigma):
    d = pd.read_parquet(ROOT / "data" / f"processed{suffix(res, sigma)}" / "opportunity.parquet")
    c = d[d.candidate & ~d.district.fillna("").str.contains("|".join(EXCLUDE))]
    min_cells = 10 if res == 9 else 3

    def top20(s):
        return s.nlargest(max(3, int(np.ceil(0.2 * len(s))))).mean()
    t = c.groupby("district").agg(cells=("h3", "size"), S=("p_raw", top20))
    return t[t.cells >= min_cells].S


def spatial_auc(res, sigma):
    m = pd.read_csv(ROOT / "outputs" / f"tables{suffix(res, sigma)}" / "model_comparison.csv")
    r = m[(m.variant == "A_surroundings") & (m.model == "XGBoost") & (m.cv == "spatial_4km")].iloc[0]
    return r.roc_auc, r.pr_auc, r.base_rate


def main(rerun):
    for name, res, sigma, steps in SETTINGS:
        print(name, flush=True)
        run(res, sigma, steps, rerun)
    base = district_scores(9, 1000)
    top_base = set(base.nlargest(10).index)
    rows = []
    for name, res, sigma, _ in SETTINGS:
        s = district_scores(res, sigma)
        common = base.index.intersection(s.index)
        auc, pr, br = spatial_auc(res, sigma)
        top = set(s.nlargest(10).index)
        rows.append(dict(setting=name, h3_res=res, sigma_m=sigma, spatial_auc=auc, pr_auc=pr, base_rate=br,
                         districts=len(s), districts_common=len(common),
                         spearman_vs_base=spearmanr(base[common], s[common]).correlation,
                         top10_overlap_vs_base=len(top_base & top),
                         top10=" | ".join(s.nlargest(10).index)))
    res = pd.DataFrame(rows)
    res["stable"] = res.top10_overlap_vs_base >= 7
    res.to_csv(ROOT / "outputs" / "tables_v3" / "sensitivity.csv", index=False, encoding="utf-8-sig")
    print(res.drop(columns="top10").round(3).to_string(index=False))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--rerun", action="store_true")
    main(ap.parse_args().rerun)
