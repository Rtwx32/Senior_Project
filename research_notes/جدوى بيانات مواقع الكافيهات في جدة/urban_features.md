# Urban feature data layers for Jeddah, for replicating the Zhao et al. (2023, 2025) grid-based café site-suitability models

Research date: 2026-10-08. Every claim is tagged **VERIFIED** (empirical query run on 2026-10-08, or the page was fetched and read) or **UNVERIFIED** (taken from a search snippet or prior knowledge and not re-checked).

How the empirical checks were run. Scripts and outputs are in the session scratchpad and were not saved to the project.
- **OSM**: Overpass API at `https://overpass-api.de/api/interpreter`. Queries were `[out:json][bbox:21.25,39.05,21.85,39.35]; nwr[...]; out count;`, plus `area(3612429519)` for the Jeddah governorate (OSM relation 12429519). OSM data timestamp was `2026-10-08T09:48–09:55Z`.
- **Overture Maps**: release **2026-09-23.1** (the latest; see the [S3 listing](https://overturemaps-us-west-2.s3.us-west-2.amazonaws.com/?list-type=2&prefix=release/&delimiter=/), which shows 2026-08-19.0, 2026-09-23.0 and 2026-09-23.1). Read with DuckDB 1.5.6 from `s3://overturemaps-us-west-2/release/2026-09-23.1/theme=places/type=place/*`, filtered on `bbox.xmin BETWEEN 39.05 AND 39.35 AND bbox.ymin BETWEEN 21.25 AND 21.85`. The Jeddah places extract took 12 s.
- **Rasters**: read with rasterio over HTTP range requests (ESA WorldCover on AWS) or after downloading (WorldPop, ~55 MB per file). Polygons come from Overture divisions, which are derived from OSM.

---

## Which Jeddah source best covers each Zhao feature? (feature matrix)

### Takeaway
About two-thirds of the Zhao (2025) feature set can be rebuilt for Jeddah from free, openly licensed data at 100 m or finer: population, built-up area, nighttime light, topography, road density, and POI kernel densities (KDEs). Six features are weak or need substitutes:
- distance to office building (no office-building inventory);
- distance to subway (Jeddah has no metro);
- distance to bus stop (no GTFS, and only about 49 OSM stops);
- the residential-POI KDE (no residential POI class in Overture);
- land rent (dashboards only, no bulk grid- or district-level download);
- footfall (no free source).

POI density in the free Jeddah sources is about 20x lower per km² than the 1.5 M Amap POIs used for Shanghai.

### Cited Findings

| # | Zhao feature | Best free Jeddah source (licence) | Resolution / year | Status |
|---|---|---|---|---|
| 1 | Distance to nearest office building | Overture places `corporate_or_business_office` (300 in bbox) plus OSM `office=*` (201) and `building=office` (4) | points, 2026 | VERIFIED counts; **weak** |
| 2 | Distance to university | Hand-curated list: 5 universities (KAU, University of Jeddah, Effat, Dar Al-Hekma, UBT) plus colleges; OSM `amenity=university` 30 objects, `college` 5; Overture `college_university` 120, `campus_building` 111 | points/polygons | VERIFIED counts |
| 3 | Distance to shopping mall | OSM `shop=mall` 43; Overture `shopping_mall` 206 (needs de-duplication and cleaning) | points/polygons, 2026 | VERIFIED counts |
| 4 | Distance to subway station | **No metro.** Substitute with the 2 Haramain HSR stations (OSM `railway=station` = 3 objects), and/or distance to major arterials (OSM motorway/trunk/primary) | — | VERIFIED (OSM) |
| 5 | Distance to bus stop | OSM `highway=bus_stop` 49 nodes and 0 `route=bus` relations; no GTFS in the Mobility Database | 2026 | VERIFIED; **weak** |
| 6–16 | KDE of 11 POI categories | Overture places 2026-09-23.1 (CDLA-Permissive-2.0 / Apache-2.0 / CC0 per source), merged with OSM (ODbL) | 22,190 places in bbox | VERIFIED |
| 17 | Population density | WorldPop Global2 R2025A, 100 m constrained, annual 2015–2030 (CC BY 4.0) | 100 m | VERIFIED (file exists) |
| 18 | Nighttime light | NASA Black Marble VNP46A4 annual 2012–2025; EOG VNL v2.2 annual 2012–2024 | ~500 m (15″) | VERIFIED (listing) |
| 19 | Road network density | OSM highways, ~15,069 km in bbox (ODbL) | vector, 2026 | VERIFIED |
| 20 | Topography | Copernicus DEM GLO-30 (tile N21E039 on AWS) | 30 m | VERIFIED (tile exists) |
| 21 | Land rent/price | MoJ / REGA real-estate indicators (district price per m²) and the Ejar rental index; interactive only | district, monthly | UNVERIFIED (snippets); covered in `rent_land_value.md` |
| 22 | Built-up flag | ESA WorldCover 2021 v200 (10 m, CC BY 4.0); GHSL BUILT-S R2023A; Overture buildings (330,007 footprints) | 10 m / 100 m | VERIFIED |
| 23–24 | Competitor distance and density | Overture `coffee_shop` 751 + `cafe` 492 (≈1,272 café-type places in bbox); OSM `amenity=cafe` 285 | points, 2026 | VERIFIED counts |

- Zhao (2025) used **1.5 million Amap POIs** for Shanghai, per the task brief. The free Jeddah equivalent is **22,190 Overture places** in a ~2,060 km² bbox, about **10.8 POIs/km²**. Shanghai's 1.5 M over its ~6,340 km² administrative area is ≈237/km² (Shanghai area is UNVERIFIED prior knowledge). Overture count is VERIFIED by DuckDB query on `theme=places` release 2026-09-23.1 — [Overture release listing](https://overturemaps-us-west-2.s3.us-west-2.amazonaws.com/?list-type=2&prefix=release/&delimiter=/)
- OSM inside the same bbox has only **4,502 `amenity=*`**, **1,655 `shop=*`**, **201 `office=*`** and **305 `tourism=*`** objects. VERIFIED by Overpass `out count`, OSM base 2026-10-08T09:48Z — [Overpass API](https://overpass-api.de/api/interpreter)
- **Overture licences.** VERIFIED (page read) — [Overture attribution page](https://docs.overturemaps.org/attribution/)
  - Places carry per-source licences: CDLA-Permissive-2.0 for Meta, Microsoft and PinMeTo; Apache-2.0 for Foursquare (with NOTICE); CC0 for AllThePlaces.
  - Buildings, divisions, transportation and base are ODbL, with "© OpenStreetMap contributors" attribution. ESA WorldCover inside base is CC BY 4.0.

### Inferences
- Use **Overture places as the primary POI source** and add OSM where it is better: bus stops, `amenity=place_of_worship`, `amenity=parking`, `leisure=park` polygons, `amenity=pharmacy`. Overture is 3–10x denser than OSM in most commercial categories, and its sources are recent: 42,086 of the ~45k source records carry a 2026 `update_time`.
- Because POI density is ~20x lower, KDE surfaces will be much smoother and sparser than in Zhao. Consider larger KDE bandwidths, or log-transformed counts within 1 km, instead of copying Zhao's parameters.
- The ODbL (share-alike) on OSM-derived layers matters if derived grids are redistributed. Overture places from Meta, Microsoft and Foursquare are permissive.

### Gaps
- No free Jeddah source matches Amap's density or its Chinese POI taxonomy. Paid options (Google Places, the commercial Foursquare API, HERE, TomTom) were not tested, per the constraints.
- **Foursquare OS Places**, the free Apache-2.0 dump, could not be checked. Its public S3 bucket returns `KeyCount 0` under `release/dt=`, and the Hugging Face copy `foursquare/fsq-os-places` is `gated: auto` (needs a logged-in account). VERIFIED via the [S3 listing](https://fsq-os-places-us-east-1.s3.amazonaws.com/?list-type=2&prefix=release/dt=&delimiter=/) and the [HF API](https://huggingface.co/api/datasets/foursquare/fsq-os-places). Overture already contains 1,736 Foursquare-sourced Jeddah places.

---

## POIs: empirical OSM and Overture counts for Jeddah, and how complete they are

### Takeaway
Overture (22,190 places) is far richer than OSM, but both badly undercount compared with official totals:
- **schools**: OSM ≈10% and Overture ≈21% of the 2,149 schools reported for 2017;
- **hospitals**: the "hospital" category is polluted with clinics in Overture and roughly complete in OSM;
- **offices**: absent in both.

Both sources cover cafés, restaurants, hotels, banks, malls and fuel stations reasonably well, and the café/competitor layer is the strongest category.

### Cited Findings

**OSM counts.** VERIFIED by Overpass `out count` on bbox `21.25,39.05,21.85,39.35`, OSM base 2026-10-08 — [Overpass API](https://overpass-api.de/api/interpreter). Counts are nodes + ways + relations.

| OSM tag | Count | | OSM tag | Count |
|---|---|---|---|---|
| amenity=university | 30 | | amenity=restaurant | 495 |
| amenity=college | 5 | | amenity=fast_food | 359 |
| amenity=school | 215 | | amenity=cafe | 285 |
| amenity=kindergarten | 4 | | name~Starbucks/ستاربكس | 34 (brand-tagged cafés 14) |
| amenity=hospital | 76 | | name~Dunkin/دانكن | 45 |
| amenity=clinic | 34 | | name~Barn's/بارنز | 16 |
| amenity=doctors | 1 | | tourism=hotel | 161 |
| healthcare=* | 272 | | leisure=park | 372 |
| amenity=pharmacy | 230 | | leisure=fitness_centre | 29 |
| shop=mall | 43 | | leisure=sports_centre | 10 |
| shop=department_store | 26 | | leisure=pitch/stadium | 314 |
| shop=supermarket | 224 | | amenity=bank | 102 |
| office=* (any) | 201 | | amenity=atm | 129 |
| office=government | 49 | | amenity=fuel | 282 |
| office=company | 35 | | amenity=parking | 892 |
| townhall/courthouse/police/post_office | 35 | | highway=bus_stop | 49 |
| building=office | 4 | | public_transport=platform/stop_position | 42 |
| building=commercial | 202 | | amenity=bus_station | 4 |
| building=retail | 83 | | route=bus relations | **0** |
| building=* (any) | 27,682 | | railway=station | 3 |
| building=residential/apartments/house/villa | 12,317 | | aeroway=aerodrome | 5 |
| amenity=place_of_worship (all religion=muslim) | 641 | | place=suburb/neighbourhood/quarter | 124 |

**Overture places, release 2026-09-23.1, same bbox.** VERIFIED by DuckDB query — [Overture S3 release](https://overturemaps-us-west-2.s3.us-west-2.amazonaws.com/?list-type=2&prefix=release/&delimiter=/)
- **Totals and quality.** 22,190 places in total: 16,548 with confidence ≥0.5 and 10,067 with confidence ≥0.7. Only 31 have `operating_status` set (28 open, 3 permanently closed). 10,854 have a website, 14,715 a phone number, and 20,603 an address string.
- **Sources** (a place can have several): Meta 18,441; Foursquare 1,736; Microsoft 1,457; AllThePlaces 524; PinMeTo 31.
- **Schema change.** The schema now uses `basic_category` and a `taxonomy{primary, hierarchy}` struct. The old `categories` column is gone. VERIFIED via `DESCRIBE`.
- **Level-1 taxonomy counts**, mapped to Zhao's 11 POI categories:

| Overture level-1 group | Count | Zhao category it maps to |
|---|---|---|
| food_and_drink | 5,690 | dining |
| shopping | 4,681 | shopping |
| services_and_business | 3,918 | corporate businesses; part of life services |
| travel_and_transportation | 1,158 | transportation facilities. Includes airport 86, train_station 8, bus_station 5, fueling 252, vehicle_service 361 |
| health_care | 1,137 | medical |
| education | 886 | science/education/culture |
| lodging | 875 | — (hotel 672) |
| (none) | 804 | — |
| cultural_and_historic | 713 | culture / scenic spots (historic_site 314) |
| lifestyle_services | 702 | life services |
| sports_and_recreation | 592 | sports/leisure (sport_or_fitness_facility 392, park 107) |
| community_and_government | 483 | government (government_office 232) |
| arts_and_entertainment | 329 | culture / leisure |
| geographic_entities | 222 | scenic spots (beach 155) |

- **Selected `basic_category` counts.**
  - Food and drink: restaurant 2,731; casual_eatery 806; coffee_shop 758; fast_food_restaurant 510; cafe 494; smoothie_juice_bar 64; lounge 109.
  - Shopping and services: shopping_mall 206; bank_or_credit_union 357; pharmacy_and_drug_store 437; gas_station 238.
  - Health and worship: hospital 479; dental_clinic 177; muslim_place_of_worship 344.
  - Offices and government: corporate_or_business_office 300; government_office 130.
  - Education: college_university 120; campus_building 114; high_school 53; preschool 52.
  - Leisure and lodging: gym 190; park 105; hotel 672.
- **Café and competitor universe.** `taxonomy.primary` = coffee_shop 751, cafe 492, tea_room 20, coffee_roastery 7, giving **1,272 café-type places (1,125 with confidence ≥0.5)**.
- **Brand name matches** (name or brand, regex) vs OSM:
  - Starbucks/ستاربكس: 115 vs OSM 34
  - Dunkin/دانكن: 161 vs OSM 45
  - Barn's/بارنز: 76 vs OSM 16
  - Tim Hortons: 25; Costa: 16; Dose: 10; Half Million: 6; % Arabica: 0
  - Top `brand.names.primary` values include دانكن 75 and Starbucks 50.
- **Duplicates.** Only 4 pairs share the same name within ~50 m; 2 of these are cafés.
- **Hospital category is polluted.** A sample of Overture `hospital` places with confidence ≥0.8 is mostly clinics, dental complexes, primary-care centres ("مركز صحي ...") and even a vehicle inspection station ("محطة فحص جدة الاولى"). VERIFIED by sampling 25 names.
- **Buildings.** **330,007 footprints** in the bbox (Microsoft ML Buildings 302,653; OSM 27,354). Only **56 have `height`**, 507 have `num_floors` and 13,102 have `class`. VERIFIED by DuckDB on `theme=buildings` (query took ~117 s).

**Reference totals used to estimate completeness**

| Facility | Reference | OSM | Overture | Source |
|---|---|---|---|---|
| Schools | **2,149** public + private, Jeddah, 2017 statistics (kindergartens 219) | 215 (≈10%) | ≈444 school-level education places (≈21%) | [Saudipedia – Education in Jeddah Governorate](https://saudipedia.com/%D8%A7%D9%84%D8%AA%D8%B9%D9%84%D9%8A%D9%85-%D9%81%D9%8A-%D9%85%D8%AD%D8%A7%D9%81%D8%B8%D8%A9-%D8%AC%D8%AF%D8%A9), VERIFIED page read. The page's own sub-totals sum to 1,840, not 2,149. A later figure of **2,862** schools covers the wider Jeddah education administration (Jeddah, Rabigh, Khulais, Al-Kamil), date not shown — [Okaz via search](https://www.okaz.com.sa/news/local/2211336), UNVERIFIED |
| Universities | **5**: KAU, University of Jeddah (public); UBT, Effat, Dar Al-Hekma (private). Article dated 2023-02-09 | 30 university + 5 college objects | 120 `college_university` | [Saudipedia – How many universities in Jeddah](https://saudipedia.com/en/how-many-universities-are-in-jeddah-governorate), VERIFIED |
| Hospitals | **57 hospitals, 8,785 beds** in Jeddah governorate, all three sectors. Article dated 2021-06-23, citing the MoH annual report (≈2020 data). Jeddah First Health Cluster alone has 6 hospitals and 55–60 PHC centres | 76 | 479 (inflated by clinics) | [Al-Watan](https://www.alwatan.com.sa/ampArticle/1079581), VERIFIED page read; [Health Holding – Jeddah Health Cluster 1](https://www.health.sa/en/clusters/jeddah_health_cluster_1), UNVERIFIED snippet |
| Malls | No official count found. Knight Frank puts total Jeddah retail stock at ≈2.9 M m² (2024) | 43 | 206 | [Enterprise AM / Knight Frank](https://enterpriseam.com/ksa/2025/06/16/retail-market-rebounds-in-2024-knight-frank/), UNVERIFIED snippet |
| Cafés | No official count. One travel guide says "more than 650" venues (unsourced) | 285 | 1,272 | [Malaysia Airlines Going Places](https://goingplaces.malaysiaairlines.com/top-cafes-in-jeddah-you-cant-miss/), UNVERIFIED and weak |

### Inferences
- **Schools.** Even Overture misses roughly 80% of schools, so the education KDE will be biased toward private and international schools that have a web presence. If schools matter, ask the MoE (or the Jeddah Education Administration) for a school list, or digitise one.
- **Hospitals and clinics.** OSM's 76 `amenity=hospital` objects already exceed the ~57 official hospitals, which suggests over-tagging (polyclinics) and node+way duplicates rather than gaps. For the medical KDE, use all of Overture `health_care` (1,137) and OSM `healthcare=*` (272). For a hospital-specific distance feature, build a curated list of ~57.
- **Universities.** A curated list of about 10–15 campuses (5 universities plus colleges such as Batterjee, Ibn Sina and Jeddah International College) is more reliable than either raw layer. The raw layers split one campus into dozens of buildings or departments.
- **Offices.** Neither OSM (201 `office=*`, 4 `building=office`) nor Overture (300 corporate offices) inventories office buildings. Practical proxies: the KDE of Overture `services_and_business` (3,918); OSM `building=commercial` (202) and `landuse=commercial|retail`; or manual digitising of business districts and towers (Tahlia/Prince Sultan corridors, King Road, Madinah Road). The `landuse` count query timed out.
- **Residential.** Zhao's residential-POI category (Amap 住宅区) has no Overture equivalent (`apartment` = 4). Use WorldPop population, Overture building-footprint density (330k footprints), or OSM `landuse=residential` instead.
- **Competitors.** Overture's ~1,272 café-type places are the best free competitor layer. They still mix specialty cafés, dessert cafés and shisha lounges, and brand matches can include in-mall kiosks. Validate a sample against Google Maps manually (see `cafe_universe.md`).

### Gaps
- Overpass queries for `landuse=*`, `addr:street` and `opening_hours` coverage timed out (HTTP 504 on overpass-api.de, 500 on private.coffee, 504 on mail.ru). Those counts are missing.
- No official Jeddah mall count or café count was found.
- No official mosque count for Jeddah was found to benchmark OSM's 641 against.
- The hospital reference (57) is ≈2020 (article from 2021). A newer MoH Statistical Yearbook table by health cluster would be better but was not retrieved.

---

## Transport: what to use for "distance to subway station" and "distance to bus stop"

### Takeaway
Jeddah has **no operating metro**. The Blue Line was only re-tendered for preliminary design in January 2026. Bus service is a young SAPTCO/Jeddah Transport Company network:
- 14 routes since 2025, plus routes 15–16 added in March 2026;
- ~117 stations or 80+ stops, with up to 383 planned;
- **no public GTFS feed**.

OSM has only 49 bus stops and no route relations. The realistic substitutes are:
- distance to the 2 Haramain HSR stations plus KAIA airport;
- distance to manually digitised bus stops (from the Jeddah Buses app or website);
- distance to, or density of, major arterials from OSM.

### Cited Findings
- **Mobility Database.** No GTFS feed for Jeddah or Saudi Arabia. The `feeds_v2.csv` catalogue (6,727 rows) has one row with country code SA, and it is a mis-coded Turkish ferry feed ("İzdeniz"). VERIFIED by download and parse — [Mobility Database catalog CSV](https://files.mobilitydatabase.org/feeds_v2.csv)
- **OSM bus data** in the bbox: `highway=bus_stop` 49; `public_transport=platform|stop_position` 42; `amenity=bus_station` 4; `route=bus` relations **0**. VERIFIED by Overpass — [Overpass API](https://overpass-api.de/api/interpreter)
- **2025 network expansion.** Routes went from 6 to 14 (lines L1–L14) with 91 new buses, and the network has "more than 80 stops and 117 air-conditioned stations". Other outlets report stops growing from 46 to 383. UNVERIFIED (search summary) — [Arab News](https://www.arabnews.com/node/2599998/saudi-arabia); [TV BRICS](https://tvbrics.com/en/news/saudi-arabia-expands-public-transport-network-in-jeddah-with-major-upgrades/)
- **March 2026 additions.** Jeddah Transport Co. added Route 15 (Prince Sultan Road) and Route 16 (Corniche to Prince Faisal bin Fahd Road, 15 stops). Timetables are distributed through the "Jeddah Buses" app. UNVERIFIED (search summary) — [Arab News PK](https://www.arabnews.pk/node/2637478/saudi-arabia); [Ajel](https://english.ajel.sa/business/jeddah-transport-company-launches-two-new-bus-routes-to-enhance-city-mobility)
- **Jeddah Metro.** A preliminary design consultancy tender for the Blue Line (≈35 km, 15 stops, KAIA to a Haramain station) was issued in January 2026, with the Jeddah Development Authority as client. No construction start or opening date was found. UNVERIFIED (search summary) — [MEED](https://www.meed.com/saudi-arabia-restarts-jeddah-metro-project); [Wikipedia – Jeddah Metro](https://en.wikipedia.org/wiki/Jeddah_Metro)
- **Haramain HSR in Jeddah.** Two stations: Al-Sulaymaniyah station (An-Naseem district) and the KAIA airport station. UNVERIFIED (search summary) — [Saudipedia – Haramain HSR](https://saudipedia.com/en/haramain-high-speed-railway); [Ajel](https://english.ajel.sa/jeddah-sulaymaniyah-haramain-station-resumes-operation-today)
- **OSM rail and air.** `railway=station` = 3 objects and `aeroway=aerodrome` = 5 objects in the bbox. VERIFIED (Overpass)
- **Overture transport.** `train_station` 8, `bus_station` 5, `airport` 86, `airport_terminal` 27 (over-segmented). VERIFIED (DuckDB)
- **OSM road length in the bbox** (from `make stat ... sum(length())`). VERIFIED (Overpass):

| Road class | Length (km) |
|---|---|
| motorway | 508.4 |
| trunk | 159.4 |
| primary | 845.1 |
| secondary | 1,487.6 |
| tertiary | 1,231.2 |
| residential | 8,391.6 |
| unclassified | 520.5 |
| service | 1,508.3 |
| *_link | 375.4 |
| living_street/road | 41.7 |
| **total** | **≈15,069** |

### Inferences
- Zhao's "distance to subway" captures access to high-capacity transit and pedestrian flows. In car-dominated Jeddah, better analogues are:
  - distance to a primary/trunk/motorway road (frontage on arterials such as Tahlia, King Abdulaziz Road and Madinah Road drives café visibility and drive-through access);
  - distance to the 2 Haramain stations and KAIA (a niche traveller flow);
  - optionally, distance to the 14–16 bus routes once digitised.
- Recommendation: drop "distance to subway". Replace it with "distance to nearest arterial (motorway/trunk/primary)", and keep "distance to bus stop" only after digitising the official stops. The OSM layer (49 stops) is too incomplete.
- Motorway and trunk lengths are inflated because dual carriageways are mapped as two ways, and the bbox includes rural road segments. Compute road density per grid cell, not as a city total.

### Gaps
- No machine-readable stop list for the Jeddah bus network was found. The Jeddah Buses app and operator website were not inspected (no scraping, per the constraints).
- The official 2026 stop total is unconfirmed: reports give 80+ stops, 117 stations or 383 planned.

---

## Population: GASTAT census, WorldPop, Meta HRSL, GHSL and Kontur

### Takeaway
The 2022 census is public only down to governorate or "place" level: Jeddah governorate 3,751,722, Jeddah place 3,712,917. **No district (حي) population was found.** The census portal domain `portal.saudicensus.sa` **no longer resolves** (NXDOMAIN on 2026-10-08).

The best gridded substitute is **WorldPop Global2 R2025A**: 100 m, constrained, annual 2015–2030, CC BY 4.0, Saudi files for 2022/2025/2026 confirmed. Alternatives are Meta HRSL 2020 (~30 m, CC BY, no longer updated), GHSL POP R2023A (100 m, epochs 2015/2020/2025/2030) and Kontur (400 m H3, 2023).

### Cited Findings
- **Census 2022, Jeddah governorate.** 3,751,722 (2010: 3,457,794). Places: Jiddah 3,712,917; Thuwal 26,957; Dhahaban 9,436. No neighbourhoods are listed, and the cited source is GASTAT. VERIFIED (page read) — [CityPopulation.de – Jiddah](https://citypopulation.de/en/saudiarabia/makkah/0202__jiddah/)
- **Census portal is offline.** `portal.saudicensus.sa`, `saudicensus.sa`, `maps.saudicensus.sa` and `www.saudicensus.sa` all return DNS Status 3 (NXDOMAIN) from Google DNS-over-HTTPS on 2026-10-08. `https://www.stats.gov.sa/en/census` returns 404. VERIFIED — [dns.google query](https://dns.google/resolve?name=portal.saudicensus.sa&type=A)
- **District-level dissemination is unconfirmed.** A UNESCWA presentation (June 2025) mentions a separate interactive census map app. A promotional transcript claims "interactive maps for districts", but this was not confirmed. UNVERIFIED (snippets) — [UNESCWA](https://www.unescwa.org/sites/default/files/event/materials/session%206%20-%20developing%20road%20map%20for%20thematic%20analysis%20%28KSA%29.pdf)
- **HDX COD-PS for Saudi Arabia** (source GASTAT, reference year 2022) covers **admin 0–1 only**: `sau_admpop_adm1_2022.csv`. Licence CC BY-IGO. VERIFIED (HDX API) — [HDX cod-ps-sau](https://data.humdata.org/dataset/cod-ps-sau)
- **WorldPop R2025A.**
  - Files `sau_pop_{2022,2025,2026}_CN_100m_R2025A_v1.tif` exist under `data.worldpop.org/GIS/Population/Global_2015_2030/R2025A/{year}/SAU/v1/100m/constrained/`. The 2025 file is 55,593,441 bytes, Last-Modified 2025-08-02; the 2022 file is 55,237,423 bytes.
  - The only other folder for SAU is `1km_ua` (1 km unconstrained, UN-adjusted). There is **no 100 m unconstrained** layer in R2025A. Releases on the server are R2024A, R2024B and R2025A.
  - The server **does not support HTTP range requests**, so whole files must be downloaded.
  - VERIFIED (HTTP HEAD and directory listing) — [WorldPop R2025A SAU directory](https://data.worldpop.org/GIS/Population/Global_2015_2030/R2025A/2025/SAU/v1/100m/constrained/)
- **WorldPop R2025A metadata.** 3 arc-second (~100 m) constrained counts, Random-Forest dasymetric, licence **CC BY 4.0**, labelled an "alpha version (R2025A) product" that "may change over the coming year". VERIFIED (page read) — [WorldPop hub listing id=135](https://hub.worldpop.org/geodata/listing?id=135). Per the [GEE community catalog](https://gee-community-catalog.org/projects/worldpop/), national totals are aligned to UN WPP 2024 and the model uses building footprints (UNVERIFIED).
- **Empirical WorldPop sums for Jeddah: NOT COMPUTED.** The R2025A 2022 and 2025 SAU rasters were downloading at about 1–4 MB/min and were incomplete when the session ended. The script `scratchpad/scripts/rasters.py` masks them to the governorate and district union; rerun it to get these sums.
- **Meta / CIESIN HRSL for Saudi Arabia.** On HDX as `sau_general_2020_geotiff.zip` (74.7 MB) plus CSV and age/sex layers, uploaded 2022-12-02, licence **CC BY**. HDX notes that "as of 2024, Meta's high resolution population density maps are no longer being updated". VERIFIED (HDX API) — [HDX Saudi Arabia HRSL](https://data.humdata.org/dataset/saudi-arabia-high-resolution-population-density-maps-demographic-estimates)
- **Kontur.** Saudi Arabia population on 400 m H3 hexagons (`kontur_population_SA_20231101.gpkg`, 16.8 MB), CC BY, a fusion of GHSL, Facebook, Microsoft buildings and OSM. VERIFIED (HDX API) — [HDX Kontur Saudi Arabia](https://data.humdata.org/dataset/kontur-population-saudi-arabia)
- **GHSL.**
  - `GHS_POP_GLOBE_R2023A` has 100 m Mollweide epochs E2015, E2020, E2025 and E2030.
  - A newer `GHS_WUP_POP_GLOBE_R2025A` series exists only at 1 km / 30″ (1975 onward).
  - VERIFIED (JRC FTP listing) — [JRC GHSL FTP](https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/). The GHSL licence is CC BY 4.0 (UNVERIFIED, prior knowledge).
- **OSM population tags.** The OSM governorate relation 12429519 is tagged population=3,456,259. Overture's "جدة" locality (from OSM) has population 3,430,697. These are stale 2010-era tags. VERIFIED (Overpass/DuckDB)
- **UN-Habitat CPI estimate.** "Jeddah hosts a permanent population of 4,082,184, on a built-up area that covers 84,675 hectares … population density of 48.21 p/ha", with density ranging from 1 to 427 p/ha inside the built-up area. VERIFIED (PDF text extracted, p. 58) — [UN-Habitat / MoMRA, Jeddah City Profile 2019](https://saudiarabia.un.org/en/download/8623/39495)

### Inferences
- Use WorldPop R2025A 2025 (or 2026) at 100 m. It aligns natively with Zhao's 100 m grid; reproject or snap the grid to the WorldPop pixel lattice to avoid resampling.
- Use Meta HRSL 2020 and GHSL 2025 as robustness checks.
- Because district census counts are unavailable, aggregating WorldPop to OSM district polygons is the only practical district-level population. It is modelled, not observed.
- WorldPop R2025A is an alpha release, so pin and cite the exact file version.

### Gaps
- No public 2022 census table at حي level was found. GASTAT may provide one on request; this is untested.
- The census map application could not be reached because the domain is dead.

---

## Nighttime lights (VIIRS DNB)

### Takeaway
Two free annual VIIRS products cover Jeddah at roughly 500 m. NASA Black Marble **VNP46A4** has annual composites for **2012–2025**; the 2025 tile h21v06 exists. EOG **VNL v2.2** annual covers 2012–2024. Both downloads need a free login (NASA Earthdata or EOG account), or can be read in Google Earth Engine. The resolution is 5x coarser than the 100 m grid, as it also was in Zhao.

### Cited Findings
- **Black Marble.** LAADS DAAC collection 5200 `VNP46A4` (annual) has year folders 2012–2025. The file `VNP46A4.A2025001.h21v06.002.2026076222704.h5` (84,993,957 bytes) covers the Jeddah tile. `VNP46A3` (monthly) has folders up to 2026. VERIFIED (LAADS JSON listing) — [LAADS VNP46A4](https://ladsweb.modaps.eosdis.nasa.gov/archive/allData/5200/VNP46A4/2025/001/). Download needs a free NASA Earthdata login (UNVERIFIED, prior knowledge).
- **EOG VNL.** The `eogdata.mines.edu/nighttime_light/annual/` listing redirects to an EOG OpenID login (`eogauth.mines.edu`). VERIFIED (curl) — [EOG annual](https://eogdata.mines.edu/nighttime_light/annual/)
- **VNL v2.2 in Earth Engine.** `NOAA/VIIRS/DNB/ANNUAL_V22` covers 2012–2024 with pixel size 463.83 m and is described as public domain. UNVERIFIED (search summary; the catalogue metadata is inconsistent) — [GEE catalog](https://developers.google.com/earth-engine/datasets/catalog/NOAA_VIIRS_DNB_ANNUAL_V22)

### Inferences
- Use VNP46A4 2025, which is gap-filled and BRDF/moon-corrected, as the main nighttime-light (NTL) layer.
- Resample to 100 m bilinearly, or compute the 1 km-radius mean as Zhao did.
- Jeddah's lights are saturated and blooming along the corniche, port and airport, so log-transform the values.

### Gaps
- The EOG VNL v2.2 licence text was not re-read in this session. Prior knowledge says CC BY 4.0 (UNVERIFIED).

---

## Built-up area and land use (WorldCover, Dynamic World, GHSL, Overture buildings, municipal portals)

### Takeaway
ESA WorldCover 2021 (10 m, CC BY 4.0) is the best ready built-up flag. Within Jeddah's district polygons it maps **562.6 km² of class 50 "built-up"**. **837.6 km²** falls in ~100 m cells that are at least 10% built-up, which closely matches UN-Habitat's 846.75 km² built-up area.

There is no open municipal land-use or zoning GIS from Amanah Jeddah. Its "Jeddah Geographic Explorer" is a viewer, and the Jeddah Urban Observatory has no live open-data portal that could be found.

### Cited Findings
- **WorldCover availability.** Tile `ESA_WorldCover_10m_2021_v200_N21E039_Map.tif` is on AWS (26,357,596 bytes, Last-Modified 2022-10-26) and supports range reads. VERIFIED (HTTP HEAD plus windowed read) — [ESA WorldCover tile](https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N21E039_Map.tif)
- **WorldCover 2021 class areas**, computed inside the union of 146 Overture/OSM neighbourhood polygons in the Jeddah governorate. VERIFIED (rasterio mask on the tile above). The tile covers ~1,736 of the 1,757 km² union; the west edge west of 39.0°E is outside it.

| Class | Area (km²) |
|---|---|
| tree | 10.2 |
| shrub | 13.3 |
| grass | 2.2 |
| cropland | 3.6 |
| **built-up** | **562.6** |
| bare/sparse | 1,137.6 |
| water | 6.7 |

- **Whole governorate.** Built-up 601.7 km² and bare 2,471.8 km² (partial tile coverage). VERIFIED (same method)
- **Aggregated to a ~0.001° (~104 × 111 m) grid** within the district union. VERIFIED (same method)

| Rule | Cells | Area (km²) |
|---|---|---|
| All cells in the union | 151,649 | 1,736 |
| ≥0.01% built-up | 83,669 | 957.9 |
| ≥10% built-up | 73,159 | 837.6 |
| ≥20% built-up | 66,473 | 761.0 |
| ≥50% built-up | 49,252 | 563.9 |

- **Overture buildings.** 330,007 footprints in the bbox, 92% from Microsoft ML Buildings and 8% from OSM. The theme is ODbL. VERIFIED (DuckDB; [Overture attribution](https://docs.overturemaps.org/attribution/))
- **GHSL BUILT-S.** `GHS_BUILT_S_GLOBE_R2023A` (plus BUILT-H, BUILT-V, SMOD and UCDB R2024A) is available on the JRC FTP. VERIFIED (listing) — [JRC GHSL FTP](https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/)
- **Dynamic World.** A 10 m near-real-time land-cover product from Google and WRI in Earth Engine, CC BY 4.0. UNVERIFIED (prior knowledge, not re-checked).
- **Amanah Jeddah "مستكشف جدة الجغرافي".** An interactive map for address search, routing, nearest services and complaints, with mobile apps. It is not described as a download portal. UNVERIFIED (non-official article) — [mhtwyat.com](https://mhtwyat.com/?p=103942)
- **Jeddah Urban Observatory.** Built on Esri ArcGIS around 2010, with 53 indicators in one comparative study. No current public data portal was found. UNVERIFIED (snippets) — [Esri ArcNews](https://esri.com/news/arcnews/spring10articles/the-uns-global.html)
- **MOMRAH / Balady open data.** Published through the national open-data portal. The visible datasets are administrative (revenues, cleaning and so on); no land-use or district GIS layers were seen. UNVERIFIED (snippet) — [Balady open data](https://www.balady.gov.sa/ar/open-data)
- **National open-data portal.** An anonymous API probe of `open.data.gov.sa/api/datasets/search` returned "Request Rejected" (WAF block). VERIFIED (curl)

### Inferences
- For Zhao's "built-up area flag", use **WorldCover built-up fraction ≥10–20% per 100 m cell**. This reproduces the UN-Habitat built-up extent (~840 km²).
- WorldCover classifies vacant "white land" and sandy lots inside the city as bare (class 60). This fits the "built-up flag" well because it excludes undeveloped parcels.
- Add a building-coverage ratio per cell from Overture footprints. It is a strong urban-form feature that WorldCover lacks.

### Gaps
- No official Jeddah land-use or zoning layer is openly downloadable. A request to Amanah Jeddah or MOMRAH would be needed.
- Only 56 of 330,007 buildings have a height, so no building-height or floor-area proxy is available.
- WorldCover is from 2021. New northern Jeddah growth (Obhur, Al-Lu'lu', Jeddah Central Project demolitions/redevelopment 2022–2026) may not be reflected. Dynamic World 2025–2026 composites could update it but were not tested.

---

## Topography

### Takeaway
Copernicus DEM GLO-30 (30 m) is directly available for Jeddah on AWS. Jeddah is a flat coastal plain with hills only on its eastern edge, so the topography feature will carry little signal, as it likely also did in Zhao.

### Cited Findings
- **Tile availability.** `Copernicus_DSM_COG_10_N21_00_E039_00_DEM.tif` exists on the public AWS bucket (42,186,525 bytes, Last-Modified 2022-05-09). VERIFIED (HTTP HEAD) — [Copernicus DEM tile](https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N21_00_E039_00_DEM/Copernicus_DSM_COG_10_N21_00_E039_00_DEM.tif)
- **Licence and alternatives.** Copernicus DEM GLO-30 is free under the Copernicus DEM licence. SRTM 1″ (30 m, public domain) is an alternative. UNVERIFIED (prior knowledge)

### Inferences
- Compute mean elevation and slope per 100 m cell. The northern tile (N21E039) covers latitudes 21–22°N; add N20E039 only if the southern governorate below 21°N is included.

### Gaps
- None material.

---

## Jeddah neighbourhood (حي) boundary polygons

### Takeaway
The best free source is **OSM**: **156 `boundary=administrative` + `admin_level=10` relations** inside the Jeddah governorate (OSM relation 12429519), each with Arabic and English names (ODbL). Overture divisions repackage them as 146 polygons covering **1,757.2 km²**. Official alternatives:
- the SPL National Address API (districts layer; needs registration, reportedly with a Saudi ID);
- Amanah Jeddah, which has no open download;
- HDX/GADM, which stops at admin 1.

### Cited Findings
- **OSM districts.** 156 relations with `admin_level=10` inside `area(3612429519)` (Jeddah governorate, admin_level 6). Examples: الراية/Ar Rayah, الروضة/Al-Rawdah, الشاطئ/Al-Shatee, البلد/Al-Balad, مطار الملك عبد العزيز/KAIA, جامعة الملك عبدالعزيز/KAU. Tags present: name, name:ar, name:en, wikidata, wikipedia; population is tagged on only one district (النسيم: 3,100). VERIFIED (Overpass `out tags` + `out count`) — [Overpass API](https://overpass-api.de/api/interpreter)
- **No other admin levels.** There are no `admin_level=8` or `9` relations in the bbox, and 124 `place=suburb|neighbourhood|quarter` points. VERIFIED (Overpass)
- **Overture divisions** (release 2026-09-23.1), as `division_area` polygons with `subtype='neighborhood'` sourced from OpenStreetMap. VERIFIED (DuckDB, `ST_Area_Spheroid`):
  - 118 polygons in the bbox, and 146 whose interior point falls inside the Overture "محافظة جدة" county polygon;
  - total area 1,757.2 km² (no overlaps: union = sum); median district 9.31 km²; largest is KAIA at 87.4 km²;
  - the governorate polygon itself is **3,332.6 km²**.
- **HDX COD-AB Saudi Arabia.** Admin 1 only (13 regions), sourced from GADM, CC BY-IGO. VERIFIED (HDX API) — [HDX cod-ab-sau](https://data.humdata.org/dataset/cod-ab-sau). Who's On First (CC BY) is also on HDX, with uneven sub-city coverage — [HDX WOF SAU](https://data.humdata.org/dataset/whosonfirst-data-admin-sau)
- **SPL National Address API.** `GetExtentsOfFeature` accepts layer "districts" (also regions, cities, streets, zipcodes). Access needs a subscription key; one plugin guide says a Saudi national ID is needed to register; one older page lists a Starter tier of 5 calls/min and 100/week. Whether full polygons or only extents are returned is unconfirmed. UNVERIFIED (snippets) — [National Address API portal](https://api.address.gov.sa/); [Get Extents of a Feature](https://api.address.gov.sa/getextentsoffeature)
- **Amanah Jeddah structure.** 16 sub-municipalities, for example Al-Aziziyah, Al-Sharafiyah, Historic Jeddah and New Jeddah. No open district GIS download was found. UNVERIFIED (snippet) — [Saudipedia – Jeddah Municipality](https://saudipedia.com/en/jeddah-municipality)

### Inferences
- Use the OSM / Overture district polygons for grid-to-neighbourhood aggregation.
- Expect the counts to differ:
  - Overture's 146 districts vs OSM's 156 relations, possibly because some relations fail polygon assembly or have interior points outside the county;
  - official Amanah/SPL district lists, which may split or merge some districts (for example the planned northern districts).
- Cite "© OpenStreetMap contributors, ODbL".

### Gaps
- No authoritative official district polygon set was obtainable without registration.
- The official number of districts in Jeddah was not confirmed. OSM has 156 inside the governorate, including non-residential "districts" such as the airport, the naval base and the Islamic port.

---

## Traffic and footfall proxies

### Takeaway
No free cell-level footfall or traffic dataset exists for Jeddah:
- TomTom publishes only city-level Traffic Index statistics (2025 congestion 27.2%);
- Google Popular Times has **no official API** (scraping is unstable and against the terms; BestTime is paid);
- no open Jeddah traffic-count data was found.

Usable free proxies are OSM road hierarchy, WorldPop, VIIRS NTL, and POI density.

### Cited Findings
- **TomTom Traffic Index 2025, Jeddah.** Average congestion 27.2% (+1.9 pp vs 2024), 43 hours lost in rush hour, 10 km in 15 min, rush-hour speed 34.2 km/h. Third in Saudi Arabia after Riyadh (43.7%) and Dammam (28.8%). UNVERIFIED (search summary) — [TomTom Traffic Index – Jeddah](https://www.tomtom.com/traffic-index/jeddah-traffic)
- **Google Popular Times.** Google's Places API field catalogue does not list Popular Times or live busyness. The data comes from opted-in Location History users. Some Android users reported Popular Times disappearing in August 2026. UNVERIFIED (search summary) — [BestTime blog](https://blog.besttime.app/popular-times-api-alternative-for-developers/); [Google Business Profile help](https://support.google.com/business/answer/6263531?hl=en-AU); [Android Authority](https://androidauthority.com/google-maps-popular-times-2-3698496)

### Inferences
- Zhao did not use footfall directly, so this is optional.
- If a traffic proxy is wanted, use OSM-based road centrality (betweenness on the 15,000 km network) or arterial frontage.
- Paid TomTom Traffic Stats or Move would be needed for segment speeds and volumes.

### Gaps
- TomTom segment-level Traffic Stats, HERE and Placer-type footfall are paid and were not tested.
- No open Jeddah traffic-count data from Amanah, the Roads General Authority or TGA was found.

---

## Jeddah's urban area in km², and grid-cell counts at 100 m

### Takeaway
Credible figures range from **≈840–850 km² built-up**, to **≈1,760 km² for the urban/district extent**, to **3,333 km² for the whole governorate**. At 100 m that gives roughly **84,000–85,000 built-up cells**, **~176,000 cells** for the district extent, or **~333,000 cells** for the governorate.

### Cited Findings
- **UN-Habitat / MoMRA Jeddah City Profile (2019):** VERIFIED (PDF text, pp. 52 and 58) — [UN-Habitat / MoMRA Jeddah City Profile](https://saudiarabia.un.org/en/download/8623/39495)
  - built-up area **84,675 ha (846.75 km²)** for a population of 4,082,184 (48.21 p/ha);
  - elsewhere "the urban area of Jeddah is calculated at approximately 84,658 hectares";
  - the 1450 H (2030) Urban Growth Boundary covers **2,668 km²**;
  - "white lands" (undeveloped land) are 27% of the land available for urbanisation inside the growth boundary;
  - the 2015 Jeddah Plan covers ">164 thousand hectares".
- **UN-Habitat programme page:** "the city has an overall area of 1,765 km2". VERIFIED (page read) — [UN-Habitat FSCP page](https://unhabitat.org/saudi-fa1-urban-planning-and-design)
- **OSM/Overture district union:** 1,757.2 km² (146 districts), which matches the 1,765 km² above. **Governorate polygon:** 3,332.6 km². VERIFIED (DuckDB)
- **WorldCover 2021 built-up fraction ≥10% per ~100 m cell:** 837.6 km² (≈83.8k 100 m-equivalent cells). At ≥50%: 563.9 km². VERIFIED (computed)
- **Other published figures, with conflicting definitions** (UNVERIFIED):
  - Worldometers (UN WUP 2025): 699 km², 6,129 p/km², 2025 population 4,284,080 — [Worldometers](https://www.worldometers.info/population/largest-cities-in-saudi-arabia/)
  - sprawlmap.org (GHSL UCDB, ≥1,500 p/km²): 149 km² — [sprawlmap.org](https://sprawlmap.org/places-bsdr/saudiarabia/makkah/jeddah/geographic-context.html), page returned 403
  - Wikipedia infobox: urban 1,686–1,793 km² depending on version — [Wikipedia mirror](https://en.Wikipedia.com/wiki/Jidda)

### Inferences
- **Recommended study area:** the union of the OSM/Overture districts (1,757 km², ~176k cells of 100 m). Then flag the built-up subset (WorldCover ≥10–20%, ~76k–84k cells) as the "candidate" domain.
- Zhao modelled the whole Shanghai territory, but Jeddah's grid has ~50% bare/vacant land. Restricting training to built-up cells avoids trivially easy negatives.
- A 1 km buffer for neighbourhood features means edge cells near the sea or desert need clipping or masking.

### Gaps
- The Demographia World Urban Areas 2025 Jeddah figure could not be retrieved (PDF 404).
- No official 2022–2026 GASTAT or Amanah built-up area figure was found.

---

## Land rent / land price feature

### Takeaway
Official district-level sale prices per m² exist but are interactive only:
- Ministry of Justice real-estate indicators / Real Estate Exchange;
- REGA indicators (rei.rega.gov.sa), with 2023 as the base year;
- the Ejar/Sakani rental index (commercial rent per m² for shops and offices by district).

No bulk, open, grid-level land-price raster exists. Thin transaction counts make many Jeddah districts unreliable. Details are in `rent_land_value.md`.

### Cited Findings
- **MoJ.** Its open data offers "real estate indicators" by region, city and neighbourhood (transaction counts, value, price per m²), plus an open-data request channel. UNVERIFIED (snippets) — [MoJ open data](https://moj.gov.sa/ar/OpenData/Pages/AdvantageOpenData.aspx)
- **REGA.** The indicator methodology computes average price per m² by district and property type and builds a Laspeyres index (base 2023). Only districts with enough transactions are included. UNVERIFIED (snippet) — [REGA REI standard indicator](https://rei.rega.gov.sa/en/methodologies/standard-indicator)
- **Ejar / Sakani rental index.** Covers cities and districts; commercial results are average price per metre for shops, showrooms and offices. Jeddah had 37,000+ rental deals in September 2023. UNVERIFIED (snippets) — [REGA news](https://rega.gov.sa/en/media-center/news-announcements/rental-index-over-294-000-transactions-recorded-in-september/); [MoMAH](https://momah.gov.sa/en/news/riyadh-tops-rental-index-list)
- **Raghdan** (third party). Republishes MoJ transactions per Jeddah district; some districts show 1–3 transactions, labelled "insufficient data". UNVERIFIED (snippet) — [Raghdan market](https://raghdan.sa/ar/market/)

### Inferences
- Join the district-level price per m² (MoJ/REGA, residential or commercial) to the OSM district polygons and assign it to grid cells. This is coarser than Zhao's land-rent layer.
- Fill sparse districts with spatial smoothing (kriging or neighbour averaging).

### Gaps
- No bulk machine-readable district price table was downloaded or verified in this session.
