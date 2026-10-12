# Café Universe in Jeddah: How Many Exist, Can a Near-Complete List Be Obtained, Chains, Closures/Openings (as of 2026-10-08)

Conventions: **VERIFIED** = I opened the source or ran the query myself; the link or exact query and result are given. **UNVERIFIED** = from a search-engine summary or my own memory, not opened or not checkable. All empirical runs below were free, read-only, and done on 2026-10-08. No Apify actor runs, no Google API calls, no API keys used.

Study bounding box used everywhere (from the assignment): lon 39.05–39.35, lat 21.25–21.85. It roughly covers Jeddah city. The far north of Obhur/Durrat Al-Arous may be partly cut off, so treat counts as approximate for the "Jeddah" footprint.

Team data I read (read-only, not modified): `C:/Users/Admin/Downloads/Updated_Cafes_Data_1249.xlsx`. It has 1,249 rows with columns name / rating / updated review count / Latitude / Longitude. It has **no placeId, category, or closed-flag columns**.

---

## Q1. Official/credible counts of cafés in Saudi Arabia and Jeddah

### Takeaway
No official Jeddah-specific café count exists in public sources. The best official-ish national figure is **~61,000 café commercial registrations (CRs) plus ~27,000 "popular café" CRs at the end of H1 2025**, attributed to the Ministry of Commerce. Applying Jeddah's ~11.7% share of the national population gives roughly **~7,100 café CRs (+~3,150 popular-café CRs)**. That is an upper-bound-style number, because CRs are not outlets. The only "Jeddah = 10,000 cafés" figure is a weak, second-hand 2023 market-research claim.

### Cited Findings
- **VERIFIED.** The national count of CRs for café activity ("نشاط المقاهي") was 61,000 at the end of H1 2025. Existing CRs for "المقاهي الشعبية" (popular cafés) were about 27,000 at the same date. The article attributes both to the Ministry of Commerce, but indirectly ("ونسبت الصحيفة نفسها لوزارة التجارة"). Article dated 16-08-2025. No city breakdown. — [Annahar, 16 Aug 2025](https://www.annahar.com/economy/238008/السعوديون-يتناولون-36-مليون-كوب-قهوة-يوميا)
- **VERIFIED.** Al-Watan repeats "more than 61 thousand registered cafés" (أكثر من 61 ألف مقهى), counting specialty cafés and traditional coffee majlis together. It gives no source and no date for the data. Article dated 25 Dec 2025. — [Al-Watan](https://www.alwatan.com.sa/article/1175016)
- **VERIFIED, but weak source.** An opinion column says Saudi Arabia has about 60,000 cafés, Riyadh about 15,000 and **Jeddah about 10,000**. It cites a 2023 study by "Stats and Markets" (ستاتس آند ماركيتس). Column by Ahmed Ajab, 17 Jul 2024. I could not find or check the underlying study. — [Al-Madina, "فاتورة القهوة"](https://www.al-madina.com/article/896278/كتاب/فاتورة-القهوة)
- **VERIFIED.** The Ministry of Commerce's Q3-2025 quarterly business bulletin, as reported, gives only sector-level CR issuance. "Accommodation & food" had 10,602 new CRs in Q3 2025. Cafés are not isolated, and there is no city split. — [Al-Watan, 20 Oct 2025](https://www.alwatan.com.sa/ampArticle/1171672)
- **UNVERIFIED (search summary, not opened).** Total existing CRs were 1,918,512 at the end of Q2 2026: Riyadh region 668,108 and Makkah region 397,029, all activities combined. — [Sabq](https://sabq.org/article/tdWJnVh)
- **VERIFIED.** The Ministry of Commerce, as reported on 23 Sep 2025, gives about 1.7M active CRs nationally, with no activity breakdown. — [Okaz](https://www.okaz.com.sa/economy/na/2214666)
- **UNVERIFIED (search summary).** In 2020 the ministry issued 2,020 new "coffee shop" CRs and 5,302 restaurant CRs. This is old data (2021 article). — [Al-Eqtisadiah 2021](https://www.aleqt.com/2021/09/13/article_2169861.html)
- **VERIFIED.** Jeddah governorate population was 3,751,722 in the 2022 census (GASTAT, via Citypopulation). The national population was about 32.2M. — [Citypopulation](https://citypopulation.de/en/saudiarabia/makkah/0202__jiddah/); [AGBI](https://www.agbi.com/articles/average-age-in-saudi-is-29-as-2022-population-hits-32-2m/)
- **UNVERIFIED (search summary).** A market-research summary claims "over 5,130 branded coffee shop outlets" in Saudi Arabia. — [Nexdigm](https://www.nexdigm.com/market-research/report-store/ksa-cafes-and-bars-market/)
- I found **no** Jeddah-level café count from MOMRAH/Balady licences, GASTAT establishment statistics, the Jeddah Chamber, or a restaurants & cafés association. Searches in Arabic and English returned only national totals. (Search-based finding.)

### Inferences
- Jeddah's share of national population is 3.75M / 32.2M ≈ 11.65%. Applied to the national CR figures, that suggests about **7,100 café CRs** and **about 3,150 popular-café CRs** in Jeddah. This is an inference, not an official figure.
- CRs overstate outlets in some ways: dormant CRs, CRs never opened, and multi-activity CRs. They understate in others: one company CR can cover many branches. So CRs give the order of magnitude (thousands), not a count of points.
- The "10,000 cafés in Jeddah" claim probably includes traditional/shisha cafés and kiosks. It should be cited only as an unverified market estimate.

### Gaps
- No public Ministry of Commerce, Balady, or GASTAT table of cafés (ISIC 5630) by city. Getting one would likely need a data request to the Ministry of Commerce or Balady, or a look at the Ministry of Commerce quarterly bulletin's open-data annex (not checked).
- It is unclear whether the 27k popular-café CRs are inside or on top of the 61k.

---

## Q2. Free empirical counts: OpenStreetMap, Overture Maps, Foursquare OS Places (run on 2026-10-08)

### Takeaway
All three free sources are reachable. None of them is a complete or clean list of Jeddah cafés:
- **OSM: 338** café-like objects. Sparse.
- **Overture 2026-09-23.1: 1,272** coffee_shop/cafe places. About 1,158 remain after merging points within 20 m. There are no closed flags.
- **Foursquare OS Places (public mirror, release 2025-02-06): 5,967** café-category POIs. 5,720 have no `date_closed` and 3,630 were refreshed in 2024 or later. It is heavily inflated by stale records and duplicates.

Overlap with the team's Google list is low: only about 36% of the team's Google cafés have an Overture café within 50 m. That low overlap is itself evidence that the real universe is much larger than any single list.

### Cited Findings

**OpenStreetMap (Overpass): VERIFIED**
- Query, sent by POST to `https://overpass-api.de/api/interpreter` (OSM base timestamp 2026-10-08T10:07:21Z): `[out:json][timeout:100];(nwr["amenity"="cafe"](21.25,39.05,21.85,39.35);nwr["cuisine"~"coffee"](21.25,39.05,21.85,39.35);nwr["shop"="coffee"](21.25,39.05,21.85,39.35););out center tags;` — [Overpass API](https://overpass-api.de/api/interpreter)
  - Result: **338 elements** (285 nodes, 53 ways).
  - By tag: 285 `amenity=cafe`; 44 `amenity=fast_food` (mostly Dunkin' with `cuisine=donut;coffee_shop`); 7 `shop=coffee`.
  - 308 have a name and 93 have a `brand` tag. Top brands: دانكن 23, Dunkin' Donuts 21, ستاربكس 18, Starbucks 14, تيم هورتونز 8, Costa 3.
  - 106 have `opening_hours`. Only 16 have a `check_date`/`survey` tag, and only 1 has a `disused:`/`was:` lifecycle tag, so OSM is almost useless for closures.
- Technical note: overpass-api.de returned **HTTP 406** to curl from Git Bash, with both GET and POST. The same query worked from PowerShell `Invoke-WebRequest -Method Post`. Mirrors (private.coffee, kumi.systems) timed out. — [Overpass API](https://overpass-api.de/api/interpreter)

**Overture Maps Places: VERIFIED**
- Latest release on the public bucket: `2026-09-23.1` (earlier: 2026-08-19.0, 2026-09-23.0). It has 16 place parquet files of about 0.7 GB each. Listed via `https://overturemaps-us-west-2.s3.amazonaws.com/?list-type=2&prefix=release/&delimiter=/`. — [Overture S3](https://overturemaps-us-west-2.s3.amazonaws.com/?list-type=2&prefix=release/&delimiter=/)
- DuckDB 1.5.x with httpfs+spatial. The query took 27.6 s and used bbox predicate pushdown, so the whole files were not downloaded: `SELECT * FROM read_parquet('s3://overturemaps-us-west-2/release/2026-09-23.1/theme=places/type=place/*.parquet') WHERE bbox.xmin BETWEEN 39.05 AND 39.35 AND bbox.ymin BETWEEN 21.25 AND 21.85` returned **22,190 places of all categories**. — [Overture docs](https://docs.overturemaps.org/)
- Schema change worth knowing: this release has **no `categories` column**. It uses `basic_category` and `taxonomy{primary,hierarchy,alternates}`, plus `operating_status`, `confidence`, `brand`, `sources[]` (with `update_time`). Observed with DESCRIBE. — [Overture S3 release 2026-09-23.1](https://overturemaps-us-west-2.s3.amazonaws.com/?list-type=2&prefix=release/2026-09-23.1/theme=places/&delimiter=/)
- Filter `basic_category IN ('coffee_shop','cafe') OR taxonomy.primary IN ('coffee_shop','cafe','tea_room','coffee_roastery')` returns **1,272 cafés**:
  - by basic_category: coffee_shop 758, cafe 494
  - by taxonomy: tea_room 20, coffee_roastery 7
  - Nearby non-café categories: smoothie_juice_bar 64, bubble_tea_shop 5.
- Quality of the 1,272:
  - **`operating_status` is NULL for all 1,272**, so Overture gives no open/closed signal here.
  - Confidence: 202 at ≥0.9; 534 at 0.77–0.9; 389 at 0.5–0.77; 147 below 0.5. 736 are at ≥0.77.
  - Source records: Meta 826, Foursquare 258, Microsoft 173, AllThePlaces 15. Source `update_time` ranges from 2020-11-16 to 2026-09-17.
  - 226 café pairs lie within 30 m of each other. Merging points within 20 m leaves 1,158 clusters, so there are probably about 5–10% duplicates (e.g., "ستاربوكس"/"Starbucks" 4 m apart).
  - Random sample of names (mix of chains and independents): Costa Coffee, Dots for Donuts and Specialty Coffee, Ammar's Cafe, قهوة فرح, 65 degrees | ٦٥ درجة, Barn's | بارنز, Tim Hortons, لانا كافيه.
- In this release, **Dunkin'** is split across categories: fast_food_restaurant 75, coffee_shop 67, casual_eatery 17. Any café filter based on categories will undercount donut-coffee chains. (My query.)

**Foursquare OS Places: VERIFIED**
- The Hugging Face copy `foursquare/fsq-os-places` is **gated**. You must log in or sign up to Hugging Face, then tick "I agree" to the conditions, which include allowing use of your organisation's name and logo. The latest folder shown is `dt=2026-09-15`; the page also links `dt=2025-11-18`. Monthly updates, Apache-2.0 licence. I did **not** sign up. — [HF dataset page](https://huggingface.co/datasets/foursquare/fsq-os-places)
- An ungated public mirror exists on Source Cooperative with releases 2024-11-19, 2024-12-03, 2025-01-10 and 2025-02-06. It has 83 parquet files and is readable anonymously at S3 endpoint `data.source.coop`, bucket `fused`, prefix `fsq-os-places/2025-02-06/places/`. — [Source Cooperative fused/fsq-os-places](https://source.coop/fused/fsq-os-places)
- Schema date fields, quoted exactly from the docs:
  - `date_created`: "The date the POI entered our database. This does not necessarily mean the POI actually opened on this date"
  - `date_refreshed`: "The date the POI last had any single reference refreshed from crawl, users or human validation"
  - `date_closed`: "The date the POI was marked as closed in our database. This does not necessarily mean the POI actually closed on this date"
  - Other fields: `fsq_category_labels`, `latitude`/`longitude`, `unresolved_flags` (closed/duplicate/doesnt_exist, …). — [FSQ OS Places schema](https://docs.foursquare.com/data-products/docs/places-os-data-schema)
- DuckDB query on the mirror (42 s): `read_parquet('s3://fused/fsq-os-places/2025-02-06/places/*.parquet') WHERE latitude BETWEEN 21.25 AND 21.85 AND longitude BETWEEN 39.05 AND 39.35` returned **85,462 POIs of all categories** (82,617 without date_closed). — [Source Cooperative](https://source.coop/fused/fsq-os-places)
  - Café subset, meaning any label starting with "Dining and Drinking > Cafe, Coffee, and Tea House": **5,967**. Labels: Café 3,220; Coffee Shop 2,901; Tea Room 254; bare parent label 84. Labels overlap.
  - 5,720 have `date_closed IS NULL`.
  - **3,630** are open and refreshed on or after 2024-01-01; 3,071 are open and refreshed on or after 2024-07-01.
  - 1,972 are open, refreshed in 2024 or later, and labelled "Coffee Shop".
  - Only 247 (about 4%) have a `date_closed`, spread over 2012–2024 (2024: 23; 2023: 18; 2022: 22).
  - This mirror lacks the `unresolved_flags` column.
- `date_created` years for open FSQ cafés: 2019 550; 2020 530; 2021 788; 2022 678; 2023 598; 2024 437; 2025 (January only) 34. This roughly tracks the post-2019 café boom, but it is the date the POI entered the database, not the opening date. (My query.)
- Anecdotal community reports: some FSQ POIs carry very old `date_closed` with a recent `date_refreshed`, and closed places without a closed flag seem common. One user found ≥30% of FSQ fast-food POIs unusable in a Swiss check. — [OSM Community thread](https://community.openstreetmap.org/t/foursquare-releases-100m-poi-dataset-under-apache-2-0/121883)

**Cross-matching with the team's Google list: VERIFIED (my analysis)**
- Of the team's 1,249 rows:
  - **1,043** fall inside the study bbox and 1,061 inside a wider Jeddah box (lat 21.0–22.2, lon 38.9–39.6).
  - About 169 rows are elsewhere in Saudi Arabia; the 8 I sampled were all in Madinah (lat about 24.4–24.5, lon about 39.5–39.7).
  - **19 rows are outside Saudi Arabia** (latitudes up to 51.77).
  - Review counts: median 252, mean 697, P90 about 1,693, max 51,357. Only 10.7% have fewer than 10 reviews.

  Source: `Updated_Cafes_Data_1249.xlsx` read with DuckDB. — [Apify Google Maps Scraper page (the source of the team's data)](https://apify.com/compass/crawler-google-places)
- Distance-only overlap, Google (1,043) vs Overture (1,272):

  | Radius | Google points with an Overture café nearby | Overture points with a Google café nearby |
  |---|---|---|
  | 25 m | 248 | 238 |
  | 50 m | 375 | 361 |
  | 100 m | 528 | 512 |
  | 200 m | 686 | 721 |

  Coordinates agree well where both sources hold the same place: for Starbucks, Google and Overture points are typically 0–14 m apart. So the low overlap reflects different place sets, not coordinate error. — [Overture S3](https://overturemaps-us-west-2.s3.amazonaws.com/?list-type=2&prefix=release/2026-09-23.1/theme=places/&delimiter=/)
- One-to-one name+distance matches. Name similarity uses difflib/Jaccard after stripping "coffee/cafe/كافيه/قهوة"; aliases were added only for chains.

  | Source | Matches with Google (≤100 m & sim ≥ 0.6 / ≤150 m & sim ≥ 0.45) | Chapman N |
  |---|---|---|
  | Overture | 109 / 129 | ≈12,100 / 10,200 |
  | OSM | 38 / 43 | ≈9,100 / 8,000 |
  | FSQ (open, refreshed ≥2023, n = 4,365) | 275 / 328 | ≈16,500 / 13,900 |

  Name-based matching undercounts true matches because of Arabic vs English names for independents, so these N values are biased upward. — (my script; data from [Overture](https://docs.overturemaps.org/), [Overpass](https://overpass-api.de/api/interpreter), [FSQ mirror](https://source.coop/fused/fsq-os-places))
- Distance-only Chapman estimates, Google × Overture: 25 m gives N ≈ 5,340; 50 m gives N ≈ 3,530; 100 m gives N ≈ 2,510. (My calculation: (n1+1)(n2+1)/(m+1) − 1, with n1 = 1,043 and n2 = 1,272.)

### Inferences
- OSM (338) covers only a small fraction of Jeddah's cafés. It should be used only as a validation layer.
- Overture's place total in the bbox (22,190 POIs of all kinds, against FSQ's 85,462) shows its Saudi coverage is thin. It is not a substitute for Google Maps.
- Capture-recapture has two biases pulling in opposite directions:
  - It is biased **downward**, because both sources favour well-known places (positive dependence) and because 50–100 m distance matches over-match in café clusters.
  - It is biased **upward**, because of Overture's stale entries and duplicates, and because names fail to match across Arabic and English.

  Taking all of this together, a reasonable working estimate is **about 2,500–5,500 Google-visible cafés/coffee shops currently in Jeddah, central about 3,500**. That excludes most traditional/shisha "popular cafés", which push the registered total toward the about 7,000–10,000 implied by CRs and the 2023 claim.
- FSQ's 3,630 "open and refreshed ≥2024" is of the same order as the 2,500–5,500 estimate. Its chain counts are inflated about 1.7–3× (see Q4), which suggests FSQ's real café count is lower than its raw total.
- The team list leans toward popular places: median 252 reviews and only 10.7% with fewer than 10. That fits search-ranked scraping, which returns prominent places first. For a Zhao-style model where existing stores are the positives, this is a **selection bias**: the positives over-represent successful high-street cafés and under-represent kiosks and new or small shops.

### Gaps
- I could not access the newest FSQ release (dt=2026-09-15), because it needs a Hugging Face sign-up, which I am not allowed to do. The mirror data is 20 months old.
- I did not match by placeId: the team file has no placeId, and the other sources have no Google IDs. A proper recapture would need the team's raw Apify JSON (with placeId and categories) plus name transliteration.
- My bbox is not the official Jeddah boundary. The Jeddah municipality polygon was not obtained.

---

## Q3. Apify Google Maps Scraper (compass/crawler-google-places): full-city coverage, fields, limits, pricing

### Takeaway
The actor can cover a whole city. It splits the area into map tiles internally, which avoids Google's 120-results-per-view cap. Inputs: a `customGeolocation` polygon, several distinct search terms, `maxCrawledPlacesPerSearch` left empty, and closed places kept (`skipClosedPlaces=false`, no category filter). Deduplicate by `placeId`.

Pricing, verified from the actor's public API, effective 2026-06-30:
- **$0.004 per place** on the FREE tier, $0.003 BRONZE, $0.002 SILVER.
- Reviews: **$0.0005 per review** on FREE.
- Place-details add-on: $0.002 per place on FREE.
- Filter add-on: $0.001 per place per filter.

`reviewsSort` has **no "oldest" option**.

### Cited Findings
- **VERIFIED (public, token-free API `https://api.apify.com/v2/acts/compass~crawler-google-places`).** Title "Google Maps Scraper", 637,953 users, 42.2M runs. Pricing model PAY_PER_EVENT, current pricing started 2026-06-30. Per-event USD by tier (FREE / BRONZE / SILVER / GOLD):

  | Event | FREE | BRONZE | SILVER | GOLD |
  |---|---|---|---|---|
  | place-scraped | 0.004 | 0.003 | 0.002 | 0.0015 |
  | filter-applied | 0.001 | 0.001 | 0.00075 | 0.000525 |
  | place-details-scraped | 0.002 | 0.002 | 0.0015 | 0.00105 |
  | review-scraped | 0.0005 | 0.0005 | 0.00037 | 0.00026 |
  | image-scraped | 0.0005 | 0.0005 | 0.00037 | 0.00026 |
  | contact-details | 0.002 | 0.002 | 0.0015 | 0.00105 |

  Actor start: $0.00005. Minimal max charge: $0.50.

  — [Apify actor API](https://api.apify.com/v2/acts/compass~crawler-google-places); [actor page](https://apify.com/compass/crawler-google-places)
- **VERIFIED.** Filter-applied description: "Extra cost per place for each filter applied (e.g. category, title match, minimum stars, website availability, or skipping closed places). Final price = places scraped * filter price * number of filters." — [Apify actor API](https://api.apify.com/v2/acts/compass~crawler-google-places)
- **VERIFIED (input schema from the default build 0.14.763, built 2026-10-06):**
  - `reviewsSort` enum = `['newest','mostRelevant','highestRanking','lowestRanking']`, default `newest`. **There is no oldest sort.**
  - `reviewsStartDate` requires "Newest" sort.
  - `maxReviews`: "To extract all reviews, set this to 99999". The `place-details` charge applies to every place scraped for reviews.
  - `maxCrawledPlacesPerSearch`: "If you want to scrape all the places available, leave this field empty."
  - `skipClosedPlaces` default false: "Skip places that are marked as temporary or permanently closed."
  - `searchMatching` enum `all|only_includes|only_exact`.
  - `allPlacesNoSearchAction` enum `''|all_places_no_search_ocr|all_places_no_search_mouse` (scrapes all pins visible on the map; zoom 1–21).
  - `reviewsOrigin` `all|google`.
  - `language` includes `ar`.

  — [Apify build API](https://api.apify.com/v2/acts/compass~crawler-google-places/builds/default); [input schema page](https://apify.com/compass/crawler-google-places/input-schema)
- **VERIFIED (README).**
  - Whole-area scraping: "You can just set the whole country or state as the location", and the scraper "intelligently splits it into subregions internally".
  - `customGeolocation` accepts `Polygon`, `MultiPolygon`, or `Point` (+`radiusKm`, default 5 km). Coordinates are in [lon, lat] order, and the first and last polygon coordinates must be identical.
  - "Location settings always take priority over Geolocation."
  - "a single location query per run". Use the Orchestrator actor (which deduplicates) or several polygons for more.
  - Automatic city polygons "may be smaller than expected (e.g., they don't include agglomeration areas)".
  - The actor bypasses "the limitation of Google Maps of displaying (and scraping) no more than 120 places per area". However, searching without a location, or with the location typed into the search term (e.g., "restaurant Pittsburgh"), limits results to "a maximum of 120".
  - Use distinct search terms; duplicates "will just increase the time of a run without providing more results".
  - Category filtering "can sometimes lead to false negatives".

  — [Apify actor page](https://apify.com/compass/crawler-google-places)
- **VERIFIED (README output example).** Fields: `placeId`, `title`, `categoryName`, `categories[]`, `totalScore`, `reviewsCount`, `price` (e.g. "$$"), `openingHours[]` (day/hours), `permanentlyClosed` (bool), `temporarilyClosed` (bool), `location` lat/lng. Each review item holds up to 5,000 reviews, so a place with 50,000 reviews becomes 10 items. — [Apify actor page](https://apify.com/compass/crawler-google-places)
- **VERIFIED (team context, from the assignment).** Earlier Google Places API Nearby Search was capped at 60 results per query point. The page above confirms Google UI views cap at 120.
- **UNVERIFIED (my recollection).** Apify's free plan includes about $5 per month of platform credit, and the paid Starter plan is about $29–39 per month and maps to the BRONZE tier. The plan prices were not opened.

### Inferences
**Recommended configuration** (a design inference, not run):
- `customGeolocation` = Jeddah municipal boundary as a `MultiPolygon`, optionally split into 4–8 sub-polygons per run so that runs stay manageable.
- `searchStringsArray` of about 10–12 distinct terms in Arabic and English: "cafe", "coffee shop", "كافيه", "كوفي", "قهوة", "مقهى", "قهوة مختصة / specialty coffee", "محمصة / coffee roasters", "drive thru coffee", "شاي / tea house", "donut shop" (needed to capture Dunkin'), "dessert cafe".
- `language`: run `ar` and/or `en`.
- `maxCrawledPlacesPerSearch` empty; `skipClosedPlaces=false`; no `categoryFilterWords`.
- Filter by `categories[]` locally afterwards. This saves $0.001 per place per filter and keeps closed places.
- Deduplicate by `placeId`.

**Cost estimate** (inference):
- Each search term charges every place it returns, so places are paid for again across terms. With a universe of about 3,000–5,000 cafés and about 10 terms that overlap heavily, expect roughly 15k–35k charged place events. That is about **$60–140 on FREE** ($0.004) or about **$30–70 on SILVER**.
- Scraping all map pins (`allPlacesNoSearchAction`) over Jeddah would charge every POI. FSQ shows more than 85k POIs in the bbox, so that would be **≥$340** on FREE. Not recommended.
- A cheaper validation run is possible: re-run only the 3–4 most productive terms on one or two sub-polygons and measure how many new placeIds appear (a saturation check).

### Gaps
- No published, independent audit of how complete the actor is against ground truth. Completeness has to be judged empirically (saturation and recapture; see Q6).
- I did not open Apify's plan-price page, so the monthly plan fees above are UNVERIFIED.

---

## Q4. Chain-café branch counts in Jeddah (for the "chain branches as expert-chosen positives" variant)

### Takeaway
Across about 19 chains, Jeddah has roughly **250–450 chain branches**:
- The team's Google list has only **136** of them.
- Overture, after deduplication, gives **436**; the stale FSQ gives **588**; OSM gives **126**.

The largest single brands are Dunkin' (about 90–110), Starbucks (**48 on the official locator**, which is a lower bound; likely about 50–85), and Barn's (about 70–115). Even all chains pooled are well below Zhao et al. (2025)'s per-brand Shanghai samples (about 1,035 Luckin and about 1,167 Starbucks; figures as given in the assignment, not re-checked). A single-brand Jeddah model would have fewer than about 100 positives.

### Cited Findings
- **VERIFIED.** Starbucks (Alshaya) store locator: "**48 Locations in Jeddah**". The same locator states "Starbucks 270 Locations in Saudi Arabia" across 22 cities. — [Alshaya locator – Jeddah](https://locations.alshaya.com/starbucks/sa/jeddah); [Alshaya locator – KSA](https://locations.alshaya.com/starbucks/sa)
- **UNVERIFIED (search summaries; underlying articles not opened).** Alshaya operated 477 Starbucks stores in KSA (Mar 2025), or 488 per World Coffee Portal. The 400th KSA store opened at Jeddah Park in July 2023. — [World Coffee Portal](https://www.worldcoffeeportal.com/news/starbucks-reaches-400-stores-in-saudi-arabia-with-new-reserve-outlet/); [WCP Mar 2025](https://portal.worldcoffeeportal.com/Latest/News/2025/March/Starbucks-and-Alshaya-Group-explore-retail-partner)
- **UNVERIFIED (search summaries).**
  - Barn's (HQ Jeddah): about 850 stores in the region with about 600 in KSA (AGBI, Apr 2025). This conflicts with 700 in KSA (WCP, Apr 2024) and 650 in 82 cities (Jan 2024). — [AGBI](https://www.agbi.com/food-drink/2025/04/saudi-coffee-chain-barns-plans-ipo-on-tadawul); [WCP](https://www.worldcoffeeportal.com/news/saudi-arabias-barns-reaches-700-stores-ahead-of-planned-global-expansion)
  - Dunkin' opened its 800th KSA store in late 2024 (Shahia Food). — [WCP](https://www.worldcoffeeportal.com/news/dunkin-reaches-800-stores-in-saudi-arabia-with-riyadh-outlet)
  - Kyan had more than 312 branches including the GCC (Feb 2025) or 356 (Verdict, Jan 2025). — [Mubasher](https://www.sharikatmubasher.com/media-hub/news/21466085/kyan-caf-network-spans-over-312-branches-in-saudi-arabia-beyond?lang=en)
  - Half Million: "over 60 stores" in KSA. — [IraqiNews](https://www.iraqinews.com/iraq/saudi-coffee-chain-half-million-plans-baghdad-expansion/)
  - Costa: 100 outlets in KSA (date not checked). — [WCP](https://www.worldcoffeeportal.com/news/costa-coffee-reaches-100-outlets-in-saudi-arabia-with-alghanim-industries/)
- **VERIFIED (2023 data; PDF text extracted).** GapMaps 2023 Saudi Café Retail Network Report:
  - Store counts: Dunkin' 664, Starbucks 434, Tim Hortons 143, Krispy Kreme 115, Dr Cafe 108, Costa 53, Java Time 25, PAUL 15, Cafe Bateel 8.
  - Totals: 9 brands, 1,566 locations, 1,122 of them in the 3 largest cities (Riyadh, Jeddah, Dammam).
  - Method: counts "as published by brands on company websites and search engine verification".

  — [GapMaps 2023 PDF](https://www.gapmaps.com/wp-content/uploads/2023/07/Cafe-Report-Saudi-2023.pdf)
- **VERIFIED (my name-match counts in the bbox).** Overture and FSQ branches were merged when within 60 m. FSQ = open and refreshed ≥2024. Name keywords in Arabic and English.

  | Chain | Team Google list | Overture (raw → dedup) | FSQ (raw → dedup) | OSM |
  |---|---|---|---|---|
  | Starbucks | 23 | 153 → 129 | 177 → 143 | 34 |
  | Barn's | 40 | 74 → 68 | 140 → 116 | 21 |
  | Dunkin' | **0** | 161 → 111 | 108 → 92 | 45 |
  | Tim Hortons | 15 | 25 → 25 | 41 → 36 | 8 |
  | Costa | 23 | 16 → 14 | 36 → 35 | 5 |
  | Half Million | **0** | 6 → 6 | 10 → 8 | 1 |
  | Dr.Cafe | **0** | 2 → 1 | 1 → 1 | 0 |
  | Kyan | 16 | 14 → 14 | 25 → 21 | 1 |
  | Brew92 | 4 | 4 → 4 | 10 → 9 | 1 |
  | %Arabica | 1 | 2 → 2 | 4 → 4 | 0 |
  | Caribou | 2 | 0 → 0 | 1 → 1 | 0 |
  | Joffrey's | **0** | 4 → 4 | 20 → 18 | 3 |
  | Overdose | 7 | 5 → 5 | 26 → 25 | 4 |
  | Camel Step | 1 | 1 → 1 | 1 → 1 | 0 |
  | Elixir Bunn | 0 | 2 → 2 | 0 → 0 | 0 |
  | Krispy Kreme | **0** | 38 → 34 | 59 → 55 | 1 |
  | Coffee Bean & Tea Leaf | 4 | 9 → 9 | 17 → 16 | 2 |
  | Bateel | 0 | 10 → 7 | 8 → 7 | 0 |
  | **Total** | **136** | **436** | **588** | **126** |

  Data sources: [Overture](https://docs.overturemaps.org/), [FSQ mirror](https://source.coop/fused/fsq-os-places), [Overpass](https://overpass-api.de/api/interpreter).

### Inferences
- **The official locator undercounts Starbucks.** It lists 270 KSA stores against about 477–488 reported. Scaling Jeddah's 48 by 477/270 gives about 85, so the true Jeddah Starbucks count is probably **about 50–85**.
- **The open datasets overcount Starbucks.** Overture (129) and FSQ (143) include stale and duplicate records, so chain counts from them are inflated by about 1.5–3×.
- Dunkin' is consistent with its national scale: about 800 in KSA × about 12–15% city share is about 95–120, against Overture's 111.
- **The team's Google list misses whole chains:**
  - Dunkin' 0, Krispy Kreme 0, Half Million 0, Dr.Cafe 0, Joffrey's 0.
  - It has only 23 of the 48 or more Starbucks (≤48%).

  The cause is likely the search terms and categories used: Dunkin' and Krispy Kreme sit under "Donut shop" or fast food. This is direct evidence that the 1,249 list is incomplete even for the most visible brands.
- For the chain-positives variant:
  - Pooled chains give about **250–450 positives**, enough for a pooled model.
  - Single-brand models (as in Zhao 2025) would have fewer than about 100–130 positives per brand, about 10× fewer than Shanghai's Luckin or Starbucks.
  - Consider pooling "international chains" against "Saudi specialty chains" (Barn's, Kyan, Half Million, Brew92, Overdose, Camel Step, Elixir Bunn).

### Gaps
- I did not obtain official Jeddah counts for Barn's, Dunkin', Tim Hortons, Dr.Cafe, Kyan, Half Million, Costa, Brew92, Joffrey's, Overdose, Camel Step or Elixir Bunn. Their locators are mostly apps. The best route is a targeted Apify run per brand with `searchMatching=only_includes` over the Jeddah polygon. Each brand run would cost under $1.
- The Zhao 2025 Shanghai counts (about 1,035 Luckin, about 1,167 Starbucks) were taken from the assignment and not re-checked against the paper.

---

## Q5. Closure detection and opening-date proxies

### Takeaway
**Closures:** the Google-based `permanentlyClosed` / `temporarilyClosed` flags from the Apify scraper are the most practical signal. Keep closed places in the run (`skipClosedPlaces=false`, which also avoids the filter fee). Google keeps closed listings for an undefined time; community reports range from days to years, and there is no official policy. FSQ `date_closed` is sparse (about 4% of Jeddah café POIs) and records when the database changed, not the real closure date. Overture's `operating_status` is empty for all Jeddah cafés.

**Openings:** the earliest Google review is the best proxy. The scraper cannot sort by oldest, so you must pull all reviews with newest sort. For the team's 1,249 places that is about 847k reviews, about **$424 on FREE**. A capped pull is much cheaper:
- cap 100 reviews per place: about $49
- cap 300 reviews per place: about $117

A capped pull gives the exact earliest review for small places and a "open since at least" bound for big ones. FSQ `date_created` is a free but noisy secondary proxy.

### Cited Findings
- **VERIFIED.** The scraper outputs `permanentlyClosed` and `temporarilyClosed` booleans. `skipClosedPlaces` (default false) "Skip[s] places that are marked as temporary or permanently closed". Skipping closed places is billed as a filter add-on. — [Apify actor page](https://apify.com/compass/crawler-google-places); [Apify actor API](https://api.apify.com/v2/acts/compass~crawler-google-places)
- **VERIFIED.** `reviewsSort` values are newest, mostRelevant, highestRanking, lowestRanking. **There is no oldest.** "To extract all reviews, set this to 99999". The per-place details charge ($0.002 FREE) applies to every place scraped for reviews. Reviews cost $0.0005 each on FREE and $0.00037 on SILVER. — [Apify build API](https://api.apify.com/v2/acts/compass~crawler-google-places/builds/default)
- **VERIFIED (my calculation on the team file).**

  | Reviews pulled | Total reviews | Cost on FREE | Cost on SILVER |
  |---|---|---|---|
  | All reviews (1,249 places) | 847,339 | ≈ $424 + $2.50 details | ≈ $313 |
  | Cap 100 per place | 98,286 | ≈ $49 | — |
  | Cap 300 per place | 233,898 | ≈ $117 | — |
  | Cap 500 per place | 328,234 | ≈ $164 | — |
  | Cap 1,000 per place | 471,966 | ≈ $236 | — |

  — [Apify actor API](https://api.apify.com/v2/acts/compass~crawler-google-places)
- **VERIFIED (community or vendor sources, not official Google policy).** Google publishes no removal timeline for "permanently closed" listings:
  - Closed profiles usually stop appearing to customers within a few days, but full removal is not guaranteed. — [Synup](https://www.synup.com/how-to/how-to-delete-remove-google-maps-listings)
  - Forum reports range from about two weeks to years. — [Local Search Forum](https://localsearchforum.com/threads/how-long-does-it-take-for-the-pin-on-google-maps-to-be-removed.62271/latest)
  - Google "want[s] to keep a record" of closed listings at addresses taken over by a new business. — [Local Search Forum](https://localsearchforum.com/threads/delete-permanently-closed-listing-if-poss-before-creating-new-listing-at-same-address.58241/latest)
  - How to remove a closed listing for good. — [Local Visibility System](https://www.localvisibilitysystem.com/2022/03/30/how-to-remove-a-permanently-closed-google-business-profile-page-from-google-maps-for-good/)
- **VERIFIED.** FSQ field semantics:
  - `date_closed`: "does not necessarily mean the POI actually closed on this date"
  - `date_created`: "does not necessarily mean the POI actually opened on this date"

  — [FSQ schema](https://docs.foursquare.com/data-products/docs/places-os-data-schema)
- **VERIFIED (my query, FSQ 2025-02-06 mirror).** Jeddah café POIs: 247 of 5,967 (about 4%) have `date_closed`. 2,090 of the "open" ones were last refreshed before 2024, so they are probably stale or closed without a flag. — [FSQ mirror](https://source.coop/fused/fsq-os-places)
- **VERIFIED (my query).** Overture 2026-09-23.1: `operating_status` is NULL for all 1,272 Jeddah cafés. Each record has `sources[].update_time` (2020-11-16 to 2026-09-17). — [Overture S3](https://overturemaps-us-west-2.s3.amazonaws.com/?list-type=2&prefix=release/2026-09-23.1/theme=places/&delimiter=/)
- **VERIFIED (my query).** In OSM, only 1 of 338 cafés has a lifecycle prefix (`disused:` or `was:`) and 16 have `check_date`/`survey`. — [Overpass](https://overpass-api.de/api/interpreter)
- **Team context (from the assignment; not re-checked).** About 67 cafés verified permanently closed out of 1,249, about 5.4%.

### Inferences
- **Closure panel.** Re-scrape the same polygon and search terms at intervals and compare placeIds:
  - newly `permanentlyClosed` means a closure
  - a placeId seen for the first time with a first review date close to the scrape date means an opening

  The team's 5 May 2026 scan plus a fresh October 2026 scan already gives about a 5-month window.
- **Stale listings.** Closed places can stay on Google Maps for years with the closed flag. A single scrape therefore captures closures from several past years, but without dates. To date a closure, use the newest review date, which is cheap: `maxReviews` = 1–5 with newest sort.
- **Opening date.** Earliest review ≈ opening (lagged by weeks). For a cap-K pull, if `reviewsCount` ≤ K you get the exact earliest review. Otherwise you get a lower bound on age ("open since at least the date of the K-th newest review"). For a site-suitability study, a capped pull (K = 100–300) is enough to separate new (< about 2 years) from established cafés.
- A cheap cross-check is FSQ `date_created` (free). It correlates loosely with opening for places created after about 2015, because the database grew fast before that.

### Gaps
- No official Google statement on how long closed places are retained. No measured Saudi-specific retention.
- I did not test whether the Apify reviews output includes the original "publishedAtDate" for very old reviews ("a year ago" granularity). I did not run any paid actor.

---

## Q6. Bottom line: completeness of the team's 1,249-café list and the best route to ≥90% completeness

### Takeaway
- Only **about 1,061 of the 1,249 rows are actually in Jeddah**. About 169 are elsewhere in Saudi Arabia (the ones I sampled were in Madinah) and 19 are outside Saudi Arabia.
- Against an estimated universe of **about 2,500–5,500 Google-visible cafés/coffee shops (central about 3,500)**, the team list is roughly **20–40% complete**.
- It is skewed toward popular places: median 252 reviews.
- It misses entire chains: Dunkin' 0, Krispy Kreme 0, Half Million 0, Dr.Cafe 0, and only 23 of 48 or more Starbucks.

**The best route to ≥90%:**
1. A fresh Apify `compass/crawler-google-places` run over a Jeddah boundary polygon, with about 10–12 distinct Arabic and English search terms, no result cap, closed places kept, and deduplication by placeId (about **$60–140** on the FREE tier, about $30–70 on SILVER).
2. Completeness validated by a saturation check and by recapture against Overture, OSM and FSQ.
3. Optionally, a capped review pull for opening dates (about **$50–120**).

**Total about $110–260.**

### Cited Findings
- **VERIFIED (my analysis).** The team file has 1,043 rows in the bbox, 1,061 in the wider Jeddah box, and 19 outside Saudi Arabia. Review median is 252 and 10.7% have fewer than 10 reviews. Chain gaps are as in Q4. — [team data scraped with Apify Google Maps Scraper](https://apify.com/compass/crawler-google-places)
- **VERIFIED (my analysis).** Only 375 of 1,043 (36%) of the team's Jeddah points have any Overture café within 50 m. Distance-based Chapman estimates are about 2,510–5,340. Name-based estimates are 8,000–16,500, biased upward. — [Overture](https://docs.overturemaps.org/); [Overpass](https://overpass-api.de/api/interpreter); [FSQ mirror](https://source.coop/fused/fsq-os-places)
- **VERIFIED.** National café CRs are about 61k (H1 2025), which scales to about 7.1k in Jeddah by population. — [Annahar](https://www.annahar.com/economy/238008/السعوديون-يتناولون-36-مليون-كوب-قهوة-يوميا)
- **VERIFIED.** Apify per-place price $0.004 (FREE) / $0.002 (SILVER); review $0.0005 / $0.00037; filter add-on $0.001 per place per filter. — [Apify actor API](https://api.apify.com/v2/acts/compass~crawler-google-places)

### Inferences
**Completeness estimate:** 1,061 / (2,500–5,500) ≈ 19–42%. The central estimate is about 30%. Even the most optimistic case, a universe of about 2,500 with distance matching at 100 m, gives only about 42%.

**Protocol for ≥90%** (a design, not executed):
1. Get the Jeddah municipality boundary, for example from OSM `admin_level` relations or Balady. Split it into about 6 sub-polygons.
2. Run the scraper with about 12 terms (see Q3) and `language=ar`, then repeat the top 4 terms with `language=en`. Leave `maxCrawledPlacesPerSearch` empty, set `skipClosedPlaces=false`, and use no category filter.
3. Union the results and deduplicate by `placeId`. Then filter locally on `categories[]` containing any of: Coffee shop, Cafe, Espresso bar, Coffee roasters, Coffee stand, Tea house, Donut shop (chains), Dessert shop (optional), and the Arabic equivalents.
4. **Saturation test:** re-run 3 high-yield terms with a higher `zoom` on 2 dense sub-polygons (e.g., Al-Rawdah/Tahlia and Obhur). If fewer than about 5% new placeIds appear, the list is near saturation.
5. **External recapture:**
   - At least 90% of Overture cafés with confidence ≥0.77 (736) should have a Google match within 50 m.
   - All 48 Starbucks from the Alshaya locator should be present.
   - At least 90% of OSM named cafés (308) should be matched.

   Report the Chapman estimate with the new list as n1.
6. Keep the closed places as a separate "negatives / failures" layer, with the newest-review date as the closure proxy.

**Cost** (inference):
- Places: about 15k–35k charged events, about $60–140 on FREE.
- Optional capped reviews (cap 100–300 over about 3,500 places): about 3,500 × median-capped reviews (about 80–190) × $0.0005 ≈ $140–330 on FREE, or about 26% less on SILVER. For the team's existing 1,249 places alone, about $49–117.

**Implication for the Zhao-replication design:**
- With about 3,500 café positives citywide, KDE of existing stores and positive/unlabeled sampling are feasible.
- With the current list, KDE would be biased toward popular corridors and against kiosk- or drive-thru-heavy districts.
- The chain-positives variant has about 250–450 points. Use pooled chains, not single brands.

### Gaps
- The true universe size cannot be pinned down without a fresh, exhaustive Google scrape. The estimate here rests on capture-recapture between imperfect sources, and the bias directions conflict.
- The cost range depends on how much the search terms overlap in Jeddah. It could be narrowed with a small pilot run (about $1–3) on one sub-polygon. Not run, because paid services are excluded from this task.
- Not checked: whether Google's own categories for Jeddah kiosk-style drive-thru coffee carts are "Coffee shop" or "Coffee stand". This affects which terms and categories are needed.
