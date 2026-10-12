# Audit of the team's existing data for a Jeddah café site-suitability model (compared with what Zhao et al. 2025, ISPRS IJGI 14(6):217, needs)

Scope and method: this is a read-only audit of local files in `C:/Users/Admin/Downloads` (no web sources). Every "source" link below points to a local file (`file:///` path). I profiled the files with Python 3.14, pandas 2.3.3 and openpyxl 3.1.5. Analysis scripts were kept in the session scratchpad. I modified no file in Downloads.
- Jeddah bounding box used throughout: lon 39.05–39.35, lat 21.25–21.85.
- "Modified" dates are filesystem modification times. They are not necessarily the scrape dates.
- Secrets: Apify API tokens appear in `reviews_scraper.py`, `app.py`, `deepseek_python_20260226_b735b8.py` and `import pandas as pd.py`. A Google API key pattern appears in `jeddah_cafes_map.py` and in several unrelated scripts. I did not copy or use any of these values. The team should rotate them before sharing the folder.

## Q1. Café files: inventory, union of unique cafés, and how many have valid Jeddah coordinates

### Takeaway
The café files are many overlapping exports of a few Google Maps / Places scrapes plus one OpenStreetMap (OSM) extract. I merged all 22,465 café rows from 18 tables into one deduplicated list (the "union"). It has 3,941 entities: 2,721 distinct Google place_ids, 3,865 entities with coordinates, and **3,647 inside the Jeddah bbox**. Of those 3,647:
- 253 are explicitly not cafés (restaurants, sweet shops, fuel stations, companies), which leaves about **3,394 plausible cafés**.
- Only **2,357** have positive café evidence (a café category or café keyword).
- About 56 of the known closed cafés are also inside the union.

There is no single clean master file. Several "final/verified" files carry serious defects: out-of-city rows, error strings in place of neighborhood names, truncated coordinates, and duplicate rows.

### Cited Findings
Per-file inventory of the café/competitor tables (computed by me):

| File (source) | Sheet | Rows | Cols | Unique IDs | Unique coord points (5 dp) | Unique neighborhood labels | % coords in Jeddah bbox | Cell missing % | Exact duplicate rows | Modified |
|---|---|---|---|---|---|---|---|---|---|---|
| [Jeddah_Super_Scan_20260505_2238.xlsx](file:///C:/Users/Admin/Downloads/Jeddah_Super_Scan_20260505_2238.xlsx) | Sheet1 | 1,249 | 9 | 1,249 place_id (from `query_place_id` in URL) | 1,244 | — | 99.9% | 10.7% | 0 | 2026-05-05 |
| [Updated_Cafes_Data_1249.xlsx](file:///C:/Users/Admin/Downloads/Updated_Cafes_Data_1249.xlsx) | Sheet1 | 1,249 | 5 | none | 1,244 | — | 83.5% | 1.1% | 0 | 2026-05-05 |
| [master_dataset_clean.xlsx](file:///C:/Users/Admin/Downloads/master_dataset_clean.xlsx) | master_data | 934 | 32 | 857 place_id | 749 (coords truncated) | 140 | 98.8% | 16.0% | 0 | 2026-05-07 |
| [master_dataset_enriched.xlsx](file:///C:/Users/Admin/Downloads/master_dataset_enriched.xlsx) | البيانات_الكاملة | 725 | 31 | none | 610 (rounded to 3 dp) | 68 | 100% | 15.6% | 0 | 2026-05-03 |
| [master_dataset_clean_updated.xlsx](file:///C:/Users/Admin/Downloads/master_dataset_clean_updated.xlsx) | Sheet1 | 725 | 23 | none | 725 | 68 | 100% | 0.0% | 0 | 2026-05-03 |
| [Jeddah_Cafes_Master_Dataset.csv](file:///C:/Users/Admin/Downloads/Jeddah_Cafes_Master_Dataset.csv) | csv | 933 | 16 | none (name = searchString) | 857 | 144 | 98.8% | 12.3% | 0 | 2026-05-07 |
| [Jeddah_Cafes_Final_Verified.xlsx](file:///C:/Users/Admin/Downloads/Jeddah_Cafes_Final_Verified.xlsx) | Sheet1 | 1,127 | 6 | none | 1,124 | 260 | 83.4% | 0.6% | 0 | 2026-05-06 |
| [Jeddah_Cafes_With_Neighborhoods.xlsx](file:///C:/Users/Admin/Downloads/Jeddah_Cafes_With_Neighborhoods.xlsx) | Sheet1 | 1,249 | 6 | none | 1,244 | 15 (mostly error strings) | 83.5% | 0.9% | 0 | 2026-05-06 |
| [Jeddah_Cafes_Clean_Names.xlsx](file:///C:/Users/Admin/Downloads/Jeddah_Cafes_Clean_Names.xlsx) | Sheet1 | 665 | 7 | none | 660 | 78 | 100% | 0.9% | 0 | 2026-05-06 |
| [Jeddah_Neighborhoods_From_Address.xlsx](file:///C:/Users/Admin/Downloads/Jeddah_Neighborhoods_From_Address.xlsx) | Sheet1 | 683 | 9 | 683 place_id | 678 | 217 | 100% | 0.7% | 0 | 2026-05-06 |
| [Jeddah_ONLY_Cafes_2245.xlsx](file:///C:/Users/Admin/Downloads/Jeddah_ONLY_Cafes_2245.xlsx) | Sheet1 | 374 | 5 | 374 place_id | no coords | — | n/a | 0.6% | 0 | 2026-05-05 |
| [Jeddah_Deep_Scan_2324.xlsx](file:///C:/Users/Admin/Downloads/Jeddah_Deep_Scan_2324.xlsx) (copies (1),(2),(3) have identical content) | Sheet1 | 1,317 | 5 | none | 1,305 | — | 99.5% | 0.7% | 0 | 2026-05-01 |
| [jeddah_cafes_data.csv](file:///C:/Users/Admin/Downloads/jeddah_cafes_data.csv) | csv | 983 | 8 | 983 place_id | 965 | — | 100% | 0.8% | 0 | 2026-03-15 |
| [jeddah_cafes1 (1) (1).xlsx](file:///C:/Users/Admin/Downloads/jeddah_cafes1%20(1)%20(1).xlsx) (OSM; identical to the "(1)(1)(1)" copy) | ☕ كافيهات جدة | 187 | 14 | 187 osm_id | 187 | — | 99.5% | 19.2% | 0 | 2026-04-28 |
| [jeddah_cafes_competitors_11.xlsx](file:///C:/Users/Admin/Downloads/jeddah_cafes_competitors_11.xlsx) | ملخص_لكل_كوفي | 923 | 11 | none | 923 | — | 100% | 0.4% | 0 | 2026-05-03 |
| same file | كل_الأزواج (café–café pairs ≤2 km) | 139,282 | 14 | none | 1,297 | — | 100% | 0.5% | 65,375 | 2026-05-03 |
| [الكافيهات_مع_البيانات_المرتبطة.xlsx](file:///C:/Users/Admin/Downloads/الكافيهات_مع_البيانات_المرتبطة.xlsx) | الكافيهات_والبيانات | 923 | 23 | none | 923 | 75 | 100% | 26.0% | 0 | 2026-05-03 |
| [1_competitors_english.csv](file:///C:/Users/Admin/Downloads/1_competitors_english.csv) | csv | 4,383 | 10 | none | 2,811 | 298 | 95.7% | 15.5% | 701 | 2026-05-08 |
| [الملف_النهائي_لتقييمات_الكافيهات.csv](file:///C:/Users/Admin/Downloads/الملف_النهائي_لتقييمات_الكافيهات.csv) | csv | 2,020 | 6 | none | 1,158 | 203 | 94.4% | 0.0% | 674 | 2026-05-08 |
| [كافيهات اخرى.xlsx](file:///C:/Users/Admin/Downloads/كافيهات%20اخرى.xlsx) | Sheet1 | 856 | 6 | none | 752 | 143 | 90.7% | 0.0% | 66 | 2026-05-07 |
| [Top_ Jeddah_Cafes_Rate.xlsx](file:///C:/Users/Admin/Downloads/Top_%20Jeddah_Cafes_Rate.xlsx) | Sheet1 | 108 | 4 | none | no coords | 33 | n/a | 0.0% | 0 | 2026-02-13 |

Contents, likely origin, and quality issues of each file:
- **Super Scan** (1,249 rows): name, rating, review count, Arabic address, Google Maps search URL with `query_place_id`, phone, website, lat/lon.
  - Rating/review count are missing for 38 rows (3%), phone for 26%, website for 64%.
  - One row lies outside Jeddah (a wholesale coffee company at 24.22 N, 45.07 E).
  - Not all rows are cafés: "مطعم" appears in 53 names, "شاورما" in 7.
  - — [Jeddah_Super_Scan_20260505_2238.xlsx](file:///C:/Users/Admin/Downloads/Jeddah_Super_Scan_20260505_2238.xlsx)
- **Updated_Cafes_Data_1249**: despite its name, it is *not* an update of the Super Scan.
  - Only 191 of its 1,244 coordinate points match Super Scan at 5 dp; 466 match Deep Scan.
  - 206 rows (16.5%) fall outside Jeddah, clustered near Makkah (~21.4 N, 39.8–39.9 E), Madinah (~24.5 N, 39.6 E) and Riyadh (~24.8 N, 46.7 E).
  - The same rows propagate into the With_Neighborhoods and Final_Verified files.
  - — [Updated_Cafes_Data_1249.xlsx](file:///C:/Users/Admin/Downloads/Updated_Cafes_Data_1249.xlsx)
- **Jeddah_Cafes_With_Neighborhoods**: the neighborhood column is unusable.
  - 1,070 of 1,249 values are the error string "خطأ: Non-successful status code 429" (geocoder rate-limit).
  - 163 are "غير محدد", 2 are "status code 502", and one is "Staré Mesto", a place in Slovakia.
  - — [Jeddah_Cafes_With_Neighborhoods.xlsx](file:///C:/Users/Admin/Downloads/Jeddah_Cafes_With_Neighborhoods.xlsx)
- **Jeddah_Cafes_Final_Verified** (1,127 rows): still has 187 rows (16.6%) outside the bbox, so the "verification" did not filter on location. — [Jeddah_Cafes_Final_Verified.xlsx](file:///C:/Users/Admin/Downloads/Jeddah_Cafes_Final_Verified.xlsx)
- **Jeddah_Neighborhoods_From_Address** (683 place_ids) and **Jeddah_Cafes_Clean_Names** (665 rows, a subset):
  - The Google category field contains non-cafés: bakery 4, juice shop 4, nut shop 4, fuel station 1, hospital 1, sports club 1, shopping mall 1.
  - The 217 neighborhood strings were parsed from addresses.
  - — [Jeddah_Neighborhoods_From_Address.xlsx](file:///C:/Users/Admin/Downloads/Jeddah_Neighborhoods_From_Address.xlsx), [Jeddah_Cafes_Clean_Names.xlsx](file:///C:/Users/Admin/Downloads/Jeddah_Cafes_Clean_Names.xlsx)
- **Jeddah_ONLY_Cafes_2245** (374 place_ids): has no coordinates. Categories are 251 "كافيه" and 65 "مقهى", plus non-cafés such as a gold dealer, fuel station, supermarket and furniture store. — [Jeddah_ONLY_Cafes_2245.xlsx](file:///C:/Users/Admin/Downloads/Jeddah_ONLY_Cafes_2245.xlsx)
- **master_dataset_clean** (`master_data`, 934 rows, 857 unique place_ids, 32 engineered features):
  - Coordinates are truncated: 851 rows at 3 dp, 76 at 2 dp, 7 at 1 dp, so positional error is up to several km. Full-precision coordinates exist in `Jeddah_Cafes_Master_Dataset.csv` and join 933/934 by name.
  - Open flag: 931 open, 3 closed.
  - The target `Target_جودة` (1 = rating ≥ 4) is 804 vs 130.
  - Street-traffic columns are 100% null; rent fields are 23.8% null; nearest competitor is 96.6% null.
  - Other sheets: `ملخص_الأحياء` (141 neighborhood rows), `دليل_الأعمدة` (32-column dictionary), `ترافيك_الشوارع` (214 streets).
  - — [master_dataset_clean.xlsx](file:///C:/Users/Admin/Downloads/master_dataset_clean.xlsx)
- **Jeddah_Cafes_Master_Dataset.csv** (933 rows):
  - `searchString` is the café name with the neighborhood appended (e.g., "V60 Coffee Al Mahjar").
  - `traffic_avg` takes only 13 distinct values, `traffic_max` is 98.4% null, and `match_level` = "Neighborhood Fallback".
  - — [Jeddah_Cafes_Master_Dataset.csv](file:///C:/Users/Admin/Downloads/Jeddah_Cafes_Master_Dataset.csv)
- **master_dataset_enriched** (725 rows):
  - Joins population (68 distinct values, one per neighborhood), competitors, rent and street congestion.
  - Review-sentiment columns are 55–72% null; open flag is 682 open, 43 closed.
  - Coordinates are rounded to 3 dp.
  - — [master_dataset_enriched.xlsx](file:///C:/Users/Admin/Downloads/master_dataset_enriched.xlsx)
- **jeddah_cafes_data.csv** (983 place_ids, 2026-03-15):
  - Matches the Places API Nearby Search code in `jeddah_cafes_map.py` (`maps.googleapis.com/maps/api/place/nearbysearch`, radius 3000, type `cafe`).
  - 64 rows have zero reviews and 6.5% have null rating.
  - It includes non-café POIs (e.g., "بوفية الوفاء", "قلاص عدني").
  - `status` (ضعيف 372 / متوسط 411 / ناجح 200) is a team-derived label.
  - — [jeddah_cafes_data.csv](file:///C:/Users/Admin/Downloads/jeddah_cafes_data.csv), [jeddah_cafes_map.py](file:///C:/Users/Admin/Downloads/jeddah_cafes_map.py)
- **OSM file** (187 cafés with `osm_id`, e.g., `node/498844064`): its stats sheet reports "إجمالي الكافيهات في جدة 224", of which 184 are named. The street field is 83% null. — [jeddah_cafes1 (1) (1).xlsx](file:///C:/Users/Admin/Downloads/jeddah_cafes1%20(1)%20(1).xlsx)
- **jeddah_cafes_competitors_11**: 923-café summary plus 139,282 café–café pairs within 2.0 km.
  - 65,375 of the pair rows are exact duplicates.
  - The Google link columns contain the literal text "🔗 فتح" rather than URLs, so the links were lost.
  - — [jeddah_cafes_competitors_11.xlsx](file:///C:/Users/Admin/Downloads/jeddah_cafes_competitors_11.xlsx)
- **1_competitors_english.csv** (4,383 rows): the broadest café list, covering 2,811 unique points.
  - 701 exact duplicate rows and 1,553 duplicates by name + coordinates.
  - Category is 78.6% null; 43 rows have rating 0; 4.3% of rows are outside Jeddah.
  - Its 298 neighborhood labels are inconsistent transliterations (e.g., "As-Salamah" vs "As-Salamah-District").
  - — [1_competitors_english.csv](file:///C:/Users/Admin/Downloads/1_competitors_english.csv)
- **The two derived lists below are subsets of `1_competitors_english`** (they add 0 entities to the union):
  - `الملف_النهائي_لتقييمات_الكافيهات.csv`: 2,020 rows / 1,158 unique points / 674 duplicate rows.
  - `كافيهات اخرى.xlsx`: 856 rows / 752 points; includes a point at 22.46 N (صعبر).
  - — [الملف_النهائي_لتقييمات_الكافيهات.csv](file:///C:/Users/Admin/Downloads/الملف_النهائي_لتقييمات_الكافيهات.csv), [كافيهات اخرى.xlsx](file:///C:/Users/Admin/Downloads/كافيهات%20اخرى.xlsx)
- **Top_ Jeddah_Cafes_Rate**: a curated top list of 108 cafés with no coordinates. Ratings run 3.6–4.9 and the minimum review count is 62. — [Top_ Jeddah_Cafes_Rate.xlsx](file:///C:/Users/Admin/Downloads/Top_%20Jeddah_Cafes_Rate.xlsx)
- **jeddah_data.json**: 60 cafés + 60 malls. 60 is the Places Nearby cap. — [jeddah_data.json](file:///C:/Users/Admin/Downloads/jeddah_data.json)
- **Scrape provenance seen in scripts:**
  - `deepseek_python_20260226_b735b8.py` calls the Apify actor `apify/google-maps-scraper` with `locationQuery` by lat/lon.
  - `reviews_scraper.py` and `import pandas as pd.py` call `compass/Google-Maps-Reviews-Scraper`.
  - Column names such as `searchString`, `totalScore`, `reviewsCount` and `publishedAtDate` match Apify Google Maps outputs.
  - — [deepseek_python_20260226_b735b8.py](file:///C:/Users/Admin/Downloads/deepseek_python_20260226_b735b8.py), [reviews_scraper.py](file:///C:/Users/Admin/Downloads/reviews_scraper.py)

Union results (my computation over all tables above except Top_ and the JSON):
- **Input:** 22,465 records from 18 tables.
- **Deduplication rules, applied in order:**
  1. Same Google place_id.
  2. Otherwise identical coordinates at 5 dp.
  3. Otherwise the same normalized name (Arabic letter and diacritic normalization) within 150 m.
  4. A second pass merged entities ≤ 40 m apart with similar names. Different place_ids were never merged.
- **Result:** 3,941 entities; 2,721 distinct place_ids; 3,865 with coordinates; 76 without coordinates (place_id only, all from ONLY_2245).
- **Location:** 3,647 entities lie inside the Jeddah bbox. 218 lie outside, mostly Makkah, Madinah and Riyadh, plus a few far-off points (max 51.77 N, min −122.4 E).
- **Café filtering (inside bbox):**
  - 253 entities carry explicit non-café evidence (non-café Google category, or restaurant/sweets/supermarket/fuel/company keywords without a café word), which leaves 3,394.
  - 2,357 have positive café evidence (café category or café keyword).
  - The keyword filter misses brand-only café names such as "Coarse Grind", "بني" and "كيمس الريان", so 2,357 is a lower bound.
- **Exclusive contributions to the in-bbox union:**
  - Places API file (jeddah_cafes_data.csv): 601 entities that appear nowhere else; only 52.9% look café-like.
  - OSM: 132.
  - Super Scan family: 98.
  - Updated_1249 family: 83.
  - 1_competitors_english: 31.
- **Corroboration across scrape families:** 947 of the 3,647 appear in only one family; 2,700 appear in two or more; 2,554 appear in two or more and are not explicitly non-café.
- **Rough completeness check:** a Lincoln–Petersen capture–recapture estimate between pairs of scrape families gives about 2,400–4,000 café-like entities. Treat this as a rough indicator only: the scrapes are neither independent nor equally likely to catch every café.

### Inferences
- The realistic positive set for a Zhao-style kernel density / grid model is about 2,400–3,400 Jeddah cafés. The team holds most of this footprint already, but scattered across 18 overlapping tables.
- A defensible master list needs four steps:
  1. Union by place_id.
  2. Clip to the Jeddah boundary.
  3. Remove non-café categories.
  4. Remove known closed cafés. About 56 closed cafés currently sit inside the "open" lists (see Q3).
- Files to avoid as base layers:
  - `Updated_Cafes_Data_1249`, `Jeddah_Cafes_With_Neighborhoods` and `Jeddah_Cafes_Final_Verified`: about 16.5% non-Jeddah rows, no IDs, error-string neighborhoods.
  - `master_dataset_clean` coordinates: truncated.
- The best-provenance base is the union of the place_id files: Super Scan, Neighborhoods_From_Address, master_dataset_clean (with coordinates taken from Master_Dataset.csv), jeddah_cafes_data.csv and ONLY_2245. Coordinates for the other rows can be filled from Deep Scan and 1_competitors_english by exact-coordinate match.

### Gaps
- No file records Google `business_status` or opening date for open cafés, so I could not separate operating from closed cafés beyond the closed lists.
- The true café universe is unknown. Every scrape is capped or bounded (Nearby Search returns 60 per query; text-search scrapes are capped), and no authoritative register was found locally, such as a municipal (Balady) license list.
- I could not determine the exact query, date, or grid used for each Apify run. File mtimes run from 2026-03-15 to 2026-05-08.

## Q2. Chain branches within the union (Arabic and English name matching)

### Takeaway
Name matching over all name variants of each in-bbox union entity gives these branch counts. Figures in parentheses are the conservative counts after merging same-chain points less than 100 m apart.
- **Large:** Barn's 92 (88), Starbucks 70 (66), Bon Cafe 67 (67), Dunkin 36 (34), Tim Hortons 33 (30), Coffee Address 32 (31), Esso Coffee 30 (28), UCOFFEE 29 (28), Costa 25 (25), Kyan 25 (25), Coarse Grind 24 (23), Kims 23 (22), Daily Cup 21 (21).
- **Small:** Krispy Kreme 14, ROW 11, Overdose 10 (9), Hyam 9, Joffrey's 8 (7), Brew92 6, Caribou 4, Half Million 3.
- **Nearly absent:** Camel Step 1, Dr.Cafe 1, %Arabica 0, Elixir Bunn 0.

Several well-known chains are clearly under-captured, so the data cannot support chain-specific modeling without an external branch list.

### Cited Findings
- Matching method:
  - I applied regular expressions to every name alias of each in-bbox union entity, e.g., `starbucks|ستاربكس|ستاربوكس`, `barn's|بارنز|بارنيز`, `dr.?cafe|د.?كيف|دكتور كيف`, `half million|هاف مليون`, `dunkin|دانكن`, `tim.?s? horton|تيم هورت`, `kyan|كيان`, `brew ?92|برو ?92|برو٩٢`, `caribou|كاريبو`, `costa|كوستا`, `joffrey|جوفري`, `overdose|اوفردوز|اوفر دوز`, `camel step|خطوة جمل`, `elixir|اليكسير`, and `\besso\b|إيسو|ايسو كوفي`.
  - Union entities were built from all the café files in Q1.
  - — [Jeddah_Super_Scan_20260505_2238.xlsx](file:///C:/Users/Admin/Downloads/Jeddah_Super_Scan_20260505_2238.xlsx), [1_competitors_english.csv](file:///C:/Users/Admin/Downloads/1_competitors_english.csv), [jeddah_cafes_data.csv](file:///C:/Users/Admin/Downloads/jeddah_cafes_data.csv), [Jeddah_Deep_Scan_2324.xlsx](file:///C:/Users/Admin/Downloads/Jeddah_Deep_Scan_2324.xlsx)
- Super Scan alone captures far fewer branches: Barn's 21, Bon 12, Starbucks 10, Dunkin 8, Coffee Address 8, Tim Hortons 7, UCOFFEE 6, Kims 6, Costa 5, Esso 4, Kyan 3, Brew92 2, Joffrey's 2, Overdose 1, Camel Step 1, and Dr.Cafe / Half Million / Caribou 0. — [Jeddah_Super_Scan_20260505_2238.xlsx](file:///C:/Users/Admin/Downloads/Jeddah_Super_Scan_20260505_2238.xlsx)
- Other frequent name stems in the union show further multi-branch brands and non-café chains: "ZED/زد" (~25), "دارة القهوة / Darat al-Qahwa" (~15), "كافيين لاب / Caffeine Lab" (~11), "Princes coffee" (8), "Oakberry Acai" (8), "المذاق المغربي / Moroccan Taste" (37, a restaurant chain), and "Aldrees" (16, fuel stations). — [1_competitors_english.csv](file:///C:/Users/Admin/Downloads/1_competitors_english.csv), [Updated_Cafes_Data_1249.xlsx](file:///C:/Users/Admin/Downloads/Updated_Cafes_Data_1249.xlsx)
- Match quality notes:
  - The only Dr.Cafe hit is "dr.CAFE COFFEE | V12 Station".
  - The "%Arabica"-like hits are actually "Arabica Coffee House ksa" and "أرابيكا كافيه لاونج", different brands, so %Arabica = 0.
  - "Kyan" matches bare "كيان" names, which could be generic.
  - An earlier bare "esso" substring rule wrongly matched "PRESSO" and "Espresso"; I corrected it to a word-boundary rule.
  - — [Jeddah_Super_Scan_20260505_2238.xlsx](file:///C:/Users/Admin/Downloads/Jeddah_Super_Scan_20260505_2238.xlsx), [1_competitors_english.csv](file:///C:/Users/Admin/Downloads/1_competitors_english.csv)

### Inferences
- Barn's, Starbucks, Bon, Dunkin, Tim Hortons, Costa and the local specialty chains (Coffee Address, UCOFFEE, Coarse Grind, Kims, Daily Cup, Esso) have enough branches for a "chain proximity / chain presence" grid feature, after dedup at 100 m.
- Dr.Cafe, Half Million, %Arabica, Elixir Bunn, Camel Step, Caribou and Brew92 are badly under-represented. This most likely reflects the search terms used, not their real footprint.
- The union counts are upper bounds: residual duplicates exist where coordinates differ more than 40 m between scrapes. The <100 m and <250 m merged counts (e.g., Starbucks 66 and 62) bracket the plausible range.

### Gaps
- No official branch lists from chain websites or store locators are stored locally, so I could not validate the branch counts.
- Brand ownership (chain vs. independent) is not coded in any file.

## Q3. Closed cafés: verified count with coordinates

### Takeaway
After excluding the fabricated `Jeddah_Closed_Cafes_with_Coords.xlsx`, the team has:
- **58 permanently closed cafés with valid Jeddah coordinates**: 42 from the List/Final scrape plus 16 from the closed-20 set, whose coordinates come from the reviews file.
- 2 temporarily closed cafés with coordinates.
- 8 "possibly closed" cafés with coordinates but unconfirmed status.
- About 5 more closed names without coordinates.

Most of these closed cafés also appear in the "open" café lists.

### Cited Findings
- **closed.txt** has 20 links:
  - 6 are full Google Maps place URLs with coordinates: رزاز كافيه, كافيه دو باريس, جلسة زمان, مون كافيه, جوز كافيه, Friends Coffee.
  - 13 are `maps.app.goo.gl` short links with no coordinates; 1 is a Google search URL.
  - — [closed.txt](file:///C:/Users/Admin/Downloads/closed.txt)
- **Jeddah_Closed_Cafes_List.xlsx**: 34 rows, all with status "مغلق نهائياً" and a `maps?q=lat,lon` link. All are in the bbox. One junk row is named only "جدة" with no address. — [Jeddah_Closed_Cafes_List.xlsx](file:///C:/Users/Admin/Downloads/Jeddah_Closed_Cafes_List.xlsx)
- **Jeddah_Closed_Cafes_Final.xlsx**: 20 rows, "مغلق نهائياً", all in the bbox. List ∪ Final = **42 unique permanently closed cafés with coordinates**, including two separate closed Brew92 branches (برو 92 in Al-Khalidiyah and برو ٩٢ in Al-Rawdah). — [Jeddah_Closed_Cafes_Final.xlsx](file:///C:/Users/Admin/Downloads/Jeddah_Closed_Cafes_Final.xlsx)
- **Jeddah_Closed_Cafes_Deep.xlsx**: 45 rows, status "غير محدد (محتمل مغلق)".
  - 26 come from the queries "كافيه مغلق نهائيا في جدة" / "مقاهي مغلقة نهائيا جدة". 18 of these are already in List/Final; 8 are new: Jiwacafe, Haleem cafe, فله مطعم وكافيه, Agave Marina Mall, Zone 8, جوار كافية, Cafe 39, ليلى.
  - 19 come from the query "كافيه للايجار جدة" and include car-rental agencies, apartments and kiosks for rent, so they are not closures.
  - — [Jeddah_Closed_Cafes_Deep.xlsx](file:///C:/Users/Admin/Downloads/Jeddah_Closed_Cafes_Deep.xlsx)
- **The "closed-20" set**, dated around 2026-02-25/26, appears in several files.
  - Files: `كافيهات مغلقة (2).xlsx` (20 names + links), `الكافيهات_الكامل_110.xlsx` (20 "مغلق" + 90 "مفتوح"), `الكافيهات_مع_الترافيك_110.xlsx`, and `jeddah_cafes_closed1.xlsx`. The last has 25 names: the 20 plus Green Zone Lounge, Lavender Cafe, اسكوايرز كافيه, تامبد (also in Final), and كابتشينو.
  - The Google flags in the 110 file show only 17 of the 20 are permanently closed. Three are *temporarily* closed: رزاز كافيه, كافيه دو باريس, بيير كافيه.
  - — [الكافيهات_الكامل_110.xlsx](file:///C:/Users/Admin/Downloads/الكافيهات_الكامل_110.xlsx), [كافيهات مغلقة (2).xlsx](file:///C:/Users/Admin/Downloads/كافيهات%20مغلقة%20(2).xlsx), [jeddah_cafes_closed1.xlsx](file:///C:/Users/Admin/Downloads/jeddah_cafes_closed1.xlsx)
- **All_Reviews.xlsx gives coordinates for 19 of the closed-20** through its `location` field.
  - 18 are in the bbox; بيير كافيه is at 39.78 E.
  - 16 of the 17 permanently closed have coordinates; "8 & Beyond" has none.
  - None of the 16 coincides with a List/Final closure: nearest distances are 62 m to 8.5 km, and the 62 m case is Ultro next to HOOT Coffee House, a different name.
  - — [All_Reviews.xlsx](file:///C:/Users/Admin/Downloads/All_Reviews.xlsx)
- **Jeddah_Closed_Cafes_with_Coords.xlsx is not usable** (confirms the warning in the brief):
  - 200 rows, of which 190 are named "مقهى/كافيه رقم N (سابقاً)" with status "مغلق نهائياً / تم التوقف".
  - There are only 18 distinct coordinate pairs, rounded to 4 dp: 17 distinct latitudes and 15 distinct longitudes.
  - The other 10 rows are vague, e.g., "سكند كاب (أفرع المولات المغلقة)" with district "متعدد", and "كافيه بارنيز (فرع قديم)".
  - I recommend excluding all 200.
  - — [Jeddah_Closed_Cafes_with_Coords.xlsx](file:///C:/Users/Admin/Downloads/Jeddah_Closed_Cafes_with_Coords.xlsx)
- **Contamination check:** 47 of the 56 closed or possibly-closed cafés with coordinates also appear in the open-café union within 50 m by name. One match, Vibes Cafe ↔ "صناع القهوة - جدة بارك", is a false positive. The scrapes therefore did not exclude closed places. Separately, 10 of the 19 review-based closed cafés have a union entity within about 50 m. — [Jeddah_Closed_Cafes_List.xlsx](file:///C:/Users/Admin/Downloads/Jeddah_Closed_Cafes_List.xlsx), [1_competitors_english.csv](file:///C:/Users/Admin/Downloads/1_competitors_english.csv), [Jeddah_Deep_Scan_2324.xlsx](file:///C:/Users/Admin/Downloads/Jeddah_Deep_Scan_2324.xlsx)
- **Some per-café attributes in the closed files are estimates, not observations.**
  - `jeddah_cafes_closed1.xlsx` gives each café an area (only the values 80/100/120/150 m²) and a "rent".
  - Its rent sample sheet has 13 rows across 6 districts. Sources are listed as "عقار", "بيوت" and "تقدير" (estimate).
  - The 110 file's sources sheet states that the 5/4/3/2/1-star distributions are a "تقدير نسبي" (relative estimate).
  - — [jeddah_cafes_closed1.xlsx](file:///C:/Users/Admin/Downloads/jeddah_cafes_closed1.xlsx), [الكافيهات_الكامل_110.xlsx](file:///C:/Users/Admin/Downloads/الكافيهات_الكامل_110.xlsx)
- Master files carry their own open/closed flags: `master_dataset_clean` marks 3 of 934 as closed (`مفتوح`=0), and `master_dataset_enriched` marks 43 of 725. — [master_dataset_clean.xlsx](file:///C:/Users/Admin/Downloads/master_dataset_clean.xlsx), [master_dataset_enriched.xlsx](file:///C:/Users/Admin/Downloads/master_dataset_enriched.xlsx)

### Inferences
- About 58 verified closures against roughly 3,400 open cafés is about 1.7%. That is too few and too clustered for a model that uses closed cafés as negatives:
  - Searches came from a few keyword queries.
  - The closed-20 set is concentrated in central and north Jeddah.
- No closure dates exist. For the 19 cafés with reviews, the date of the last review is the only proxy (Q4).
- Closed cafés must be removed from the positive set before kernel density estimation; otherwise about 47 positives are wrong.

### Gaps
- The 13 short links in `closed.txt` were not resolved, which would need network access.
- "8 & Beyond" and 4 of the closed1 extras (Green Zone Lounge, Lavender Cafe, اسكوايرز كافيه, كابتشينو) lack coordinates.
- No systematic `business_status = CLOSED_PERMANENTLY` sweep over the whole union exists locally.

## Q4. Reviews: coverage, date range, and usefulness of earliest review as an opening-date proxy

### Takeaway
Dated reviews cover only the closed cafés:
- **All_Reviews.xlsx** has 6,180 reviews for **19 cafés**, all from the closed-20 set, dated 2016-12-24 to 2026-02-19.
- The other review files either lack dates and IDs or have nothing to do with cafés.
- `master_dataset_clean` claims 108,636 collected reviews for 934 cafés, but the raw review data is not in Downloads.

Earliest-review dates are therefore available only for those 19 closed cafés, and even there they are upper bounds on opening dates.

### Cited Findings
- **All_Reviews.xlsx contents and quality:**
  - Sheet `Cleaned_Reviews` has 6,180 rows × 22 columns, including `publishedAtDate`, `stars`, `text`, `reviewerId`, `location`, `title`, `totalScore`, `reviewsCount` and `place_url`.
  - There are 19 distinct `place_url`/`title` values and 0 duplicate reviewer–place pairs.
  - Languages: ar 5,024, en 788. Stars: 1★ 744, 2★ 238, 3★ 505, 4★ 746, 5★ 3,947.
  - All four copies `All_Reviews (1)/(2)/(3).xlsx` have the same MD5 hash.
  - The fields match the output of the Apify actor `compass/Google-Maps-Reviews-Scraper` used in `reviews_scraper.py`.
  - — [All_Reviews.xlsx](file:///C:/Users/Admin/Downloads/All_Reviews.xlsx), [reviews_scraper.py](file:///C:/Users/Admin/Downloads/reviews_scraper.py)
- **Per-café coverage** = scraped reviews ÷ Google `reviewsCount`. It ranges 0.17–0.84 (median about 0.6). Examples:
  - Ash 835/1,647, Razaz 793/1,200, Ultro 772/978, Moon 622/1,372, Arkila 536/1,078.
  - Dijon 454/2,598, DI CAFE 399/513, Yaz 393/541, Friends Coffee 3/6, Ekleel 2/4.
  - — [All_Reviews.xlsx](file:///C:/Users/Admin/Downloads/All_Reviews.xlsx)
- **Date distribution:**
  - Review years: 2016: 2, 2017: 85, 2018: 263, 2019: 279, 2020: 110, 2021: 916, 2022: 1,540, 2023: 1,329, 2024: 1,267, 2025: 387, 2026: 2.
  - Year of the earliest review per café: 2016: 1, 2017: 1, 2018: 1, 2019: 1, 2020: 1, 2021: 3, 2022: 7, 2023: 4.
  - Year of the last review per café: 2022: 4, 2024: 3, 2025: 10, 2026: 2. Example: Ash, last review 2022-12-27, suggesting closure around 2023.
  - — [All_Reviews.xlsx](file:///C:/Users/Admin/Downloads/All_Reviews.xlsx)
- **The big photos-and-reviews workbook** `كافيهات_كاملة_صور_و_عينة_من_المراجعات.xlsx` (17 MB, 4 identical copies) has three sheets: 20 closed cafés; 873 review texts with no date and no stars; 376 photo links. — [كافيهات_كاملة_صور_و_عينة_من_المراجعات.xlsx](file:///C:/Users/Admin/Downloads/كافيهات_كاملة_صور_و_عينة_من_المراجعات.xlsx)
- **Gathering_All_600_Reviews.xlsx** holds only 98 reviews (despite "600"), in English. Dates are relative ("a year ago" 38, "2 years ago" 12, ...). There is no café ID; it is probably the "Gathering" café in Al-Naeem, which is in the closed list. The "(1)" copy has the same 98 rows; copies (2) and (3) are the same size as (1) and were not opened. — [Gathering_All_600_Reviews.xlsx](file:///C:/Users/Admin/Downloads/Gathering_All_600_Reviews.xlsx)
- **action_layer_reviews.csv is not about cafés**: 600 app-store reviews where `App` = Amazon, timestamps from April 2026, with Portuguese and English texts. — [action_layer_reviews.csv](file:///C:/Users/Admin/Downloads/action_layer_reviews.csv)
- **Aggregated review features without the raw data:**
  - `master_dataset_clean` has `عدد_المراجعات_الفعلي` summing to 108,636 across 934 cafés (median 100, max 500), plus stars and sentiment shares.
  - `master_dataset_enriched` carries sentiment scores for service, price, coffee, ambience and cleanliness for only about 28–45% of its cafés.
  - — [master_dataset_clean.xlsx](file:///C:/Users/Admin/Downloads/master_dataset_clean.xlsx), [master_dataset_enriched.xlsx](file:///C:/Users/Admin/Downloads/master_dataset_enriched.xlsx)
- `Best_5_Restaurants_Jeddah.xlsx` has 1,536 reviews (2025-02 to 2026-02) of 5 restaurants (Al-Baik, McDonald's and others), not cafés. — [Best_5_Restaurants_Jeddah.xlsx](file:///C:/Users/Admin/Downloads/Best_5_Restaurants_Jeddah.xlsx)

### Inferences
- The earliest review can serve as an opening-date proxy only for those 19 cafés, and it is biased late because coverage was below 100%.
- For a Zhao-style temporal analysis (e.g., new openings vs. existing cafés), the team would need to re-scrape dated reviews, or at least the oldest review, for the full open-café union.
- The last-review date is a usable closure-date proxy for the 17 permanently closed cafés with reviews. Combined with first-review dates, it gives approximate café lifespans of about 1–8 years.

### Gaps
- The raw ~108k review dataset behind `master_dataset_clean` was not found in Downloads; it may exist elsewhere.
- I could not tell whether the Apify run capped reviews per place or sorted them by newest. Either would affect earliest-date bias.

## Q5. Population: source, year, number of neighborhoods, plausibility

### Takeaway
The team has neighborhood population **totals** for 156 Jeddah neighborhoods (of 193 listed), summing to **3,623,456**. That is close to the ~3.7 M city total given in the brief. The data has no stated year, no geometry, and some copy errors. A 55-district file adds area (km²) and service counts.

### Cited Findings
- **`عدد السكان في كل حي.xlsx`** (the base file, and a byte-identical "(1)" copy):
  - One row "عدد السكان" × 193 columns named "حى …". 156 have values, summing to 3,623,456.
  - Values range from 10 (التوفيق) to 222,125 (الصفاء); 23 neighborhoods have fewer than 500.
  - Some identical values are suspicious copies onto non-residential zones:
    - 2,199: مطار الملك عبد العزيز, الأصيل, العروس.
    - 19,366: النخيل and المسلخ المركزي.
    - 32,689: البغدادية الغربية and سوق السمك المركزي.
    - 2,107: السرورية and سوق الأنعام المركزي.
  - — [عدد السكان في كل حي.xlsx](file:///C:/Users/Admin/Downloads/عدد%20السكان%20في%20كل%20حي.xlsx)
- **The other population files are the same 156 rows**:
  - `population_neighborhoods_final.xlsx`, `population_neighborhoods_english.xlsx`, `4_population_english.csv` and `population_same_format_sa_combined.xlsx` all sum to 3,623,456.
  - The English transliteration collapses names to 131 unique labels in `_final` (e.g., "Al Naim" and "Al Balad" each appear twice).
  - Three empty template columns are included (annual price, shop area, street width).
  - 63 neighborhoods are flagged as present in the rent file (sa_combined).
  - — [population_neighborhoods_final.xlsx](file:///C:/Users/Admin/Downloads/population_neighborhoods_final.xlsx), [population_neighborhoods_english.xlsx](file:///C:/Users/Admin/Downloads/population_neighborhoods_english.xlsx), [4_population_english.csv](file:///C:/Users/Admin/Downloads/4_population_english.csv)
- **Jeddah Districts Statistics.xlsx**:
  - 55 districts × 9 metrics: area, population, education, parks/public places, commercial, food & beverage, financial, hotels, sports.
  - Population sum 2,152,717; area sum 576.46 km².
  - Values match the 156-neighborhood file exactly for the 19 overlapping names.
  - — [Jeddah Districts Statistics.xlsx](file:///C:/Users/Admin/Downloads/Jeddah%20Districts%20Statistics.xlsx)
- `الكثافة السكنية لأحياء جدة.xlsx` contains population only for 48 districts, with no area, despite the "density" name. — [الكثافة السكنية لأحياء جدة.xlsx](file:///C:/Users/Admin/Downloads/الكثافة%20السكنية%20لأحياء%20جدة.xlsx)
- **Stated source and an inconsistency:**
  - The team's own sources sheets cite population as "بيانات بلدية جدة + تقارير ديل العقارية".
  - They list Al-Rawdah = 50,761 and Al-Safa = 188,027 from a "Deal" 2025 real-estate report.
  - Those figures differ from the population file: Al-Rawdah 71,601 and Al-Safa 222,125.
  - — [الكافيهات_الكامل_110.xlsx](file:///C:/Users/Admin/Downloads/الكافيهات_الكامل_110.xlsx), [الكافيهات_مع_الترافيك_110.xlsx](file:///C:/Users/Admin/Downloads/الكافيهات_مع_الترافيك_110.xlsx)

### Inferences
- The "اسم الخدمة / حى …" layout of the population and statistics files suggests an export from a municipal district-statistics portal (likely Jeddah Municipality). This is inferred from format only.
- City-level plausibility is good: 3.62 M vs ~3.7 M. Neighborhood-level values need cleaning:
  - Remove values copied onto markets, slaughterhouse and airport zones.
  - Reconcile with the Deal figures.
- Without polygons, the population can only be assigned to grid cells by point allocation (neighborhood centroid) or by dasymetric methods using another layer (e.g., the Landsat built-up rasters in `jeddah_landsat/`). Zhao-style per-cell population would need a gridded product or neighborhood polygons.

### Gaps
- Census year and official source URL are not recorded in any file.
- 37 of the 193 listed neighborhoods have no value.
- There is no gridded population (e.g., WorldPop) and no demographic breakdown (age, income, nationality).

## Q6. Rent / land price

### Takeaway
Commercial rent data amounts to about 200 unique shop listings. Their location is known only at the neighborhood level and they span 61–62 neighborhoods (sa_combined, inferred from aqar.fm). There are also 32 cleaned aqar.fm listings and 13 "sample" rents.
- Area units are mixed and many listings are large showrooms.
- There is no listing date and no coordinates.
- There is **no land-price data**.
- The apartment price files appear synthetic.

### Cited Findings
- **aqar_shops_jeddah.xlsx** (2026-03-25): 1,050 rows, but only 44 contain a price (format "400,000 §/سنوي").
  - 1,006 rows have "—".
  - 1,000 rows are just category-page headings, "شمال جدة (202)" and "جنوب جدة (24)", 500 each.
  - — [aqar_shops_jeddah.xlsx](file:///C:/Users/Admin/Downloads/aqar_shops_jeddah.xlsx)
- **aqar_shops_jeddah_clean.xlsx** (2026-04-28): 32 listings across 23 neighborhoods.
  - Annual price SAR 30,000–4,150,000 (median 175,000); area 24–6,005 m² (median 750).
  - Median about SAR 307/m²/year; one listing is duplicated (Al-Rawdah 280,000).
  - Fields: Location, Price (SAR, annual), Title, Area (m²), Link (sa.aqar.fm).
  - — [aqar_shops_jeddah_clean.xlsx](file:///C:/Users/Admin/Downloads/aqar_shops_jeddah_clean.xlsx)
- **sa_combined.xlsx** (2026-05-03): 202 rows, 37 of them exact duplicates (about 165 unique).
  - Fields: "السعر- سنوي" (annual price), "مساحة المحل" (shop area), "عرض الشارع" (street width), "الحي".
  - 61 districts, labelled "حي …, جدة".
  - Price 15,000–4,150,000 (median 101,500); area 25–18,165 m² (median 627.5); street width 5–120 m (median 32); median SAR 170/m²/yr.
  - — [sa_combined.xlsx](file:///C:/Users/Admin/Downloads/sa_combined.xlsx)
- **sa_combined_y.csv** (2026-05-08): 410 rows, 202 exact duplicates, 62 districts in English transliteration. Minimum price 160 is an anomaly; median SAR 203/m²/yr. — [sa_combined_y.csv](file:///C:/Users/Admin/Downloads/sa_combined_y.csv)
- **Rent features in the master files** are neighborhood averages:
  - `master_dataset_clean` has rent for 712 of 934 cafés but only 35 distinct values, plus a sample count and an average street width.
  - The 110/closed files use "الإيجار_التقديري" (estimated rent) for an assumed shop area.
  - — [master_dataset_clean.xlsx](file:///C:/Users/Admin/Downloads/master_dataset_clean.xlsx), [كافيهات_ايجار_نهائي_20260226_1254.xlsx](file:///C:/Users/Admin/Downloads/كافيهات_ايجار_نهائي_20260226_1254.xlsx)
- **The apartment files look synthetic, not market data.**
  - `Jeddah_Apartments.xlsx` and `jeddah-apartments.csv` each have 1,625 apartment rows ("APT-0001…") in 25 districts.
  - Coordinates are identical between the two files, but prices match in only 0.1% of rows and areas in 1.8%.
  - Points are tightly clustered (σ ≈ 0.0014°) around district points.
  - — [Jeddah_Apartments.xlsx](file:///C:/Users/Admin/Downloads/Jeddah_Apartments.xlsx), [jeddah-apartments.csv](file:///C:/Users/Admin/Downloads/jeddah-apartments.csv)

### Inferences
- The usable rent layer is about 165–208 unique shop listings with street width, aggregated to roughly 60 neighborhoods: enough for a neighborhood-level rent surface, not a fine grid. Rent per m² should be computed after dropping showrooms over about 1,000 m² and duplicates.
- Zhao-style land/rent price per grid cell would require geocoded listings or an official land-price layer, such as Ministry of Justice transaction data.

### Gaps
- No listing dates, so the temporal match to café openings is unknown.
- No coordinates on any rent listing.
- No land transaction or land price data was found.

## Q7. Traffic and roads

### Takeaway
The team holds a large street-segment speed/congestion dataset: 198,515 rows over 214 named streets and 8 time sets. It is apparently a TomTom Traffic Stats export (August 2024) and has **no coordinates or geometry**. There is also a single-snapshot 35-district "traffic density" table with inaccurate district coordinates. No road-network file exists.

### Cited Findings
- **Three CSVs carry the same 198,515 rows**:
  - `3_traffic_english.csv` and `Jeddah_Traffic_with_Standard_Districts.csv` have 12 columns each. Their district labels differ only in spelling (35.8% identical strings).
  - `جدة_بيانات_كاملة_نظيفة.csv` has 11 columns (no district); a copy sits in `Telegram Desktop`.
  - Columns: street name, time period, average and median speed, speed limit, congestion %, delay ratio, travel time, sample size, segment length (m), FRC road class 0–5, and English district.
  - — [3_traffic_english.csv](file:///C:/Users/Admin/Downloads/3_traffic_english.csv), [Jeddah_Traffic_with_Standard_Districts.csv](file:///C:/Users/Admin/Downloads/Jeddah_Traffic_with_Standard_Districts.csv), [جدة_بيانات_كاملة_نظيفة.csv](file:///C:/Users/Admin/Downloads/جدة_بيانات_كاملة_نظيفة.csv)
- **Time and spatial coverage:**
  - Time sets: hourly 0–1 through 5–6, 12–13, and "6:00-12:00, 13:00-24:00". Each set has about 24,800 rows and about 2,027 km of segment length.
  - Districts: 18 labels, but 62% of rows are "Jeddah-Central" (123,437 rows). The rest include Al-Aziziyah 13,728, Al-Shati 12,872, Al-Bawadi 12,176 and others.
  - — [3_traffic_english.csv](file:///C:/Users/Admin/Downloads/3_traffic_english.csv)
- **Traffic jeddah.xlsx** is titled "أكثر 50 شارع ازدحاماً في جدة — أغسطس 2024 | TomTom" and "جميع شوارع جدة — أغسطس 2024 | TomTom". It has a top-50 sheet, an all-streets sheet (237 streets) and a time-of-day summary. — [Traffic jeddah.xlsx](file:///C:/Users/Admin/Downloads/Traffic%20jeddah.xlsx)
- **jeddah_traffic_20260325_123419.csv**: 35 districts with "كثافة_المرور" (0–30.8), road count, and fetch time 12:34 on 2026-03-25, a single snapshot.
  - Its district coordinates are approximate or wrong. Examples: Al-Salamah at 21.51 N / 39.20 E vs 21.588 / 39.153 in `district_coords.xlsx`; Al-Zahra at 21.52 / 39.195 vs 21.592 / 39.131.
  - The 110-traffic file says traffic matched only 13 of its 25 café districts.
  - — [jeddah_traffic_20260325_123419.csv](file:///C:/Users/Admin/Downloads/jeddah_traffic_20260325_123419.csv), [district_coords.xlsx](file:///C:/Users/Admin/Downloads/district_coords.xlsx), [الكافيهات_مع_الترافيك_110.xlsx](file:///C:/Users/Admin/Downloads/الكافيهات_مع_الترافيك_110.xlsx)
- **Joins to cafés are weak:**
  - In `master_dataset_clean` the café-level street congestion and speed columns are 100% null; the street sheet aggregates the 214 streets.
  - In `الكافيهات_مع_البيانات_المرتبطة.xlsx`, nearest main road and congestion are 75.6% null.
  - — [master_dataset_clean.xlsx](file:///C:/Users/Admin/Downloads/master_dataset_clean.xlsx), [الكافيهات_مع_البيانات_المرتبطة.xlsx](file:///C:/Users/Admin/Downloads/الكافيهات_مع_البيانات_المرتبطة.xlsx)
- A search of Downloads (depth 3) found no road-network file (.shp/.geojson/.kml/.gpkg/OSM extract). — [Downloads folder](file:///C:/Users/Admin/Downloads/)

### Inferences
- The TomTom-like data is rich, but only usable spatially if the 214 street names (or the original segment IDs) are matched to a road geometry such as an OSM Jeddah extract.
- Zhao-style road density and distance-to-road features need a road network the team does not have locally. It is freely obtainable from OSM, but that is outside this audit.

### Gaps
- The original TomTom segment geometry and IDs are not in the files.
- Traffic is dated August 2024, while the café scrapes are from 2026.
- No pedestrian, footfall or transit data.

## Q8. Neighborhood boundaries and POIs by category

### Takeaway
There are **no neighborhood polygons** anywhere:
- `district_coords.xlsx` has 25 centroid points.
- Neighborhood names elsewhere are text labels parsed from addresses, with inconsistent spellings.

There are also no point-level POIs by category for Jeddah. The only category data is district-level counts for 55 districts, and it looks incomplete.

### Cited Findings
- `district_coords.xlsx`: 25 districts (Al Naeem, Al Salamah, Al Rawdah … Sandus) as single lat/lon points. — [district_coords.xlsx](file:///C:/Users/Admin/Downloads/district_coords.xlsx)
- `Jeddah_Neighborhoods_From_Address.xlsx`: 683 cafés with a neighborhood string parsed from the Google address, giving 217 distinct strings. Top values: النعيم 26, السلامة 24, البوادي 24, الروضة 22. — [Jeddah_Neighborhoods_From_Address.xlsx](file:///C:/Users/Admin/Downloads/Jeddah_Neighborhoods_From_Address.xlsx)
- Neighborhood label counts vary widely across files, and no common neighborhood code exists:
  - 260 in Final_Verified, 298 in 1_competitors_english, 203 in the final ratings CSV, 140/144 in the master files.
  - 156 in the population files, about 61 in the rent files, 18 in traffic.
  - — [Jeddah_Cafes_Final_Verified.xlsx](file:///C:/Users/Admin/Downloads/Jeddah_Cafes_Final_Verified.xlsx), [1_competitors_english.csv](file:///C:/Users/Admin/Downloads/1_competitors_english.csv), [master_dataset_clean.xlsx](file:///C:/Users/Admin/Downloads/master_dataset_clean.xlsx)
- **POIs by category, district level only:**
  - `Jeddah Districts Statistics.xlsx` totals across 55 districts: education 1,729; parks/public places 446; commercial 71; food & beverage 3,339; financial 0; hotels 763; sports 168.
  - Zero financial POIs and only 71 commercial POIs across 55 districts imply incomplete categories.
  - — [Jeddah Districts Statistics.xlsx](file:///C:/Users/Admin/Downloads/Jeddah%20Districts%20Statistics.xlsx)
- **Other POI files are partial or not Jeddah:**
  - `jeddah_data.json`: 60 malls, capped.
  - `dataset_crawler-google-places_2026-02-15_04-32-05-111.xlsx`: 39 mixed Jeddah POIs (19 coffee shops, a park, a mall and others).
  - `places.xlsx`: 4,260 POIs in 14 service types, but in Riyadh and its region (3,706 in Riyadh, 0 in Jeddah).
  - — [jeddah_data.json](file:///C:/Users/Admin/Downloads/jeddah_data.json), [dataset_crawler-google-places_2026-02-15_04-32-05-111.xlsx](file:///C:/Users/Admin/Downloads/dataset_crawler-google-places_2026-02-15_04-32-05-111.xlsx), [places.xlsx](file:///C:/Users/Admin/Downloads/places.xlsx)
- `master_dataset_clean` includes `عدد_المنافسين_الكلي_1كم` ("total establishments within 1 km"), and its competitor lists name hardware stores. A general-POI scrape therefore existed at some point, but no raw general-POI file was found. — [master_dataset_clean.xlsx](file:///C:/Users/Admin/Downloads/master_dataset_clean.xlsx), [Jeddah_Cafes_Master_Dataset.csv](file:///C:/Users/Admin/Downloads/Jeddah_Cafes_Master_Dataset.csv)
- `jeddah_landsat/` holds Landsat GeoTIFFs for 2003, 2008, 2013, 2018 and 2024, plus growth charts. These rasters could support built-up-area features. — [jeddah_landsat](file:///C:/Users/Admin/Downloads/jeddah_landsat/)

### Inferences
- Zhao-style grid features (POI density by category per cell, neighborhood-level joins) cannot be built from current holdings. The team would need:
  1. Jeddah neighborhood polygons (municipal GIS or OSM `admin_level`/`place=suburb`).
  2. A category-complete POI layer (OSM or Google Places by type).
- A neighborhood name crosswalk is required before any join, given the 18–298 label variants.

### Gaps
- No polygon geometry of any kind was found.
- The source and date of the district statistics are unknown.

## Q9. Yelp and other out-of-scope files

### Takeaway
The Yelp files are US data (Yelp Open Dataset cities). They are useful only as an external methodological or benchmark sample, not for Jeddah.

### Cited Findings
- **Yelp files:**
  - `yelp_cafes_dataset.xlsx`: 822 × 39.
  - `yelp_cafes_data.xlsx`: 2,859 × 14.
  - `yelp_location_dataset.xlsx`: 4,634 × 34.
  - `yelp_business_1000.xlsx`: 1,000 × 56.
  - `processed_yelp_data.csv`: 2,859 × 17.
  - Top cities are Philadelphia, Tampa, New Orleans, Indianapolis and Tucson.
  - — [yelp_cafes_dataset.xlsx](file:///C:/Users/Admin/Downloads/yelp_cafes_dataset.xlsx), [yelp_location_dataset.xlsx](file:///C:/Users/Admin/Downloads/yelp_location_dataset.xlsx), [processed_yelp_data.csv](file:///C:/Users/Admin/Downloads/processed_yelp_data.csv)
- **Other café-adjacent files that are not useful for the grid model:**
  - The `AlNaeem_Competitors_Market*.xlsx` copies and `Competitors_Full_Analysis.xlsx` cover 10–20 Al-Naeem competitors with price level and opening hours.
  - `Coffee Shop Sales.xlsx` / `Coffee.csv` were not opened; by name they are generic coffee-sales datasets.
  - — [AlNaeem_Competitors_Market (2).xlsx](file:///C:/Users/Admin/Downloads/AlNaeem_Competitors_Market%20(2).xlsx), [Competitors_Full_Analysis.xlsx](file:///C:/Users/Admin/Downloads/Competitors_Full_Analysis.xlsx)

### Inferences
- The Yelp data could be used to pre-train or sanity-check a model, since Yelp businesses carry open/closed flags. Any transfer to Jeddah should be presented as external validation only.

### Gaps
- I did not open the generic coffee-sales files, nor unrelated personal and course folders (e.g., `العقارات` contains course PDFs), per the scope constraint.

## Q10. Consolidated: Zhao-required data items vs. team holdings vs. gap

### Takeaway
The team is strong on raw café points (about 2,400–3,400 Jeddah cafés with place_ids), moderate on population (156 neighborhood totals) and street traffic attributes, and weak or missing on:
- closed-café negatives (58 verified),
- POIs by category,
- geocoded rent and land price,
- road network geometry,
- neighborhood polygons,
- dated reviews for open cafés.

Roughly half of Zhao's data inputs are covered in usable form. The biggest effort items are boundary and road geometry, a POI layer, and a cleaned, deduplicated café master with open/closed status.

### Cited Findings

| Zhao et al. data item | What the team has (best files) | Counts / quality | Gap to close |
|---|---|---|---|
| Complete café locations (positives + KDE) | Super Scan, Neighborhoods_From_Address, master_dataset_clean + Master_Dataset.csv, jeddah_cafes_data.csv, Deep Scan, 1_competitors_english, OSM | Union: 3,647 entities in bbox; 2,721 place_ids; 2,357 (strict) to 3,394 (lenient) cafés; about 47 closed cafés mixed in; 16.5% non-Jeddah rows in the "Updated/Verified" family; truncated coordinates in master_dataset_clean | Build one master: union by place_id, clip to city, filter categories, check `business_status`; estimate completeness |
| Chain branches | Name matching inside the union | Barn's ~88–92, Starbucks ~62–70, Bon 67, Dunkin ~34–36, Tim Hortons ~30–33, Costa 25, Kyan 25, etc.; Dr.Cafe 1, Half Million 3, %Arabica 0, Elixir Bunn 0 | Official branch lists; chain flag column |
| Closed cafés (negatives) | Closed List/Final, closed-20 set + All_Reviews locations, Deep | 58 permanently closed with coordinates (+2 temporary, +8 possible, about 5 without coordinates); `with_Coords` file fabricated (exclude 200 rows) | Far more negatives needed (systematic CLOSED_PERMANENTLY sweep); closure dates |
| POIs by category | Districts Statistics (55 districts, 7 categories); 60 malls; 39 mixed POIs | No point-level, category-complete Jeddah POI layer; financial = 0, commercial = 71 | Full POI extraction (OSM / Places types) |
| Population | `عدد السكان في كل حي.xlsx` and its derivatives | 156 neighborhoods, sum 3,623,456; no year; copy errors; English names collapse to 131 | Year/source; polygons or gridded population; cleaning |
| Rent / land price | sa_combined (≈165–208 unique shop listings, 61–62 neighborhoods); aqar clean (32) | Annual SAR, m², street width; no coordinates, no dates; apartment files likely synthetic; no land price | Geocoded rent listings; land-price/transaction data |
| Roads | None | — | Road network (e.g., OSM) for density and distance features |
| Traffic | TomTom-style street stats (198,515 rows, 214 streets, 8 time sets, Aug 2024); 35-district snapshot | No geometry; 62% of rows labelled "Jeddah-Central"; district coordinates in the snapshot are wrong | Segment geometry or street-name match to road network |
| Neighborhood boundaries | district_coords (25 points); address-parsed names | No polygons; 18–298 inconsistent label sets | Polygons + name crosswalk |
| Reviews | All_Reviews (6,180 dated reviews, 19 closed cafés); aggregated review features for 934 cafés | No dated raw reviews for open cafés locally | Re-scrape (or locate) dated reviews/oldest review per café |

All numbers in the table come from the files cited in Q1–Q8, e.g., [master_dataset_clean.xlsx](file:///C:/Users/Admin/Downloads/master_dataset_clean.xlsx), [All_Reviews.xlsx](file:///C:/Users/Admin/Downloads/All_Reviews.xlsx), [sa_combined.xlsx](file:///C:/Users/Admin/Downloads/sa_combined.xlsx), [3_traffic_english.csv](file:///C:/Users/Admin/Downloads/3_traffic_english.csv) and [district_coords.xlsx](file:///C:/Users/Admin/Downloads/district_coords.xlsx).

### Inferences
- Priority order to make a Zhao-style replication feasible:
  1. Neighborhood polygons + road network + POI layer. These are unblockers for any grid feature.
  2. A deduplicated café master with an open/closed status check. This fixes both the positives and the negatives.
  3. Geocode rent listings, or accept neighborhood-level rent.
  4. Dated reviews for the open-café master, only if temporal features are needed.
- Many "final", "verified" and "clean" file names do not correspond to cleaner data, so file names should not drive file selection. The provenance notes in Q1 should be used instead.

### Gaps
- I did not verify the exact variable list of Zhao et al. (2025) from the paper; the mapping uses the item list in the brief.
- Completeness against ground truth (a licensed-café register) could not be assessed locally.
