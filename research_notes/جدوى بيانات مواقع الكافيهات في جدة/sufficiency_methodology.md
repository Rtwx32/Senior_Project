# Data sufficiency for a grid-based café site-suitability model in Jeddah (replicating Zhao et al. 2023 and 2025)

Researcher notes, compiled 2026-10-08. Claims are marked **VERIFIED** (checked against the primary source in this session, link given), **PARTIALLY VERIFIED** (secondary source or abstract only), or **UNVERIFIED**. All calculations are mine. Formulas and outputs are shown in full under the relevant question. The Python scripts used numpy 2.4, scipy 1.17 and scikit-learn 1.8.

Access note: MDPI returns HTTP 403 to curl and WebFetch. Both Zhao papers were read in full through the in-app browser at mdpi.com, with tables extracted from the page DOM. ScienceDirect (Gao et al. 2025, Lu et al. 2024) and Wiley (Valavi 2019) presented CAPTCHA or Cloudflare checks. I did not bypass them, so those papers are covered from abstracts, IDEAS/RePEc and the reference lists of other papers. OpenAlex and PubMed E-utilities worked without keys.

---

## Q1. Zhao, Zong & Wu (2023), Beijing: design details and the later-data validation protocol (plus the Zhao et al. 2025 Shanghai design)

### Takeaway
Zhao 2023's main model is a random-forest **regression** on coffee-shop kernel density. It uses **500 m grid centroids** over the 1,366 km² main urban area of Beijing: 5,508 cells, of which 922 contain a café, built from about 2,382 cafés. A binary RF on all cells (positives versus all other cells, about 1:5) is reported only as a feasibility check. The "72.97% success rate" is 27 of 37 planned commercial clusters, and it is **statistically indistinguishable from the 71.7% base rate** of clusters where café density simply rose. The later-data validation is therefore weak evidence. Zhao 2025 used a balanced 1:1 presence/negative design at 100 m with a random 70/30 split and no spatial or temporal hold-out.

### Cited findings: Zhao et al. 2023 (all VERIFIED from the full text, https://doi.org/10.3390/ijgi12080329, read at https://www.mdpi.com/2220-9964/12/8/329)
- **Study area:** the main urban area of Beijing (Dongcheng, Xicheng, Haidian, Chaoyang, Fengtai and Shijingshan), "approximately 1366 km²", 8.3% of the city's area, with 10.985 M residents in 2020. — [Zhao 2023](https://doi.org/10.3390/ijgi12080329)
- **Data:**
  - Amap POIs, accessed 1 Dec 2020 and 1 Dec 2022, in 20 POI classes: 669,580 POIs in 2020 and 626,944 in 2022. The "cafe" subcategory was removed from catering because it is the dependent variable.
  - LandScan population at 1 km. The 2021 layer was used in place of 2022.
  - Lianjia listing prices, crawled and interpolated by Kriging.
  - VIIRS night lights, using September monthly composites to avoid COVID effects.
  - OSM roads (motorway, trunk, primary, secondary, tertiary).
  - Beijing's Commercial Consumption Special Plan (2022–2035). — [Zhao 2023](https://doi.org/10.3390/ijgi12080329)
- **Number of coffee shops:** the text never states an explicit total. Table 7, the distance of cafés to main roads, sums to 893+737+302+147+303 = **2,382 cafés (2020)**. This is consistent with "1835 coffee shops … accounting for 77.04% of all coffee shops in the main city" (1,835/0.7704 ≈ 2,382). — [Zhao 2023](https://doi.org/10.3390/ijgi12080329)
- **Features:**
  - 23 candidate factors in 7 groups: kernel densities of 20 POI types, plus night light, average house price and population density.
  - After RF importance pruning (dropping the 8 factors with importance below 0.5%), **15 factors** remain.
  - The top factors were sports and leisure services, commercial residences, catering, and financial/insurance services. — [Zhao 2023](https://doi.org/10.3390/ijgi12080329)
- **Grid and sampling:**
  - Sampling points are the geometric centres of a **500 m grid**, with all features min-max normalised.
  - For the binary exploration, "4586 grids with no coffee shop" were coded 0 and "922 grids with at least one coffee shop" were coded 1. **All cells were used, with no negative subsampling** (prevalence 16.7%).
  - The split was 70/30 (training 3,854, test 1,653), repeated over 50 rounds.
  - Test recall was 0.895, precision 0.887 and F1 0.888. The text reports "average test accuracy rate was 88.7%". — [Zhao 2023](https://doi.org/10.3390/ijgi12080329)
- **Main models:**
  - RF, gradient-descent linear regression (GD) and OLS, each **regressing coffee-shop KDE** on the factors.
  - The abstract's "accuracy 0.915/0.929" values are **R²**: RF 0.915 without the road buffer and 0.929 within the 150 m main-road buffer. GD scored 0.873/0.893 and OLS 0.859/0.872.
  - The 2022 data gave RF R² of 0.907 before pruning, 0.920 after pruning and 0.921 with the buffer. — [Zhao 2023](https://doi.org/10.3390/ijgi12080329)
- **Road constraint:** 37.5% of cafés lie within 50 m of a main road, 68.4% within 100 m, 81.1% within 150 m and 87.3% within 200 m. Only sampling points inside the 150 m buffer were kept for the buffered model. — [Zhao 2023](https://doi.org/10.3390/ijgi12080329)
- **Later-data validation protocol (exact):**
  1. The units are 53 commercial consumption clusters from the Beijing plan.
  2. The recommendation signal is e = predicted KDE₂₀₂₀ − actual KDE₂₀₂₀. A cluster is "recommended" if e > 0.
  3. The actual trend is f = actual KDE₂₀₂₂ − actual KDE₂₀₂₀.
  4. A prediction counts as a success if e × f ≥ 0.
  5. Without the road buffer, 39 of 53 succeeded (73.58%). With the buffer, 16 clusters fell outside it, leaving 37, of which 27 succeeded (**72.97%**).
  6. The authors also report that café density rose in 38 of 53 clusters (71.7%). — [Zhao 2023](https://doi.org/10.3390/ijgi12080329)
- The authors acknowledge that all cafés were treated as homogeneous, and that service quality, cost and profit were not modelled. — [Zhao 2023](https://doi.org/10.3390/ijgi12080329)

### Cited findings: Zhao, Chen, Duan & Xu (2025), Shanghai (all VERIFIED from the full text, https://doi.org/10.3390/ijgi14060217, read at https://www.mdpi.com/2220-9964/14/6/217)
- **Study area and stores:** Shanghai, 6,341 km², which had 9,553 coffee shops in 2023. Store locations were scraped through the Amap API and verified against the brands' websites, giving **1,035 Luckin and 1,167 Starbucks** stores. There were 1,508,610 cleaned POIs, and the grid was 100 m × 100 m. — [Zhao 2025](https://doi.org/10.3390/ijgi14060217)
- **26 features (Table 3):**
  - X1 elevation and X2 built-up/land use (binary)
  - X3 road density and X4 distance to a major road
  - X5 distance to a subway entrance and X6 distance to a bus stop
  - X7 night light, X8 population and X9 land rent (Anjuke listing prices)
  - X10–X12 distances to the nearest mall, office building and university
  - X13–X23 kernel densities of 11 POI classes, with a 1,000 m radius
  - X24 distance to the nearest competitor, X25 competitor density, and X26 number of same-brand shops within walking distance. — [Zhao 2025](https://doi.org/10.3390/ijgi14060217)
- **Negatives:** "grids containing the research objects along with an equal number of negative sample points" (1:1). The paper does **not** say how the negatives were drawn: random, buffered, or from the built-up area only. **UNVERIFIED / not reported.** — [Zhao 2025](https://doi.org/10.3390/ijgi14060217)
- **Pipeline:**
  - 70:30 split.
  - Features ranked by SHAP, then forward selection with 20% of the training set held out for validation. Luckin peaks at 0.910 with **14 features** and Starbucks at 0.924 with **18 features**.
  - Hyperparameters set by grid search with 5-fold CV: n_estimators 420/300, max_depth 15/16, max_features sqrt.
  - GBDT, ExtraTrees, AdaBoost and Stacking were also compared. RF was chosen for stability. — [Zhao 2025](https://doi.org/10.3390/ijgi14060217)
- **Table 6:**

  | Brand | Training accuracy | Validation accuracy | Precision | Recall | F1 | "ROC" |
  |---|---|---|---|---|---|---|
  | Luckin | 0.986 | 0.900 | 0.893 | 0.918 | 0.906 | 0.900 |
  | Starbucks | 0.982 | 0.922 | 0.909 | 0.951 | 0.929 | 0.920 |

  The text says "predictions were made on the training set", while the table labels the rows "validation set". — [Zhao 2025](https://doi.org/10.3390/ijgi14060217)
- **Forecast step:**
  - The top 100 cells, excluding cells with existing stores, were taken as candidates. The number 100 was chosen because Starbucks Shanghai grew from 1,000 to 1,113 stores between Sep 2022 and Nov 2023.
  - Relative suitability = predicted probability − normalised KDE of existing stores.
  - Validation is qualitative, against planning documents. There is **no out-of-time test against actual openings.** — [Zhao 2025](https://doi.org/10.3390/ijgi14060217)
- **Stated limitations:** "weak spatial heterogeneity between adjacent grids" at 100 m, with larger grids suggested for future work, and franchise/partner openings that do not follow brand logic. Data are "available upon request". — [Zhao 2025](https://doi.org/10.3390/ijgi14060217)

### Inferences
- **The 72.97% figure is not evidence of skill.**
  - A trivial rule that recommends every cluster would score about 71.7% (38/53), because "success" includes all clusters where café density rose.
  - Exact binomial test of 27/37 against p₀ = 38/53: one-sided p = 0.515. Wilson 95% CI for 27/37 = 0.570–0.846. For 39/53, p = 0.448 (CI 0.604–0.836).
  - n = 37–53 clusters cannot separate a useful model from the base rate. The Jeddah study should not reuse this metric without a baseline comparison.
- **Zhao 2023's binary and regression tests used random 70/30 splits of neighbouring 500 m cells.** The target (café KDE) and the predictors (POI KDEs) are smoothed surfaces, so spatial autocorrelation almost certainly inflates R² and accuracy (see Q4).
- **Zhao 2025's "ROC" values equal accuracy to three decimals (0.900/0.900; 0.920/0.922).** This suggests AUC was computed from thresholded 0/1 predictions, not probabilities. That is an inference, not confirmed.
- **Zhao 2025 has a leakage risk.** X24–X26 (competitor distance, competitor density, same-brand shops within walking distance) are partly functions of the target stores' own locations. For an "all-cafés" Jeddah model, any café-density feature must exclude the focal cell's own cafés, or it will leak the label.
- **Replication implication:** the two papers give two different templates.
  - Zhao 2023: 500 m, all cells, prevalence about 17%, KDE regression. Jeddah's built-up area (about 1,261 km², Q5) gives about 5,000 cells at 500 m, almost identical in size to Beijing's 5,508.
  - Zhao 2025: 100 m, 1:1 balanced, presence/absence RF.

### Gaps
- Zhao 2023 does not report the 2022 café count or the KDE bandwidth/search radius (only the ArcGIS default cell size, min(extent)/250).
- Zhao 2025 does not report the negative-sampling rule or the number of positive cells, as distinct from stores; several stores can share a 100 m cell.

---

## Q2. Sample sizes in other ML store/café site-selection studies: what is the smallest used successfully?

### Takeaway
Presence/absence grid models of cafés in the peer-reviewed literature found here use **about 900–1,200 positive cells or stores per model**. The smallest store counts that "worked" are **66 (McDonald's, Karamshuk 2013) and 75 (Costa, Xu et al. 2016)**. Both are *ranking/popularity* tasks among existing or candidate locations. In Xu et al., the model was trained on about 1,700 coffee shops and the 75 were only a test set. None of these supports a presence/absence model built on a few dozen stores.

### Cited findings
- **Karamshuk et al. 2013 (KDD), "Geo-Spotting"** (VERIFIED, [arXiv 1306.1704](https://arxiv.org/abs/1306.1704)):
  - Data: Foursquare check-ins for a 10 × 10 km area around Manhattan, May–Nov 2010.
  - Chains: **Starbucks 186, Dunkin' Donuts 104, McDonald's 66** stores.
  - Task: rank candidate areas by store popularity (check-ins).
  - Evaluation: 1,000 random sub-samples, each holding out 33% of the store areas ("geographic cross validation" by random sub-sampling, not spatial blocking).
  - Supervised NDCG@10 was about 0.72–0.83, depending on algorithm and chain.
- **Xu et al. 2016 (ACM SIGSPATIAL), DD3S, Beijing** (VERIFIED, [doi:10.1145/2996913.2996996](https://doi.org/10.1145/2996913.2996996); full text [arXiv 1606.03662](https://arxiv.org/abs/1606.03662)):
  - Training sets were all coffee-shop POIs except the test brand: **1,733 and 1,807 coffee shops**.
  - Test brands: **Starbucks 149, Costa 75**. A parallel inn experiment used Home-Inn 235 and JinJiang 57 as tests, with 1,108/1,265 training inns.
  - Task: regression of customer numbers, scored as ranking with nDCG@10.
  - Best results: 0.774 (Starbucks, RF) and 0.755 (Costa, LambdaMART), against random baselines of 0.513 and 0.523.
  - Two anecdotal case validations: a Starbucks opened Jan 2016 and a Haidilao opened Sep 2015, scored with query data from Apr–Jun 2015.
- **Lu et al. 2024, JRCS 77:103620** (VERIFIED from the abstract, [IDEAS](https://ideas.repec.org/a/eee/joreco/v77y2024ics0969698923003715.html); [doi](https://doi.org/10.1016/j.jretconser.2023.103620)): store-performance prediction for **743 stores** of one jewellery brand. A sequential ensemble beat industry benchmarks. The metrics were not visible (paywalled).
- **Gao, Liao, Jiao et al. 2025, Cities 158:105668**, "Location differs between traditional and new retail… Starbucks and Luckin Coffee in China using machine learning" (PARTIALLY VERIFIED, [doi](https://doi.org/10.1016/j.cities.2024.105668)): XGBoost with partial dependence plots, Guangzhou. This is corroborated by Zhao 2025's citation of "XGBoost combined with PDPs [21]" ([Zhao 2025](https://doi.org/10.3390/ijgi14060217)). **Store counts and validation design are UNVERIFIED**, because ScienceDirect presented a CAPTCHA, which was not bypassed.
- **Gao et al. 2025, JRCS 84:104174**, "Cafe geography tells how locations vary across retail models" (VERIFIED abstract, [IDEAS](https://ideas.repec.org/a/eee/joreco/v84y2025ics0969698924004703.html)): compares Starbucks, Luckin and community cafés. Sample sizes are not in the abstract.
- **You & Zhang 2022, ISPRS Archives XLVIII-3/W2-2022, 79–84** (VERIFIED abstract, [Copernicus](https://isprs-archives.copernicus.org/articles/XLVIII-3-W2-2022/79/2022/)): Shenyang, nine districts. It uses GIS spatial analysis and an **OLS** model, **not ML**. Starbucks shows a single-centre pattern, Luckin a multi-centre one. Store counts were not verified.
- **DeepStore (Liu et al. 2019, IEEE IoT J)** (VERIFIED abstract, [doi](https://doi.org/10.1109/JIOT.2019.2916143)): predicts users' consumption level at stores from multi-source data, using a wide & deep network. Dataset size is UNVERIFIED; the HAL PDF was not retrievable.
- **Zhao 2023 and Zhao 2025 (Q1):** 922 positive 500 m cells from about 2,382 cafés, and 1,035 / 1,167 brand stores at 100 m. — [Zhao 2023](https://doi.org/10.3390/ijgi12080329); [Zhao 2025](https://doi.org/10.3390/ijgi14060217)

### Inferences
- "Smallest successful n" depends on the task.
  - **Ranking among a fixed candidate set** has worked with **66–75 test stores**, but with large training pools or very fine-grained check-in signals.
  - **City-wide presence/absence surfaces with 14–25 features** have only been published with about **900+ positives**.
- Jeddah's about 1,249 cafés are therefore at the low end of, but inside, the published range for an all-café model.
- A **single-chain** model with "a few hundred" branches is below that range. It would be closer to Karamshuk/Xu-style ranking studies than to Zhao 2025.

### Gaps
- Exact store counts and validation schemes for Gao et al. (Cities 2025), DeepStore 2019 and You & Zhang 2022 could not be verified (paywall/CAPTCHA).
- No study found reports a formal learning curve, i.e. performance versus number of stores, for café site models.

---

## Q3. Minimum positives: species-distribution-model (SDM) minima and prediction-model sample-size rules, translated to 15–25 features

### Takeaway
SDM minima (about 14–30 presences) are far too low to justify a 15–25-feature city model. Prediction-model criteria (Riley et al.) imply roughly **200–550 positive cells** for 15–25 candidate features in a balanced design, assuming realistic out-of-sample C of 0.75–0.85. Random forests are known to need many more events than logistic regression. The defensible target is therefore **≥500 positives as a minimum and ≥1,000 as recommended**, with performance judged only by spatial or temporal hold-out.

### Cited findings
- **van Proosdij et al. 2016**, Ecography 39:542–552 (VERIFIED abstract, [doi:10.1111/ecog.01509](https://doi.org/10.1111/ecog.01509)):
  - Minimum records were **3 (narrow-ranged) to 13 (widespread)** in an idealised virtual area, and **14 to 25** in a real African study area.
  - Performance rises with sample size and falls with prevalence.
  - AUC is prevalence-dependent with presence-only data, so the authors recommend testing AUC against random expectation.
- **Hernandez et al. 2006**, Ecography 29:773–785 (VERIFIED abstract, [doi](https://doi.org/10.1111/j.0906-7590.2006.04700.x)): Maxent gave useful results with **5, 10 and 25** occurrences.
- **Wisz et al. 2008**, Diversity & Distributions 14:763–773 (VERIFIED abstract, [doi](https://doi.org/10.1111/j.1472-4642.2008.00482.x)):
  - Tested 12 algorithms on 46 species at 100, 30 and 10 records.
  - "No algorithm predicted consistently well with small sample size (n < 30)". Such models should be restricted to exploratory use.
  - Complex methods (GBM, MARS-INT) did best at large n but not at small n.
- **Stockwell & Peterson 2002**, Ecol. Model. 148:1–13 (PARTIALLY VERIFIED via the Semantic Scholar TLDR; the abstract is elided by the publisher, [doi](https://doi.org/10.1016/S0304-3800(01)00388-X)): accuracy reached about 90% of maximum with **10** points and was near maximal at **50**.
- **Peduzzi et al. 1996**, J Clin Epidemiol 49:1373–1379 (VERIFIED abstract, [doi](https://doi.org/10.1016/S0895-4356(96)00236-3)): with **EPV < 10**, logistic coefficients were biased and confidence-interval coverage failed. No major problems occurred at EPV ≥ 10.
- **van Smeden et al. 2019**, SMMR 28:2455–2474 (VERIFIED abstract, [doi](https://doi.org/10.1177/0962280218784726)): EPV "does not have a strong relation with metrics of predictive performance". Sample size should be based on the number of predictors, the total n and the event fraction.
- **Riley et al. 2020**, BMJ 368:m441 (VERIFIED abstract, [doi](https://doi.org/10.1136/bmj.m441)) and **Riley et al. 2019**, Stat Med (method):
  - Minimum n is the maximum over three criteria:
    - (i) expected shrinkage S ≥ 0.9
    - (ii) optimism in Nagelkerke R² ≤ 0.05
    - (iii) the overall risk estimated within ±0.05
  - The formulas are as implemented in pmsampsize. The transcription below is mine; the formulas were not re-fetched in this session.
- **Riley et al. 2021**, Stat Med 40:859–864 (VERIFIED abstract, [doi](https://doi.org/10.1002/sim.8806)): derives the anticipated Cox–Snell R² from a reported C statistic for use in these calculations.
- **van der Ploeg et al. 2014**, BMC Med Res Methodol 14:137 (VERIFIED abstract, [doi](https://doi.org/10.1186/1471-2288-14-137)):
  - Logistic regression reached a stable AUC at about **20–50 EPV**.
  - "RF, SVM and NN models showed instability and a high optimism even with >200 events per variable".
  - Modern methods "may need over 10 times as many events per variable".
- **Barbet-Massin et al. 2012**, MEE 3:327–338 (VERIFIED abstract, [doi](https://doi.org/10.1111/j.2041-210X.2011.00172.x)):
  - For regression methods, use many pseudo-absences (e.g. 10,000), weighted equally with the presences.
  - For classification and machine-learning methods, "the number of pseudo-absences had the greatest impact on model accuracy". Averaging several runs with fewer pseudo-absences worked best.
  - The truncated tail of the abstract recommends the *same number* of pseudo-absences as presences for classification-tree methods such as RF. That last clause is UNVERIFIED, recalled rather than seen in the truncated abstract.

### Calculation: Riley criteria applied to a café grid model
Definitions:
- p = number of candidate predictors (15, 20, 25)
- φ = outcome proportion: 0.5 for a balanced 1:1 design as in Zhao 2025; 0.2 or 0.1 for "all cells" designs as in Zhao 2023 (prevalence 17%)
- C = anticipated out-of-sample AUC

Formulas:
- R²_CS from C (Riley 2021 approach), simulated with n = 500,000: the linear predictor is binormal with equal variance (non-events N(0,1), events N(√2·Φ⁻¹(C), 1)). A logistic model is fitted, then R²_CS = 1 − exp(−LR/n).
- max R²_CS = 1 − (φ^φ (1−φ)^(1−φ))².
- Criterion (i): n = p / [(S−1)·ln(1 − R²_CS/S)], with S = 0.9.
- Criterion (ii): the same formula with S_VH = R²_CS / (R²_CS + 0.05·max R²_CS).
- Criterion (iii): n = (1.96/0.05)²·φ(1−φ).

Results (N = total cells, Pos = required positives):

| φ (design) | C | R²_CS | p = 15: N / Pos | p = 20: N / Pos | p = 25: N / Pos |
|---|---|---|---|---|---|
| 0.5 (1:1) | 0.75 | 0.187 | 646 / 323 | 861 / 431 | 1,076 / 538 |
| 0.5 (1:1) | 0.80 | 0.262 | 435 / 218 | 580 / 290 | 725 / 363 |
| 0.5 (1:1) | 0.85 | 0.347 | 385 / 193 | 423 / 212 | 529 / 265 |
| 0.5 (1:1) | 0.90 | 0.445 | 385 / 193 | 391 / 196 | 489 / 245 |
| 0.2 | 0.80 | 0.183 | 662 / 133 | 882 / 177 | 1,102 / 221 |
| 0.1 | 0.80 | 0.111 | 1,138 / 114 | 1,517 / 152 | 1,896 / 190 |
| 0.1 | 0.75 | 0.075 | 1,724 / 173 | 2,299 / 230 | 2,874 / 288 |

### Inferences
- **Translation for 15–25 features:**
  - The EPV ≥ 10 rule gives **150–250 positives**.
  - Riley criteria give **about 200–540 positives**, for realistic spatially validated C of 0.75–0.85 in a balanced design.
  - LR stability at 20–50 EPV (van der Ploeg) gives **300–1,250 positives**.
  - RF "small optimism" at >200 EPV gives **3,000–5,000+**, which is not attainable. Accept optimism and estimate it honestly with spatial or temporal hold-out.
- **Proposed thresholds for an all-café Jeddah RF with 15–25 candidate features:**
  - Minimum: **≥500 positive cells.** This covers Riley's worst case at C = 0.75, p = 25, and gives about 20–33 EPV.
  - Recommended: **≥1,000 positive cells**, comparable to Zhao 2023 (922) and Zhao 2025 (1,035–1,167).
- **Brand-specific submodels** with about 100–300 branches should be limited to **≤10 features**, roughly one per 10–30 positives, and treated as exploratory.
- **SDM minima (14–30 presences) answer a different question:** a range map from a few climate layers. They are not a target here. They only show that below about 30 positives *any* model is exploratory (Wisz 2008).
- The C values in Zhao's papers (about 0.90) come from random splits. Use C of 0.75–0.80 when planning sample size.

### Gaps
- No café- or retail-specific learning-curve study was found to calibrate an RF multiplier.
- The van der Ploeg findings come from clinical data with about 7–47% event rates. Transfer to spatial grids is an assumption.

---

## Q4. Spatial cross-validation: block size, number of folds and blocks for a Jeddah-sized city

### Takeaway
Random 70/30 splits like Zhao's overstate performance when predictors and labels are spatially autocorrelated. Smoothed KDE features with a 1 km bandwidth guarantee such autocorrelation. Use spatial block CV with block size set from the **autocorrelation range of model residuals**, using the covariate median range as an initial guide. Jeddah's about 1,261 km² built-up area supports roughly **50 blocks at 5 km** or **about 140 blocks at 3 km**, which is enough for 5-fold block CV. Blocks of 10 km or more (about 13 blocks) would be too few.

### Cited findings
- **Roberts et al. 2017**, Ecography 40:913–929 (VERIFIED abstract, [doi:10.1111/ecog.02881](https://doi.org/10.1111/ecog.02881)):
  - Random CV on structured data causes "serious underestimation of predictive error" and allows overfitting with non-causal predictors.
  - Block CV is "nearly universally more appropriate" when predicting to new data.
  - But blocking can "induce extrapolations… thus overestimating" errors.
  - Recommendation: use block CV wherever dependence structures exist, even if residuals look independent.
- **Valavi et al. 2019 (blockCV)**, MEE 10:225–232 (VERIFIED abstract, [doi:10.1111/2041-210X.13107](https://doi.org/10.1111/2041-210X.13107)): the package generates spatially or environmentally separated folds and includes tools to measure spatial autocorrelation ranges in covariates.
- **blockCV documentation** (VERIFIED, [cv_spatial_autocor.R source](https://raw.githubusercontent.com/rvalavi/blockCV/master/R/cv_spatial_autocor.R)):
  - The range comes from a fitted empirical variogram. The suggested block size is "the median of all calculated ranges" for raster covariates.
  - "Roberts et al. (2017) recommend choosing spatial blocks with reference to the autocorrelation range of model residuals."
  - Covariate ranges are only "exploratory guides" and may yield blocks that are too small or too large.
- **blockCV tutorial 2** (VERIFIED, [CRAN vignette](https://cran.r-project.org/web/packages/blockCV/vignettes/tutorial_2.html)): examples use k = 5. cv_summary flags empty or tiny test folds, single-class folds, severe imbalance and "optimistic/leaky" folds. cv_similarity (MESS) flags environmental novelty, i.e. extrapolation.
- **Ploton et al. 2020**, Nature Communications 11:4540 (VERIFIED abstract, [doi:10.1038/s41467-020-18321-y](https://doi.org/10.1038/s41467-020-18321-y)): in an RF biomass model, non-spatial validation suggested more than half the variance was explained, while spatial validation accounting for SAC revealed "quasi-null predictive power".
- **Karamshuk 2013 and Zhao 2023/2025 used random (non-spatial) splits.** — [Karamshuk](https://arxiv.org/abs/1306.1704); [Zhao 2023](https://doi.org/10.3390/ijgi12080329); [Zhao 2025](https://doi.org/10.3390/ijgi14060217)

### Calculation: blocks available over Jeddah's built-up area
Built-up area is 1,261 km² (Demographia 2025, Q5). Counts below are by area only; the coastline, the elongated N–S shape and empty desert blocks will reduce the usable count.

| Block size | Approximate number of blocks |
|---|---|
| 1 km | 1,261 |
| 2 km | 315 |
| 3 km | 140 |
| 5 km | 50 |
| 10 km | 13 |

### Inferences
- **Choosing the block size:**
  - Zhao 2025's KDE features use a 1,000 m radius, so predictor autocorrelation ranges of at least about 1–2 km are expected by construction. This is an inference to be confirmed by variogram.
  - Car-oriented catchments in Jeddah are likely larger.
  - Planning value: **3–5 km blocks**, refined to the residual-variogram range.
- **Viability:**
  - With k = 5, each fold should contain at least about 8–10 blocks and at least 100 positives, so that fold-level AUC is not noise. 5 km blocks give about 10 blocks per fold.
  - 10 km blocks (about 13 blocks, about 2–3 per fold) are not viable. Spatial leave-one-cluster-out or buffered leave-one-out (Ploton-style) is the fallback.
- **Cafés cluster** (Corniche, Tahlia, Al-Rawdah and similar). Assign blocks to folds with balancing iterations so that every fold contains both downtown and peripheral blocks. Check with cv_summary and cv_similarity.
- **Report both random-split and block-CV AUC.** The gap between them is the optimism the Zhao papers did not quantify.

### Gaps
- No published estimate of residual autocorrelation range for café occurrence in any Gulf city was found. It must be estimated from the Jeddah data.
- Roberts 2017's full text (exact guidance on fold numbers) could not be opened; Wiley showed a Cloudflare check.

---

## Q5. Grid design for a car-oriented city: Jeddah's urban area, cell counts, positive-to-cell ratios and negative sampling

### Takeaway
Jeddah's built-up urban area is **about 1,261 km²** (Demographia 2025), similar to Beijing's 1,366 km² study area and about 1/5 of Shanghai's. At **500 m that is about 5,000 cells**, a near one-to-one match to Zhao 2023. At **250 m it is about 20,000 cells** and at **100 m about 126,000 cells**, where 1,249 cafés occupy at most about 1% of cells. Recommended approach:
- 250 m as the primary grid, with 100 m (Zhao 2025 replication) and 500 m (Zhao 2023 replication) as sensitivity runs.
- Negatives restricted to built-up, road-accessible cells, preferably a target-group background, with a small exclusion buffer around cafés.

### Cited findings
- **Demographia World Urban Areas, 20th edition (2025)** (VERIFIED, [demographia.com/db-worldua.pdf](http://www.demographia.com/db-worldua.pdf); row reconstructed from the PDF): **Jiddah: population 5,482,000; built-up land area 487 mi² = 1,261 km²; 4,346 people/km².** Riyadh for comparison: 8,589,000 people on 1,673 km².
- **Wikipedia** (UNVERIFIED secondary): city about 1,600 km², "urban" 1,793 km², metro 2,485 km².
- **Sprawlmap (GHSL)** (UNVERIFIED secondary): "built-up area 149 km² (2020)". This is most likely the GHSL built-up *surface*, i.e. building footprints, not the urban extent. — [sprawlmap](https://sprawlmap.org/places-bsdr/saudiarabia/makkah/jeddah/geographic-context.html)
- **UN-Habitat/MoMRA Jeddah City Profile (2019)**, Future Saudi Cities Programme: exists, with a section on urban growth boundaries. Its area figures were not extracted. — [UN-Habitat](https://unhabitat.org/jeddah-city-profile)
- **Zhao 2023:** 81.1% of Beijing cafés lie within 150 m of a main road. Restricting samples to that buffer raised RF R² from 0.915 to 0.929. — [Zhao 2023](https://doi.org/10.3390/ijgi12080329)
- **Zhao 2025:** 100 m cells show "weak spatial heterogeneity between adjacent grids". — [Zhao 2025](https://doi.org/10.3390/ijgi14060217)
- **Phillips et al. 2009**, Ecol. Appl. 19:181–197 (VERIFIED abstract, [doi:10.1890/07-2153.1](https://doi.org/10.1890/07-2153.1)): drawing background from the *target group*, meaning occurrences of related taxa collected with the same bias, improved average performance for all methods. The choice of background "had as large an effect… as the choice of modeling method".
- **Barbet-Massin et al. 2012** (VERIFIED abstract, [doi](https://doi.org/10.1111/j.2041-210X.2011.00172.x)): randomly selected pseudo-absences gave the most reliable models for regression methods. For ML classifiers, the number of pseudo-absences mattered most, and averaging several runs helped.

### Calculation: cell counts and positive ratios
Cell counts by study area:

| Area | 100 m | 250 m | 500 m |
|---|---|---|---|
| Jeddah built-up (Demographia), 1,261 km² | 126,100 | 20,176 | 5,044 |
| Jeddah "urban" (Wikipedia), 1,793 km² | 179,300 | 28,688 | 7,172 |
| Beijing main urban (Zhao 2023), 1,366 km² | 136,600 | 21,856 | 5,464 (paper: 5,508) |
| Shanghai (Zhao 2025), 6,341 km² | 634,100 | 101,456 | 25,364 |

Positives as % of Jeddah built-up cells. These are upper bounds that assume one café per cell; clustering lowers them.

| Cafés | 100 m | 250 m | 500 m |
|---|---|---|---|
| 300 (chains) | 0.24% | 1.49% | 5.95% |
| 1,249 | 0.99% | 6.19% | 24.8% |
| 2,000 | 1.59% | 9.91% | 39.7% |
| 4,000 | 3.17% | 19.8% | 79.3% |

Comparators:
- Beijing: 922 of 5,508 cells (16.7%), at 2.58 cafés per occupied 500 m cell.
- Shanghai: Luckin 0.163% and Starbucks 0.184% of 100 m cells.

At Beijing-like clustering, Jeddah would have about **484** positive 500 m cells with 1,249 cafés, about 775 with 2,000 and about 1,550 with 4,000.

### Inferences
- **At 500 m, positives may fall below the ≥500 minimum.** With 1,249 cafés there would be about 480 positive cells (Q3), and if the true café count is 2,000–4,000, 25–80% of cells contain unrecorded cafés. That label noise is serious at 500 m.
- **At 100 m, positives are plentiful but each label is noisy.** There are about 1,100–1,249 positive cells, but geocoding error (often tens of metres) and car-based catchments make neighbouring 100 m cells nearly identical (Zhao's own caveat).
- **250 m balances these.** About 20,000 cells and about 1,000+ positives at about 5–6% prevalence.
- **Negatives in a car-oriented city:**
  1. Restrict the sampling frame to the built-up area, removing port, airport, desert and sea cells. Optionally restrict to a main-road buffer, tested as in Zhao 2023, but in Jeddah use arterial and service-road access.
  2. Draw negatives from a **target-group background**: cells containing other food and beverage or retail POIs from the same source (Google/Foursquare/OSM). This mimics the mapping bias of the café layer (Phillips 2009).
  3. Exclude cells within one cell (or about 100–250 m) of a known café, to reduce false negatives from incomplete café lists.
  4. Use a 1:1 to 1:3 ratio averaged over about 10 random draws for RF (Barbet-Massin), or all eligible cells with class weights.
  5. Report results under at least two negative schemes.
- **Coverage audit.** If the true café count is 2,000–4,000 and the list holds 1,249, up to about 70% of cafés are missing. That is the biggest threat to validity, not sample size. Estimate completeness by checking a random sample of about 100–200 grid cells against Google Maps, Foursquare OS Places and OSM.

### Gaps
- The official Jeddah municipality (Amanah) urban-boundary area and the UN-Habitat profile figures were not extracted.
- The true café count in Jeddah is unknown (estimated 2,000–4,000, unverified).

---

## Q6. Validation with closed cafés: power to show closed cafés score lower (AUC 0.60 / 0.65 / 0.70), and whether 67 is enough

### Takeaway
With about 1,182 open cafés as the comparison group, **67 closed cafés give about 78% power for AUC = 0.60, 98% for 0.65 and about 100% for 0.70** (two-sided α = 0.05). The minimum detectable AUC at 80% power is about **0.603**. So 67 is enough to detect a moderate effect but **not** a weak one: AUC 0.55 needs about 340 closures. It is also below the external-validation convention of **≥100 events, ideally ≥200**. The 95% CI half-width on AUC with 67 closures is about **±0.073**; ±0.05 needs about 150.

### Cited findings
- **Hanley & McNeil 1982**, Radiology 143:29–36 (VERIFIED abstract, [doi:10.1148/radiology.143.1.7063747](https://doi.org/10.1148/radiology.143.1.7063747)): AUC equals the Wilcoxon/Mann–Whitney probability. The paper gives closed-form SE expressions for sample-size planning.
- **Vergouwe et al. 2005**, J Clin Epidemiol 58:475–483 (VERIFIED abstract, [PubMed 15845334](https://pubmed.ncbi.nlm.nih.gov/15845334/)): detecting a fall in c from 0.83 to 0.73 needed **81–106 events**. The authors recommend "a minimum of 100 events and 100 nonevents" for external validation.
- **Collins et al. 2016**, Stat Med 35:214–226 (VERIFIED abstract, [doi:10.1002/sim.6787](https://doi.org/10.1002/sim.6787)): external validation "requires a minimum of 100 events and ideally 200 (or more) events".
- **Riley et al. 2021**, Stat Med 40:4230–4251 (VERIFIED abstract, [doi:10.1002/sim.9025](https://doi.org/10.1002/sim.9025)): validation sample sizes should target precise calibration, C and net benefit. The calibration slope usually drives the requirement.

### Calculation (explicit)
Setup: n₁ = closed cafés, n₂ = open cafés = 1,249 − 67 = 1,182. Score = model "opportunity". H₀: AUC = 0.5. H₁: AUC = A, where AUC = P(open score > closed score).

Hanley–McNeil standard error:
SE(A) = √{[A(1−A) + (n₁−1)(Q₁−A²) + (n₂−1)(Q₂−A²)] / (n₁n₂)}, with Q₁ = A/(2−A) and Q₂ = 2A²/(1+A).

Power:
Power = Φ[(A − 0.5 − z₁₋α/₂·SE(0.5)) / SE(A)].

Cross-checks:
- Noether (1987): N = (z_α + z_β)² / [12·c(1−c)(A−0.5)²], with c = n₁/N.
- Monte Carlo: binormal scores, Mann–Whitney U test, 4,000 replicates.

Required closed cafés for 80% power (n₂ = 1,182):

| AUC | Two-sided α=0.05 (HM) | Noether | One-sided | Equal groups (n per group, two-sided) | 90% power, two-sided |
|---|---|---|---|---|---|
| 0.55 | 340 | – | – | – | – |
| 0.575 | 132 | – | – | – | – |
| 0.60 | **71** | 70 | 56 | 130 | 98 |
| 0.65 | **31** | 30 | 24 | 57 | 42 |
| 0.70 | **17** | 17 | 14 | 32 | 23 |

Power with 67 closed cafés:

| AUC | Hanley–McNeil | Monte Carlo (MWU) |
|---|---|---|
| 0.55 | 0.285 | – |
| 0.575 | 0.542 | – |
| 0.60 | 0.780 | 0.795 |
| 0.65 | 0.983 | 0.985 |
| 0.70 | 1.000 | 1.000 |

Other results:
- Minimum detectable AUC with 67 closed at 80% power: 0.603 two-sided, 0.592 one-sided.
- Precision with 67 closed: SE ≈ 0.037, so the 95% CI is about ±0.073 at AUC 0.60–0.70.
  - CI ±0.10 needs 36 closures.
  - CI ±0.075 needs about 65.
  - CI ±0.05 needs about 150–152.
- Spatial clustering of closures reduces the effective n. With a design effect of 1.5, power is 0.61 / 0.92 / 0.99 at AUC 0.60 / 0.65 / 0.70; with a design effect of 2.0 it is 0.50 / 0.83 / 0.97.
- A larger open group barely helps. With n₂ = 2,000 the requirements are 70 / 31 / 17; with n₂ = 4,000 they are 69 / 30 / 17.

### Inferences
- **Verdict on 67 closures:**
  - Adequate for a **one-shot hypothesis test** if the true effect is AUC ≥ 0.65.
  - Borderline at 0.60.
  - Inadequate for a precise AUC estimate, for calibration, or for subgroup analysis such as chain versus independent cafés.
- **Closure has many non-location causes** (management, rent, concept, COVID), so a realistic location-only AUC is probably about 0.55–0.65. Plan to collect **≥100 closures (minimum) and ≥150–200 (recommended)**.
- **Validity requirements for the test (inferences):**
  - Score each café with features **as of its opening date or the snapshot before its closure**, not with today's POI layer, which already reflects the closure.
  - Exclude closed cafés from the training positives, or score them with a model trained without them (out-of-fold). Otherwise the test is circular.
  - Match on café age and type, chain versus independent. Recently opened cafés have not yet had time to close (survivorship).
  - Use a one-sided test only if pre-registered.
- **Also report a lift/hit-rate metric** for practitioners, e.g. the share of closures falling in the bottom tercile of opportunity, with a binomial CI.

### Gaps
- No café-specific study was found reporting the AUC of location features for predicting closure. The planning range of 0.55–0.65 is an assumption.
- The verification status of the 67 closures (dates, reasons) is unknown.

---

## Q7. Temporal backtest feasibility: train on cafés before a cutoff, test on later openings

### Takeaway
A temporal backtest is the strongest validation the Zhao papers lacked. Zhao 2023's two-snapshot test had only 37–53 cluster units and no baseline. Feasibility in Jeddah depends on four things:
1. **Dated openings**, ideally ≥100 (minimum) and ≥200 (recommended) new cafés after the cutoff.
2. **As-of-cutoff predictor snapshots.**
3. A **cell-level evaluation** against naive baselines.
4. A cutoff that leaves 1–3 years of openings.

### Cited findings
- **Zhao 2023 protocol:** two snapshots (2020 and 2022) of POIs and cafés, with success defined at the level of 53 clusters (Q1). The near-equality to the 71.7% base rate is computed in Q1. — [Zhao 2023](https://doi.org/10.3390/ijgi12080329)
- **Zhao 2025:** no temporal test. The candidate count was set from Starbucks' 1,000 → 1,113 growth over Sep 2022–Nov 2023. — [Zhao 2025](https://doi.org/10.3390/ijgi14060217)
- **Xu et al. 2016:** used query data from Apr–Jun 2015 to "predict" two stores that opened later (Sep 2015, Jan 2016). This is anecdotal: n = 2. — [arXiv 1606.03662](https://arxiv.org/abs/1606.03662)
- **Foursquare Open Source Places** (VERIFIED, [schema](https://docs.foursquare.com/data-products/docs/places-os-data-schema); Apache-2.0) has date fields with caveats:
  - `date_created`: "The date the POI entered our database. This does not necessarily mean the POI actually opened on this date".
  - `date_closed`: "The date the POI was marked as closed in our database…" (not the actual closure date).
  - `date_refreshed`: also available.
- **ohsome API** (VERIFIED landing page, [docs.ohsome.org](https://docs.ohsome.org/ohsome-api/v1/)): an "HTTP API for OpenStreetMap history statistics and extractions". It allows as-of-date extraction of OSM POIs and roads, though OSM mapping dates are not business dates.
- **External-validation event minima of ≥100 and ideally ≥200** (Vergouwe 2005; Collins 2016). — [PubMed](https://pubmed.ncbi.nlm.nih.gov/15845334/); [doi](https://doi.org/10.1002/sim.6787)

### Inferences
- **Requirements for a valid Jeddah backtest:**
  1. A café list with credible opening dates. Options: Balady/municipal licence issue dates if obtainable; Foursquare `date_created`; first-review date on Google Maps as a proxy (UNVERIFIED reliability).
  2. A cutoff T chosen so that about 70–80% of cafés predate it and **≥100–200 opened after it**. At 1,249 cafés this needs about 8–16% to have opened after T.
  3. Predictors rebuilt **as of T**: OSM history via ohsome, POI snapshot dates, and 2–3-year-old population and night-light layers. No post-T POIs, especially no post-T café-density features.
  4. Evaluation at **cell level** over cells free of cafés at T:
     - AUC of new-opening cells versus never-opened cells
     - top-k% hit rate and lift
     - comparison against baselines: KDE of existing cafés, distance to arterial road, and a random ranking
  5. A repeat with a second cutoff if possible (rolling-origin evaluation).
- **Power for the backtest:**
  - Detecting AUC 0.65 vs 0.5 needs only about 30 new-opening cells (Q6 table with a large comparison group).
  - Estimating AUC to ±0.05 needs about 150, and calibration needs more. So **100 is the minimum and 200 is recommended.**
- **If dated openings are unavailable,** fall back to (a) spatial block CV (Q4) plus (b) the closed-café test (Q6). State explicitly that out-of-time validity is untested.

### Gaps
- Jeddah's annual café opening rate is unknown, so the number of post-cutoff openings cannot yet be estimated.
- The reliability of Foursquare `date_created` and Google first-review dates as opening-date proxies has not been validated for Saudi Arabia.

---

## Q8. Requirements table and sufficiency verdict framework (status filled with known Jeddah numbers)

### Takeaway
On the known numbers (1,249 cafés, a few hundred chain branches, 67 closures, 1,261 km² built-up area, 15–25 features):
- An **all-café model passes the minimum** at 100 m and 250 m.
- It is **borderline at 500 m**.
- **Brand-level models are exploratory only.**
- **Closed-café validation is borderline**: powered only for AUC ≥ 0.63–0.65 and imprecise.
- **Temporal validation is not yet assessable.**

The binding risk is **café-list completeness** (1,249 against a possible 2,000–4,000), not raw sample size.

### Cited findings
- Thresholds are taken from Q1–Q7: Riley 2020 ([doi](https://doi.org/10.1136/bmj.m441)); van der Ploeg 2014 ([doi](https://doi.org/10.1186/1471-2288-14-137)); Wisz 2008 ([doi](https://doi.org/10.1111/j.1472-4642.2008.00482.x)); Vergouwe 2005 ([PubMed](https://pubmed.ncbi.nlm.nih.gov/15845334/)); Collins 2016 ([doi](https://doi.org/10.1002/sim.6787)); Roberts 2017 ([doi](https://doi.org/10.1111/ecog.02881)); Phillips 2009 ([doi](https://doi.org/10.1890/07-2153.1)); Demographia 2025 ([pdf](http://www.demographia.com/db-worldua.pdf)); Zhao 2023 ([doi](https://doi.org/10.3390/ijgi12080329)); Zhao 2025 ([doi](https://doi.org/10.3390/ijgi14060217)).

### Requirements table
Minimums and recommendations are my synthesis of the cited sources. Status uses the known numbers only.

| Requirement | Minimum | Recommended | Basis | Jeddah status (known numbers) |
|---|---|---|---|---|
| Positive cells, all-café model (15–25 features) | ≥500 (about 20–33 EPV; Riley worst case C=0.75, p=25 gives 538) | ≥1,000 (Zhao-scale: 922–1,167) | Riley 2019/20; Peduzzi; van der Ploeg; Zhao 2023/25 | **PASS (min) at 100 m / 250 m** (about 1,100–1,249 positive cells). **BORDERLINE at 500 m** (about 480 cells if clustered like Beijing). Recommended level roughly met at 100–250 m. |
| Positives, brand/chain-specific model | ≥200 per brand with ≤10–15 features; <30 means exploratory only | ≥500 per brand | Riley; Wisz 2008 (n<30 unreliable) | **FAIL to BORDERLINE:** "a few hundred" chain branches in total, probably <200 per brand. Pool chains or use brand as a feature. |
| Features per positive | ≤1 feature per 10 positives (EPV ≥ 10) | ≤1 per 20–50 | Peduzzi; van der Ploeg | 1,249/25 = 50 EPV at 100–250 m: **PASS.** 480/25 ≈ 19 at 500 m: **acceptable.** |
| Café-list completeness | ≥80% of true cafés captured (audit) | ≥90%, with a completeness map | Label-noise inference; Phillips 2009 bias logic | **UNKNOWN / AT RISK:** 1,249 vs a possible 2,000–4,000 means 31–62% captured. **Audit required.** |
| Study-area definition | Built-up extent with a documented source | Built-up area masked further by road access | Demographia; Zhao 2023 road buffer | 1,261 km² (Demographia 2025): **PASS** once the polygon is chosen. |
| Grid size | One primary resolution plus one sensitivity | 250 m primary, with 100 m and 500 m sensitivities | Zhao 2023/25; Zhao 2025 limitation | Cells: 126,100 (100 m); 20,176 (250 m); 5,044 (500 m). **Feasible.** |
| Negatives | Random within the built-up area, 1:1, multiple draws | Target-group background, excluding cells near cafés, ratios 1:1–1:3 averaged over about 10 draws, and a second scheme as sensitivity | Barbet-Massin 2012; Phillips 2009; Zhao 2025 | **Design choice; feasible.** |
| Spatial CV | Block CV, k=5, ≥8 blocks per fold, block size ≥ residual SAC range | Block size from the residual variogram (about 3–5 km planning value), plus a buffered LOO check, reporting random vs blocked AUC | Roberts 2017; Valavi 2019; Ploton 2020 | 3 km gives about 140 blocks; 5 km gives about 50: **PASS.** 10 km gives about 13: **FAIL.** |
| Closed-café validation (events) | ≥71 for 80% power at AUC 0.60 (two-sided); ≥100 by convention | ≥150 (CI ±0.05); ≥200 (Collins) | Hanley–McNeil; Noether; Vergouwe; Collins | **67: BORDERLINE.** Power 0.78 at AUC 0.60, 0.98 at 0.65. CI ±0.073. Below the 100-event convention. |
| Closed-café data quality | Closure date and as-of features for each case | Plus opening date, chain flag and reason, and matched open controls | Inference (leakage/survivorship) | **UNKNOWN.** |
| Temporal backtest (new openings after cutoff) | ≥100 dated openings, as-of-cutoff predictors | ≥200 openings and 2 cutoffs, compared against KDE and road baselines | Vergouwe; Collins; Zhao 2023 weakness | **NOT YET ASSESSABLE.** Opening dates unavailable. |
| Performance evidence | Spatial-CV AUC reported with CI | Spatial-CV AUC ≥0.75 that beats a café-KDE baseline; calibration plot | Roberts; Ploton; Zhao critique | **Pending.** |

### Sufficiency verdict framework
- **GREEN (sufficient to replicate and claim predictive validity):** all of the following.
  - ≥1,000 positive cells.
  - Completeness ≥90% (audited).
  - Spatial block-CV AUC reported and better than baselines.
  - ≥100 closures or ≥100 dated post-cutoff openings for external or temporal validation.
- **AMBER (sufficient to replicate Zhao's method as a descriptive/exploratory suitability map; validation claims limited):** all of the following.
  - ≥500 positive cells.
  - Completeness ≥80% or documented bias.
  - Spatial CV done.
  - Fewer than 100 validation events.
  - Report the CIs explicitly.
- **RED (not sufficient):** any of the following.
  - Fewer than 300 positives for 15–25 features.
  - No completeness audit while the true count may be 2–3× the list.
  - Only random-split metrics.
  - Or a temporal "success rate" not compared with its base rate (Zhao 2023's flaw).

### Inferences
- **Current position (2026-10-08): AMBER**, conditional on the completeness audit.
  - Sample size is adequate for an all-café 100–250 m model with up to 25 features.
  - Validation evidence is thin: 67 closures, no dated openings.
- **Highest-value next data collections, in order:**
  1. A completeness audit of the café list.
  2. Raising closures to ≥100, ideally ≥150, with dates.
  3. Opening dates for a temporal backtest.
  4. Residual-variogram estimation to set block size.

### Gaps
- Final status cells depend on the actual number of positive cells after gridding. Run a spatial join of the 1,249 points at 100, 250 and 500 m to replace the Beijing-clustering estimate (about 480 at 500 m).
