# Enterprise Power BI & Retail Analytics Design Decisions

1. **Daily Calendar Allocation per Promotion Tier (`Promo ROI Verdict` Apples-to-Apples):**
   Comparing total promotional revenue/margin across unequal campaign lengths produces misleading winners. Each day in `DimDate` is mapped cleanly to a single network-wide campaign (`215` No Promo days + `45`/`40`/`35`/`30` promo days) so `ExpectedBaselineMargin = BaselineDailyMargin * DISTINCTCOUNT(DimDate[DateKey])` isolates whether a promotion genuinely lifted rupee profit per active day.

2. **Units vs. Margin Cannibalization Trade-Off:**
   Steep clearance campaigns (`Flash Clearance 28%` and `End-of-Season Mega 35%`) generate high **Unit Lift %** (`+40%+` daily units), creating the illusion of campaign success on unit-volume scorecards while driving `Promo Margin < Expected Baseline Margin` (`Margin-Destructive Promo`).

3. **Single-Direction RLS Security Modeling:**
   Rather than duplicating security rules on `FactSales` or enabling ambiguous bi-directional cross-filtering, `DimSecurityMap` sits upstream of `DimStore` (`[ManagerEmail] = USERPRINCIPALNAME()` -> `AssignedRegion` -> `Region` -> `FactSales`), keeping filter propagation predictable and PL-300 compliant.
