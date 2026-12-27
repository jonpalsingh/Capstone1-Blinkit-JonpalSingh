# Quick-Commerce Delivery SLA Diagnostic

Program: Applied AI & Data Intelligence · Vishlesan i-hub - IIT Patna · Batch: WE-DA-EN-II-2608  
Note: All data is synthetic (`make_data.py`, seed `2608`). Money values are in INR.

---

## A1. Clean the data

Script: `clean.py`

Steps performed:
1. Remove exact duplicate rows (`raw.drop_duplicates()`).
2. Remove test records (`customer_id == 'test_01'`).
3. Replace `city` with the canonical `city` from `dark_stores.csv` via a merge on `store_id`, and bring in `cluster`.
4. Save the cleaned dataset to `orders_clean.csv`.

What would go wrong if each step were skipped:
- **Exact duplicate rows:** Order counts and totals would be double-counted, distorting city, cluster, and hour-level SLA compliance wherever duplicates happen to land.
- **Test records (`test_01`):** Thirty synthetic 1.0-minute orders (`city = 'test'`) would inflate delivered volume and artificially raise SLA compliance while pulling down mean delivery time.
- **City spelling standardization (`dark_stores.csv` merge):** City-level metrics would fragment across seven values (`Bangalore`, `Bengaluru`, `Mumbai`, `Mumbai `, `bengaluru`, `mumbai`, `test`) instead of two canonical cities (`Bengaluru`, `Mumbai`).

Run output (`python3 make_data.py && python3 clean.py`):

```text
20702 rows written
=== Reconciliation Table ===
Raw rows              : 20,702
Duplicates removed    : 240
Test records removed  : 30
Clean rows            : 20,432
Cancelled             : 660
Delivered             : 19,772
Distinct cities after : ['Bengaluru', 'Mumbai']
```

Checkpoint check: Raw rows (`20,702`), duplicates (`240`), test records (`30`), clean rows (`20,432`), cancelled (`660`), and delivered (`19,772`) all match the brief exactly.

---

## A2. KPI card

| Field | Value |
| --- | --- |
| Name | 10-Minute Delivery SLA Compliance |
| Definition | Share of delivered orders reaching the doorstep in 10.0 minutes or less from order timestamp. |
| Question Answered | What percentage of fulfilled orders met the 10-minute delivery promise? |
| Formula | `(Delivered orders with delivery_minutes <= 10.0 / Delivered orders) × 100` |
| Counted On | Delivered orders only (`status = 'delivered'`, `n = 19,772`); cancelled orders (`n = 660`) excluded. |
| Cut By | City, week, day-part, dark-store cluster, and product category. |
| Target | 90.00% in every city. |
| Starting Point | 86.51% overall in Week 1 (2–8 Nov 2026); 84.26% overall across all 4 weeks. |
| Owner | Regional Operations Director |
| Source | `orders_clean.csv` (joined with `dark_stores.csv` on `store_id`), synthetic data for 2–29 Nov 2026. |

Boundary test (`<= 10` vs `< 10`):
- `delivery_minutes <= 10`: **16,659** / 19,772 = **84.26%**
- `delivery_minutes < 10`: **16,486** / 19,772 = **83.38%**
- Delivered orders at exactly `10.0` minutes: **173**
- Difference between rounded figures: **0.88 percentage points** (exact unrounded: `173 / 19,772 = 0.87%`)

**Published version:** `delivery_minutes <= 10` (**84.26%**). Changing a single symbol from `<=` to `<` flips 173 valid on-time orders into late orders and understates compliance by nearly 0.9 percentage points, misstating how far the network sits from the 90% target.

---

## A3. Baseline in SQL

SQL files in `sql/` (loaded into SQLite `qc.db` via `analysis.py`):
- `sql/a3_overall_compliance.sql`
- `sql/a3_compliance_by_city.sql`
- `sql/a3_compliance_by_week.sql` (`STRFTIME('%W', order_ts)` maps weeks 44–47 to Weeks 1–4)

Run output (`python3 analysis.py`):

```text
=== A2: SLA Compliance (<= 10 vs < 10) ===
Delivered orders : 19,772
<= 10.0 min      : 16,659 (84.26%)
<  10.0 min      : 16,486 (83.38%)
Exactly 10.0 min : 173
Difference (pp)  : 0.88

=== A3: SQL Overall Compliance ===
 delivered_orders  on_time_orders  late_orders  compliance_pct
            19772           16659         3113           84.26

=== A3: SQL Compliance by City ===
     city  delivered_orders  on_time_orders  late_orders  compliance_pct
Bengaluru              9825            8343         1482           84.92
   Mumbai              9947            8316         1631           83.60

=== A3: SQL Compliance by Week ===
 week_num week_of_year  delivered_orders  on_time_orders  late_orders  compliance_pct
        1       44              4936            4270          666           86.51
        2       45              4960            4242          718           85.52
        3       46              4935            4132          803           83.73
        4       47              4941            4015          926           81.26

=== A3: Pandas Overall Compliance ===
 delivered_orders  on_time_orders  late_orders  compliance_pct
            19772           16659         3113           84.26

=== A3: Pandas Compliance by City ===
     city  delivered_orders  on_time_orders  late_orders  compliance_pct
Bengaluru              9825            8343         1482           84.92
   Mumbai              9947            8316         1631           83.60

=== A3: SQL vs Pandas Agreement ===
Overall exact match : True
By-city exact match : True
```

Both SQL and pandas agree exactly on overall compliance (**84.26%**) and city-level compliance (Bengaluru **84.92%**, Mumbai **83.60%**).

---

## A4. Stakeholders

| Quadrant | Role(s) | Action |
| --- | --- | --- |
| High Influence, High Interest | Regional Operations Director, City Operations Heads | Manage closely: run a weekly SLA review, highlight top bottleneck segments, and assign action owners and due dates. |
| Low Influence, High Interest | Dark-Store Managers | Keep informed: share concise, jargon-free cluster scorecards and shift-level alerts. |
| High Influence, Low Interest | Finance | Keep satisfied: share executive exception notes and dashboard cost/refresh trade-offs. |
| Low Influence, Low Interest | Data Team | Monitor: keep data pipeline, canonical mappings, and reconciliation checks reliable. |

| Ask | Need | Build |
| --- | --- | --- |
| Identify where the 10-minute delivery misses come from in Mumbai and Bengaluru. | Prioritize operational fixes at the highest-impact day-parts, clusters, and categories. | Clean dataset and pipeline, SQL/pandas diagnostic breakdown, dashboard spec, and a 400-word decision memo. |

Need sentence: "The Regional Operations Director needs to review the top 3 SLA bottleneck segments weekly so that Mumbai and Bengaluru can progress toward the 90% 10-minute delivery compliance target."

---

## B1. By time of day (SQL)

SQL file: `sql/b1_by_daypart.sql` (uses `CASE WHEN` on `CAST(STRFTIME('%H', order_ts) AS INTEGER)`).

```text
=== B1: SQL Compliance by Day-Part ===
         day_part  orders  late_orders  compliance_pct
  Morning (07-10)    3509          274           92.19
   Midday (11-14)    3253          240           92.62
Afternoon (15-18)    3739          268           92.83
  Evening (19-21)    7387         2197           70.26
    Night (22-23)    1884          134           92.89
```

Comparison: All four non-evening day-parts exceed the 90% target (92.19% to 92.89%), whereas **Evening (19-21)** drops sharply to **70.26%** and accounts for 2,197 of the 3,113 total late orders (70.58%).

---

## B2. By dark-store cluster (SQL)

SQL file: `sql/b2_by_cluster.sql` (uses a CTE and `DENSE_RANK() OVER (PARTITION BY city ORDER BY late_rate DESC)`).

```text
=== B2: SQL Compliance by Dark-Store Cluster (Ranked per City) ===
     city      cluster  orders  late_orders  compliance_pct  city_rank_worst_first
Bengaluru   Whitefield    2478          633           74.46                      1
Bengaluru  Koramangala    2473          289           88.31                      2
Bengaluru  Indiranagar    2399          276           88.50                      3
Bengaluru   HSR Layout    2475          284           88.53                      4
   Mumbai  Lower Parel    2534          420           83.43                      1
   Mumbai Andheri West    2466          404           83.62                      2
   Mumbai        Powai    2460          402           83.66                      3
   Mumbai       Bandra    2487          405           83.72                      4
```

Observation: **Whitefield (Bengaluru)** stands far apart at **74.46%** compliance (13.85 pp worse than the next Bengaluru cluster), whereas Mumbai's four clusters span only **0.29 pp** (83.43% to 83.72%), so the Mumbai rank order is not operationally meaningful.

---

## B3. By category (pandas)

```text
=== B3: Pandas Compliance by Category ===
                 category  orders  late_orders  compliance_pct
      Fruits & Vegetables    3874          772           80.07
       Ice Cream & Frozen    2387          404           83.07
Personal Care & Household    1877          285           84.82
        Grocery & Staples    5429          784           85.56
           Dairy & Bakery    2912          409           85.95
       Snacks & Beverages    3293          459           86.06

Two weakest categories: ['Fruits & Vegetables', 'Ice Cream & Frozen']

=== B3: Split by City (All categories, focus on weakest two) ===
city                       Bengaluru  Mumbai
category                                    
Dairy & Bakery                 84.49   87.41
Fruits & Vegetables            85.99   74.34
Grocery & Staples              85.06   86.06
Ice Cream & Frozen             81.89   84.23
Personal Care & Household      84.94   84.69
Snacks & Beverages             85.96   86.17

=== B3: Split by Evening vs Other Hours (All categories, focus on weakest two) ===
is_evening                 Evening (19-21)  Other hours
category                                               
Dairy & Bakery                       73.25        93.49
Fruits & Vegetables                  61.35        88.77
Grocery & Staples                    71.68        93.58
Ice Cream & Frozen                   72.34        93.67
Personal Care & Household            70.56        93.49
Snacks & Beverages                   72.10        93.96

=== B3: Evening share of orders by category (%) ===
category
Dairy & Bakery               37.2
Fruits & Vegetables          31.7
Grocery & Staples            36.6
Ice Cream & Frozen           49.7
Personal Care & Household    37.8
Snacks & Beverages           36.1
```

Conclusion: **Fruits & Vegetables** survives both checks as a real bottleneck **only in Mumbai** (74.34% in Mumbai vs 85.99% in Bengaluru; 61.35% in Evening and still the weakest category at 88.77% outside Evening). **Ice Cream & Frozen** appears as Bengaluru's weakest category in the city split (81.89%), yet it does not survive the Evening split—it performs in line with other categories both inside Evening (72.34% vs Grocery & Staples 71.68%) and outside Evening (93.67% vs 93.58%)—so its weak overall compliance is a mix effect caused by heavier ordering during evening peak hours (49.7% of its orders fall in Evening, against 31.7% to 37.8% for the other categories).

---

## B4. Top 3 bottleneck patterns

Formula: `excess late orders = late orders in segment − orders in segment × overall late rate` (`overall late rate = 3,113 / 19,772 = 15.7445%`).

```text
=== B4: Excess Late Orders (overall late rate = 15.7445%) ===
-- Day-parts --
         day_part  orders  late_orders  compliance_pct  excess_late
  Evening (19-21)    7387         2197           70.26       1034.0
    Night (22-23)    1884          134           92.89       -162.6
   Midday (11-14)    3253          240           92.62       -272.2
  Morning (07-10)    3509          274           92.19       -278.5
Afternoon (15-18)    3739          268           92.83       -320.7

-- Clusters --
     city      cluster  orders  late_orders  compliance_pct  excess_late
Bengaluru   Whitefield    2478          633           74.46        242.9
   Mumbai  Lower Parel    2534          420           83.43         21.0
   Mumbai Andheri West    2466          404           83.62         15.7
   Mumbai        Powai    2460          402           83.66         14.7
   Mumbai       Bandra    2487          405           83.72         13.4
Bengaluru  Koramangala    2473          289           88.31       -100.4
Bengaluru  Indiranagar    2399          276           88.50       -101.7
Bengaluru   HSR Layout    2475          284           88.53       -105.7

-- City x Category (all 12) --
     city                  category  orders  late_orders  compliance_pct  excess_late
   Mumbai       Fruits & Vegetables    1968          505           74.34        195.1
Bengaluru        Ice Cream & Frozen    1176          213           81.89         27.8
   Mumbai        Ice Cream & Frozen    1211          191           84.23          0.3
Bengaluru            Dairy & Bakery    1451          225           84.49         -3.5
   Mumbai Personal Care & Household     934          143           84.69         -4.1
Bengaluru Personal Care & Household     943          142           84.94         -6.5
Bengaluru         Grocery & Staples    2704          404           85.06        -21.7
Bengaluru        Snacks & Beverages    1645          231           85.96        -28.0
   Mumbai        Snacks & Beverages    1648          228           86.17        -31.5
Bengaluru       Fruits & Vegetables    1906          267           85.99        -33.1
   Mumbai            Dairy & Bakery    1461          184           87.41        -46.0
   Mumbai         Grocery & Staples    2725          380           86.06        -49.0

=== B4: Top 3 Bottleneck Patterns Ranked ===
 rank          family                      segment  orders  late_orders  compliance_pct  excess_late
    1        Day-part              Evening (19-21)    7387         2197           70.26       1034.0
    2         Cluster       Whitefield (Bengaluru)    2478          633           74.46        242.9
    3 City x Category Mumbai - Fruits & Vegetables    1968          505           74.34        195.1
```

1. **Rank 1 — Evening (19-21) (Day-part):** 7,387 orders, 70.26% compliance, **+1,034.0** excess late orders. Evening orders miss the 10-minute SLA about four times as often (4.02x) as the rest of the day, driving the bulk of all late deliveries. *Hypothesis:* Peak order volume between 19:00 and 21:00 may overload dark-store picking/packing capacity or rider supply during evening rush hours.
2. **Rank 2 — Whitefield, Bengaluru (Cluster):** 2,478 orders, 74.46% compliance, **+242.9** excess late orders. Whitefield lags every other Bengaluru cluster by more than 13.8 percentage points and accounts for over two-fifths of Bengaluru's late orders. *Hypothesis:* Longer average delivery distances across Whitefield's catchment area may push travel times past the 10-minute threshold.
3. **Rank 3 — Mumbai – Fruits & Vegetables (City × Category):** 1,968 orders, 74.34% compliance, **+195.1** excess late orders. Produce orders in Mumbai miss SLA far more often than Mumbai's other categories and Bengaluru's produce orders. *Hypothesis:* Quality checks, weighing, or extra manual packing steps for fresh produce in Mumbai dark stores may add prep time not present in other categories or Bengaluru stores.

*(Cause note: the dataset contains no rider, staffing, traffic, or weather columns, so all explanations above are labelled Hypotheses.)*

---

## B5. Evidence check (95% confidence intervals)

Formula: `gap = mean(segment) − mean(comparison)`, `SE = √(s₁²/n₁ + s₂²/n₂)` (sample std, `ddof=1`), `95% CI = gap ± 1.96 × SE`.

```text
=== B5: 95% Confidence Intervals (Mean Delivery Minutes Gap) ===
                                               comparison  n_seg  mean_seg  n_comp  mean_comp   gap     se  ci_low  ci_high  includes_zero
                   Evening (19-21) vs all other day-parts   7387      8.98   12385       6.90  2.08 0.0388    2.00     2.15          False
                         Whitefield vs all other clusters   2478      8.85   17294       7.51  1.34 0.0553    1.23     1.45          False
       Mumbai Fruits & Vegetables vs other cats in Mumbai   1968      8.76    7979       7.43  1.33 0.0638    1.20     1.45          False
      Ice Cream & Frozen vs Grocery & Staples (All hours)   2387      7.77    5429       7.54  0.23 0.0670    0.10     0.36          False
Ice Cream & Frozen vs Grocery & Staples (Outside Evening)   1201      6.67    3441       6.78 -0.11 0.0687   -0.25     0.02           True
```

Interval interpretation:
- **Evening (19-21) vs all other day-parts:** `[+2.00, +2.15]` min — **does not include zero** (statistically confirmed slowdown).
- **Whitefield vs all other clusters:** `[+1.23, +1.45]` min — **does not include zero** (statistically confirmed slowdown).
- **Mumbai Fruits & Vegetables vs other categories in Mumbai:** `[+1.20, +1.45]` min — **does not include zero** (statistically confirmed slowdown).
- **Ice Cream & Frozen vs Grocery & Staples (All hours):** `[+0.10, +0.36]` min — **does not include zero** (appears slightly slower overall).
- **Ice Cream & Frozen vs Grocery & Staples (Outside Evening):** `[-0.25, +0.02]` min — **includes zero**.

What the Ice Cream pair says: Taken together, the two intervals show that **Ice Cream & Frozen is not a true category bottleneck**. Outside Evening peak hours, its delivery time is statistically indistinguishable from Grocery & Staples (CI includes zero). Its modest +0.23 min gap across all hours is a confounding effect of heavier ordering during the Evening rush.

---

## C1. Five worksheets

Full text specification lives in `dashboard_spec.md` (no external dashboard links, images, or screenshots). Summary of the five Tableau worksheets built from `orders_clean.csv` (`n = 19,772` delivered orders, target `90.00%`):

| # | Worksheet | Question Answered | Chart Type | Key Values Shown |
| ---: | --- | --- | --- | --- |
| 1 | SLA Compliance KPI vs Target | Are we hitting the 90% target overall? | KPI Big Number (BAN) | **84.26%** (`16,659` / `19,772`); **-5.74 pp** vs target |
| 2 | Compliance by Week | Is SLA improving or worsening? | Line chart + 90% ref line | Wk 1 **86.51%**, Wk 2 **85.52%**, Wk 3 **83.73%**, Wk 4 **81.26%** |
| 3 | Compliance by Day-Part | Which hours drive misses? | Vertical bar chart | Evening **70.26%**; all other day-parts **92.19%–92.89%** |
| 4 | Compliance by Cluster (Top N) | Which clusters miss most severely? | Horizontal bar chart | Whitefield **74.46%** (+242.9 excess); Mumbai clusters **83.43%–83.72%** |
| 5 | Compliance by Category | Which categories lag target? | Horizontal bar chart | Fruits & Veg **80.07%** to Snacks & Bev **86.06%** |

---

## C2. Interactivity

- **Global City filter:** `(All)`, `Bengaluru`, `Mumbai` — applied to all 5 worksheets.
- **Top-N parameter:** `Top N Clusters` (Integer, default **5**, range **3–8**, step 1) limiting Worksheet 4 by `Excess Late Orders`.
- **Three annotations:** Mark annotation on Whitefield (`74.46%`, `+242.9` excess), point annotation on Week 4 (`86.51%` to `81.26%`, `-5.25 pp`), and area annotation on Evening (`70.26%`, `2,197` of `3,113` late orders).

---

## C3. Layout and refresh

`1200 × 768` px fixed canvas: Title + global controls at top `(0, 0, 1200×64)`, KPI left `(0, 64, 360×210)` beside Weekly Trend `(360, 64, 840×210)`, Day-Part `(0, 274, 600×250)` beside Cluster Top-N `(600, 274, 600×250)`, Category full-width bottom `(0, 524, 1200×200)`, and Footer note `(0, 724, 1200×44)`.  
**Refresh frequency:** Daily overnight extract refresh (04:00 IST) rather than real-time live queries, avoiding unnecessary warehouse compute costs and latency for a weekly operations review.

---

## D1. First-read prompt (151 words)

**Task:** Perform a verified first-read audit of `orders_raw.csv` for a quick-commerce 10-minute delivery SLA diagnostic covering Mumbai and Bengaluru.

**Context:** Columns are `order_id` (str), `customer_id` (str), `store_id` (str), `city` (str), `order_ts` (datetime str), `category` (str), `items` (int), `order_value_inr` (int, INR), `distance_km` (float), `delivery_minutes` (float, blank when cancelled), and `status` (`'delivered'` or `'cancelled'`). An order is on time when `delivery_minutes <= 10.0`. SLA compliance target is 90% per city.

**Constraints:** Use only the listed columns and `dark_stores.csv` if provided. Compute every figure with Python or SQL code; do not estimate or invent metrics. List assumptions explicitly instead of guessing. State clearly whenever a requested number cannot be computed from available columns.

**Format:** Return five short sections: (1) dataset size (rows, columns, date range); (2) column profile (types, nulls, distinct counts); (3) data quality issues found; (4) three headline numbers with the exact code used; and (5) clarifying questions for the data owner.

---

## D2. Audit a draft (8 errors verified)

| # | Quoted Claim | Correct Statement / Figure | Proof (pandas / SQL) | Error Type |
| ---: | --- | --- | --- | --- |
| 1 | `"The file holds 20,702 orders from 2 to 29 November 2026."` | Raw file holds 20,702 **rows**, not unique orders: 240 are exact duplicates and 30 are `test_01` test records, leaving **20,432** clean orders (660 cancelled, 19,772 delivered). | `len(raw), len(raw.drop_duplicates()), len(clean)` → `20702, 20462, 20432` | Conflating raw rows with valid orders |
| 2 | `"Mumbai delivered 3,380 orders."` | Mumbai delivered **9,947** orders after standardizing city spellings (`Mumbai`, `mumbai`, `Mumbai `). | `((clean['city']=='Mumbai') & (clean['status']=='delivered')).sum()` → `9947` (raw exact `'Mumbai'` gives `3380`) | Unstandardized text / filtering bug |
| 3 | `"Average customer satisfaction is 4.2 out of 5 across all clusters."` | Cannot be computed: no customer satisfaction or rating column exists in `orders_raw.csv` or `dark_stores.csv`. | `list(raw.columns)` → 11 columns, none for satisfaction/rating | Hallucinated / fabricated metric |
| 4 | `"The average delivery takes 7.7 minutes, so the 10-minute promise is met for almost every order."` | Mean delivery time is **7.68 minutes**, but only **84.26%** meet `<= 10 min` — **3,113** delivered orders (15.74%) missed SLA. | `round(delivered['delivery_minutes'].mean(), 2), round(100*(delivered['delivery_minutes']<=10).mean(), 2), (delivered['delivery_minutes']>10).sum()` → `7.68, 84.26, 3113` | Mean-vs-threshold fallacy |
| 5 | `"The fastest delivery took 1.0 minute, a new record."` | All 30 rows at `1.0` min are `test_01` test records. Fastest real delivered order took **2.6 minutes**. | `delivered['delivery_minutes'].min()` → `2.6`; `((raw['delivery_minutes']==1.0) & (raw['customer_id']=='test_01')).sum()` → `30` | Unfiltered test records |
| 6 | `"Compliance fell from 86.5% in week 1 to 81.3% in week 4, a 12-point drop."` | Compliance fell from **86.51%** (Wk 1) to **81.26%** (Wk 4) — a **5.25 percentage-point drop**, not 12 points. | `sql_week.loc[sql_week['week_num']==4, 'compliance_pct'].values[0] - sql_week.loc[sql_week['week_num']==1, 'compliance_pct'].values[0]` → `-5.25` | Arithmetic error |
| 7 | `"Late deliveries are caused by a shortage of riders."` | **Cause unknown.** No rider, staffing, traffic, or weather columns exist in the dataset; rider shortage is only an untested hypothesis. | `any('rider' in c.lower() for c in raw.columns)` → `False` | Unsupported causal claim |
| 8 | `"Delays are skyrocketing everywhere, so the worst cluster should be closed."` | Delays are concentrated, not everywhere: all 4 non-evening day-parts exceed **92%**, and before 19:00 Whitefield achieves **85.36%**. Closing Whitefield drops 2,478 delivered orders without diagnosing root cause. | `delivered[pd.to_datetime(delivered['order_ts']).dt.hour < 19].groupby('cluster')['delivery_minutes'].apply(lambda s: round(100*(s<=10).mean(), 2))` | Over-generalization / unsupported extreme action |

---


Pasted D2 audit verification output (`python3 analysis.py`):

```text
=== D2: Audit Verification Checks ===
Raw rows / after dedup / clean : 20,702 / 20,462 / 20,432
Raw exact 'Mumbai' delivered   : 3,380
Clean 'Mumbai' delivered       : 9,947
Mean delivery minutes          : 7.68
Fastest real delivered order   : 2.6 min
test_01 rows at 1.0 min        : 30
Week 1 -> Week 4 change (pp)   : -5.25
Pre-19:00 SLA compliance by cluster (%):
cluster
Andheri West    93.79
Bandra          91.93
HSR Layout      95.31
Indiranagar     94.35
Koramangala     95.18
Lower Parel     92.34
Powai           92.15
Whitefield      85.36
```

---

## D3. Reusable pipeline (`pipeline.py`)

`pipeline.py` sets `RAW_FILE = "orders_raw.csv"` in one line and exposes `clean(raw, stores)`, `check(raw, cleaned)`, and `summarize(cleaned)`.

Run output (`python3 pipeline.py`):

```text
=== Reconciliation Table ===
Raw rows              : 20,702
Duplicates removed    : 240
Test records removed  : 30
Clean rows            : 20,432
Cancelled             : 660
Delivered             : 19,772

=== Summary Metrics ===
Overall compliance    : 84.26% (16,659 / 19,772)

Compliance by city:
     city  delivered_orders  on_time_orders  late_orders  compliance_pct
Bengaluru              9825            8343         1482           84.92
   Mumbai              9947            8316         1631           83.60

Worst cluster         : Whitefield (Bengaluru) — 74.46% (633 late / 2,478 delivered)
```

---

## E1. Decision memo

**To:** Regional Operations Director  
**From:** Regional Operations Analytics  
**Date:** 30 November 2026  
**Subject:** Top 3 10-Minute Delivery SLA Bottlenecks (Mumbai & Bengaluru, 2–29 Nov 2026)

### Decision Required
Approve targeted operational audits and pilot fixes for three confirmed SLA bottleneck segments so Mumbai and Bengaluru move back toward the 90% 10-minute delivery target. Do not close any dark store or launch category-wide interventions for Ice Cream & Frozen.

### What We Found
Across 19,772 delivered orders (2–29 November 2026), overall SLA compliance (`delivery_minutes <= 10.0`) is **84.26%**—5.74 percentage points below the 90% target (3,113 late orders). Bengaluru stands at **84.92%** and Mumbai at **83.60%**. Weekly compliance dropped **5.25 percentage points** from Week 1 (86.51%) to Week 4 (81.26%).

Every non-evening day-part exceeds 92% (Morning 92.19%, Midday 92.62%, Afternoon 92.83%, Night 92.89%). All three patterns also show slower mean delivery than their benchmarks (95% intervals exclude zero): Evening peak hours (19:00–21:00) versus all other day-parts (+2.08 min); Whitefield versus all other clusters (+1.34 min); and Mumbai Fruits & Vegetables versus other categories in Mumbai (+1.33 min). Mumbai's four clusters sit within 0.29 percentage points (83.43%–83.72%), so ranking them individually adds no operational value.

**Ice Cream & Frozen** appears weak overall (83.07%) only because volume concentrates in late Evening hours. Outside Evening, Ice Cream & Frozen beats Grocery & Staples on compliance (93.67% vs 93.58%) with a mean gap of -0.11 min (95% CI: -0.25 to +0.02, includes zero)—it is **not** a bottleneck. Distance is a structural factor in its own right: even excluding Whitefield, compliance falls from 91.08% (under 1.0 km) to 71.54% (over 1.5 km).

### Evidence

| Rank | Bottleneck Segment | Orders | Late Orders | Compliance | Excess Late Orders | Benchmark Comparison (Mean Gap, 95% CI) |
| ---: | --- | ---: | ---: | ---: | ---: | --- |
| 1 | Evening (19–21) | 7,387 | 2,197 | 70.26% | +1,034.0 | vs all other day-parts (+2.08 min; `[+2.00, +2.15]`) |
| 2 | Whitefield (Bengaluru) | 2,478 | 633 | 74.46% | +242.9 | vs all other clusters (+1.34 min; `[+1.23, +1.45]`) |
| 3 | Mumbai – Fruits & Vegetables | 1,968 | 505 | 74.34% | +195.1 | vs other Mumbai categories (+1.33 min; `[+1.20, +1.45]`) |

### Recommendation
- **Audit** Evening (19:00–21:00) picking, packing, and dispatch queues across both cities to identify peak bottlenecks (cause unknown from current logs) — City Operations Heads, by 7 December 2026.
- **Review** Whitefield catchment boundaries and rider routing for orders over 1.5 km (mean 1.65 km vs 0.92 km elsewhere; Hypothesis: longer distance) — Bengaluru City Operations Head, by 11 December 2026.
- **Inspect** Mumbai Fruits & Vegetables weighing, quality-check, and packing steps against Bengaluru stores (cause unknown from current logs) — Mumbai City Operations Head, by 11 December 2026.

### Next Steps
Deploy the daily-refresh regional SLA dashboard specified in `dashboard_spec.md` and track weekly progress for the three segments in Monday operations reviews.

### Limitations
Data is synthetic and lacks rider, staffing, traffic, and weather columns; root causes remain unverified (cause unknown).

---

## E2. Explainer (for a dark-store manager)

**What 84% compliance means:** Out of every 100 orders the network delivers, roughly 84 reach the customer's door in 10 minutes or less, and about 16 arrive late. Our goal is 90 out of 100 on time, so right now we are missing the target by about 6 orders per 100 delivered.

**Why an average under 8 minutes is not enough:** The network average delivery time is 7.68 minutes, which sounds fast. However, an average hides the slow orders. Very quick 4-minute or 5-minute deliveries balance out slow 14-minute or 16-minute deliveries, pulling the average below 10 even while 3,113 orders across both cities missed the 10-minute promise. Customers remember the late order, not the average.

**What a 95% interval tells you:** Whenever we compare two groups—like Evening versus the rest of the day—a single number can shift slightly by luck. The 95% interval gives a realistic range for the true delay gap. If the entire range stays above zero (for example, +2.00 to +2.15 minutes for Evening), the slowdown is real. If zero sits inside the range (like Ice Cream outside Evening: -0.25 to +0.02 minutes), we cannot confirm a real difference.

---

## E3. Extension — X1: Distance analysis (SQL)

SQL file: `sql/e3_x1_distance.sql` (buckets `distance_km` into `Under 1.0 km`, `1.0 to 1.5 km` inclusive of 1.5, and `Over 1.5 km`, for all clusters and excluding Whitefield).

```text
=== E3 (X1): SQL Compliance by Distance Bucket ===
               scope distance_bucket  orders  late_orders  compliance_pct
        All clusters    Under 1.0 km   10339          926           91.04
        All clusters   1.0 to 1.5 km    5545          997           82.02
        All clusters     Over 1.5 km    3888         1190           69.39
Excluding Whitefield    Under 1.0 km   10023          894           91.08
Excluding Whitefield   1.0 to 1.5 km    4822          889           81.56
Excluding Whitefield     Over 1.5 km    2449          697           71.54

=== E3 (X1): Distance Summary (km) ===
Whitefield mean / max     : 1.65 km / 2.50 km
Other clusters mean / max : 0.92 km / 1.80 km
```

**Conclusion:** **Distance is a bottleneck in its own right.** Even after excluding Whitefield completely, SLA compliance drops **19.54 percentage points** from `Under 1.0 km` (91.08%) to `Over 1.5 km` (71.54%), and only `Under 1.0 km` orders meet the 90% target. Whitefield averages **1.65 km** per delivered order (max 2.50 km) versus **0.92 km** elsewhere (max 1.80 km), compounding this network-wide distance penalty.

```
=== Derived figures ===
Gap to 90% target, overall (pp)      : 5.74
Gap to 90% target, Evening (pp)      : 19.74
Evening share of late orders (%)     : 70.58
Evening late rate / other hours (x)  : 4.02
Whitefield vs next Bengaluru (pp)    : 13.85
Whitefield share of Bengaluru late % : 42.71
Mumbai cluster spread (pp)           : 0.29
Distance drop excl. Whitefield (pp)  : 19.54
```
---

## E4. AI-use log

During this project, AI assistance was used to draft analysis code, structure documentation, and review wording. Every metric, SQL query, checkpoint, confidence interval, and error audit was run locally in Python/SQLite (and Colab) and verified against raw CSV outputs.

| Tool | Task | Prompt Summary | What It Got Wrong | What You Changed |
| --- | --- | --- | --- | --- |
| Gemini (free tier) | Part A–E code & README drafting | Build cleaning scripts, SQLite queries, dashboard spec, pipeline, and verified answers from `make_data.py` brief. | Initial A2 rounded difference printed `0.87` before checking `84.26 - 83.38 = 0.88`; initial D1 word-count header read `162` instead of `151`; initial `e3_x1_distance.sql` failed SQLite `UNION ALL` `ORDER BY` syntax. | Verified exact `0.88 pp` rounded difference (noting `0.87%` unrounded), corrected D1 count to `151 words`, wrapped `e3_x1_distance.sql` in a CTE, and re-ran all scripts. |

**Validation note**
- **Sources:** Synthetic `orders_raw.csv` and `dark_stores.csv` generated by `make_data.py` (seed `2608`).
- **AI Usage:** Used for drafting scripts, SQL, `dashboard_spec.md`, and `README.md` text; no paid services used.
- **Manual Checks:** Ran `python3 make_data.py && python3 clean.py && python3 pipeline.py && python3 analysis.py` cleanly in Colab (exit code `0`) and verified every printed table matches `README.md` (`20,702` raw, `240` duplicates, `30` test, `20,432` clean, `660` cancelled, `19,772` delivered; overall `84.26%`, Bengaluru `84.92%`, Mumbai `83.60%`).
- **Changes Made:** Fixed `e3_x1_distance.sql` CTE ordering, corrected D1 word count label, and aligned A2 rounding note.
- **Analysis Limits:** Synthetic dataset with no rider, staffing, traffic, or weather fields; all operational causes are labelled *Hypothesis* or *cause unknown*.

---

## E5. Engineering and documentation quality

1. `README.md` answers appear in exact order from **A1 to E5**, each clearly labelled with its task number.
2. Repository layout matches Submission Guidelines item 7: `README.md`, `make_data.py`, `clean.py`, `pipeline.py`, `analysis.py`, `dashboard_spec.md`, and `sql/` (6 `.sql` files). Zero external URLs and zero uploaded media.
3. Clean-checkout run passed with exit code `0` and zero edits: `python3 make_data.py` → `python3 clean.py` → `python3 pipeline.py` → `python3 analysis.py`.
4. Every `.sql` file in `sql/` opens with a `--` comment naming the question it answers.
5. No secrets, API keys, credentials, or unused code exist across any file.
