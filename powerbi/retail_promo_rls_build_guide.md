# PL-300 Power BI Build, Tabular Editor 2 & Dynamic RLS Guide

## 1. Star Schema Relationships
Import the exported CSVs from `data/export/` via Power Query (`powerquery/etl_star_schema.m`):
* `DimDate[DateKey]` (1) -> `(*) FactSales[DateKey]` (Single direction)
* `DimProduct[ProductKey]` (1) -> `(*) FactSales[ProductKey]` (Single direction)
* `DimStore[StoreKey]` (1) -> `(*) FactSales[StoreKey]` (Single direction)
* `DimPromotion[PromotionKey]` (1) -> `(*) FactSales[PromotionKey]` (Single direction)
* **Dynamic Security Bridge:** `DimSecurityMap[AssignedRegion]` (1) -> `(*) DimStore[Region]` (Single direction, 1-to-many from unique regional manager entries or distinct region bridge -> stores).

## 2. Measures & Tabular Editor Calculation Groups
1. Load all base financial, velocity, and `Promo ROI Verdict` measures from `dax/measures_and_rls.dax`.
2. Open **External Tools -> Tabular Editor 2** and run `dax/calculation_group_tabular_editor.csx` to register the `Metric Switcher` Calculation Group, or create the `KPI Selector Parameter` Field Parameter inside Power BI Desktop (`Modeling -> New Parameter -> Fields`).

## 3. Configure & Test Dynamic Row-Level Security (RLS)
1. Go to **Modeling -> Manage Roles -> Create Role**: `RegionalManager`.
2. Select `DimSecurityMap` and enter DAX filter:
   ```dax
   [ManagerEmail] = USERPRINCIPALNAME()
   ```
3. Click **View As -> Other User** and enter `karthik.rajan@retailcorp.in` (South) or `rohan.desai@retailcorp.in` (West) to verify single-direction propagation automatically restricts all store, promo, and margin visuals to that manager's region.
