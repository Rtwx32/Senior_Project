# Commercial rent and land-value data for Jeddah at neighborhood level (as of 2026-10-08)

Scope: sources of shop rent (SAR/m²/yr) and land/property price (SAR/m²) for Jeddah districts (أحياء), to replace or augment the team's 202 Aqar asking-price listings (median ~5 per district, ~24% of cafés without a rent value). The aim is to use them as a site-suitability feature (as Zhao et al. 2025 did) and as a budget filter in the recommender.

Labels: **VERIFIED** means I saw it myself on the live page or official API response on 2026-10-08, and the link is given. **UNVERIFIED** means it comes from a search snippet, a third party, or my own inference. Methods: the official portals block plain HTTP clients (open.data.gov.sa returned "Request Rejected" to curl; ejar.sa and sakani.sa returned 403), so I checked them in a real browser. I also made a few small calls to the JSON endpoints those pages use. I downloaded no files and did no bulk scraping.

---

## 1. REGA rental index (مؤشر الإيجارات / Ejar): is there commercial shop rent per m² by Jeddah neighborhood, and how do you get it?

### Takeaway
Yes, but it comes in two forms.
- **(a) The interactive dashboard on REGA's Real Estate Indicators Platform (rei.rega.gov.sa).** It shows district-level, quarterly average shop rent (unit type محل), and also offices and showrooms, for Jeddah, with deal counts, from at least Q4 2023 to Q2 2026. It has no download button.
- **(b) Quarterly CSV/XLSX files that REGA publishes on open.data.gov.sa** ("مؤشر الايجار لمنطقة مكة المكرمة", Q1 2025 to Q1 2026). These are district-level and include shop contract counts, but **the rent and rent-per-m² fields are 0 for every commercial row**. Only residential rows carry rent values.

Contract-based shop rent per m² for most Jeddah districts is therefore available only from the dashboard, through manual lookups or a formal data request.

### Cited Findings
- **VERIFIED.** rei.rega.gov.sa ("منصة المؤشرات العقارية") has a "صفقات إيجار العقارات" section with two indicators, "متوسط قيمة الإيجار للوحدة" and "عدد صفقات إيجار العقارات". Both take filters for المنطقة / المدينة / **الحي** / نوع الوحدة. Their source is "شبكة إيجار", updated monthly, and the default period is Q3-2025 to Q2-2026 — [rei.rega.gov.sa/ar](https://rei.rega.gov.sa/ar)
- **VERIFIED.** The unit-type dropdown includes residential and commercial types: شقة، فيلا، دوبلكس، دور، استوديو، **مكتب، محل، معرض تجاري** — [rei.rega.gov.sa/ar](https://rei.rega.gov.sa/ar)
- **VERIFIED.** Jeddah (city id 18394) has **186 district options** in the dashboard. Some names repeat (البلد appears 4 times) and some are non-residential zones (صناعي1، حكومي1-3، مطار الملك عبدالعزيز، ميناء جدة الإسلامي). Each district has a REGA id and a code such as `00201001034` for الحرازات — [rei.rega.gov.sa/ar](https://rei.rega.gov.sa/ar), from the page's district-list response
- **VERIFIED.** Choosing Jeddah, a district, and محل changes the chart. For الصواري the quarterly values were 435 / 694 / 562 / 381 SAR for Q3-2025 to Q2-2026, the same as the data response. For الروضة the shop values were 741 (Q1-2026, 230 deals) and 1,057 (Q2-2026, 156 deals) — [rei.rega.gov.sa/ar](https://rei.rega.gov.sa/ar)
- **VERIFIED.** The Jeddah city-level shop series was 425 (Q3-2025, 17,847 deals), 804 (Q4-2025, 17,930), 736 (Q1-2026, 18,825) and 772 (Q2-2026, 20,334). For comparison, the average annual apartment rent per unit was about 24.4k–24.9k SAR on about 102k–120k contracts per quarter — [rei.rega.gov.sa/ar](https://rei.rega.gov.sa/ar)
- **VERIFIED.** History goes back further than the default view. For الصواري, a request for 2024 returned shop values for Q4-2023 (922, 14 deals) and Q1–Q4 2024 (757/45, 654/54, 745/60, 727/49) — [rei.rega.gov.sa/ar](https://rei.rega.gov.sa/ar)
- **VERIFIED.** In a systematic sample of 15 of the 186 Jeddah districts (every ~12th entry), **13 of 15 had shop-rent values** for Q3-2025 to Q2-2026. The two without data were الربيع and الدرة. Deal counts varied widely, from 2–3 per quarter (الشرائع) and 9–21 (الصناعية) up to 400–650 (مشرفة, السلامة). Examples:
  - المحمدية: 718 / 1,946 / 1,287 / 1,096
  - السامر: 525 / 790 / 776 / 921
  - الحرازات: 221 / 520 / 326 / 504

  Source: [rei.rega.gov.sa/ar](https://rei.rega.gov.sa/ar)
- **VERIFIED.** The platform's own description of the rent indicator says it "يقيس متوسط قيمة ايجار الوحدات السكنية ... بقسمة اجمالي قيم الإيجارات على عدد الوحدات المؤجرة بعد استبعاد القيم المتطرفة" (it averages residential rents per rented unit, after excluding outliers). It does not explain how commercial units are measured. The same page also carries a quarterly **"الرقم القياسي لأسعار الإيجارات التجارية"** (base Q2-2022, Q3-2023 to Q2-2026). That index has no geographic filter on the page — [rei.rega.gov.sa/ar](https://rei.rega.gov.sa/ar)
- **UNVERIFIED** (search snippet; ejar.sa returned 403). Ejar describes the index as giving the average rent of residential units and the **average price per metre of commercial units (shops, showrooms, offices) by neighborhood**, with a first phase covering Riyadh, Jeddah, Makkah, Dammam, Khobar and Madinah — [ejar.sa/ar/event/96790](https://www.ejar.sa/ar/event/96790)
- **VERIFIED.** A 2023 REGA release says the rental index recorded 294k contracts in September 2023 (61k commercial), with Jeddah second at more than 37k. At that time the index was reached through Sakani at sakani.sa/reports-and-data. That page returned 403 to me — [REGA news, 16 Oct 2023](https://rega.gov.sa/en/media-center/news-announcements/rental-index-over-294-000-transactions-recorded-in-september/)
- **VERIFIED.** REGA publishes quarterly district-level rental files for the Makkah region on the national open data portal:

  | Quarter | Dataset |
  |---|---|
  | Q1-2025 | [86aba02a](https://open.data.gov.sa/ar/datasets/view/86aba02a-92ac-4273-bc0b-e5f5e147d3fc) |
  | Q2-2025 | [d9d7426a](https://open.data.gov.sa/ar/datasets/view/d9d7426a-9dce-4527-ba2f-26a363c9eb50) |
  | Q3-2025 | [7fdcca79](https://open.data.gov.sa/ar/datasets/view/7fdcca79-f616-49d6-9b61-d19eea129277) |
  | Q4-2025 | [ddd9df92](https://open.data.gov.sa/ar/datasets/view/ddd9df92-fc15-4ec2-80c1-d913ed36c0c7) |
  | Q1-2026 | [d2098ff2](https://open.data.gov.sa/ar/datasets/view/d2098ff2-1c95-4667-82c1-0be282d89e31) |

  Columns: السنة، الربع، المنطقة، المدينة، **الحي**، نوع العقار، تصنيف العقار، عدد الصفقات، متوسط الايجار ر.س، **متوسط الايجار لكل متر مربع ر.س**. Formats are CSV and XLSX, under the open data licence.
- **VERIFIED.** In the Q1-2026 file (3,103 rows), Jeddah has rows for **157 districts**. **135 districts** have shop (محل) contracts, 16,707 shop contracts in total, and **118 districts have 5 or more**. However, **all 311 Jeddah commercial rows (محل / معرض تجاري / مكتب) have متوسط الايجار = 0 and per-m² = 0**. Residential rows do have values, for example a villa in درة العروس at 252,964 SAR/yr and 483.93 SAR/m². The Q1-2025 file is the same: 215 Jeddah commercial rows, all zero, and 92 districts with shop contracts — [Q1-2026 preview](https://open.data.gov.sa/ar/datasets/view/d2098ff2-1c95-4667-82c1-0be282d89e31/preview/parsed/Rental%20indicators%20in%20Makkah%20region%201st%20Q%202026.json)
- **VERIFIED.** An older REGA file gives city-level rental indicators for Makkah region cities, 2019–2024 (city, property type, quarter, deal count, average; no district). Last updated April 2025 — [a3096049](https://open.data.gov.sa/ar/datasets/view/a3096049-0662-4ecb-96b1-d86628dbde1e)
- **VERIFIED.** REGA's open-data page offers a "Request Open Data" (طلب بيانات مفتوحة) form — [rega.gov.sa/en/open-data](https://rega.gov.sa/en/open-data/)
- **UNVERIFIED** (third party). Raghdan, a private platform licensed by REGA, says its rental indicators use REGA district-level quarterly data, Q1-2025 to Q1-2026 — [raghdan.sa help](https://raghdan.sa/ar/help/market-indicators/indicators-data-sources/)

### Inferences
- **Unit of the commercial value (UNVERIFIED inference).** For residential units the dashboard's "avg" is SAR per unit per year (apartments ~25–35k). For shops, offices and showrooms it is clearly **SAR per m² per year**, for three reasons: the commercial `sumRent` totals are fractional (e.g. 170,412.315), the values sit around 300–1,900, and this matches Ejar's "average price per metre of commercial units". The open-data residential files also label their per-m² figure as annual SAR/m² (e.g. villa 252,964 SAR / 483.93 SAR/m² ≈ 523 m²). I could not find an official statement that the commercial figure is annual rather than monthly. Annual is the only plausible reading, since monthly would mean roughly 9,000 SAR/m²/yr.
- **Coverage.** These are **contract (transaction) based**, outlier-trimmed figures, so they are better than asking prices. Coverage is broad: about 135 of 157 rental-active Jeddah districts had shop contracts in a single quarter, and 13 of 15 sampled dashboard districts had values.
- **Noise.** Quarterly values are volatile. Q3-2025 looks systematically low (city average 425 against 736–804 in the other quarters). Districts with fewer than about 10 deals swing wildly (الشرائع: 1,852 → 370 → 2,778). The team should pool 4–10 quarters, use deal-weighted medians, and flag districts with fewer than ~10 pooled deals.
- **Access.** The dashboard is a Next.js app with no download or export button, and its data comes through undocumented internal calls, so programmatic use is fragile and REGA has not sanctioned it. A clean path is (1) manual lookup of about 150–186 districts × 1 query each with a long date range (an estimated 3–5 person-hours) and/or (2) a formal request through REGA's open-data request form for the commercial per-m² columns that the open-data files zero out.
- **Asking vs contract gap.** Aqar asking rents for small prime shops are much higher than the REGA contract averages. For example, 74 m² in الروضة at 180k is about 2,430 SAR/m²/yr, and 200 m² in الزهراء at 215k is about 1,075. Contract averages include larger and older units and back-street shops. The two should not be mixed without calibration.

### Gaps
- No official documentation says whether the commercial "avg" is per m² per year, or how contract area is defined (e.g. whether mezzanines are included).
- Coverage across all 186 districts was not measured (only a 15-district sample), to stay within the small-checks constraint.
- I could not open ejar.sa or sakani.sa pages (403), so the Ejar description is from a snippet only.
- It is unknown why REGA zeroes commercial rent in the open files (confidentiality threshold or policy). A data request could answer this.

---

## 2. Ministry of Justice sale transactions (البورصة العقارية / MOJ open data): price per m² by Jeddah district, commercial vs residential, downloadability

### Takeaway
MOJ publishes a **free, quarterly, transaction-level CSV/XLSX** of registered sales ("الصفقات العقارية") on open.data.gov.sa, covering 2020-Q1 to 2026-Q2 (26 datasets). Each row carries city/district, a property classification (سكني / تجاري / زراعي …), price and area, so price/m² = السعر ÷ المساحة. Jeddah is roughly 16% of rows, so district coverage over several quarters should be close to complete for all property, and much thinner for تجاري only. There is no land-vs-building field in the current schema.

### Cited Findings
- **VERIFIED.** The MOJ publisher on open.data.gov.sa lists quarterly datasets titled "الصفقات العقارية [year] الربع […]" from 2020-Q1 to 2026-Q2, each with one CSV and one XLSX. For 2026-Q2: created 2026-08-05, period 2026-04-01 to 2026-06-30, update frequency QUARTERLY, open data licence — [2026-Q2 dataset](https://open.data.gov.sa/ar/datasets/view/34e1da80-d4cd-4d65-bdc8-a8d48a7e7ee2)
- **VERIFIED.** The dataset description says the data covers "أهم المبايعات المعتمدة و المسجلة على العقار ... ويمكن من خلالها معرفة عدد الصفقات والعقارات والاسعار والمساحة في المناطق والمدن والأحياء" — the main approved, registered sales, giving deal and property counts, prices and areas by region, city and district. Columns: المنطقة، المدينة، **المدينة / الحي**، الرقم المرجعي للصفقة، تاريخ الصفقة ميلادي، تاريخ الصفقة هجري، **تصنيف العقار**، عدد العقارات، **السعر**، **المساحة** — [2026-Q2 dataset](https://open.data.gov.sa/ar/datasets/view/34e1da80-d4cd-4d65-bdc8-a8d48a7e7ee2)
- **VERIFIED.** The 2026-Q2 file has **34,665 rows** Kingdom-wide. A preview sample of about 4,000 rows showed classification values تجاري / زراعي / سكني. In a separate 4,000-row sample, **652 rows were Jeddah** (city spelled "جده", district written as "جده/ الحي"), spread over **96 distinct districts**: 620 سكني and 32 تجاري. Examples: "جده/العزيزية | تجاري | 870,000 | 900 m²" and "جده/ الساحل | تجاري | 1,672,650 | 1,230 m²" — [2026-Q2 dataset](https://open.data.gov.sa/ar/datasets/view/34e1da80-d4cd-4d65-bdc8-a8d48a7e7ee2)
- **VERIFIED.** Other quarterly MOJ dataset ids for 2023-Q4 to 2026-Q1 are listed below. There is also an older "المؤشر العقاري للأحياء 2018–2021" (district index) — [3d9ce8d0](https://open.data.gov.sa/ar/datasets/view/3d9ce8d0-728f-472f-b380-71e851ba08ff)

  | Quarter | Dataset |
  |---|---|
  | 2023-Q4 | [e0e477d7](https://open.data.gov.sa/ar/datasets/view/e0e477d7-753d-4fee-98de-a474987079e6) |
  | 2024-Q1 | [bb9624d4](https://open.data.gov.sa/ar/datasets/view/bb9624d4-17f1-446e-b14b-44604f9939d0) |
  | 2024-Q2 | [ec57c751](https://open.data.gov.sa/ar/datasets/view/ec57c751-35c1-457c-b770-1b912bb0c705) |
  | 2024-Q3 | [b6ee330e](https://open.data.gov.sa/ar/datasets/view/b6ee330e-9bb0-4174-ad94-42dd27faadf0) |
  | 2024-Q4 | [65b73189](https://open.data.gov.sa/ar/datasets/view/65b73189-cd27-4afa-9afd-b3a62ccdafaa) |
  | 2025-Q1 | [0fd9a088](https://open.data.gov.sa/ar/datasets/view/0fd9a088-8bd9-4d8a-8d69-63eac103238d) |
  | 2025-Q2 | [ad218919](https://open.data.gov.sa/ar/datasets/view/ad218919-2014-4917-a85d-d4ec1a43c050) |
  | 2025-Q3 | [5948497a](https://open.data.gov.sa/ar/datasets/view/5948497a-d84f-45a4-944c-50c59cff9629) |
  | 2025-Q4 | [596f7335](https://open.data.gov.sa/ar/datasets/view/596f7335-afa5-4cb3-80a3-a1a67b947c35) |
  | 2026-Q1 | [543ceeeb](https://open.data.gov.sa/ar/datasets/view/543ceeeb-4c3d-410e-a43a-dd2bdef1ab3c) |

- **VERIFIED.** The portal documents a keyless public API for dataset metadata and resource download URLs, e.g. `https://open.data.gov.sa/data/api/datasets/resources?version=-1&dataset=<id>`. The site's WAF rejected requests from a plain curl client in this environment ("Request Rejected"), but they worked in a browser — [API tab](https://open.data.gov.sa/ar/datasets/view/34e1da80-d4cd-4d65-bdc8-a8d48a7e7ee2/api)
- **VERIFIED.** REGA also publishes city-level (no district) quarterly "مؤشرات صفقات البيع لمنطقة مكة المكرمة" files (2024-Q1 to 2026-Q1). They include average, minimum and maximum price/m², area, deed count, نوع العقار and **استخدام العقار** — e.g. [2026-Q1](https://open.data.gov.sa/ar/datasets/view/4c12f9d5-e1e4-445e-b824-96d24f4e755d)
- **VERIFIED.** REGA's indicators platform shows MOJ/Real Estate Registry sales indicators (count, value, area, average value; quarterly, Q3-2023 to Q2-2026, filter by unit type), plus a daily snapshot (7 Oct 2026: 654 deals, 279.9M SAR) — [rei.rega.gov.sa/ar](https://rei.rega.gov.sa/ar)
- **VERIFIED** (portal menus only). srem.moj.gov.sa (البورصة العقارية) has public menu items for "مؤشر البورصة العقارية اليومي", "الصفقات المباشرة", "البيانات العقارية" and "الخريطة العقارية". Most services need a login — [srem.moj.gov.sa](https://srem.moj.gov.sa/)
- **UNVERIFIED** (secondary). An MOJ press release via SPA says the exchange lets users monitor transactions in real time with deal value, location, price per m², area and timestamp — [SPA](https://www.spa.gov.sa/en/N2140030)
- **VERIFIED** (third-party aggregation of MOJ data). Raghdan's Jeddah page reports a city median of 2,602 SAR/m² from 175,487 transactions across **294 "districts"** (2020 to Q2-2026). Examples: Al Waha 3,275 SAR/m² (7,596 transactions), As Safa 3,626 (5,218), Al Marwah 3,537 (5,889). The page has internal inconsistencies (Al Waha shows 3,646 elsewhere), and it says late-arriving MOJ records cause recent counts to rise later. Its "districts" include planning schemes (مخططات) and outskirts such as جوهرة العروس — [raghdan.sa Jeddah](https://raghdan.sa/en/market/%D8%AC%D8%AF%D8%A9/)
- **VERIFIED.** The old MOJ interactive district-indicator pages on moj.gov.sa (`/ar/opendata/bi/birealestateDistrct/...` and `/ar/OpenData/Pages/Default.aspx`) now return 404 — [moj.gov.sa](https://www.moj.gov.sa/ar/opendata/bi/birealestateDistrct/Pages/default.aspx)

### Inferences
- **Usable fields.** price_per_m2 = السعر / المساحة at the transaction level, filtered on المدينة = "جده", then aggregated by district (median, with trimming). This gives a **transaction-based land and property value** feature.
- **Expected volume (estimate).** About 5,600 Jeddah deals per quarter (16% of ~34.7k), or roughly 50k+ over 2024-Q1 to 2026-Q2. That should give values for well over 90% of Jeddah's ~140+ residential districts when all classifications are pooled. Using تجاري only (~5% of Jeddah rows, ~280 per quarter) will leave many districts thin.
- **Mixed property types.** The current schema has no land/building or apartment/villa field, so per-m² mixes raw land with built units. Medians and outlier trimming (e.g. drop the top and bottom 5%, drop area below 50 m²) are essential. Alternatively, use the price/m² rank (percentile) rather than the level.
- **Name normalisation.** District names need it ("الربوه" vs "الربوة", "جده/ الساحل" with stray spaces, plan names). Building a crosswalk to the team's district polygons is the main effort.
- **Possible subset.** "أهم المبايعات" and the 34.7k rows per quarter, against about 65k deals per quarter on REGA's dashboard, suggest the open file may be a subset (e.g. excluding some transaction types). Treat it as a sample, not a census.

### Gaps
- I did not confirm the full set of تصنيف العقار values (صناعي may also appear), or whether older files (2020–2023) carry a نوع العقار (land/apartment/villa) column.
- I did not measure the exact share of Jeddah districts with at least N commercial transactions, because that would mean downloading the files, which needs user approval.
- I could not establish why the open file count (34.7k for 2026-Q2) differs from REGA's dashboard total.

---

## 3. Aqar.fm: number of Jeddah shop listings, neighborhood coverage, historical listings, ToS on scraping

### Takeaway
Aqar shows **about 390 active "محلات للإيجار" listings in Jeddah** at a time (357 north, 33 south, on 2026-10-08). That is too few for stable district medians, and the listings are asking prices with noisy area fields. Aqar's terms **prohibit collecting or aggregating platform data without permission**, and Aqar offers no public historical archive.

### Cited Findings
- **VERIFIED.** The Jeddah "محلات للإيجار" page shows the facets "شمال جدة (357)" and "جنوب جدة (33)" on 2026-10-08 — [sa.aqar.fm محلات للإيجار جدة](https://sa.aqar.fm/%D9%85%D8%AD%D9%84%D8%A7%D8%AA-%D9%84%D9%84%D8%A5%D9%8A%D8%AC%D8%A7%D8%B1/%D8%AC%D8%AF%D8%A9)
- **VERIFIED.** The listings show annual asking price, area, street width and district, and the area field is often inconsistent with the text. Examples:
  - 150,000/yr with area "1,719 m²", while the text says about 10.25 × 7.80 m.
  - 35,000/yr with "2,500 m²", while the text describes 35–70 m² units.
  - Featured (مميز) listings include a 1,350,000 SAR shop in الزهراء.

  Source: [sa.aqar.fm محلات للإيجار جدة](https://sa.aqar.fm/%D9%85%D8%AD%D9%84%D8%A7%D8%AA-%D9%84%D9%84%D8%A5%D9%8A%D8%AC%D8%A7%D8%B1/%D8%AC%D8%AF%D8%A9)
- **VERIFIED.** Aqar's platform terms include "عدم عن نسخ أي محتوى من المنصة وإعادة نشره في مواقع أخرى بدون موافقة مالك المحتوى" (no copying content to republish elsewhere without the owner's consent). They also prohibit using any means (including VPN/proxy) "للوصول لمحتوى المنصة بشكل غير مسموح أو لتجميع وتحصيل معلومات وبيانات تخص المنصة أو مستخدميها والاستفادة منها بأي شكل من الأشكال أو إعادة نشرها بدون إذن" (to access content without permission, or to collect platform or user data and use or republish it in any way without permission) — [Aqar شروط وأحكام المنصة](https://help.aqar.fm/ar/articles/8804175)
- **VERIFIED.** Aqar's robots.txt disallows many listing paths for all user agents, including /search/, /district/, /map/, /محلات/ and /محلات-/ — [sa.aqar.fm/robots.txt](https://sa.aqar.fm/robots.txt)
- **VERIFIED.** Aqar publishes an "Aqar connector for Claude — Privacy Notice" and an "Aqar plugin for ChatGPT" notice, meaning there is an official assistant connector for searching listings — [Aqar policies](https://help.aqar.fm/ar/collections/4195200)
- **VERIFIED.** Aqar listings show a REGA advertising licence number, with source "الهيئة العامة للعقار" — [Aqar listing example](https://sa.aqar.fm/%D9%85%D8%AD%D9%84%D8%A7%D8%AA-%D9%84%D9%84%D8%A5%D9%8A%D8%AC%D8%A7%D8%B1/%D8%AC%D8%AF%D8%A9/%D8%B4%D9%85%D8%A7%D9%84-%D8%AC%D8%AF%D8%A9/%D8%AD%D9%8A-%D8%A7%D9%84%D8%B3%D9%84%D8%A7%D9%85%D8%A9)
- **UNVERIFIED** (search snippet). Aqar's app has displayed MOJ transaction information (الصفقات العقارية) — [Aqar blog](https://sa.aqar.fm/blog/%D8%A3%D8%AE%D8%A8%D8%A7%D8%B1-%D8%B9%D9%82%D8%A7%D8%B1%D9%8A%D8%A9/%D8%A7%D9%84%D8%A2%D9%86%D8%9B-%D9%85%D8%B9%D9%84%D9%88%D9%85%D8%A7%D8%AA-%D8%A7%D9%84%D8%B5%D9%81%D9%82%D8%A7%D8%AA-%D8%A7%D9%84%D8%B9%D9%82%D8%A7%D8%B1%D9%8A%D8%A9-%D9%81%D9%8A-%D8%AA%D8%B7%D8%A8/)

### Inferences
- About 390 live listings across ~140+ districts means an average of under 3 per district, heavily skewed to the north, so even repeated snapshots will leave many southern and eastern districts empty. The team's 202-listing sample (median ~5 per district) is consistent with this.
- Historical listings are not exposed publicly (no archive found). Building a time series would require repeated collection, which the ToS forbids without permission. Asking Aqar for permission or a data partnership is the compliant route.
- Aqar is still useful as a **calibration and validation layer**: it gives asking rent for small street shops (typically about 1,000–2,500 SAR/m²/yr in prime districts, by my arithmetic on the listings above) to compare against REGA contract averages.

### Gaps
- No historical count series or archive was found.
- I did not test the Aqar Claude connector (it would need user setup).
- I did not count listings per district, which would need pagination (scraping-like).

---

## 4. Other platforms, consultancy reports, GASTAT, data.gov.sa

### Takeaway
None of these gives neighborhood-level Jeddah shop rent in a usable form.
- **Bayut, PropertyFinder, Wasalt, Haraj:** more asking-price listings, largely overlapping with Aqar, and harder to access (Bayut sits behind a bot check).
- **Consultancies (Knight Frank, JLL):** city-level mall rents only.
- **GASTAT REPI:** national and regional indices only.
- **open.data.gov.sa:** the open-data portal is the real win, through the MOJ and REGA files in §1–2.

### Cited Findings
- **VERIFIED.** bayut.sa/en/to-rent/shops/jeddah/ served a "Security check | Bayut" page (bot detection) in the browser; I did not try to bypass it. WebFetch got 503 — [bayut.sa](https://www.bayut.sa/en/to-rent/shops/jeddah/)
- **UNVERIFIED** (undated blog). Bayut's guide to Jeddah shop rents gives rough ranges: main streets in upscale districts about 500–800 SAR/m² and popular districts under 300. The period (monthly or annual) is unclear — [Bayut blog](https://www.bayut.sa/blog/%D8%A7%D8%AA%D8%AC%D8%A7%D9%87%D8%A7%D8%AA-%D8%A7%D9%84%D8%B3%D9%88%D9%82/%D9%85%D8%AD%D9%84%D8%A7%D8%AA-%D9%84%D9%84%D8%A7%D9%8A%D8%AC%D8%A7%D8%B1-%D8%AC%D8%AF%D8%A9/)
- **UNVERIFIED.** The PropertyFinder URL I tried returned 404. A Wasalt search found no indexed Jeddah shop listings, only a nationwide commercial-floors page — [wasalt.sa](https://wasalt.sa/en/floors-for-rent-in-saudi-arabia?page=7)
- **UNVERIFIED** (search summary of the PDF; the text extraction failed). Knight Frank's Spring 2025 Saudi Retail Market Overview puts Jeddah regional and super-regional mall rents at about SAR 2,513/m², up about 2% in the 12 months to Q1-2025, with occupancy at 86%. Community centres are about SAR 1,800/m². Figures are city-level by mall format, not by district — [Knight Frank PDF](https://content.knightfrank.com/research/2863/documents/en/saudi-arabia-retail-market-overview-spring-2025-12180.pdf)
- **UNVERIFIED** (secondary). Enterprise AM reports the same Knight Frank figure: regional malls up 2% y-o-y to SAR 2.5k/m², occupancy 86% — [Enterprise AM](https://enterpriseam.com/ksa/2025/06/16/retail-market-rebounds-in-2024-knight-frank/)
- **UNVERIFIED** (secondary). In H1-2026, Jeddah retail occupancy improved to 88%, with "a modest easing in headline rents" — [MEED](https://www.meed.com/saudi-q1-retail-spending-underpins-real-estate)
- **UNVERIFIED** (secondary). JLL's Q2-2026 commentary describes limited rent fluctuation in Riyadh and Jeddah retail, with no district figures — [Zawya/JLL](https://www.zawya.com/en/press-release/companies-news/quality-assets-and-experience-concept-drive-saudi-arabias-commercial-real-estate-transformation-in-q2-2026-jll-466592)
- **UNVERIFIED** (secondary). GASTAT's Real Estate Price Index for Q2-2026 shows +1.3% y-o-y overall and −3.2% for the commercial sector (commercial land −3.5%, buildings −0.6%, shops and showrooms +0.4%), weight 25.4%. Makkah region overall +0.4%. Coverage is national and regional, not district — [Enterprise AM](https://enterpriseam.com/ksa/2026/07/21/real-estate-prices-return-to-growth-in-2q-after-two-quarters-of-decline/); [GASTAT Q4-2025 release](https://stats.gov.sa/en/w/news/157)
- **VERIFIED.** The REGA dashboard shows the GASTAT residential price and residential rent indices at Kingdom level only — [rei.rega.gov.sa/ar](https://rei.rega.gov.sa/ar)
- **VERIFIED.** open.data.gov.sa hosts REGA's (161 datasets) and MOJ's (1,613 datasets) publications, including the district-level files in §1–2 — [open.data.gov.sa](https://open.data.gov.sa/ar/datasets/view/34e1da80-d4cd-4d65-bdc8-a8d48a7e7ee2)

### Inferences
- **Haraj** was not checked. As an unstructured classifieds site with free-text prices, it would add noise rather than coverage.
- **Consultancy and GASTAT figures** are useful only as city-level sanity checks or deflators, e.g. to adjust 2024 values to 2026 with REGA's commercial rent index.

### Gaps
- I could not count Bayut or PropertyFinder Jeddah shop listings (bot check / 404).
- Knight Frank's Summer 2026 retail overview was not reviewed.
- I found no JLL, CBRE, Colliers or Savills Jeddah rent data broken down by area or corridor.

---

## 5. How published studies handled land rent/price for site selection (Zhao et al. 2025 and Saudi/Gulf work)

### Takeaway
Zhao et al. (2025) did not use commercial rent. Their "land rent" feature was a **proxy built from listed (asking) residential housing prices** (Anjuke, 2023) on 100 m grids. Saudi and Gulf site-selection studies I found generally omit land price or use residential land-price models. Using MOJ sale price/m² or REGA residential rent per m² as a land-value proxy is therefore methodologically defensible, and REGA shop rent per m² would be a stronger, more direct cost feature than the original paper had.

### Cited Findings
- **VERIFIED.** Zhao, Z., Chen, G., Duan, J., Xu, Y. (2025/6). "Site Selection Analysis and Prediction of New Retail Stores from an Urban Commercial Space Perspective: A Case Study of Luckin Coffee and Starbucks in Shanghai", *ISPRS IJGI* 14(6):217. The study uses 100 m × 100 m grids and random forest — [MDPI](https://www.mdpi.com/2220-9964/14/6/217)
- **VERIFIED.** In that paper's variable and data tables, "Land rent X9" is sourced from "Listed Housing Prices" (2023, point vector data, Anjuke Real Estate Platform, shanghai.anjuke.com). The text says "Population density and housing prices further reflect land value and local purchasing power" — [MDPI](https://www.mdpi.com/2220-9964/14/6/217)
- **VERIFIED.** X9 (land rent) is in the final selected feature set for Starbucks but not for Luckin. The paper says "the peak effect of land rent (X9) on Starbucks is positioned to the right of that for Luckin, indicating that Starbucks has a higher tolerance for selecting locations in prime commercial areas" — [MDPI](https://www.mdpi.com/2220-9964/14/6/217)
- **UNVERIFIED** (abstract-level). Murad's GIS studies of Jeddah retail centres (2011–2015) used retail-centre geodatabases, road networks, district boundaries and spatial interaction models, with no land-price variable reported — [SAI conference paper](https://ftp.saiconference.com/Downloads/Volume6No7/Paper_18-Using_GIS_for_Retail_Location_Assessment_at_Jeddah_City.pdf); [Inderscience](https://www.inderscience.com/offers.php?id=59755)
- **UNVERIFIED** (student project). A King Saud University GIS course project mapped Riyadh Starbucks with heat maps. It found clustering in crowded and business areas, and noted that district income and purchasing-power data were missing — [KSU PDF](https://faculty.ksu.edu.sa/sites/default/files/starbucks_in_riyadh.pdf)
- **UNVERIFIED** (search snippet). A 2024 Riyadh study modelled residential land prices with OLS, GWR and MGWR on 61 parcels offered for sale (asking prices), finding prices peak along highways near downtown — [JASH/QU](https://jash.qu.edu.sa/journal/vol2/iss4/8)

### Inferences
- **Precedent for proxies.** The main reference study used an **asking-price residential proxy**. That supports the team using (a) MOJ transaction price/m² (better: transaction-based) as a land-value feature, and (b) REGA contract shop rent per m² as an occupancy-cost feature and as the recommender's budget filter (rent per m² × café area).
- **Interpolation.** District-level values can be assigned to grid cells or candidate sites by district membership. Optionally, they can be smoothed with neighbouring districts (spatial lag or empirical Bayes) for thin districts, which is a common treatment.

### Gaps
- I found no peer-reviewed Saudi or Gulf café or restaurant site-selection paper that uses commercial rent or land price as a feature. Google Scholar or Scopus searches with Arabic terms (e.g. "اختيار موقع" "مقهى" "قيمة الأرض") could still turn one up.

---

## 6. Bottom line: can the team get rent/price for ≥90% of Jeddah neighborhoods? Which sources, and at what effort and cost?

### Takeaway
**Yes, at no cost.** The best combination:
1. **REGA dashboard (rei.rega.gov.sa) for contract-based shop rent per m² by district**, pooled over Q4-2023 to Q2-2026.
2. **MOJ quarterly open-data transaction files for sale price/m² by district** (2024–2026).
3. **REGA open-data rental files for residential rent per m² and shop-contract counts by district**, as an activity and coverage signal and a fallback proxy.
4. **Aqar asking rents only for calibration**, for districts with no contracts.

Likely coverage of the ~140+ residential districts:
- Shop rent: about 85–90% directly, rising to 95% or more with spatial imputation.
- Sale price/m²: 90% or more.
- Residential rent/m²: 95% or more.

### Cited Findings
- **VERIFIED.** Jeddah shop contracts by district in REGA open data, Q1-2026: 135 districts with shop contracts, 118 with 5 or more, out of 157 rental-active districts. Commercial rent values are zeroed in the file — [Q1-2026 preview](https://open.data.gov.sa/ar/datasets/view/d2098ff2-1c95-4667-82c1-0be282d89e31/preview/parsed/Rental%20indicators%20in%20Makkah%20region%201st%20Q%202026.json)
- **VERIFIED.** 13 of 15 sampled dashboard districts had shop rent per m² values for Q3-2025 to Q2-2026, with history to at least Q4-2023 — [rei.rega.gov.sa/ar](https://rei.rega.gov.sa/ar)
- **VERIFIED.** MOJ quarterly transaction files cover 2020-Q1 to 2026-Q2, are free (open data licence), and come as CSV/XLSX with a district field — [MOJ 2026-Q2](https://open.data.gov.sa/ar/datasets/view/34e1da80-d4cd-4d65-bdc8-a8d48a7e7ee2)
- **VERIFIED.** Aqar has about 390 active Jeddah shop listings, and its ToS bars data collection without permission — [Aqar](https://sa.aqar.fm/%D9%85%D8%AD%D9%84%D8%A7%D8%AA-%D9%84%D9%84%D8%A5%D9%8A%D8%AC%D8%A7%D8%B1/%D8%AC%D8%AF%D8%A9); [Aqar terms](https://help.aqar.fm/ar/articles/8804175)

### Inferences (recommended plan, effort and cost)
- **Step 1 — MOJ sales (about 0.5–1 day, free).** Download 2024-Q1 to 2026-Q2 (10 quarterly CSVs) through a browser; the WAF blocks scripted clients. Filter to جده, split "المدينة / الحي", normalise names, and compute the district median price/m². Keep both all-class and تجاري-only medians with counts.
- **Step 2 — REGA residential rent (about 2 hours, free).** Download the 5 Makkah rental files (Q1-2025 to Q1-2026). Keep Jeddah residential per-m² rents (apartment/villa) as a purchasing-power and land-value proxy. Use shop-contract counts as a commercial-activity feature and to identify districts where shop rent should exist.
- **Step 3 — REGA dashboard shop rent (about 3–5 person-hours, free).** For each Jeddah district (≈150 relevant of 186 options), select محل (optionally معرض تجاري) and record quarterly values and deal counts over the widest available range. Compute a deal-weighted median. In parallel, **submit REGA's open-data request form** asking for the commercial per-m² columns in the district files, which is the clean, citable route.
- **Step 4 — Fill gaps (about 0.5 day).** For districts with fewer than ~10 pooled shop deals or no data (e.g. الربيع, الدرة, peripheral and industrial zones):
  - impute from neighbouring districts (spatial smoothing), or
  - use a regression of shop rent on MOJ price/m² and residential rent/m², which are both available almost everywhere.

  Use the team's existing Aqar listings only to calibrate the asking-vs-contract ratio. Flag imputed values in the recommender.
- **Budget filter.** Annual rent estimate = district shop rent/m²/yr × assumed café area (e.g. 60–150 m²). Show a range (e.g. 25th–75th percentile across quarters) rather than a point value, given the volatility.
- **Cost.** All recommended sources are free public data. No paid APIs or keys are needed. Consultancy reports add only city-level context.

### Gaps
- Exact coverage percentages across all districts were not computed. They are extrapolated from a 15-district dashboard sample and one quarter of the open-data file.
- It is unconfirmed whether the commercial dashboard figure is annual SAR/m², or how contract area is measured.
- How the team's "~140+ neighborhoods" list maps to REGA's 186 district ids and MOJ's free-text district names is unknown. A crosswalk to official district polygons is the main hidden effort.
- I have not confirmed whether REGA will fulfil an open-data request for the zeroed commercial rent columns, or how long it would take.
