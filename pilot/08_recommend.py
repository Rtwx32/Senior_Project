"""Step 8 - recommender: budget filter + top-5 districts + Arabic SHAP explanations + map.

District suitability  S_d  = mean P of the best 20% of the district's built-up cells (min 3)
District saturation   SI_d = Σ observed cafés / Σ expected cafés (count model, OOF)
Annual rent estimate       = REGA shop rent (SAR/m²/yr) × requested area
"""
import argparse
import json

import folium
import geopandas as gpd
import h3
import numpy as np
import pandas as pd
import shap
from shapely import wkb
from xgboost import XGBClassifier

from config import CRS_LL, GRID, MAPS, PROCESSED, RAW, ROOT, TAB

EXCLUDE = ("مطار", "ميناء", "صناعي", "صناعية", "حكومي", "عسكري", "المستودعات", "الخمرة")
AR = {
    "poi_food_and_drink_ta": "كثافة المطاعم ومحلات الأكل حوله", "poi_shopping_ta": "كثافة المحلات التجارية",
    "poi_services_and_business_ta": "كثافة الأعمال والخدمات (طلب نهاري)", "poi_education_ta": "قرب المدارس والجامعات",
    "poi_lodging_ta": "قرب الفنادق", "poi_all_ta": "النشاط التجاري العام", "pop": "السكان داخل الخلية",
    "pop_ta": "السكان في نطاق الوصول", "road_secondary_m": "شوارع تجارية/ثانوية", "road_local_m": "شبكة شوارع محلية كثيفة",
    "road_major_m": "طرق رئيسية", "dist_major_road": "القرب من طريق رئيسي", "bldg_n": "كثافة المباني",
    "bldg_area": "مساحة البناء", "bldg_area_ta": "الكتلة العمرانية حوله", "built_frac": "نسبة العمران",
    "dist_hotel": "القرب من الفنادق", "dist_office": "القرب من المكاتب", "dist_university": "القرب من الجامعات",
    "dist_mall": "القرب من المولات", "dist_sea": "القرب من البحر/الكورنيش", "dist_hospital": "القرب من المستشفيات",
    "dist_school": "القرب من المدارس", "dist_beach_park": "القرب من الحدائق والشواطئ", "road_ta": "كثافة الطرق حوله",
}
TYPE_BOOST = {"specialty": None, "student": "poi_education_ta", "office": "poi_services_and_business_ta",
              "neighborhood": "pop_ta"}


def district_table(d):
    c = d[d.candidate & ~d.district.str.contains("|".join(EXCLUDE))]
    def top20(s):
        k = max(3, int(np.ceil(0.2 * len(s))))
        return s.nlargest(k).mean()
    # rank on the raw model score: isotonic calibration flattens the top of the scale
    t = c.groupby("district").agg(cells=("h3", "size"), suitability=("p_raw", top20), cafes=("cafe_n", "sum"),
                                  expected=("mu_oof", "sum"), pop_ta=("pop_ta", "mean"),
                                  edu=("poi_education_ta", "mean"), biz=("poi_services_and_business_ta", "mean"),
                                  lat=("lat", "mean"), lon=("lon", "mean"))
    t = t[t.cells >= 10]
    t["saturation_SI"] = (t.cafes + 0.5) / (t.expected + 0.5)
    t["saturation"] = pd.cut(t.saturation_SI, [0, 0.8, 1.2, np.inf], labels=["منخفض", "متوازن", "مرتفع"])
    return t


def main(budget, area, ctype, region):
    d = pd.read_parquet(PROCESSED / "opportunity.parquet")          # already holds all features
    g = pd.read_parquet(GRID)[["h3", "lat", "lon"]]
    d = d.merge(g, on="h3", how="left")
    t = district_table(d)

    rent = pd.read_csv(ROOT / "pilot" / "inputs" / "district_rent.csv")
    city = float(rent.loc[rent.district == "__CITY__", "shop_rent_sar_m2_year"].iloc[0])
    rmap = rent.set_index("district")["shop_rent_sar_m2_year"]
    estimated = t.index.map(rent.set_index("district")["source"]).fillna("").str.contains("neighbour")
    t["rent_m2"] = t.index.map(rmap).astype(float)
    t["rent_source"] = np.where(t.rent_m2.isna(), "تقدير: متوسط جدة",
                                np.where(estimated, "تقدير: الأحياء المجاورة (REGA)", "REGA (الحي)"))
    t["rent_m2"] = t.rent_m2.fillna(city)
    t["annual_rent"] = t.rent_m2 * area
    t = t[t.annual_rent <= budget]
    if region == "north":
        t = t[t.lat >= 21.60]
    elif region == "south":
        t = t[t.lat < 21.48]
    elif region == "central":
        t = t[(t.lat >= 21.48) & (t.lat < 21.60)]
    boost = TYPE_BOOST.get(ctype)
    t["score"] = t.suitability.rank(pct=True)
    if boost:
        col = {"poi_education_ta": "edu", "poi_services_and_business_ta": "biz", "pop_ta": "pop_ta"}[boost]
        t["score"] = 0.7 * t.score + 0.3 * t[col].rank(pct=True)
    top = t.sort_values("score", ascending=False).head(5)

    # SHAP drivers per recommended district (mean over its best cells)
    feats = json.load(open(PROCESSED / "feature_list.json"))["features"]
    model = XGBClassifier(); model.load_model(PROCESSED / "xgb_variantA.json")
    expl = shap.TreeExplainer(model)
    # type supply per district (v3, 12_cafe_types.py): a café counts under every type it has
    mix_path = TAB / "district_type_mix.csv"
    mix = pd.read_csv(mix_path, encoding="utf-8-sig").set_index("district") if mix_path.exists() else None
    type_cols = ["درايف ثرو", "سريع/تيك أواي", "مذاكرة/عمل", "جلسات/عائلي"]

    def supply(name):
        if mix is None or name not in mix.index:
            return ""
        m = mix.loc[name]
        inferred = lambda t: int(m.get(f"{t} (متوقع)", 0) or 0)  # noqa: E731  (21_type_inference.py)
        return "، ".join(f"{t} {int(m[t])}" + (f" (+{inferred(t)} متوقع)" if inferred(t) else "")
                        for t in type_cols if t in m) + f" (من {int(m.cafes_with_type_info)} كافيه معروف نوعه)"

    out = []
    for name, r in top.iterrows():
        cells = d[(d.district == name) & d.candidate].nlargest(max(3, int(0.2 * r.cells)), "p_cal")
        sv = pd.Series(expl.shap_values(cells[feats].values).mean(0), index=feats).sort_values(ascending=False)
        drivers = [AR.get(k, k) for k in sv.index[:3]]
        out.append(dict(الحي=name, درجة_الملاءمة=round(r.suitability, 2), مستوى_التشبع=str(r.saturation),
                        كافيهات_حالية=int(r.cafes), متوقع_حسب_المحيط=round(r.expected, 1),
                        إيجار_سنوي_تقديري=int(round(r.annual_rent, -3)), مصدر_الإيجار=r.rent_source,
                        أهم_الأسباب="، ".join(drivers), معروض_الأنواع=supply(name)))
    res = pd.DataFrame(out)
    res.to_csv(TAB / f"recommendation_{ctype}_{int(budget)}_{int(area)}.csv", index=False, encoding="utf-8-sig")
    print(f"budget={budget:,.0f} SAR/yr  area={area} m²  type={ctype}  region={region}")
    print(res.to_string(index=False))

    # map
    dist = pd.read_parquet(RAW / "overture_districts_jeddah.parquet")
    dist = gpd.GeoDataFrame(dist[["name"]], geometry=dist.wkb.apply(lambda b: wkb.loads(bytes(b))), crs=CRS_LL)
    m = folium.Map(location=[21.54, 39.17], zoom_start=11, tiles="CartoDB positron")
    cand = d[d.candidate]
    q = cand.p_cal.quantile([0.5, 0.75, 0.9]).values
    for _, r in cand[cand.p_cal >= q[0]].iterrows():
        col = "#1a9850" if r.p_cal >= q[2] else "#91cf60" if r.p_cal >= q[1] else "#d9ef8b"
        folium.Polygon([(a, b) for a, b in h3.cell_to_boundary(r.h3)], color=None, fill=True,
                       fill_color=col, fill_opacity=0.55, weight=0).add_to(m)
    for i, (name, _) in enumerate(top.iterrows(), 1):
        geo = dist[dist.name == name]
        folium.GeoJson(geo.__geo_interface__, style_function=lambda x: {"color": "#d7191c", "weight": 3,
                                                                         "fillOpacity": 0}).add_to(m)
        rr = top.loc[name]
        folium.Marker([rr.lat, rr.lon], tooltip=f"{i}. {name}",
                      icon=folium.DivIcon(html=f"<div style='font-size:15px;font-weight:700;color:#d7191c'>{i}</div>")).add_to(m)
    m.save(MAPS / "recommendation_map.html")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--budget", type=float, default=100_000)
    ap.add_argument("--area", type=float, default=100)
    ap.add_argument("--type", default="specialty", choices=list(TYPE_BOOST))
    ap.add_argument("--region", default="any", choices=["any", "north", "south", "central"])
    a = ap.parse_args()
    main(a.budget, a.area, a.type, a.region)
