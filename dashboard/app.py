import os

import altair as alt
import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv()


@st.cache_resource
def get_client() -> MongoClient:
    mongo_uri = os.getenv(
        "MONGO_URI",
        "mongodb://localhost:27017/?replicaSet=rs0&directConnection=true",
    )
    return MongoClient(mongo_uri)


@st.cache_data(ttl=60)
def load_collection(collection_name: str) -> pd.DataFrame:
    db_name = os.getenv("DB_NAME", "big_data_project")
    client = get_client()
    records = list(client[db_name][collection_name].find({}, {"_id": 0}))
    return pd.DataFrame(records)


def summarize_delivery(delivery: pd.DataFrame) -> pd.DataFrame:
    grouped = (
        delivery.groupby("delivery_status")
        .agg(
            total_orders=("total_orders", "sum"),
            late_risk_orders=("late_risk_orders", "sum"),
            shipping_days_weighted=("shipping_days_weighted", "sum"),
            scheduled_days_weighted=("scheduled_days_weighted", "sum"),
        )
        .reset_index()
    )
    grouped["late_risk_rate"] = grouped["late_risk_orders"] / grouped["total_orders"]
    grouped["avg_shipping_days"] = grouped["shipping_days_weighted"] / grouped["total_orders"]
    grouped["avg_scheduled_days"] = grouped["scheduled_days_weighted"] / grouped["total_orders"]
    grouped["shipping_delay_gap"] = grouped["avg_shipping_days"] - grouped["avg_scheduled_days"]
    grouped["late_risk_percent"] = grouped["late_risk_rate"] * 100
    return grouped.sort_values("shipping_delay_gap", ascending=False)


st.set_page_config(
    page_title="DataCo MongoDB Analytics",
    layout="wide",
)

st.title("DataCo MongoDB Analytics")

category_monthly_collection = os.getenv("AGG_CATEGORY_MONTHLY_COLLECTION", "agg_category_monthly")
delivery_monthly_collection = os.getenv("AGG_DELIVERY_MONTHLY_COLLECTION", "agg_delivery_monthly")

category_monthly = load_collection(category_monthly_collection)
delivery_monthly = load_collection(delivery_monthly_collection)

if category_monthly.empty or delivery_monthly.empty:
    st.warning("Monthly aggregate collections are empty. Run `python -m app.main` before opening the dashboard.")
    st.stop()

for column in ["total_sales", "avg_profit", "order_count"]:
    category_monthly[column] = pd.to_numeric(category_monthly[column], errors="coerce").fillna(0)

for column in [
    "total_orders",
    "late_risk_orders",
    "avg_shipping_days",
    "avg_scheduled_days",
    "late_risk_rate",
    "shipping_delay_gap",
]:
    delivery_monthly[column] = pd.to_numeric(delivery_monthly[column], errors="coerce").fillna(0)

delivery_monthly["shipping_days_weighted"] = (
    delivery_monthly["avg_shipping_days"] * delivery_monthly["total_orders"]
)
delivery_monthly["scheduled_days_weighted"] = (
    delivery_monthly["avg_scheduled_days"] * delivery_monthly["total_orders"]
)

months = sorted(category_monthly["order_month"].dropna().unique().tolist())
markets = sorted(category_monthly["market"].dropna().unique().tolist())

st.sidebar.header("Filters")
selected_markets = st.sidebar.multiselect("Markets", markets, default=markets)

available_regions = sorted(
    category_monthly[category_monthly["market"].isin(selected_markets)]["order_region"]
    .dropna()
    .unique()
    .tolist()
)
selected_regions = st.sidebar.multiselect("Regions", available_regions, default=available_regions)

start_month, end_month = st.sidebar.select_slider(
    "Time range",
    options=months,
    value=(months[0], months[-1]),
)

month_mask = category_monthly["order_month"].between(start_month, end_month)
base_category = category_monthly[
    month_mask
    & category_monthly["market"].isin(selected_markets)
    & category_monthly["order_region"].isin(selected_regions)
].copy()

category_rank = (
    base_category.groupby("category_name", as_index=False)["total_sales"]
    .sum()
    .sort_values("total_sales", ascending=False)
)

top_n = st.sidebar.slider("Top categories shown", min_value=5, max_value=25, value=10, step=5)
category_options = category_rank["category_name"].head(25).tolist()
selected_categories = st.sidebar.multiselect(
    "Category drill-down",
    category_options,
    default=category_options[: min(5, len(category_options))],
)

filtered_category = base_category
if selected_categories:
    filtered_category = filtered_category[
        filtered_category["category_name"].isin(selected_categories)
    ]

delivery_mask = delivery_monthly["order_month"].between(start_month, end_month)
filtered_delivery = delivery_monthly[
    delivery_mask
    & delivery_monthly["market"].isin(selected_markets)
    & delivery_monthly["order_region"].isin(selected_regions)
].copy()

sales_total = filtered_category["total_sales"].sum()
orders_total = filtered_category["order_count"].sum()
avg_order_value = sales_total / orders_total if orders_total else 0
delay_summary = summarize_delivery(filtered_delivery)
avg_delay_gap = (
    (delay_summary["shipping_delay_gap"] * delay_summary["total_orders"]).sum()
    / delay_summary["total_orders"].sum()
    if not delay_summary.empty and delay_summary["total_orders"].sum()
    else 0
)

metric_1, metric_2, metric_3, metric_4 = st.columns(4)
metric_1.metric("Filtered sales", f"${sales_total:,.0f}")
metric_2.metric("Filtered order rows", f"{orders_total:,.0f}")
metric_3.metric("Average order value", f"${avg_order_value:,.2f}")
metric_4.metric("Avg days off schedule", f"{avg_delay_gap:,.2f}")

left, right = st.columns(2)

with left:
    st.subheader("Which selected categories drive the most revenue?")
    top_categories = (
        filtered_category.groupby("category_name", as_index=False)
        .agg(total_sales=("total_sales", "sum"), order_count=("order_count", "sum"))
        .sort_values("total_sales", ascending=False)
        .head(top_n)
    )
    category_chart = (
        alt.Chart(top_categories)
        .mark_bar(color="#4fa3d9")
        .encode(
            x=alt.X("total_sales:Q", title="Total sales"),
            y=alt.Y("category_name:N", title="Category", sort="-x"),
            tooltip=[
                alt.Tooltip("category_name:N", title="Category"),
                alt.Tooltip("total_sales:Q", title="Total sales", format="$,.0f"),
                alt.Tooltip("order_count:Q", title="Order rows", format=","),
            ],
        )
    )
    st.altair_chart(category_chart.properties(height=320), use_container_width=True)

with right:
    st.subheader("Which regions generate the most filtered sales?")
    regional_view = (
        filtered_category.groupby(["market", "order_region"], as_index=False)
        .agg(total_sales=("total_sales", "sum"), order_count=("order_count", "sum"))
        .sort_values("total_sales", ascending=False)
        .head(20)
    )
    regional_view["region"] = regional_view["market"] + " / " + regional_view["order_region"]
    region_chart = (
        alt.Chart(regional_view)
        .mark_bar(color="#6fbe7d")
        .encode(
            x=alt.X("total_sales:Q", title="Total sales"),
            y=alt.Y("region:N", title="Market / region", sort="-x"),
            tooltip=[
                alt.Tooltip("region:N", title="Market / region"),
                alt.Tooltip("total_sales:Q", title="Total sales", format="$,.0f"),
                alt.Tooltip("order_count:Q", title="Order rows", format=","),
            ],
        )
    )
    st.altair_chart(region_chart.properties(height=320), use_container_width=True)

trend_left, trend_right = st.columns(2)

with trend_left:
    st.subheader("How are filtered sales trending over time?")
    monthly_trend = (
        filtered_category.groupby("order_month", as_index=False)
        .agg(total_sales=("total_sales", "sum"), order_count=("order_count", "sum"))
        .sort_values("order_month")
    )
    trend_chart = (
        alt.Chart(monthly_trend)
        .mark_line(point=True, color="#d68a45")
        .encode(
            x=alt.X("order_month:N", title="Month"),
            y=alt.Y("total_sales:Q", title="Total sales"),
            tooltip=[
                alt.Tooltip("order_month:N", title="Month"),
                alt.Tooltip("total_sales:Q", title="Total sales", format="$,.0f"),
                alt.Tooltip("order_count:Q", title="Order rows", format=","),
            ],
        )
    )
    st.altair_chart(trend_chart.properties(height=300), use_container_width=True)

with trend_right:
    st.subheader("Which delivery statuses run furthest ahead or behind schedule?")
    delivery_bars = (
        alt.Chart(delay_summary)
        .mark_bar(color="#b36ad8")
        .encode(
            x=alt.X("shipping_delay_gap:Q", title="Average days off schedule"),
            y=alt.Y("delivery_status:N", title="Delivery status", sort="-x"),
            tooltip=[
                alt.Tooltip("delivery_status:N", title="Delivery status"),
                alt.Tooltip("shipping_delay_gap:Q", title="Avg days off schedule", format=".2f"),
                alt.Tooltip("avg_shipping_days:Q", title="Avg actual days", format=".2f"),
                alt.Tooltip("avg_scheduled_days:Q", title="Avg scheduled days", format=".2f"),
                alt.Tooltip("late_risk_percent:Q", title="Late risk %", format=".1f"),
                alt.Tooltip("total_orders:Q", title="Order rows", format=","),
            ],
        )
    )
    st.altair_chart(delivery_bars.properties(height=300), use_container_width=True)

with st.expander("Filtered aggregate drill-down"):
    st.write("Category-month aggregate", filtered_category.head(100))
    st.write("Delivery-month aggregate", delay_summary)
