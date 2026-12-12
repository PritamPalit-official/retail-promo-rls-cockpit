"""Interactive Streamlit PL-300 Retail Margin, Promo Cannibalization & Dynamic RLS Cockpit."""

from __future__ import annotations

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from retailkit.config import DATA_EXPORT_DIR, RLS_SECURITY_MAP
from retailkit.engine import evaluate_retail_star_schema
from retailkit.simulate import generate_star_schema


st.set_page_config(
    page_title="Retail Promo Cannibalization & RLS Cockpit",
    page_icon="🛒",
    layout="wide",
)


@st.cache_resource(show_spinner="Loading 220,000-row Star Schema tables...")
def load_tables():
    fact_path = DATA_EXPORT_DIR / "FactSales.csv"
    if fact_path.exists():
        return {
            name: pd.read_csv(DATA_EXPORT_DIR / f"{name}.csv")
            for name in ["FactSales", "DimDate", "DimProduct", "DimStore", "DimPromotion", "DimSecurityMap"]
        }
    return generate_star_schema()


tables = load_tables()

st.title("🛒 Multi-Region Retail Margin, Promo Cannibalization & Dynamic RLS Cockpit")

with st.sidebar:
    st.header("🔐 Row-Level Security (`View As Role`)")
    role_options = ["HQ Executive (All Regions)"] + [
        f"{m['ManagerName']} — {m['AssignedRegion']} ({m['ManagerEmail']})" for m in RLS_SECURITY_MAP
    ]
    selected_role = st.selectbox("USERPRINCIPALNAME() Context", role_options)
    mgr_email = None
    if selected_role != "HQ Executive (All Regions)":
        mgr_email = selected_role.split("(")[-1].rstrip(")")

    st.header("🎛️ Dynamic Field Parameter")
    kpi_choice = st.radio(
        "Switch All Visuals Between:",
        ["Net Revenue (INR)", "Gross Margin (INR)", "Margin %"],
        index=1,
    )

res = evaluate_retail_star_schema(tables, manager_email=mgr_email)
ov = res["overall"]
promo_df = res["promo_table"]

st.caption(
    f"Active Security Context: **`{mgr_email or 'All Regions (HQ Admin)'}`** | "
    f"Transactions Visible: **{int(ov['transactions']):,}** | "
    f"Selected Field Parameter: **{kpi_choice}**"
)

k1, k2, k3, k4 = st.columns(4)
k1.metric("Net Revenue", f"₹{ov['net_revenue'] / 1e6:,.2f}M", f"Discounts: ₹{ov['total_discount'] / 1e6:,.2f}M")
k2.metric("Gross Margin (INR)", f"₹{ov['gross_margin'] / 1e6:,.2f}M", f"{ov['margin_pct']:.2f}% Margin Rate")
k3.metric("Units Sold", f"{int(ov['total_units']):,}", f"Across {int(ov['active_days'])} active days")
destructive_cnt = int((promo_df["promo_roi_verdict"] == "Margin-Destructive Promo").sum())
k4.metric("Margin-Destructive Tiers", f"{destructive_cnt} Campaigns", "Flagged via Baseline Daily Margin")

col_map = {
    "Net Revenue (INR)": ("net_revenue", "₹ Net Revenue", 1e6, "₹M"),
    "Gross Margin (INR)": ("gross_margin", "₹ Gross Margin", 1e6, "₹M"),
    "Margin %": ("margin_pct", "Gross Margin %", 1.0, "%"),
}
metric_col, metric_label, scale_div, unit_lbl = col_map[kpi_choice]

t1, t2, t3 = st.tabs([
    "🏷️ Promo Cannibalization & Verdict",
    "🗺️ Regional RLS & Category Performance",
    "📅 Monthly Field-Parameter Trend",
])

with t1:
    st.subheader("Baseline Daily Velocity vs. Promotional Margin Verdict")
    st.dataframe(promo_df, use_container_width=True, hide_index=True)

with t2:
    c1, c2 = st.columns(2)
    with c1:
        st.markdown(f"**{metric_label} by Region (Filtered by RLS)**")
        reg_df = res["region_table"]
        fig_r, ax_r = plt.subplots(figsize=(6, 3.6))
        ax_r.bar(reg_df["Region"], reg_df[metric_col] / scale_div, color="#1d4ed8")
        ax_r.set_ylabel(f"{metric_label} ({unit_lbl})")
        st.pyplot(fig_r)
    with c2:
        st.markdown(f"**{metric_label} by Category**")
        cat_df = res["category_table"]
        fig_c, ax_c = plt.subplots(figsize=(6, 3.6))
        ax_c.bar(cat_df["Category"], cat_df[metric_col] / scale_div, color="#0f766e")
        ax_c.set_ylabel(f"{metric_label} ({unit_lbl})")
        st.pyplot(fig_c)

with t3:
    mon_df = res["monthly_table"]
    fig_m, ax_m = plt.subplots(figsize=(11, 3.8))
    ax_m.plot(mon_df["Month"], mon_df[metric_col] / scale_div, marker="o", linewidth=2.3, color="#b91c1c")
    ax_m.set_title(f"Monthly {metric_label} Trend ({unit_lbl})")
    ax_m.tick_params(axis="x", rotation=35)
    st.pyplot(fig_m)
