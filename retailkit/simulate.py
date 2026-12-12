"""Generate realistic 220,000-row Star Schema POS tables for Power BI & DuckDB."""

from __future__ import annotations

import numpy as np
import pandas as pd

from .config import (
    POS_ROWS,
    PROMO_CATALOG,
    RANDOM_STATE,
    RLS_SECURITY_MAP,
)


def build_dimensions(seed: int = RANDOM_STATE) -> dict[str, pd.DataFrame]:
    """Construct DimDate, DimProduct, DimStore, DimPromotion, and DimSecurityMap."""
    rng = np.random.default_rng(seed)

    # 1. DimDate (Full 2025 Calendar: 365 days)
    dates = pd.date_range("2025-01-01", "2025-12-31", freq="D")
    dim_date = pd.DataFrame(
        {
            "DateKey": dates.strftime("%Y%m%d").astype(int),
            "Date": dates.strftime("%Y-%m-%d"),
            "Month": dates.strftime("%Y-%m"),
            "MonthName": dates.strftime("%b"),
            "MonthNum": dates.month,
            "Quarter": "Q" + dates.quarter.astype(str),
            "DayOfWeek": dates.strftime("%a"),
            "IsWeekend": dates.day_of_week.isin([5, 6]).astype(int),
        }
    )

    # Assign calendar-wide promotions exactly matching ActiveDaysTarget (sum=365)
    promo_pool = []
    for p in PROMO_CATALOG:
        promo_pool.extend([p["PromotionKey"]] * p["ActiveDaysTarget"])
    promo_assignment = np.array(promo_pool, dtype=int)
    rng.shuffle(promo_assignment)
    dim_date["CalendarPromoKey"] = promo_assignment

    # 2. DimPromotion
    dim_promotion = pd.DataFrame(
        [
            {
                "PromotionKey": p["PromotionKey"],
                "PromoCode": p["PromoCode"],
                "PromoType": p["PromoType"],
                "DiscountPct": p["DiscountPct"],
            }
            for p in PROMO_CATALOG
        ]
    )

    # 3. DimStore (48 stores: 12 per Region across flagship/high-street/express)
    cities_by_region = {
        "North": ["New Delhi", "Gurugram", "Jaipur", "Chandigarh"],
        "South": ["Bengaluru", "Hyderabad", "Chennai", "Kochi"],
        "West": ["Mumbai", "Pune", "Ahmedabad", "Surat"],
        "East": ["Kolkata", "Bhubaneswar", "Patna", "Guwahati"],
    }
    store_types = ["Flagship Mall", "High Street", "Express"]
    store_rows = []
    s_key = 1
    for region, cities in cities_by_region.items():
        for city in cities:
            for idx in range(3):
                store_rows.append(
                    {
                        "StoreKey": s_key,
                        "StoreCode": f"STR-{region[:1]}{s_key:03d}",
                        "StoreType": store_types[idx],
                        "City": city,
                        "Region": region,
                    }
                )
                s_key += 1
    dim_store = pd.DataFrame(store_rows)

    # 4. DimProduct (60 SKUs across 4 Categories with realistic INR prices & margin spreads)
    category_specs = [
        ("Apparel", ["Denim", "Ethnic", "Activewear"], 1200, 3800, (0.52, 0.60)),
        ("Home & Kitchen", ["Cookware", "Bedding", "Decor"], 900, 4500, (0.55, 0.62)),
        ("Electronics", ["Audio", "Wearables", "Accessories"], 2200, 12500, (0.68, 0.76)),
        ("FMCG", ["Beverages", "Personal Care", "Pantry"], 220, 950, (0.64, 0.72)),
    ]
    brands = ["Aurelia", "VoltEdge", "CasaBella", "PureHarvest", "UrbanThread", "NovaTech"]
    prod_rows = []
    p_key = 1
    for cat, subcats, p_min, p_max, cost_ratio_range in category_specs:
        for i in range(15):
            sub = subcats[i % len(subcats)]
            brand = brands[(p_key + i) % len(brands)]
            price = float(np.round(rng.uniform(p_min, p_max), 2))
            cost_ratio = float(rng.uniform(*cost_ratio_range))
            cost = float(np.round(price * cost_ratio, 2))
            prod_rows.append(
                {
                    "ProductKey": p_key,
                    "SKU": f"SKU-{p_key:04d}",
                    "Category": cat,
                    "Subcategory": sub,
                    "Brand": brand,
                    "BaseUnitPrice": price,
                    "BaseUnitCost": cost,
                }
            )
            p_key += 1
    dim_product = pd.DataFrame(prod_rows)

    # 5. DimSecurityMap (Regional Manager RLS Role Mapping)
    dim_security_map = pd.DataFrame(RLS_SECURITY_MAP)

    return {
        "DimDate": dim_date,
        "DimProduct": dim_product,
        "DimStore": dim_store,
        "DimPromotion": dim_promotion,
        "DimSecurityMap": dim_security_map,
    }


def generate_star_schema(
    n_rows: int = POS_ROWS,
    seed: int = RANDOM_STATE,
) -> dict[str, pd.DataFrame]:
    """Generate full 220,000-row FactSales Star Schema tables deterministically."""
    rng = np.random.default_rng(seed)
    dims = build_dimensions(seed=seed)

    dim_date = dims["DimDate"]
    dim_product = dims["DimProduct"]
    dim_store = dims["DimStore"]
    dim_promo = dims["DimPromotion"]

    # Traffic lift multiplier per PromotionKey creates realistic daily unit lift
    tx_mult_map = {1: 1.00, 2: 1.42, 3: 1.56, 4: 1.48, 5: 1.58}
    promo_discount_map = dict(zip(dim_promo["PromotionKey"], dim_promo["DiscountPct"]))

    day_weights = np.array(
        [
            tx_mult_map[pk] * (1.18 if w == 1 else 0.94)
            for pk, w in zip(dim_date["CalendarPromoKey"], dim_date["IsWeekend"])
        ]
    )
    day_probs = day_weights / day_weights.sum()

    # Sample day indices for 220,000 POS line items
    day_idx = rng.choice(len(dim_date), size=n_rows, p=day_probs)
    date_keys = dim_date["DateKey"].to_numpy()[day_idx]
    promo_keys = dim_date["CalendarPromoKey"].to_numpy()[day_idx]

    # Sample stores weighted by StoreType (Flagship > High Street > Express)
    store_weights = np.where(
        dim_store["StoreType"] == "Flagship Mall", 1.45,
        np.where(dim_store["StoreType"] == "High Street", 1.05, 0.65)
    )
    store_probs = store_weights / store_weights.sum()
    store_idx = rng.choice(len(dim_store), size=n_rows, p=store_probs)
    store_keys = dim_store["StoreKey"].to_numpy()[store_idx]

    # Product mix shifts slightly toward Apparel/Home on Bank/Festival promos
    # and toward Electronics/FMCG on Flash/Mega clearance
    prod_cats = dim_product["Category"].to_numpy()
    base_cat_w = np.where(prod_cats == "Apparel", 1.25, np.where(prod_cats == "Home & Kitchen", 1.15, 0.95))
    accretive_w = np.where(np.isin(prod_cats, ["Apparel", "Home & Kitchen"]), 1.65, 0.55)
    destructive_w = np.where(np.isin(prod_cats, ["Electronics", "FMCG"]), 1.75, 0.55)

    p_base = base_cat_w / base_cat_w.sum()
    p_acc = accretive_w / accretive_w.sum()
    p_dest = destructive_w / destructive_w.sum()

    prod_idx = np.empty(n_rows, dtype=int)
    m_base = promo_keys == 1
    m_acc = np.isin(promo_keys, [2, 3])
    m_dest = np.isin(promo_keys, [4, 5])
    prod_idx[m_base] = rng.choice(len(dim_product), size=int(m_base.sum()), p=p_base)
    prod_idx[m_acc] = rng.choice(len(dim_product), size=int(m_acc.sum()), p=p_acc)
    prod_idx[m_dest] = rng.choice(len(dim_product), size=int(m_dest.sum()), p=p_dest)

    product_keys = dim_product["ProductKey"].to_numpy()[prod_idx]
    unit_prices = dim_product["BaseUnitPrice"].to_numpy()[prod_idx]
    unit_costs = dim_product["BaseUnitCost"].to_numpy()[prod_idx]

    # UnitsSold boosted modestly during promotions
    base_units = rng.choice([1, 2, 3, 4], size=n_rows, p=[0.52, 0.28, 0.14, 0.06])
    promo_unit_bump = np.where(promo_keys == 1, 0, rng.binomial(1, 0.22, size=n_rows))
    units_sold = base_units + promo_unit_bump

    discount_pcts = np.array([promo_discount_map[k] for k in promo_keys])
    discount_amt = np.round(units_sold * unit_prices * discount_pcts, 2)

    fact_sales = pd.DataFrame(
        {
            "SalesKey": np.arange(1, n_rows + 1, dtype=int),
            "DateKey": date_keys,
            "ProductKey": product_keys,
            "StoreKey": store_keys,
            "PromotionKey": promo_keys,
            "UnitsSold": units_sold,
            "UnitPrice": unit_prices,
            "UnitCost": unit_costs,
            "DiscountAmt": discount_amt,
        }
    )

    # Drop helper calendar promo column from exported DimDate so Date grain stays clean
    dim_date_export = dim_date.drop(columns=["CalendarPromoKey"])

    return {
        "FactSales": fact_sales,
        "DimDate": dim_date_export,
        "DimProduct": dim_product.drop(columns=["BaseUnitPrice", "BaseUnitCost"]),
        "DimStore": dim_store,
        "DimPromotion": dim_promo,
        "DimSecurityMap": dims["DimSecurityMap"],
    }
