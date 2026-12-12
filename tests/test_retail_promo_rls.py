"""Pytest suite validating 220k Star Schema FK integrity, Promo ROI Verdict & Dynamic RLS."""

from __future__ import annotations

from retailkit.config import POS_ROWS, RLS_SECURITY_MAP
from retailkit.engine import evaluate_retail_star_schema
from retailkit.simulate import generate_star_schema


def test_star_schema_pk_fk_and_row_count():
    """Verify 220,000 unique SalesKey PKs and clean 1:* referential integrity."""
    tables = generate_star_schema(n_rows=POS_ROWS)
    fact = tables["FactSales"]

    assert len(fact) == POS_ROWS
    assert fact["SalesKey"].nunique() == POS_ROWS
    assert set(fact["DateKey"]).issubset(set(tables["DimDate"]["DateKey"]))
    assert set(fact["ProductKey"]).issubset(set(tables["DimProduct"]["ProductKey"]))
    assert set(fact["StoreKey"]).issubset(set(tables["DimStore"]["StoreKey"]))
    assert set(fact["PromotionKey"]).issubset(set(tables["DimPromotion"]["PromotionKey"]))


def test_promo_cannibalization_flags_margin_destructive_tiers():
    """Confirm deep discount clearance tiers lift units yet destroy expected rupee margin."""
    tables = generate_star_schema(n_rows=40_000, seed=17)
    res = evaluate_retail_star_schema(tables)
    promo_df = res["promo_table"].set_index("PromoType")

    assert promo_df.loc["No Promo", "promo_roi_verdict"] == "Baseline"
    assert promo_df.loc["Bank Cashback 8%", "promo_roi_verdict"] == "Accretive Promo"
    assert promo_df.loc["Festival Bundle 12%", "promo_roi_verdict"] == "Accretive Promo"

    assert promo_df.loc["Flash Clearance 28%", "promo_unit_lift_pct"] > 0
    assert promo_df.loc["Flash Clearance 28%", "promo_roi_verdict"] == "Margin-Destructive Promo"
    assert promo_df.loc["End-of-Season Mega 35%", "promo_unit_lift_pct"] > 0
    assert promo_df.loc["End-of-Season Mega 35%", "promo_roi_verdict"] == "Margin-Destructive Promo"


def test_dynamic_rls_isolates_regional_managers():
    """Verify USERPRINCIPALNAME() RLS limits regional views and sums exactly to HQ totals."""
    tables = generate_star_schema(n_rows=30_000, seed=5)
    hq = evaluate_retail_star_schema(tables, manager_email=None)

    summed_tx = 0
    summed_margin = 0.0
    for mgr in RLS_SECURITY_MAP:
        rls_view = evaluate_retail_star_schema(tables, manager_email=mgr["ManagerEmail"])
        regions = list(rls_view["region_table"]["Region"])
        assert regions == [mgr["AssignedRegion"]]
        summed_tx += int(rls_view["overall"]["transactions"])
        summed_margin += float(rls_view["overall"]["gross_margin"])

    assert summed_tx == int(hq["overall"]["transactions"])
    assert abs(summed_margin - float(hq["overall"]["gross_margin"])) < 0.05
