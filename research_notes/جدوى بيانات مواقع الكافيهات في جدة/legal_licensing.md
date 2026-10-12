# Legal, terms-of-service and licensing constraints on the data for a café site-suitability ML study in Jeddah (2026)

> **Not legal advice.** These are research notes compiled on 2026-10-08 from the public terms, licences and statutes cited below. They are not legal advice. For a binding view, the team should consult the university's legal or research-ethics office, or a licensed Saudi lawyer.
> **Tags:** [VERIFIED] means I read the primary source myself on 2026-10-08, and the section or clause is given. [UNVERIFIED] means the claim comes from a secondary source or search summary, or the primary page could not be fetched.
> **Version dates of the main documents (as displayed on 2026-10-08):**
> - Google Maps Platform (GMP) Terms of Service: last modified **26 Aug 2026**
> - GMP Service Specific Terms: **10 Jun 2026**
> - GMP Analytics Service Specific Terms: **3 Sep 2026**
> - Google Terms of Service: effective **30 Jul 2026** (Saudi Arabia country version)
> - Google Maps End-User Additional Terms: **27 Jan 2026**
> - Apify General Terms: effective **9 Jul 2026**
> - Apify Acceptable Use Policy: **20 Feb 2026**
> - Overture attribution page: **15 May 2026**
> - OSM Attribution Guideline: edited **10 Sep 2026**
> - Saudi PDPL: Royal Decree M/19 of 9/2/1443H (16 Sep 2021), amended by M/148 of 5/9/1444H

## Q1. What do the Google Maps Platform Terms, the Service Specific Terms and the general Google Terms say about scraping, caching, copying names, addresses and reviews, point-in-polygon analysis and ML use? Is there an academic exception? Does scraping the public Maps website fall under them? What is the practical risk?

### Takeaway
The current GMP Terms (26 Aug 2026) forbid nearly every use the project made of Google data:
- **No scraping**, including "copy and save business names, addresses, or user reviews" (§3.2.3(a)).
- **No caching** beyond narrow exceptions (§3.2.3(b)).
- **No point-in-polygon** analysis on Places lat/lng (§3.2.3(c)(iv)).
- **No ML use.** Google Maps Content may not be used "to train, test, validate or fine-tune" ML models (§3.2.3(c)(vii)). This clause first appears in the version dated 4 June 2025.

None of the three Google Maps terms documents I reviewed has an academic or research exception.

Data scraped from the public Google Maps website via Apify is not covered by the GMP Terms. It is covered by the Google Terms of Service and the Google Maps End-User Additional Terms, which prohibit copying content and "mass download or create bulk feeds". The realistic consequences for a student project are not lawsuits:
- API or account suspension
- an obligation to delete the data
- the dataset cannot be shared or published
- academic-integrity and reviewer objections

### Cited Findings

**GMP Terms of Service, current version**
- [VERIFIED] The GMP Terms page shows "Last modified August 26, 2026". The earlier versions listed include 23 Jun 2026, 14 Jul 2025, 4 Jun 2025 and 31 Mar 2025. — [GMP Terms of Service](https://cloud.google.com/maps-platform/terms)
- [VERIFIED] **Definition:** "'Google Maps Content' means any content provided through the Services (whether created by Google or its third-party licensors), including map and terrain data, imagery, traffic data, and places data (including business listings)." — [GMP Terms, Definitions](https://cloud.google.com/maps-platform/terms)
- [VERIFIED] **§3.2.3(a) No Scraping:** "Customer will not export, extract, or otherwise scrape Google Maps Content for use outside the Services. For example, Customer will not:
  - (i) pre-fetch, index, store, reshare, or rehost Google Maps Content outside the services;
  - (ii) bulk download … places information …;
  - (iii) copy and save business names, addresses, or user reviews; …" — [GMP Terms §3.2.3(a)](https://cloud.google.com/maps-platform/terms)
- [VERIFIED] **§3.2.3(b) No Caching:** "Customer will not cache Google Maps Content except as expressly permitted under the Maps Service Specific Terms." — [GMP Terms §3.2.3(b)](https://cloud.google.com/maps-platform/terms)
- [VERIFIED] **§3.2.3(c) No Creating Content From Google Maps Content.** The examples include:
  - "(iv) use latitude/longitude values from the Places API as an input for point-in-polygon analysis"
  - "(vii) use Google Maps Content to improve machine learning and artificial intelligence models, including to train, test, validate or fine-tune the models."
  — [GMP Terms §3.2.3(c)](https://cloud.google.com/maps-platform/terms)
- [VERIFIED] **§3.2.3(d) No Re-Creating Google Products or Features.** Example (iii): do not "use the Google Maps Core Services in a listings or directory service". — [GMP Terms §3.2.3(d)](https://cloud.google.com/maps-platform/terms)
- [VERIFIED] **§3.2.3(e) No Use With Non-Google Maps.** Example: "(i) display or use Places content on a non-Google Map". — [GMP Terms §3.2.3(e)](https://cloud.google.com/maps-platform/terms)
- [VERIFIED] **§3.2.4 Benchmarking.** If test or evaluation results for the Services are published, "the disclosure must include all information necessary for Google or a third party to replicate the Test". — [GMP Terms §3.2.4](https://cloud.google.com/maps-platform/terms)
- [VERIFIED] **§3.2.1(b):** Customer will not "sell, resell, sublicense, transfer, or distribute the Services". — [GMP Terms §3.2.1](https://cloud.google.com/maps-platform/terms)

**When the ML clause was added**
- [VERIFIED] I compared archived versions of the GMP Terms:
  - The 31 Mar 2025 version has the no-scraping (reviews) and point-in-polygon clauses but **no** ML clause.
  - The 4 Jun 2025, 14 Jul 2025 and 23 Jun 2026 versions all contain clause (vii) on ML ("train, test, validate or fine-tune").
  - This confirms the ML ban took effect with the **4 June 2025** version.
  — [Archive 2025-03-31](https://cloud.google.com/archive/maps-platform/terms-20250331); [Archive 2025-06-04](https://cloud.google.com/archive/maps-platform/terms-20250604); [Archive 2026-06-23](https://cloud.google.com/archive/maps-platform/terms-20260623)

**No academic or research exception**
- [VERIFIED] A text search of the legal body of the GMP Terms, the Service Specific Terms and the Analytics Service Specific Terms for "academic", "research", "non-profit", "educational", "university" and "student" returned no exception. The only "research" hit is in the Air Quality API section ("environmental risk indices and correlational research"), which is irrelevant here. — [GMP Terms](https://cloud.google.com/maps-platform/terms); [Service Specific Terms](https://cloud.google.com/maps-platform/terms/maps-service-terms); [Analytics Service Specific Terms](https://cloud.google.com/terms/maps-platform/maps-analytics-service-terms)

**GMP Service Specific Terms (caching and Places rules)**
- [VERIFIED] The Service Specific Terms are "Last modified June 10, 2026". They apply to customers whose billing address is outside the EEA. — [GMP Service Specific Terms](https://cloud.google.com/maps-platform/terms/maps-service-terms)
- [VERIFIED] **§A.3 Google ID Caching:** "Customer may cache the Google ID values … For example, Customer may cache (a) place_id from Places API …". **§A.2 Attribution:** "Customer will attribute all the Services in accordance with the Documentation." — [Service Specific Terms §A.2–A.3](https://cloud.google.com/maps-platform/terms/maps-service-terms)
- [VERIFIED] **§14 Places API (Legacy and New):**
  - §14.2: "Customer must not use Google Maps Content from the Places API in conjunction with a non-Google map."
  - §14.3: "Customer may temporarily cache latitude and longitude values from the Places API for up to 30 consecutive calendar days, after which Customer must delete the cached latitude and longitude values."
  — [Service Specific Terms §14](https://cloud.google.com/maps-platform/terms/maps-service-terms)
- [VERIFIED] The Places API policies page says the place ID "is exempt from the caching restrictions. You can therefore store place ID values indefinitely". It also requires that, when reviews are displayed, the author be attributed ("avatar, name, and profile link"). — [Places API (New) policies](https://developers.google.com/maps/documentation/places/web-service/policies)

**Scraping the public website: the general Google terms**
- [VERIFIED] **Google Terms of Service** (effective 30 Jul 2026, Saudi Arabia country version). They list as abuse "using automated means to access content from any of our services in violation of the machine-readable instructions on our web pages (for example, robots.txt files that disallow crawling, training, or other activities)". Google may suspend accounts for "scraping content that doesn't belong to you". — [Google Terms of Service](https://policies.google.com/terms?hl=en)
- [VERIFIED] **Google Maps End-User Additional Terms** (last modified 27 Jan 2026). These apply to anyone "using Google Maps". Under §2 Prohibited Conduct you may not:
  - "copy the content (unless you are otherwise permitted to do so by the Using Google Maps, Google Earth, and Street View permissions page or applicable intellectual property law, including 'fair use')";
  - "mass download or create bulk feeds of the content (or let anyone else do so)";
  - "use Google Maps to create or augment any other mapping-related dataset (including … business listings database …) for use in a service that is a substitute for … Google Maps".
  — [Google Maps Additional Terms of Service](https://www.google.com/help/terms_maps/)
- [VERIFIED] google.com/robots.txt (fetched 2026-10-08) has "Disallow: /maps/" but explicitly allows "/maps/place/", "/maps/search/" and "/maps/preview" for `User-agent: *`. So the robots.txt-based clause in the Google ToS may not be triggered by place-page access. The contractual bans on copying and mass download in the Maps Additional Terms still apply. — [google.com/robots.txt](https://www.google.com/robots.txt)

**Enforcement against scrapers**
- [VERIFIED] On 19 Dec 2025 Google sued SerpApi under DMCA §1201 for circumventing its "SearchGuard" anti-bot system. On 20 Jul 2026 Judge Gonzalez Rogers (N.D. Cal.) dismissed the claim **with prejudice** "to the extent that [it is] premised on instances where SearchGuard controls access to Google Search results that do not contain any copyrighted content", with partial leave to amend. — [ChatGPT Is Eating the World case note, 20 Jul 2026](https://chatgptiseatingtheworld.com/2026/07/20/judge-gonzalez-rogers-dismisses-googles-dmca-anti-circumvention-claim-v-serpapi-for-alleged-circumvention-of-searchguard-v-scraping-google-results/); [IPWatchdog, 26 Dec 2025](https://ipwatchdog.com/2025/12/26/google-sues-serpapi-parasitic-scraping-circumvention-protection-measures/)
- [UNVERIFIED, secondary reports] Google's complaint sought $200–$2,500 in statutory damages per circumvention act. The case number is 4:25-cv-10826-YGR. — [Search Engine Journal](https://searchenginejournal.com/court-dismisses-googles-dmca-claims-against-serpapi/583033)

### Inferences

**Places API Nearby Search data**
- Storing names, ratings and review counts beyond the request breaches §3.2.3(a)(iii) and (b).
- Keeping lat/lng for more than 30 days breaches SST §14.3.
- Assigning cafés to districts, grid cells or buffers breaches §3.2.3(c)(iv) (point-in-polygon).
- Using any of it as features, labels or validation data for XGBoost breaches §3.2.3(c)(vii).
- Plotting it on an OSM or Folium basemap breaches §3.2.3(e) and SST §14.2.
- Only place_id may be kept indefinitely.

**Apify-scraped Google Maps website data**
- This data is outside the GMP "Customer" contract, but conflicts with the Maps Additional Terms §2 (copy, mass download, bulk feeds).
- The Maps Additional Terms carve-out for "applicable intellectual property law, including 'fair use'" is a US doctrine. Saudi copyright exceptions were not researched (see Gaps), so a research use should not be assumed lawful under that carve-out.
- The review texts are also the reviewers' copyright-protected expression and their personal data (see Q4).

**Practical risk for a student project**
- The probability of litigation is low. Google's known suits target commercial scraping services such as SerpApi.
- The realistic harms are:
  - termination of the Google Cloud or API project
  - a demand to delete the data
  - an unpublishable or unshareable dataset
  - a thesis that examiners or journals may flag
- These risks are an inference; I found no reported case against a student or academic.

**The "test, validate" wording matters.** Even using Google data only as ground truth to *evaluate* a model trained on open data falls within clause (vii) for API-sourced content.

### Gaps
- I found no official Google statement on whether clause (vii) applies to non-commercial academic research. The text has no carve-out.
- The exact endpoints the Apify actors call are not known, so it is unclear whether any robots.txt-disallowed paths were hit. The robots.txt analysis covers only the URL paths listed above.
- I found no reported enforcement against academic or student scraping of Google Maps.
- Saudi copyright law research or fair-dealing exceptions, and the Saudi Anti-Cyber Crime Law's applicability to scraping public pages, were not researched (primary texts not fetched).

## Q2. What do Google's official alternatives (Places Aggregate API and Places Insights on BigQuery) provide? Are they available in Saudi Arabia, what do they cost, and may their outputs be used for ML?

### Takeaway
**Places Insights** (a BigQuery data-clean-room product) is the only Google route whose terms **expressly allow** using Google places data "as an input into a statistical or machine learning model". Conditions: no addresses, and no disaggregation or reverse engineering. It has a **Saudi Arabia country listing and a Jeddah sample listing**. However, it requires sign-up and onboarding, and pricing is "Contact sales". It is not a self-serve free product.

The **Places Aggregate API** covers Saudi Arabia and is pay-as-you-go. It is a Pro SKU with a 5,000-request monthly free cap, and it needs a billing account. Its terms allow combining POI counts into "Customer Values" (for example a location score), but they do **not** expressly allow ML training. POI counts may be cached only for 30 days.

### Cited Findings

**Places Insights**
- [VERIFIED] **Analytics Service Specific Terms** (last modified 3 Sep 2026), Places Insights section:
  - §2.2: "Customer will not … disaggregate, de-anonymize, or reverse engineer directly or indirectly any Google Maps Content."
  - §2.3: "Other than addresses, Customer may export Google Maps Content provided through Places Insights into Customer Applications or other systems owned and operated by Customer."
  - §2.4: "Other than addresses, Customer may use Google Maps Content provided through Places Insights as an input into a statistical or machine learning model, subject to Section 2.2 above."
  — [Analytics Service Specific Terms §2](https://cloud.google.com/terms/maps-platform/maps-analytics-service-terms)
- [VERIFIED] The same Analytics terms replace the general restriction with "(c) No Unfair Exploitation". Under it, "unless expressly permitted by the Analytics Service Specific Terms, Customer will not … (iii) use Google Maps Content to improve machine learning and artificial intelligence models, including to train, test, validate or fine-tune the models". Clause (d)(v) also forbids attempting "to identify, or associate the Services with, a specific individual". — [Analytics Service Specific Terms](https://cloud.google.com/terms/maps-platform/maps-analytics-service-terms)
- [VERIFIED] The Analytics Services Summary (last modified 4 Dec 2025) lists Street View Insights, **Places Insights** and Road Management Insights as the covered services. — [Analytics Services Summary](https://cloud.google.com/terms/maps-platform/maps-analytics-services)
- [VERIFIED] **What Places Insights provides:** "aggregated counts and density information for millions of Points-of-Interest". Queries are SQL in BigQuery, filtered by place types, ratings, store hours and so on. The `PLACES_COUNT_PER_H3` function is described as "Purpose-built for spatial ML models & feature engineering". It returns exact counts (including 0) and up to 250 place_id values per cell, with a minimum search area of 40 m × 40 m. Monthly snapshots (for example 2026-01) allow growth and closure trends. — [Places Insights overview](https://developers.google.com/maps/documentation/placesinsights/overview)
- [VERIFIED] **Availability:** the setup page lists a full-data listing "Saudi Arabia SA places_insights___sa.places / places_historical / types / FUNCTION_NAME" and a sample listing "Jeddah, Saudi Arabia SA places_insights___sa___sample.places_sample". Users must "Sign up to request access to Places Insights" and have a Google Cloud account with the BigQuery API enabled. — [Set up Places Insights](https://developers.google.com/maps/documentation/placesinsights/cloud-setup)
- [VERIFIED] **Pricing:** "Contact sales for more information about pricing." Standard BigQuery quotas apply. — [Places Insights quota and pricing](https://developers.google.com/maps/documentation/placesinsights/usage-and-billing)

**Places Aggregate API**
- [VERIFIED] **What it provides:** "aggregated counts or the identified place IDs in the search area". It filters by type, operating status, price level and user ratings, and gives "Place IDs … only if the count is 100 or lower". The documentation includes an "Opening a new cafe" example. — [Places Aggregate API overview](https://developers.google.com/maps/documentation/places-aggregate/overview)
- [VERIFIED] **Coverage:** Saudi Arabia (SA) is marked available (⬤). — [Places Aggregate API coverage](https://developers.google.com/maps/documentation/places-aggregate/coverage)
- [VERIFIED] **Billing:** Places Aggregate is billed under its own "Pro" SKU, billing must be enabled, and the limit is 1,200 QPM. Pro SKUs have a free monthly cap of "All Pro SKUs: 5,000 requests". — [Places Aggregate usage and billing](https://developers.google.com/maps/documentation/places-aggregate/usage-and-billing); [GMP pricing categories](https://developers.google.com/maps/billing-and-pricing/pricing-categories)
- [VERIFIED] **SST §13 Places Aggregate API:**
  - §13.1: Customer may use POI Counts to create "Customer Values" (content combining POI Counts with third-party data, or a metric built with proprietary business logic that is "substantially transformed"), provided the value cannot substitute for POI Counts and the counts are not reverse-engineered.
  - §13.2: "Customer may temporarily cache the POI Count for 30 consecutive calendar days solely for the purpose of calculating the Customer Value, after which Customer must delete the cached POI Count."
  - §13.3 forbids consumer-protection violations and decisions about individuals relating to housing, employment, credit or insurance.
  — [Service Specific Terms §13](https://cloud.google.com/maps-platform/terms/maps-service-terms)
- [VERIFIED] Places Aggregate policies: the place ID is exempt from caching restrictions, and Google Maps attribution is required when content is displayed. — [Places Aggregate API policies](https://developers.google.com/maps/documentation/places-aggregate/policies)

### Inferences
- **Places Insights** is the only Google option that cleanly permits ML features, under §2.4 of the Analytics terms. It is realistic only if Google onboards a student project and the cost (sales-negotiated plus BigQuery) is zero or covered. A university Google Cloud research or education credit could be explored. This is not verified as available.
- **Places Aggregate API.** Training XGBoost on POI counts sits uneasily between SST §13.1 (Customer Values allowed) and GMP §3.2.3(c)(vii) (no ML training or validation). With no express ML permission like Places Insights §2.4, the conservative reading is that using raw POI counts as model features or labels is not allowed. A derived "location score" displayed to users is the intended use.
- Neither product supplies review texts or per-place ratings in exportable form for ML. Places Insights gives rating-filtered counts. A model built on Places Insights would therefore use **aggregate density features** (for example, the count of cafés with rating ≥ 4.5 per H3 cell), not per-café labels.

### Gaps
- Whether Places Insights grants free or academic access, and whether the Jeddah sample listing can be queried without a paid contract, is not stated. Pricing is not public.
- The actual USD price per 1,000 Places Aggregate requests was not captured. The pricing page renders tables dynamically.
- I found no official Google guidance on whether Places Aggregate "Customer Values" may be used as ML features.

## Q3. What do Apify's own terms say, and what is Apify's position on the legality of scraping?

### Takeaway
Apify places all legal responsibility on the user: "You are solely responsible for the legality … and use of all Customer Data". It prohibits activities that "contravene applicable laws, regulations, or the rights of any third party". Its General Terms say the Services are "intended for business use only".

Apify's public position is that scraping *publicly available* data is "generally legal", with caveats for personal data, intellectual property and terms of service. Its Google Maps actor notes that reviewer personal-data extraction must be explicitly enabled and that users should "factor in Google's Terms of Use". Using Apify does **not** shift or cure any Google ToS or PDPL problem.

### Cited Findings
- [VERIFIED] **Apify General Terms** (effective 9 Jul 2026):
  - "The Services are intended for business use only and are not designed, marketed, or suitable for consumers."
  - Customer Data clause in §5, immediately before §5.9: "Apify does not have control over Customer Data. You are solely responsible for the legality, accuracy, quality, appropriateness, and use of all Customer Data."
  - §9.1: "We are not responsible for your privacy obligations or data security practices."
  — [Apify General Terms](https://apify.com/terms-of-use)
- [VERIFIED] **Apify Acceptable Use Policy** (last updated 20 Feb 2026). Prohibited activities in §2.1 include "engaging in activities that contravene applicable laws, regulations, or the rights of any third party". §3.1 lets Apify block or delete non-compliant users or Actors without notice. — [Apify Acceptable Use Policy](https://docs.apify.com/legal/acceptable-use-policy)
- [VERIFIED] **Apify blog "Is web scraping legal?"** (10 Feb 2026, updated in 2026):
  - "Web scraping is generally legal if you scrape data that is publicly available on the internet. However, some kinds of data are protected by terms of service or national and even international regulations, so take great care when scraping data behind a login, personal data, intellectual property, or confidential data."
  - Websites "can" contractually limit scraping. Browsewrap terms are "generally" not accepted as valid.
  - The post suggests that scraping people from Google Maps reviews to detect fake reviews "and then discarding the personal data could easily pass the legitimate interest test" (GDPR framing).
  — [Apify blog](https://blog.apify.com/is-web-scraping-legal/)
- [VERIFIED] **Google Maps Scraper actor page** (compass/crawler-google-places):
  - "personal data extraction about reviewers is also possible but has to be explicitly enabled in input". The available fields include "Reviewer's name", "Reviewer's ID, URL & photo" and "isLocalGuide".
  - Its legality section says: "You should only scrape personal data if you have a legitimate reason to do so, and you should also factor in Google's Terms of Use."
  — [Apify Google Maps Scraper](https://apify.com/compass/crawler-google-places)

### Inferences
- Apify's terms are irrelevant to Google's rights. They only govern the team's relationship with Apify, and they make the team the responsible party under both the PDPL and the Google terms.
- If the team enabled the reviewer personal-data option, they actively chose to collect personal data. The PDPL analysis (Q4) then applies directly.
- The "business use only" clause means students using personal Apify accounts are technically outside Apify's intended user base. This is a minor contractual point.

### Gaps
- The text of the separate Apify "Actor Terms" and of the compass/google-maps-reviews-scraper README legal section was not extracted. The reviews-scraper page did not render the legal section in the fetched HTML.

## Q4. What does the Saudi Personal Data Protection Law (PDPL, SDAIA) imply for storing reviewer names and IDs, and what anonymization does research require?

### Takeaway
Reviewer names, profile IDs, profile URLs and photos are "personal data" under PDPL Article 1. The law applies to any processing in the Kingdom and to processing of residents' data from abroad (Art. 2).

Collection from a "publicly available source" is a permitted basis (Art. 10(2)). However, the research exemption from consent (Art. 27) is cleanest when the data "does not include anything that specifically identifies" the person, or when identifiers are destroyed during processing before any disclosure.

**Location data is "sensitive data"** under Art. 1, so a reviewer's linked history of visited places adds risk. The most defensible course is to **not collect, or immediately delete, reviewer identifiers** and keep only non-identifying aggregates.

Penalties: up to SAR 5 million (Art. 36). Up to 2 years' imprisonment and/or SAR 3 million for disclosing sensitive data with intent to harm or for personal benefit (Art. 35).

### Cited Findings
All PDPL text below is from the Arabic official text on the Bureau of Experts site. English renderings are my translations.
- [VERIFIED] **Issuance:** Royal Decree M/19 dated 9/2/1443H (16 Sep 2021), published 24 Sep 2021, status "ساري" (in force). Articles were amended by Royal Decree M/148 dated 5/9/1444H. — [PDPL, Bureau of Experts (Arabic)](https://laws.boe.gov.sa/BoeLaws/Laws/LawDetails/b7cfae89-828e-4994-b167-adaa00e37188/1)
- [VERIFIED] **Art. 1, personal data:** "كل بيان -مهما كان مصدره أو شكله- من شأنه أن يؤدي إلى معرفة الفرد على وجه التحديد، أو يجعل التعرف عليه ممكنًا بصفة مباشرة أو غير مباشرة، ومن ذلك: الاسم… وصور الفرد الثابتة أو المتحركة". In English: any data, whatever its source or form, that identifies an individual or makes identification possible directly or indirectly, including name and photos. — [PDPL Art. 1](https://laws.boe.gov.sa/BoeLaws/Laws/LawDetails/b7cfae89-828e-4994-b167-adaa00e37188/1)
- [VERIFIED] **Art. 1, sensitive data** includes "… البيانات الصحية، وبيانات تحديد الموقع …". In English: sensitive data includes health data and **location-determination data**. — [PDPL Art. 1](https://laws.boe.gov.sa/BoeLaws/Laws/LawDetails/b7cfae89-828e-4994-b167-adaa00e37188/1)
- [VERIFIED] **Art. 1, processing** covers collection, recording, storage, indexing, combining, use, disclosure, publication and so on. — [PDPL Art. 1](https://laws.boe.gov.sa/BoeLaws/Laws/LawDetails/b7cfae89-828e-4994-b167-adaa00e37188/1)
- [VERIFIED] **Art. 2, scope:** the law applies to any processing in the Kingdom "بما في ذلك معالجة البيانات الشخصية المتعلقة بالأفراد المقيمين في المملكة… من أي جهة خارج المملكة" (including processing of residents' data by any entity outside the Kingdom). The only exclusion is an individual's processing for personal or family use "ما دام أنه لم ينشرها أو يفصح عنها للغير" (as long as it is not published or disclosed to others). — [PDPL Art. 2](https://laws.boe.gov.sa/BoeLaws/Laws/LawDetails/b7cfae89-828e-4994-b167-adaa00e37188/1)
- [VERIFIED] **Art. 10 (as amended by M/148):** data may be collected from someone other than the data subject in listed cases, including:
  - (2) "إذا كانت البيانات الشخصية متاحة للعموم، أو جرى جمعها من مصدر متاح للعموم" (publicly available data or a publicly available source);
  - (6) if the data "لن تُسجل أو تُحفظ في صيغة تجعل من الممكن تحديد هوية صاحبها" (will not be recorded or stored in an identifiable form);
  - (7) legitimate interests of the controller, provided the data subject's rights are not prejudiced and **no sensitive data** is involved.
  — [PDPL Art. 10](https://laws.boe.gov.sa/BoeLaws/Laws/LawDetails/b7cfae89-828e-4994-b167-adaa00e37188/1)
- [VERIFIED] **Art. 27, research:** "يجوز جمع البيانات الشخصية أو مُعالجتها لأغراض علمية أو بحثية أو إحصائية دون موافقة صاحبها" (data may be processed for scientific, research or statistical purposes without consent) in one of three cases:
  - (1) the data does not specifically identify the person;
  - (2) identifiers will be **destroyed during processing and before disclosure** to any other party, and the data is **not sensitive**;
  - (3) another law or a prior agreement requires it.
  - The Implementing Regulations set the controls.
  — [PDPL Art. 27](https://laws.boe.gov.sa/BoeLaws/Laws/LawDetails/b7cfae89-828e-4994-b167-adaa00e37188/1)
- [VERIFIED] **Penalties:**
  - Art. 35(a): disclosing or publishing sensitive data contrary to the law, with intent to harm or for personal benefit, carries up to 2 years' imprisonment and/or a fine up to SAR 3,000,000.
  - Art. 36: other violations carry a warning or a fine up to SAR 5,000,000, which can be doubled for repeat violations.
  — [PDPL Arts. 35–36](https://laws.boe.gov.sa/BoeLaws/Laws/LawDetails/b7cfae89-828e-4994-b167-adaa00e37188/1)
- [VERIFIED] **Timeline:** the PDPL became effective on 14 Sep 2023, and organisations had until 14 Sep 2024 to fully comply. SDAIA has issued supplementary guidance, including a Data Minimisation Guideline requiring collection "limited to the personal data that is strictly necessary for a specific purpose, avoiding the collection of data for undefined future use". — [Clyde & Co, 10 Sep 2024](https://www.clydeco.com/en/insights/2024/09/saudi-arabia-s-personal-data-protection-law-become)
- [UNVERIFIED, secondary] Anonymized data (with direct and indirect identifiers removed so that identification is permanently impossible) falls outside the PDPL. Pseudonymized or coded data, where identifiers are replaced by codes, remains personal data. — Search-result summaries of [HSF, Nov 2023](https://www.hsfkramer.com/insights/2023-11/saudi-arabias-personal-data-protection-law-%E2%80%93-what-you-need-to-know) and [SecurePrivacy](https://secureprivacy.ai/laws/saudi-arabia-dpl). The SDAIA English text could not be fetched; sdaia.gov.sa returned "Request Rejected".

### Inferences
- **The PDPL applies.** A Jeddah-based team processing reviews written largely by KSA residents is in scope (Art. 2). The personal-use exclusion does not apply because a senior project report is disclosed to others.
- **Basis for collection.** "Publicly available" (Art. 10(2)) arguably covers collecting public Google reviews. That only addresses the *source* rule. Purpose limitation, minimisation (SDAIA guideline) and data-subject rights still apply.
- **Art. 27(2) is the cleanest research basis.** It requires destroying identifiers during processing and before disclosure, and it does not cover sensitive data.
- **Location-data risk.** A reviewer ID linking the person's reviews across many cafés effectively reconstructs where that person has been, which arguably qualifies as location data (sensitive). This is my interpretation, not an SDAIA ruling. It makes Art. 27(2) and Art. 10(7) unavailable for that linked form.
- **Hashing is not enough.** Hashing or coding reviewer IDs is likely pseudonymization, so the data stays personal data (per the unverified secondary sources).

**Recommended handling**
- (a) Delete reviewer name, ID, profile URL, photo, Local Guide status and reviewer review-count fields now.
- (b) Never join reviews across places by reviewer.
- (c) Reduce review text to aggregate, non-identifying features per café, such as sentiment scores and topic frequencies, then delete the raw text.
- (d) Do not publish verbatim reviews. Quoted text can be searched back to the reviewer, and it is also the reviewer's copyright-protected expression.
- (e) Record the deletion in the report.

### Gaps
- I could not read the official English PDPL or the Implementing Regulation's research and anonymization controls (Art. 27 says the "Regulations" define them). SDAIA's site blocked automated access.
- I did not find whether SDAIA has issued a specific anonymization or de-identification guideline.
- University research-ethics or IRB requirements for using online user-generated content in Saudi universities were not researched.

## Q5. What licences and terms govern each planned open or government source (Overture, OSM, Foursquare OS Places, WorldPop, VIIRS, ESA WorldCover, Copernicus DEM, GASTAT and data.gov.sa, REGA and Ejar, MOJ, Aqar.fm)?

### Takeaway
All the satellite and gridded sources (WorldPop, VIIRS, ESA WorldCover, Copernicus DEM) and the open POI sources (Overture, Foursquare OS Places, OSM) **permit academic ML use with attribution**.

**ODbL share-alike** applies only if the team *publicly* releases a derivative database built substantially from OSM, or from the ODbL-licensed Overture themes. Trained models need attribution in their documentation, and predictions are not covered.

Saudi government open data (the national portal, MOJ) is reusable under the national Open Data License, which requires attribution, carrying the licence with redistributed data, and no distortion.

**Aqar.fm prohibits collecting platform data by any means** without permission, and its robots.txt disallows search, listing, map, district and rental paths. Scraping Aqar should be treated as **prohibited** without written permission.

### Cited Findings

**Overture Maps**
- [VERIFIED] The attribution page was last updated 15 May 2026.
- **Places theme:** data from Meta, Microsoft, PinMeTo, Krick, RenderSEO, DAC and BrightQuery "Available under CDLA Permissive 2.0". Data from Foursquare is "Copyright 2024 Foursquare Labs, Inc. … Available under Apache 2.0 … transformed to the Overture schema … NOTICE.txt". Data from AllThePlaces is CC0 1.0.
- **Base, Buildings, Divisions and Transportation themes:** "ODbL © OpenStreetMap contributors". Other sources in these themes are under CC BY 4.0 and similar.
— [Overture attribution](https://docs.overturemaps.org/attribution/)

**OpenStreetMap**
- [VERIFIED] **Attribution Guideline** (adopted 25 Jun 2021, last edited 10 Sep 2026):
  - "attribution is only necessary when a Produced Work is used Publicly"; "© OpenStreetMap contributors" is acceptable.
  - For databases, the ODbL text or a link must be included.
  - ML models: "Training datasets that are substantial extractions from OpenStreetMap data are considered Derivative Databases and need to be made available on ODbL terms if publicly used. Models that have been trained with such training sets must be attributed in documentation … such as a README … Predictions made using such a model are not implicated by ODbL."
  — [OSMF Attribution Guidelines](https://osmfoundation.org/wiki/Licence/Attribution_Guidelines)
- [VERIFIED] **OSMF Licence FAQ §1.7.1:**
  - "If you distribute our data onwards … you must do so under the ODbL … The same applies for any Derivative Database".
  - A Produced Work may be licensed on any terms, but recipients may request the underlying data and Derivative Database.
  - "If you do not make Public Use of the data, then you do not have to share anything with anybody."
  — [OSMF Licence and Legal FAQ](https://osmfoundation.org/wiki/Licence/Licence_and_Legal_FAQ)

**Foursquare OS Places**
- [VERIFIED] Licence: Apache 2.0 ("Copyright 2024 Foursquare Labs, Inc."). The data is now delivered through the **Foursquare Places Portal** (Iceberg catalog). Users "Create an account", "Generate an access token", and there is also a Hugging Face copy. — [Foursquare OS Places access docs](https://docs.foursquare.com/data-products/docs/access-fsq-os-places)
- [VERIFIED] The Hugging Face dataset `foursquare/fsq-os-places` (License: apache-2.0) is **gated**. Users must agree to share contact information. By ticking "I agree" they "(b) agree to allow repository authors to use your employer or entity name and logo in descriptions of its partners on its website, in media, and in marketing materials." — [Hugging Face fsq-os-places](https://huggingface.co/datasets/foursquare/fsq-os-places)

**WorldPop**
- [VERIFIED] "WorldPop datasets are available under the Creative Commons Attribution 4.0 International License". "WorldPop datasets derived from OpenStreetMap, Microsoft Building Footprints or Microsoft Roads Detection are available under the Open Database License (ODbL)."
- A recommended citation is given (WorldPop / Univ. of Southampton et al. and CIESIN).
- The page also says the data "should not be used, for purposes that discriminate against, exploit, surveil, or otherwise harm individuals".
— [WorldPop Hub dataset page](https://hub.worldpop.org/geodata/summary?id=24767)

**VIIRS night lights (EOG)**
- [VERIFIED] EOG makes "DMSP nighttime lights, VIIRS nighttime lights (VNL) …" available under CC BY 4.0.
- Derived products "should carry the notice" in Exhibit 1: "This product was made utilizing (name the appropriate EOG data product) data produced by the Earth Observation Group, Payne Institute for Public Policy, Colorado School of Mines." For small formats: "Source: EOG, Colorado School of Mines."
- Publications "should cite" the Exhibit 2 papers, for example Elvidge et al. 2017, *IJRS* 38:5860–5879, and Elvidge et al. 2021, *Remote Sensing* 13(5):922.
— [EOG Products CC License (PDF)](https://eogdata.mines.edu/files/EOG_products_CC_License.pdf)
- [VERIFIED] Users must "register a free account with verified e-mail address". Programmatic access for non-commercial users is "for a nominal fee". — [EOG registration](https://eogdata.mines.edu/products/register/)

**ESA WorldCover**
- [VERIFIED] "provided free of charge, without restriction of use … Creative Commons Attribution 4.0 International License. Publications, models and data products that make use of these datasets must include proper acknowledgement".
- Map attribution text: "© ESA WorldCover project [year] / Contains modified Copernicus Sentinel data ([year]) processed by ESA WorldCover consortium".
- Data citation: Zanaga et al. 2021 (v100, doi:10.5281/zenodo.5571936) and Zanaga et al. 2022 (v200).
— [ESA WorldCover data access](https://esa-worldcover.org/en/data-access)

**Copernicus DEM GLO-30**
- [UNVERIFIED, from a search summary of the official licence PDF] Free worldwide licence ("Licence for the use of the Copernicus WorldDEM-30").
- For modified data, the required notice is: "produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved". A liability disclaimer is also required when redistributing.
- It is a surface model (DSM), not bare earth.
— [License COPDEM 30 (PDF)](https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/Data/DEM/resources/license/License-COPDEM-30.pdf); [Earth Engine catalog](https://developers.google.com/earth-engine/datasets/catalog/COPERNICUS_DEM_GLO30)

**Saudi open data (national portal, MEP, GASTAT)**
- [VERIFIED] The Ministry of Economy and Planning open-data terms (2026) say all portal visitors "are entitled to use and reuse the datasets … If you publicly convey this dataset, any derivative dataset, or the dataset as part of a collective dataset, then you must: Do this only under the terms of the Open Data License. Include a copy of the Open Data License … Keep intact any copyright or Data Set Right notices". Data "must not be used for political purposes, or to support illegal or criminal activity, or … racist or discriminatory expressions …". — [MEP Terms of Use and Open Data Users' responsibility](https://mep.gov.sa/en/knowledge-base/open-data/policy)
- [UNVERIFIED] Wikipedia says that "datasets provided on the Saudi Open Data Platform are covered under the Open Data Commons Attribution License". It cites `open.data.gov.sa/en/pages/policies/license` and `Open_Data_License_En.pdf`. Both were blocked ("Request Rejected") when fetched on 2026-10-08. — [Wikipedia: Open.data.gov.sa](https://en.wikipedia.org/wiki/Open.data.gov.sa)

**Ministry of Justice (MOJ)**
- [VERIFIED] The MOJ open-data page states it makes "real estate data and indicators available for individuals, investors, consultants…". It notes platforms such as Suhail reuse MOJ open data, and an MOJ API is available on the Saudi Open Data Portal. — [MOJ Open Data](https://moj.gov.sa/English/opendata/Pages/AdvantageOpenData.aspx)
- [VERIFIED, third-party] Raghdan says MOJ sales transactions on open.data.gov.sa cover "officially registered sales transactions from 2020 through Q2 2026 … over one million transactions". It also says REGA rental indicators are "aggregated quarterly indicators at the district level covering Q1 2025 through Q1 2026". — [Raghdan help page, updated 2026-04-04](https://raghdan.sa/en/help/market-indicators/indicators-data-sources/)

**REGA rental index and Ejar**
- [VERIFIED] The Rental Index is published from Ejar data integrated with Sakani. One release reported "over 294,000 residential and commercial rental transactions … over 160 cities and governorates". — [REGA news](https://rega.gov.sa/en/media-center/news-announcements/rental-index-over-294-000-transactions-recorded-in-september/)
- I found **no licence or reuse terms** for the Rental Index itself (see Gaps).

**Aqar.fm**
- [VERIFIED] Aqar platform Terms and Conditions (Arabic), Art. 2, user obligations. These apply to any user "سواء بتسجيل أو بدون تسجيل" (with or without registration). Users must:
  - "عدم … نسخ أي محتوى من المنصة وإعادة نشره في مواقع أخرى بدون موافقة مالك المحتوى" (not copy any content and republish it elsewhere without the owner's consent);
  - "عدم استخدام أي وسيلة (بما في ذلك … VPN أو البروكسي) … للوصول لمحتوى المنصة بشكل غير مسموح أو لتجميع وتحصيل معلومات وبيانات تخص المنصة أو مستخدميها والاستفادة منها بأي شكل من الأشكال أو إعادة نشرها بدون إذن" (not use any means, including VPN or proxy, to access platform content in an unpermitted way, or to collect and harvest data about the platform or its users and benefit from it in any way, or republish it, without permission).
  - The terms are governed by Saudi law (Art. 1).
  — [Aqar platform terms](https://help.aqar.fm/ar/articles/8804175-شروط-وأحكام-المنصة)
- [VERIFIED] sa.aqar.fm/robots.txt (fetched 2026-10-08) has `User-agent: *` with Disallow for `/search/`, `/view/`, `/map/`, `/district/`, `/city/`, `/عقارات-للإيجار/`, `/محلات/`, `/شقق-للإيج/`, `/graphql` and other paths. — [sa.aqar.fm/robots.txt](https://sa.aqar.fm/robots.txt)

### Inferences

**Open sources**
- Overture Places is mostly CDLA-Permissive-2.0 and Apache-2.0 plus CC0, so it has **no share-alike**. Keep `sources[]` and the attribution file. Overture *Base, Buildings, Divisions and Transportation* (and therefore roads, land use and boundaries) carry ODbL obligations like OSM.
- If the team publishes its feature table (for example on GitHub or Kaggle) and it contains substantial OSM or Overture-ODbL extractions, that table must be released under ODbL. An internal-only feature table triggers nothing.
- Foursquare OS Places itself is permissive, but the Hugging Face gate's marketing-consent clause (b) is unusual. The Places Portal route may avoid it. The Overture Places theme already includes Foursquare data and needs no sign-up.

**Saudi government sources**
- GASTAT, MOJ and REGA data obtained from open.data.gov.sa can be used with attribution. If redistributed, ship the licence copy and do not alter the data.
- REGA or Ejar indicators viewed only in Sakani or Ejar dashboards, and not downloadable from the portal, should be cited as aggregate figures and **not** bulk-scraped.

**Aqar.fm**
- Already-scraped Aqar listings are a **prohibited** source under Aqar's own terms. The listings may also contain advertiser personal data (names, phone numbers), which falls under the PDPL.
- Better substitutes:
  - MOJ sales transactions and REGA district rental indicators from the open portal;
  - aggregated, manually recorded rent ranges per district, with citation;
  - a written permission or data request to Aqar.

### Gaps
- I could not read the full text of the national Saudi Open Data License (version, date, exact attribution wording). The portal blocked automated access, so ODC-By is unconfirmed.
- No licence or terms of use were found for the **REGA Rental Index**, Ejar or Sakani reports, or the **GASTAT** portal page, which did not render.
- The date of the Aqar terms is not shown on the page.
- The Copernicus DEM licence was not opened directly.
- Overture and Foursquare coverage and quality for Jeddah cafés were not assessed here; that question is out of scope.

## Q6. What is the most compliant data strategy, and what exactly should the report's limitations and ethics section state?

### Takeaway
Rebuild the modelling dataset on **open-licensed sources**:
- the café universe and competitor density from Overture Places and/or Foursquare OS Places, with OSM POIs;
- context from OSM roads, WorldPop, VIIRS, ESA WorldCover and Copernicus DEM;
- price proxies from MOJ sales transactions, REGA district rental indicators and GASTAT on the national open-data portal.

Then:
- Stop new Google and Aqar scraping.
- Delete reviewer personal data immediately.
- Exclude Google-derived content from training, testing and validation.
- Use Google only through a terms-compliant route: Places Insights (ML allowed under Analytics terms §2.4) if access can be obtained, or no Google data at all.

The report should openly disclose the earlier collection, the remediation and the residual limitations. *(Research notes, not legal advice.)*

### Cited Findings
- [VERIFIED] GMP Terms §3.2.3(c)(vii) bars using Google Maps Content to "train, test, validate or fine-tune" ML models. §3.2.3(a)(iii) bars "copy and save business names, addresses, or user reviews". — [GMP Terms](https://cloud.google.com/maps-platform/terms)
- [VERIFIED] Places Insights content (except addresses) "may [be used] as an input into a statistical or machine learning model" (Analytics terms §2.4). Saudi Arabia and Jeddah listings exist. — [Analytics Service Specific Terms](https://cloud.google.com/terms/maps-platform/maps-analytics-service-terms); [Places Insights setup](https://developers.google.com/maps/documentation/placesinsights/cloud-setup)
- [VERIFIED] Under PDPL Art. 27(2), research processing without consent is permitted if identifiers are destroyed during processing and before disclosure, and the data is not sensitive. Location data is sensitive (Art. 1). — [PDPL (BOE)](https://laws.boe.gov.sa/BoeLaws/Laws/LawDetails/b7cfae89-828e-4994-b167-adaa00e37188/1)
- [VERIFIED] OSM: a trained model needs attribution in its documentation, predictions are not covered by ODbL, and internal use triggers no share-alike. — [OSMF Attribution Guidelines](https://osmfoundation.org/wiki/Licence/Attribution_Guidelines); [OSMF FAQ](https://osmfoundation.org/wiki/Licence/Licence_and_Legal_FAQ)
- [VERIFIED] Aqar terms forbid collecting and harvesting platform data by any means without permission. — [Aqar platform terms](https://help.aqar.fm/ar/articles/8804175-شروط-وأحكام-المنصة)

### Inferences

**Per-source risk assessment** (my synthesis of the cited terms; not legal advice):

| Source (as used or planned) | Rating | Key conditions / reason |
|---|---|---|
| Google Maps via Apify scraping (café list, ratings, review counts) | **Prohibited** | Maps Additional Terms §2 ("copy", "mass download or create bulk feeds"); Google ToS anti-scraping. Do not use for training or validation; do not publish. |
| Google Maps reviews with reviewer metadata (Apify) | **Prohibited** as collected | Google terms, plus PDPL personal data (Arts. 1, 2, 10, 27), plus reviewers' copyright. Delete identifiers now; at most keep de-identified per-café aggregates, and disclose that even this conflicts with Google's terms. |
| Google Places API Nearby Search results | **Prohibited for this use** | GMP §3.2.3(a)(iii), (b), (c)(iv) point-in-polygon, (c)(vii) ML, (e) and SST §14.2 non-Google map, SST §14.3 30-day lat/lng. Only place_id may be retained. |
| Google Places Aggregate API | **Allowed with conditions, but not for ML training** (conservative reading) | SST §13: "Customer Values", 30-day cache. No express ML permission, so GMP §3.2.3(c)(vii) applies. Paid Pro SKU (5,000 free requests/month). |
| Google Places Insights (BigQuery) | **Allowed with conditions** | ML input expressly allowed (Analytics §2.4); no addresses; no disaggregation (§2.2). Requires onboarding and contact-sales pricing. |
| Aqar.fm scraped rental listings | **Prohibited** | Aqar terms Art. 2 anti-harvesting clause; robots.txt disallows; possible advertiser personal data under the PDPL. |
| Overture Maps — Places | **Allowed (attribution)** | CDLA-Permissive-2.0 / Apache-2.0 (Foursquare, keep NOTICE) / CC0. |
| Overture — Base, Buildings, Divisions, Transportation | **Allowed with conditions** | ODbL: attribution; share-alike only if a derivative database is publicly released. |
| OpenStreetMap | **Allowed with conditions** | "© OpenStreetMap contributors"; ODbL share-alike for publicly released derivative databases; attribute the model in its README. |
| Foursquare OS Places | **Allowed with conditions** | Apache 2.0 (keep licence and NOTICE). Gated access requires an account or token; the Hugging Face gate includes a marketing-consent clause. |
| WorldPop | **Allowed (attribution)** | CC BY 4.0 (ODbL for OSM- or Microsoft-derived products); responsible-use statement. |
| VIIRS VNL (EOG) | **Allowed (attribution)** | CC BY 4.0; Exhibit 1 product notice; cite Elvidge et al.; free registration required. |
| ESA WorldCover | **Allowed (attribution)** | CC BY 4.0; prescribed map attribution plus Zanaga et al. citation. |
| Copernicus DEM GLO-30 | **Allowed (attribution)** | Free licence; "produced using Copernicus WorldDEM-30 …" notice (UNVERIFIED wording). |
| GASTAT / open.data.gov.sa / MEP | **Allowed with conditions** | National Open Data License: attribute, include licence copy if redistributing, do not distort, no prohibited purposes. |
| MOJ real-estate transactions (open portal) | **Allowed with conditions** | Same national licence; use as published; cite MOJ and the portal. |
| REGA Rental Index / Ejar / Sakani | **Unclear: use only published aggregates** | No licence found. Cite figures; do not scrape dashboards; request data formally if needed. |

**Recommended steps**

1. **Freeze and remediate.**
   - Stop all Google and Aqar scraping.
   - Delete reviewer names, IDs, URLs and photos.
   - Delete Places API lat/lng older than 30 days and all non-place_id API fields.
   - Keep a short internal log of what was deleted and when.

2. **Re-source the café universe.**
   - Use the Overture Places "cafe" and "coffee_shop" categories and Foursquare OS Places (open, closed and refreshed dates).
   - Deduplicate with OSM `amenity=cafe`.
   - Fields such as Foursquare's `date_closed` and `date_refreshed`, Overture's `confidence` and operating status, and multi-source presence give possible **open-data labels**, for example survival or closure, or density of active cafés. Whether these fields are good enough for Jeddah is outside this note's scope.

3. **Choose the target variable.** The most defensible framing is **suitability through demand and supply proxies**: a café-presence or density model on an H3 grid with open features. A Google-rating target cannot be used in training or validation without breaching §3.2.3(c)(vii).

4. **If Google data is essential**, request Places Insights access and use `PLACES_COUNT_PER_H3` aggregates (for example cafés with rating ≥ 4) as features under Analytics §2.4. Document this as the only Google-compliant ML route.

5. **Rents and prices.**
   - Replace Aqar with MOJ sales transactions and REGA quarterly district rental indicators from open.data.gov.sa, with attribution.
   - If listing-level rents are needed, request written permission from Aqar.

6. **Publication.**
   - Publish code, the model card and aggregate results.
   - Do not publish raw Google or Aqar data.
   - If the processed feature table is released, license it ODbL (because of OSM and Overture ODbL themes) and include an attributions file.

**Wording points for the limitations and ethics section** (the team should adapt these):
- "This report is an academic study and does not constitute legal advice. Data-use decisions were checked against the providers' terms as published on [dates]."
- **Disclosure:** "During exploratory work, the team collected Google Maps place data and public reviews using third-party scraping tools (Apify) and the Google Places API, and rental listings from Aqar.fm. On review, these collection methods conflict with the Google Maps Platform Terms of Service (§3.2.3, version of 26 Aug 2026), the Google Maps Additional Terms (§2), and Aqar.fm's Terms (Art. 2). This data was therefore excluded from model training, testing and validation, and [deleted / retained only in de-identified aggregate form for descriptive comparison]."
- **Personal data:** "No reviewer names, identifiers, profile links or photos are stored or reported. Consistent with Articles 10 and 27 of the Saudi Personal Data Protection Law (Royal Decree M/19, 1443H, as amended), any identifying information was destroyed during processing and before any disclosure. No verbatim review text is reproduced."
- **Open-data attribution block**, listing each source:
  - "© OpenStreetMap contributors, ODbL"
  - Overture Maps Foundation, with per-theme licences and the Foursquare Apache-2.0 NOTICE
  - Foursquare OS Places (Apache-2.0)
  - WorldPop (CC BY 4.0) with its citation
  - "This product was made utilizing VIIRS Nighttime Lights data produced by the Earth Observation Group, Payne Institute for Public Policy, Colorado School of Mines" with the Elvidge et al. citation
  - "© ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium" with the Zanaga et al. citation
  - "produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved"
  - Saudi Open Data Portal, MOJ and REGA, with dataset names and access dates
- **Limitations:**
  - Open POI datasets may under-cover small or new Jeddah cafés and lack ratings or popularity signals.
  - Labels are proxies (presence, survival or density), not commercial success.
  - Rental data are district-level quarterly aggregates.
  - Results should not be used for decisions about individuals.
  - Model predictions are not a substitute for a commercial feasibility study.
- **Reproducibility:** list dataset release versions (for example the Overture release ID) and access dates.

### Gaps
- Whether the university or advisor will accept retaining de-identified aggregates derived from the scraped Google reviews for descriptive context only. This is an institutional policy question, not answered by any source.
- Whether Google would grant a student Places Insights onboarding at no cost.
- Whether open POI coverage for Jeddah cafés is good enough to replace Google. This belongs to another researcher's scope.
