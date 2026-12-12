"""End-to-end pipeline exporting 220k Star Schema CSVs, Star Schema PNG, charts & JSON."""

from __future__ import annotations

import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from .config import (
    ASSETS_DIR,
    DATA_EXPORT_DIR,
    DOCS_DIR,
    IMAGES_DIR,
    SNAPSHOT_JSON,
    STAR_SCHEMA_PNG,
)
from .engine import evaluate_retail_star_schema
from .simulate import generate_star_schema


def _draw_star_schema_diagram(out_path: Path) -> None:
    """Render clean enterprise 1:* Star Schema & USERPRINCIPALNAME RLS bridge diagram."""
    fig, ax = plt.subplots(figsize=(13.5, 7.2), dpi=180)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")

    def draw_table(x, y, w, h, title, fields, header_color="#1e3a8a", fill="#f8fafc"):
        box = mpatches.FancyBboxPatch(
            (x, y), w, h, boxstyle="round,pad=0.6", facecolor=fill, edgecolor=header_color, linewidth=1.8
        )
        ax.add_patch(box)
        hdr = mpatches.FancyBboxPatch(
            (x, y + h - 6.5), w, 6.5, boxstyle="round,pad=0.3", facecolor=header_color, edgecolor=header_color
        )
        ax.add_patch(hdr)
        ax.text(x + w / 2, y + h - 3.3, title, ha="center", va="center", color="white", fontweight="bold", fontsize=10)
        for idx, fld in enumerate(fields):
            ax.text(x + 1.5, y + h - 10.2 - idx * 3.8, fld, ha="left", va="center", fontsize=8.5, color="#1f2937")

    # Central Fact Table
    draw_table(
        35, 30, 30, 38,
        "FactSales (220,000 rows)",
        [
            "PK  SalesKey",
            "FK  DateKey  -> DimDate",
            "FK  ProductKey -> DimProduct",
            "FK  StoreKey -> DimStore",
            "FK  PromotionKey -> DimPromotion",
            "--- UnitsSold, UnitPrice",
            "--- UnitCost, DiscountAmt",
        ],
        header_color="#b91c1c",
        fill="#fff1f2",
    )

    # Dimensions
    draw_table(4, 62, 23, 28, "DimDate (365d)", ["PK  DateKey", "    Date, Month, Quarter", "    DayOfWeek, IsWeekend"], "#1d4ed8")
    draw_table(4, 10, 23, 28, "DimProduct (60 SKUs)", ["PK  ProductKey", "    Category, Subcategory", "    Brand, SKU"], "#1d4ed8")
    draw_table(73, 62, 23, 28, "DimPromotion (5 Tiers)", ["PK  PromotionKey", "    PromoCode, PromoType", "    DiscountPct"], "#0f766e")
    draw_table(73, 30, 23, 25, "DimStore (48 Stores)", ["PK  StoreKey", "    StoreCode, StoreType", "    City, Region"], "#1d4ed8")
    draw_table(73, 2, 23, 19, "DimSecurityMap (RLS)", ["PK  SecurityKey", "    ManagerEmail (UPN)", "    AssignedRegion -> Region"], "#6d28d9", "#f5f3ff")

    # Relationship arrows (Single-direction 1 -> *)
    arrows = [
        ((27, 74), (35, 58), "1:*"),
        ((27, 25), (35, 42), "1:*"),
        ((73, 74), (65, 58), "1:*"),
        ((73, 42), (65, 46), "1:*"),
        ((84.5, 21.8), (84.5, 29.2), "1:* RLS"),
    ]
    for (x1, y1), (x2, y2), lbl in arrows:
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops={"arrowstyle": "->", "lw": 1.8, "color": "#334155"})
        tx = (x1 + x2) / 2 + (3.6 if "RLS" in lbl else 0.0)
        ty = (y1 + y2) / 2 + (0.0 if "RLS" in lbl else 1.8)
        ax.text(tx, ty, lbl, ha="center", va="center", fontsize=8.5, fontweight="bold", color="#334155")

    ax.text(50, 96, "Enterprise PL-300 Retail Star Schema & Dynamic Row-Level Security (RLS)", ha="center", va="center", fontsize=13, fontweight="bold", color="#0f172a")
    plt.tight_layout()
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def _plot_promo_cannibalization(promo_df: pd.DataFrame, out_path: Path) -> None:
    """Plot Promo Daily Unit Lift % vs. Margin Erosion vs. Expected Baseline."""
    sns.set_theme(style="whitegrid")
    df_p = promo_df[promo_df["PromoType"] != "No Promo"].copy()
    x_pos = np.arange(len(df_p))

    fig, axes = plt.subplots(1, 2, figsize=(13.8, 5.2), dpi=180)
    bar_colors = ["#0f766e" if v == "Accretive Promo" else "#dc2626" for v in df_p["promo_roi_verdict"]]

    axes[0].bar(x_pos, df_p["promo_unit_lift_pct"], color=bar_colors, alpha=0.88)
    for i, val in enumerate(df_p["promo_unit_lift_pct"]):
        axes[0].text(i, val + 1.2, f"+{val:.1f}%", ha="center", va="bottom", fontsize=9, fontweight="bold")
    axes[0].set_xticks(x_pos)
    axes[0].set_xticklabels(df_p["PromoType"], rotation=18, ha="right", fontsize=8.5)
    axes[0].set_ylim(0, df_p["promo_unit_lift_pct"].max() * 1.22)
    axes[0].set_title("Promo Volume Vanity: Daily Unit Velocity Lift (%)", fontweight="bold")
    axes[0].set_ylabel("Daily Units Lift vs. Non-Promo (%)")

    margin_m = df_p["margin_vs_baseline"] / 1e6
    axes[1].bar(x_pos, margin_m, color=bar_colors, alpha=0.88)
    axes[1].axhline(0, color="#111827", linewidth=1.2)
    for i, (mval, verdict) in enumerate(zip(margin_m, df_p["promo_roi_verdict"])):
        offset = 1.1 if mval >= 0 else -1.8
        va = "bottom" if mval >= 0 else "top"
        tag = "Accretive" if "Accretive" in verdict else "Destructive"
        axes[1].text(i, mval + offset, f"₹{mval:+.1f}M\n({tag})", ha="center", va=va, fontsize=8.5, fontweight="bold")
    axes[1].set_xticks(x_pos)
    axes[1].set_xticklabels(df_p["PromoType"], rotation=18, ha="right", fontsize=8.5)
    axes[1].set_ylim(margin_m.min() * 1.28, max(margin_m.max() * 1.72, 18.0))
    axes[1].set_title("True Promo ROI: Incremental Gross Margin vs. Baseline (INR Millions)", fontweight="bold")
    axes[1].set_ylabel("Gross Margin vs. Expected Baseline (₹M)")

    plt.tight_layout()
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def _plot_region_category(region_df: pd.DataFrame, cat_df: pd.DataFrame, out_path: Path) -> None:
    """Plot Regional Manager RLS territories and SKU category margin %."""
    sns.set_theme(style="whitegrid")
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 4.9), dpi=180)

    r_ord = region_df.sort_values("gross_margin", ascending=True)
    axes[0].barh(r_ord["Region"], r_ord["gross_margin"] / 1e6, color="#1d4ed8", alpha=0.88)
    for i, (gm, mp) in enumerate(zip(r_ord["gross_margin"] / 1e6, r_ord["margin_pct"])):
        axes[0].text(gm + 0.6, i, f"₹{gm:.1f}M ({mp:.1f}%)", va="center", fontsize=8.8)
    axes[0].set_xlim(0, (r_ord["gross_margin"].max() / 1e6) * 1.32)
    axes[0].set_title("RLS Territory Gross Margin (₹M & Margin %)", fontweight="bold")
    axes[0].set_xlabel("Gross Margin (₹ Millions)")

    c_ord = cat_df.sort_values("margin_pct", ascending=True)
    axes[1].barh(c_ord["Category"], c_ord["margin_pct"], color="#0f766e", alpha=0.88)
    for i, (mp, gm) in enumerate(zip(c_ord["margin_pct"], c_ord["gross_margin"] / 1e6)):
        axes[1].text(mp + 0.5, i, f"{mp:.1f}% (₹{gm:.1f}M)", va="center", fontsize=8.8)
    axes[1].set_xlim(0, c_ord["margin_pct"].max() * 1.32)
    axes[1].set_title("Product Category Margin % vs. Profit Contribution", fontweight="bold")
    axes[1].set_xlabel("Gross Margin (%)")

    plt.tight_layout()
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def _plot_field_parameter_monthly(monthly_df: pd.DataFrame, out_path: Path) -> None:
    """Plot monthly KPIs mirroring the 3 Field Parameter metrics (Net Rev, Gross Margin, Margin %)."""
    sns.set_theme(style="whitegrid")
    fig, ax1 = plt.subplots(figsize=(11.5, 4.8), dpi=180)

    months = monthly_df["Month"]
    ax1.bar(months, monthly_df["net_revenue"] / 1e6, color="#93c5fd", label="Net Revenue (₹M)")
    ax1.plot(months, monthly_df["gross_margin"] / 1e6, color="#1e3a8a", marker="o", linewidth=2.3, label="Gross Margin (₹M)")
    ax1.set_ylabel("INR (Millions)")
    ax1.tick_params(axis="x", rotation=35)

    ax2 = ax1.twinx()
    ax2.plot(months, monthly_df["margin_pct"], color="#dc2626", marker="s", linestyle="--", linewidth=2.0, label="Margin %")
    ax2.set_ylabel("Gross Margin (%)", color="#dc2626")
    ax2.grid(False)

    l1, lb1 = ax1.get_legend_handles_labels()
    l2, lb2 = ax2.get_legend_handles_labels()
    ax1.set_ylim(0, monthly_df["net_revenue"].max() / 1e6 * 1.18)
    ax1.legend(l1 + l2, lb1 + lb2, bbox_to_anchor=(0.5, 1.01), loc="lower center", ncol=3, frameon=True)
    ax1.set_title("Field Parameter Monthly View: Net Revenue, Gross Margin (₹M) & Margin %", fontweight="bold", pad=28)

    plt.tight_layout()
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def run_pipeline() -> dict:
    """Generate 220k Star Schema CSVs, run full & RLS evaluations, save diagrams & JSON."""
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    DATA_EXPORT_DIR.mkdir(parents=True, exist_ok=True)

    tables = generate_star_schema()
    for tbl_name, df in tables.items():
        df.to_csv(DATA_EXPORT_DIR / f"{tbl_name}.csv", index=False)

    hq_eval = evaluate_retail_star_schema(tables, manager_email=None)
    # Test RLS for South manager (Karthik Rajan) as reproducible verification
    south_rls = evaluate_retail_star_schema(tables, manager_email="karthik.rajan@retailcorp.in")

    _draw_star_schema_diagram(STAR_SCHEMA_PNG)
    _plot_promo_cannibalization(hq_eval["promo_table"], IMAGES_DIR / "promo_margin_cannibalization.png")
    _plot_region_category(hq_eval["region_table"], hq_eval["category_table"], IMAGES_DIR / "region_category_margin.png")
    _plot_field_parameter_monthly(hq_eval["monthly_table"], IMAGES_DIR / "field_parameter_kpi_trend.png")

    snapshot = {
        "total_fact_rows": int(len(tables["FactSales"])),
        "dimension_counts": {k: int(len(v)) for k, v in tables.items() if k != "FactSales"},
        "overall_hq": {k: (int(v) if isinstance(v, (np.integer, int)) else float(v)) for k, v in hq_eval["overall"].items()},
        "promo_roi_summary": hq_eval["promo_table"].to_dict(orient="records"),
        "region_summary": hq_eval["region_table"].to_dict(orient="records"),
        "category_summary": hq_eval["category_table"].to_dict(orient="records"),
        "rls_verification_south": {
            "manager_email": "karthik.rajan@retailcorp.in",
            "regions_visible": list(south_rls["region_table"]["Region"]),
            "overall": {k: (int(v) if isinstance(v, (np.integer, int)) else float(v)) for k, v in south_rls["overall"].items()},
        },
    }

    with open(SNAPSHOT_JSON, "w", encoding="utf-8") as f:
        json.dump(snapshot, f, indent=2)

    return snapshot


if __name__ == "__main__":
    res = run_pipeline()
    ov = res["overall_hq"]
    print(f"FactSales Rows: {res['total_fact_rows']:,} | Net Revenue: INR {ov['net_revenue']:,.2f} | Gross Margin: INR {ov['gross_margin']:,.2f} ({ov['margin_pct']}%)")
    for p in res["promo_roi_summary"]:
        print(f"  {p['PromoType']:24s} | Lift: {p['promo_unit_lift_pct']:+6.2f}% | Margin vs Base: INR {p['margin_vs_baseline']:+14,.2f} | {p['promo_roi_verdict']}")
