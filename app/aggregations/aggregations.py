import pandas as pd

from app.config import settings
from app.db.mongo_client import get_db
from app.utils.logger import logger


def build_aggregations(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    df = df.copy()
    if "order_date_dateorders" in df.columns:
        df["order_month"] = pd.to_datetime(
            df["order_date_dateorders"],
            errors="coerce",
        ).dt.to_period("M").astype(str)
    else:
        df["order_month"] = "unknown"
    df["sales"] = pd.to_numeric(df["sales"], errors="coerce").fillna(0)
    df["order_profit_per_order"] = pd.to_numeric(
        df["order_profit_per_order"],
        errors="coerce"
    ).fillna(0)
    df["late_delivery_risk"] = pd.to_numeric(
        df["late_delivery_risk"],
        errors="coerce"
    ).fillna(0)
    df["days_for_shipping_real"] = pd.to_numeric(
        df["days_for_shipping_real"],
        errors="coerce"
    ).fillna(0)
    df["days_for_shipment_scheduled"] = pd.to_numeric(
        df["days_for_shipment_scheduled"],
        errors="coerce"
    ).fillna(0)

    category_sales = (
        df.groupby("category_name")
        .agg(
            total_sales=("sales", "sum"),
            avg_profit=("order_profit_per_order", "mean"),
            order_count=("order_id", "nunique")
        )
        .reset_index()
        .sort_values("total_sales", ascending=False)
    )

    region_sales = (
        df.groupby(["market", "order_region"])
        .agg(
            total_sales=("sales", "sum"),
            avg_order_value=("sales", "mean"),
            order_count=("order_id", "nunique")
        )
        .reset_index()
        .sort_values("total_sales", ascending=False)
    )

    delivery_risk = (
        df.groupby("delivery_status")
        .agg(
            total_orders=("order_id", "count"),
            late_risk_orders=("late_delivery_risk", "sum"),
            avg_shipping_days=("days_for_shipping_real", "mean"),
            avg_scheduled_days=("days_for_shipment_scheduled", "mean")
        )
        .reset_index()
    )

    delivery_risk["late_risk_rate"] = (
        delivery_risk["late_risk_orders"] / delivery_risk["total_orders"]
    )
    delivery_risk["shipping_delay_gap"] = (
        delivery_risk["avg_shipping_days"] - delivery_risk["avg_scheduled_days"]
    )

    category_monthly = (
        df.groupby(["order_month", "market", "order_region", "category_name"])
        .agg(
            total_sales=("sales", "sum"),
            avg_profit=("order_profit_per_order", "mean"),
            order_count=("order_id", "count"),
        )
        .reset_index()
        .sort_values(["order_month", "total_sales"], ascending=[True, False])
    )

    delivery_monthly = (
        df.groupby(["order_month", "market", "order_region", "delivery_status"])
        .agg(
            total_orders=("order_id", "count"),
            late_risk_orders=("late_delivery_risk", "sum"),
            avg_shipping_days=("days_for_shipping_real", "mean"),
            avg_scheduled_days=("days_for_shipment_scheduled", "mean"),
        )
        .reset_index()
    )
    delivery_monthly["late_risk_rate"] = (
        delivery_monthly["late_risk_orders"] / delivery_monthly["total_orders"]
    )
    delivery_monthly["shipping_delay_gap"] = (
        delivery_monthly["avg_shipping_days"] - delivery_monthly["avg_scheduled_days"]
    )

    return {
        "category_sales": category_sales,
        "region_sales": region_sales,
        "delivery_risk": delivery_risk,
        "category_monthly": category_monthly,
        "delivery_monthly": delivery_monthly,
    }


def run_aggregations() -> None:
    db = get_db()

    records = list(db[settings.clean_collection].find({}, {"_id": 0}))
    df = pd.DataFrame(records)

    logger.info("Starting aggregation process")
    aggregations = build_aggregations(df)

    db[settings.agg_category_collection].delete_many({})
    db[settings.agg_region_collection].delete_many({})
    db[settings.agg_delivery_collection].delete_many({})
    db[settings.agg_category_monthly_collection].delete_many({})
    db[settings.agg_delivery_monthly_collection].delete_many({})

    db[settings.agg_category_collection].insert_many(aggregations["category_sales"].to_dict("records"))
    db[settings.agg_region_collection].insert_many(aggregations["region_sales"].to_dict("records"))
    db[settings.agg_delivery_collection].insert_many(aggregations["delivery_risk"].to_dict("records"))
    db[settings.agg_category_monthly_collection].insert_many(aggregations["category_monthly"].to_dict("records"))
    db[settings.agg_delivery_monthly_collection].insert_many(aggregations["delivery_monthly"].to_dict("records"))

    db[settings.checkpoint_collection].update_one(
        {"stage": "aggregation"},
        {
            "$set": {
                "stage": "aggregation",
                "category_rows": len(aggregations["category_sales"]),
                "region_rows": len(aggregations["region_sales"]),
                "delivery_rows": len(aggregations["delivery_risk"]),
                "category_monthly_rows": len(aggregations["category_monthly"]),
                "delivery_monthly_rows": len(aggregations["delivery_monthly"]),
                "status": "complete",
            }
        },
        upsert=True,
    )

    logger.info("Aggregations saved to MongoDB")

    print("Aggregations saved:")
    print(f"- {settings.agg_category_collection}")
    print(f"- {settings.agg_region_collection}")
    print(f"- {settings.agg_delivery_collection}")
    print(f"- {settings.agg_category_monthly_collection}")
    print(f"- {settings.agg_delivery_monthly_collection}")
