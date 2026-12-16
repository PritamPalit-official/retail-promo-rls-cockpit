# Multi-Region Retail Margin, Promo Cannibalization & RLS Cockpit

[![CI](https://github.com/PritamPalit-official/retail-promo-rls-cockpit/actions/workflows/ci.yml/badge.svg)](https://github.com/PritamPalit-official/retail-promo-rls-cockpit/actions/workflows/ci.yml)
![Power BI](https://img.shields.io/badge/BI-Power%20BI%20(PL--300)-F2C811)
![DAX](https://img.shields.io/badge/DAX-Calculation%20Groups%20%26%20RLS-blue)
![Python](https://img.shields.io/badge/Validation-DuckDB%20%2B%20Streamlit-FF4B4B)

**Live Streamlit App:** [https://pritampalit-official-retail-promo-rls-cockpit-app-jda5xs.streamlit.app/](https://pritampalit-official-retail-promo-rls-cockpit-app-jda5xs.streamlit.app/)

An enterprise **Microsoft PL-300 Power BI architecture** analyzing **`220,000` POS transactions** (`408,150` units sold across `365` calendar days, `48` stores, `60` SKUs, and `4` regional territories). The solution models a strict **single-direction `1:*` Star Schema**, implements **Power Query (M)** ETL standardization, switches KPIs dynamically via **Field Parameters** and a **Tabular Editor 2 Calculation Group**, detects **Margin-Destructive Promotions**, and enforces **`USERPRINCIPALNAME()` Row-Level Security**.

---

## 1. Enterprise Star Schema & Dynamic RLS Design

![Enterprise PL-300 Star Schema & RLS Diagram](docs/star_schema_diagram.png)

* **Fact Table:** `FactSales` (`220,000` rows, grain: `SalesKey` PK) linking via single-direction `1:*` relationships to `DimDate` (`365` days), `DimProduct` (`60` SKUs), `DimStore` (`48` stores), and `DimPromotion` (`5` promotional tiers).
* **Dynamic Row-Level Security (`[ManagerEmail] = USERPRINCIPALNAME()`):** `DimSecurityMap` filters `DimStore[Region]` upstream (`1:*`), confining regional directors (`North`, `South`, `West`, `East`) strictly to their assigned territory without ambiguous bi-directional filtering.
  * *Verified South Manager RLS Proof (`karthik.rajan@retailcorp.in`):* Restricts `220,000` HQ rows cleanly to `55,097` South-only transactions (`₹304.16M` Net Revenue, `₹78.97M` Gross Margin, `25.96%` Margin Rate), with all 4 regional views summing identically to HQ (`₹317,429,394.84` Gross Margin).

---

## 2. Promo Cannibalization Audit (`Promo ROI Verdict`)

Comparing each campaign's daily gross margin against non-promo `Baseline Daily Margin` exposes **volume-vanity promotions** that inflate daily units sold (`+63.5%` to `+76.2%`) while destroying total rupee profit:

| Campaign Tier | Discount | Active Days | Daily Unit Lift vs. Baseline | Gross Margin (INR) | Margin % | Margin vs. Expected Baseline | Verdict |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **No Promo** | `0%` | `215` | `Baseline` (`871.2` / day) | `₹216,339,989` | `34.63%` | Baseline | `Baseline` |
| **Bank Cashback 8%** | `8%` | `45` | **`+57.77%`** (`1,374.4` / day) | `₹55,403,236` | `32.30%` | **`+₹10,122,773`** | **`Accretive Promo`** |
| **Festival Bundle 12%** | `12%` | `40` | **`+81.06%`** (`1,577.3` / day) | `₹49,074,621` | `29.19%` | **`+₹8,825,321`** | **`Accretive Promo`** |
| **Flash Clearance 28%** | `28%` | `35` | `+63.46%` (`1,424.1` / day) | `₹4,851,988` | **`3.50%`** | **`-₹30,366,150`** | **`Margin-Destructive Promo`** |
| **End-of-Season Mega 35%** | `35%` | `30` | `+76.24%` (`1,535.4` / day) | `-₹8,240,440` | **`-6.97%`** | **`-₹38,427,415`** | **`Margin-Destructive Promo`** |

*Overall Portfolio Baseline (`220,000` POS rows): `₹1,221,252,881` Net Revenue, `₹155,419,068` Discounts, and **`₹317,429,395` Gross Margin (`25.99%`)**.*

![Promo Volume Vanity vs True Margin Erosion](images/promo_margin_cannibalization.png)

---

## 3. Regional Territory & Product Category Margin Breakdown

Across SKU categories, **Apparel (`40.87%` margin, `₹89.61M`)** and **Home & Kitchen (`36.88%` margin, `₹113.17M`)** drive `63.9%` of total retail gross margin, whereas **Electronics (`16.11%` margin, `₹103.87M` on `₹644.62M` revenue)** turns negative during deep clearance discounts.

![RLS Territory Gross Margin and Category Margin %](images/region_category_margin.png)

![Monthly Field Parameter KPI View](images/field_parameter_kpi_trend.png)

---

## 4. Repository Structure

```text
retail-promo-rls-cockpit/
├── .github/workflows/ci.yml                 # GitHub Actions CI running pytest
├── assets/
│   └── readout_snapshot.json                # Verified HQ, Promo Verdict, Category & RLS totals
├── data/
│   └── export/                              # 220k FactSales + 5 Dim CSVs (generated locally for Power BI)
├── dax/
│   ├── measures_and_rls.dax                 # Core Margin INR, Promo ROI Verdict, Field Param & RLS DAX
│   └── calculation_group_tabular_editor.csx # Tabular Editor 2 C# Calculation Group script
├── docs/
│   ├── star_schema_diagram.png              # Enterprise 1:* Star Schema & RLS architecture diagram
│   └── DECISIONS.md                         # PL-300 modeling, calendar promo & RLS design notes
├── images/                                  # Auto-generated charts for Promo ROI, RLS & Field Params
├── powerbi/
│   └── retail_promo_rls_build_guide.md      # Step-by-step Power BI Desktop + Tabular Editor 2 guide
├── powerquery/
│   └── etl_star_schema.m                    # Power Query (M) typed ETL queries
├── retailkit/
│   ├── config.py                            # 220k config, promo tiers & regional manager UPN map
│   ├── simulate.py                          # Deterministic 220,000-row Star Schema generator
│   ├── engine.py                            # DuckDB evaluator mirroring exact DAX & RLS behavior
│   └── pipeline.py                          # Export CSVs, render Star Schema PNG, charts & snapshot JSON
├── tests/
│   └── test_retail_promo_rls.py             # Pytest suite verifying PK/FK, Promo ROI & Dynamic RLS
├── app.py                                   # Interactive Streamlit PL-300 Field-Param & RLS Cockpit
├── pytest.ini
└── requirements.txt
```

---

## 5. Quickstart (Python, Streamlit & Power BI Desktop)

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate | macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt

# 1. Generate 220k Star Schema CSVs into data/export/, regenerate diagrams & snapshot JSON
python -m retailkit.pipeline

# 2. Verify Star Schema PK/FK integrity, Margin-Destructive flags & Regional RLS isolation
pytest -v

# 3. Launch Interactive Streamlit PL-300 Field Parameter & Manager RLS Simulator
streamlit run app.py
```

To build in **Power BI Desktop**, import the 6 CSV files from `data/export/` using [`powerquery/etl_star_schema.m`](powerquery/etl_star_schema.m) and apply the measures, Tabular Editor script, and RLS role rules documented in [`powerbi/retail_promo_rls_build_guide.md`](powerbi/retail_promo_rls_build_guide.md).
