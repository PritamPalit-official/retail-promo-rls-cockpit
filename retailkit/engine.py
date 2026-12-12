"""DuckDB execution mirroring Power BI Star Schema DAX measures, Promo ROI & RLS."""

from __future__ import annotations

import duckdb
import pandas as pd


def evaluate_retail_star_schema(
    tables: dict[str, pd.DataFrame],
    manager_email: str | None = None,
) -> dict[str, pd.DataFrame | dict]:
    """
    Join FactSales with 5 Dimensions in DuckDB honoring Dynamic RLS
    ([ManagerEmail] = USERPRINCIPALNAME()) and compute exact DAX-equivalent metrics.
    """
    con = duckdb.connect(database=":memory:")
    for name, df in tables.items():
        con.register(name, df)

    rls_where = "1=1"
    if manager_email:
        safe_email = manager_email.replace("'", "''")
        rls_where = f"sec.ManagerEmail = '{safe_email}'"

    base_view_sql = f"""
    CREATE OR REPLACE TEMP VIEW v_fact_enriched AS
    SELECT
        f.SalesKey,
        f.DateKey,
        d.Date,
        d.Month,
        d.Quarter,
        f.ProductKey,
        p.Category,
        p.Subcategory,
        p.Brand,
        f.StoreKey,
        s.StoreCode,
        s.StoreType,
        s.City,
        s.Region,
        sec.ManagerEmail,
        sec.ManagerName,
        f.PromotionKey,
        pr.PromoCode,
        pr.PromoType,
        pr.DiscountPct,
        f.UnitsSold,
        f.UnitsSold * f.UnitPrice AS GrossRevenue,
        f.DiscountAmt,
        (f.UnitsSold * f.UnitPrice) - f.DiscountAmt AS NetRevenue,
        f.UnitsSold * f.UnitCost AS COGS,
        f.UnitsSold * (f.UnitPrice - f.UnitCost) - f.DiscountAmt AS GrossMargin
    FROM FactSales f
    INNER JOIN DimDate d ON f.DateKey = d.DateKey
    INNER JOIN DimProduct p ON f.ProductKey = p.ProductKey
    INNER JOIN DimStore s ON f.StoreKey = s.StoreKey
    INNER JOIN DimPromotion pr ON f.PromotionKey = pr.PromotionKey
    INNER JOIN DimSecurityMap sec ON s.Region = sec.AssignedRegion
    WHERE {rls_where};
    """
    con.execute(base_view_sql)

    overall_row = con.execute("""
        SELECT
            COUNT(*) AS transactions,
            SUM(UnitsSold) AS total_units,
            COUNT(DISTINCT DateKey) AS active_days,
            ROUND(SUM(GrossRevenue), 2) AS gross_revenue,
            ROUND(SUM(DiscountAmt), 2) AS total_discount,
            ROUND(SUM(NetRevenue), 2) AS net_revenue,
            ROUND(SUM(GrossMargin), 2) AS gross_margin,
            ROUND(SUM(GrossMargin) * 100.0 / NULLIF(SUM(NetRevenue), 0), 2) AS margin_pct
        FROM v_fact_enriched
    """).df().iloc[0].to_dict()

    promo_df = con.execute("""
        WITH agg AS (
            SELECT
                PromotionKey,
                PromoType,
                MAX(DiscountPct) * 100.0 AS discount_pct,
                COUNT(*) AS transactions,
                COUNT(DISTINCT DateKey) AS active_days,
                SUM(UnitsSold) AS total_units,
                ROUND(SUM(NetRevenue), 2) AS net_revenue,
                ROUND(SUM(DiscountAmt), 2) AS total_discount,
                ROUND(SUM(GrossMargin), 2) AS gross_margin,
                ROUND(SUM(GrossMargin) * 100.0 / NULLIF(SUM(NetRevenue), 0), 2) AS margin_pct,
                ROUND(SUM(UnitsSold) * 1.0 / COUNT(DISTINCT DateKey), 2) AS daily_units,
                ROUND(SUM(GrossMargin) * 1.0 / COUNT(DISTINCT DateKey), 2) AS daily_margin
            FROM v_fact_enriched
            GROUP BY PromotionKey, PromoType
        ),
        baseline AS (
            SELECT daily_units AS base_daily_units, daily_margin AS base_daily_margin
            FROM agg
            WHERE PromoType = 'No Promo'
        )
        SELECT
            a.*,
            ROUND((a.daily_units - b.base_daily_units) * 100.0 / NULLIF(b.base_daily_units, 0), 2) AS promo_unit_lift_pct,
            ROUND(b.base_daily_margin * a.active_days, 2) AS expected_baseline_margin,
            ROUND(a.gross_margin - (b.base_daily_margin * a.active_days), 2) AS margin_vs_baseline,
            CASE
                WHEN a.PromoType = 'No Promo' THEN 'Baseline'
                WHEN a.gross_margin < (b.base_daily_margin * a.active_days) THEN 'Margin-Destructive Promo'
                ELSE 'Accretive Promo'
            END AS promo_roi_verdict
        FROM agg a
        CROSS JOIN baseline b
        ORDER BY a.PromotionKey;
    """).df()

    region_df = con.execute("""
        SELECT
            Region,
            ManagerEmail,
            COUNT(*) AS transactions,
            SUM(UnitsSold) AS total_units,
            ROUND(SUM(NetRevenue), 2) AS net_revenue,
            ROUND(SUM(GrossMargin), 2) AS gross_margin,
            ROUND(SUM(GrossMargin) * 100.0 / NULLIF(SUM(NetRevenue), 0), 2) AS margin_pct
        FROM v_fact_enriched
        GROUP BY Region, ManagerEmail
        ORDER BY gross_margin DESC;
    """).df()

    category_df = con.execute("""
        SELECT
            Category,
            COUNT(*) AS transactions,
            SUM(UnitsSold) AS total_units,
            ROUND(SUM(NetRevenue), 2) AS net_revenue,
            ROUND(SUM(GrossMargin), 2) AS gross_margin,
            ROUND(SUM(GrossMargin) * 100.0 / NULLIF(SUM(NetRevenue), 0), 2) AS margin_pct
        FROM v_fact_enriched
        GROUP BY Category
        ORDER BY gross_margin DESC;
    """).df()

    monthly_df = con.execute("""
        SELECT
            Month,
            COUNT(*) AS transactions,
            SUM(UnitsSold) AS total_units,
            ROUND(SUM(NetRevenue), 2) AS net_revenue,
            ROUND(SUM(GrossMargin), 2) AS gross_margin,
            ROUND(SUM(GrossMargin) * 100.0 / NULLIF(SUM(NetRevenue), 0), 2) AS margin_pct
        FROM v_fact_enriched
        GROUP BY Month
        ORDER BY Month;
    """).df()

    con.close()
    return {
        "overall": overall_row,
        "promo_table": promo_df,
        "region_table": region_df,
        "category_table": category_df,
        "monthly_table": monthly_df,
    }
