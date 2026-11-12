"""Build inputs/district_rent.csv from the REGA shop-rent export (safe to re-run).

Input  inputs/rega_shop_rent_raw.csv: one row per REGA district, read by hand from
       rei.rega.gov.sa > المؤشر التفصيلي (مكة المكرمة / جدة / تجاري / محل, 2025-10 to 2026-09; needs a Nafath login).
       Each quarter's avg is sum(rent SAR/m2/yr) / contracts for that quarter.
Output inputs/district_rent.csv, the table 08_recommend.py reads.
"""
import csv

from config import ROOT

INP = ROOT / "pilot" / "inputs"
raw, ranking = INP / "rega_shop_rent_raw.csv", ROOT / "outputs" / "tables" / "district_ranking.csv"
QS = ["Q4-2025", "Q1-2026", "Q2-2026", "Q3-2026"]
MIN_Q_DEALS, MIN_QUARTERS = 5, 3          # a quarter counts only with >=5 contracts; need >=3 such quarters
ALIAS = {"البغددية الشرقية": "البغدادية الشرقية"}   # REGA spelling -> project spelling
SRC = "REGA rei.rega.gov.sa detailed indicator (تجاري/محل)"
PERIOD = "Q4-2025 to Q3-2026"

rows = list(csv.DictReader(raw.open(encoding="utf-8-sig")))
for r in rows:
    r["district"] = ALIAS.get(r["district"], r["district"])

city_s = {q: 0.0 for q in QS}; city_d = {q: 0 for q in QS}
out, thin = [], []
for r in rows:
    good = []
    for q in QS:
        d = int(r[f"{q}_deals"] or 0)
        if d:
            a = float(r[f"{q}_avg"]); city_s[q] += a * d; city_d[q] += d
        if d >= MIN_Q_DEALS:
            good.append(float(r[f"{q}_avg"]))
    if len(good) >= MIN_QUARTERS:
        out.append([r["district"], round(sum(good) / len(good)), SRC, PERIOD,
                    f"mean of {len(good)} quarters; {r['deals_12m']} contracts"])
    elif int(r["deals_12m"] or 0) > 0:
        thin.append((r["district"], int(r["deals_12m"])))

city = round(sum(city_s[q] / city_d[q] for q in QS) / len(QS))
out.append(["__CITY__", city, SRC + " Jeddah city", PERIOD,
            "deal-weighted city mean per quarter, averaged over 4 quarters; fallback for districts without enough contracts"])

with (INP / "district_rent.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["district", "shop_rent_sar_m2_year", "source", "period", "note"]); w.writerows(out)

proj = [x["district"] for x in csv.DictReader(ranking.open(encoding="utf-8-sig"))]
have = {o[0] for o in out}
rega = {r["district"] for r in rows}
print(f"REGA districts: {len(rows)} | with value: {len(out)-1} | thin (excluded): {len(thin)} | no contracts: {sum(1 for r in rows if not int(r['deals_12m'] or 0))}")
print(f"city fallback: {city} SAR/m2/yr; city contracts: {sum(city_d.values())}")
print(f"project districts: {len(proj)} | covered: {sum(p in have for p in proj)}")
print("project districts without value:", [(p, 'not in REGA' if p not in rega else 'thin') for p in proj if p not in have])
