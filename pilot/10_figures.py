"""Step 10 - figures for the methodology report (English labels; PNG, 160 dpi)."""
import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from shapely import wkb

from config import CRS_LL, CRS_M, FIG, INTERIM, PROCESSED, RAW, TAB


def base_ax(ax, dist):
    dist.boundary.plot(ax=ax, color="#bbbbbb", linewidth=0.3)
    ax.set_axis_off()


def main():
    d = pd.read_parquet(PROCESSED / "opportunity.parquet")
    g = pd.read_parquet(PROCESSED / "grid.parquet")[["h3", "x", "y"]]
    d = d.merge(g, on="h3", suffixes=("", "_g"))
    dist = pd.read_parquet(RAW / "overture_districts_jeddah.parquet")
    dist = gpd.GeoDataFrame(dist[["name"]], geometry=dist.wkb.apply(lambda b: wkb.loads(bytes(b))),
                            crs=CRS_LL).to_crs(CRS_M)
    cafes = pd.read_parquet(INTERIM / "cafes_open.parquet")
    closed = pd.read_parquet(INTERIM / "cafes_closed.parquet")
    c = d[d.candidate]

    # 1. study area, cafés and closures
    fig, ax = plt.subplots(figsize=(6, 9))
    base_ax(ax, dist)
    ax.scatter(c.x_g, c.y_g, s=0.4, c="#e0e0e0")
    ax.scatter(cafes.x, cafes.y, s=1.2, c="#2c7bb6", label=f"operating cafés (n={len(cafes):,})")
    ax.scatter(closed.x, closed.y, s=6, c="#d7191c", marker="x", label=f"closed cafés (n={len(closed)})")
    ax.legend(loc="lower left", fontsize=8); ax.set_title("Jeddah: built-up cells, cafés and closures", fontsize=10)
    fig.savefig(FIG / "01_study_area.png", dpi=160, bbox_inches="tight"); plt.close(fig)

    # 2. suitability P and saturation side by side
    fig, axs = plt.subplots(1, 2, figsize=(11, 9))
    for ax, col, cmap, title in [(axs[0], "p_raw", "YlGn", "Suitability P (XGBoost, surroundings only)"),
                                 (axs[1], "SI", "RdYlBu_r", "Saturation index SI = observed / expected")]:
        base_ax(ax, dist)
        v = c[col].clip(upper=c[col].quantile(0.98)) if col == "SI" else c[col]
        sc = ax.scatter(c.x_g, c.y_g, s=1.2, c=v, cmap=cmap)
        plt.colorbar(sc, ax=ax, shrink=0.5); ax.set_title(title, fontsize=10)
    fig.savefig(FIG / "02_suitability_saturation.png", dpi=160, bbox_inches="tight"); plt.close(fig)

    # 3. random vs spatial CV
    mc = pd.read_csv(TAB / "model_comparison.csv")
    a = mc[mc.variant == "A_surroundings"].pivot(index="model", columns="cv", values="roc_auc")
    b = mc[mc.variant == "baseline"].set_index("model")["roc_auc"]
    fig, ax = plt.subplots(figsize=(7, 3.6))
    x = np.arange(len(a))
    ax.bar(x - 0.18, a["random"], 0.36, label="random 5-fold CV", color="#9ecae1")
    ax.bar(x + 0.18, a["spatial_4km"], 0.36, label="spatial 4 km block CV", color="#3182bd")
    for i, (nm, v) in enumerate(b.items()):
        ax.axhline(v, ls="--", lw=0.8, color=["#e6550d", "#31a354", "#756bb1"][i],
                   label=f"{nm.replace('baseline_', '')} (no model) = {v:.3f}")
    ax.set_xticks(x, a.index); ax.set_ylim(0.7, 0.95); ax.set_ylabel("ROC-AUC")
    ax.legend(fontsize=7, loc="lower right"); ax.set_title("Café presence: models vs naive baselines", fontsize=10)
    fig.savefig(FIG / "03_model_comparison.png", dpi=160, bbox_inches="tight"); plt.close(fig)

    # 4. validation: temporal + closure AUC with CIs
    t = pd.read_csv(TAB / "validation_temporal.csv")
    t = t[t.scope == "cells empty before 2022"].set_index("score")
    cl = pd.read_csv(TAB / "validation_closure.csv").set_index("score")
    fig, axs = plt.subplots(1, 2, figsize=(11, 3.8))
    for ax, df, col, title in [(axs[0], t, "auc", "Temporal test: first café 2022-25 in previously empty cells"),
                               (axs[1], cl, "auc_open_vs_closed", "Closure test: operating vs closed cafés")]:
        df = df.sort_values(col)
        ax.errorbar(df[col], np.arange(len(df)), xerr=[df[col] - df.ci_low, df.ci_high - df[col]], fmt="o",
                    color="#3182bd", ecolor="#9ecae1", capsize=3)
        ax.axvline(0.5, color="grey", ls=":"); ax.set_yticks(np.arange(len(df)), df.index, fontsize=8)
        ax.set_xlim(0, 1); ax.set_xlabel("AUC (95% spatial-block bootstrap CI)"); ax.set_title(title, fontsize=9)
    fig.savefig(FIG / "04_validation.png", dpi=160, bbox_inches="tight"); plt.close(fig)
    print("figures written to", FIG)


if __name__ == "__main__":
    main()
