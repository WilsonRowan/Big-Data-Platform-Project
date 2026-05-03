import pandas as pd
from pandas.api.types import is_object_dtype, is_string_dtype
from pydantic import ValidationError

from app.config import settings
from app.db.mongo_client import get_db
from app.models.schemas import DatacoRecord
from app.utils.logger import logger

NUMERIC_COLUMNS = [
    "days_for_shipping_real",
    "days_for_shipment_scheduled",
    "benefit_per_order",
    "sales_per_customer",
    "late_delivery_risk",
    "category_id",
    "customer_id",
    "department_id",
    "latitude",
    "longitude",
    "order_customer_id",
    "order_id",
    "order_item_cardprod_id",
    "order_item_discount",
    "order_item_discount_rate",
    "order_item_id",
    "order_item_product_price",
    "order_item_profit_ratio",
    "order_item_quantity",
    "sales",
    "order_item_total",
    "order_profit_per_order",
    "product_card_id",
    "product_category_id",
    "product_price",
    "product_status",
    "delivery_delay_days",
    "synthetic_batch",
]


def transform_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = (
        df.columns
        .str.strip()
        .str.lower()
        .str.replace(" ", "_")
        .str.replace("-", "_")
    )

    df = df.drop_duplicates()

    text_columns = [
        column
        for column in df.columns
        if is_object_dtype(df[column]) or is_string_dtype(df[column])
    ]
    for col in text_columns:
        df[col] = (
            df[col]
            .fillna("unknown")
            .astype(str)
            .str.strip()
            .str.lower()
            .replace({"": "unknown", "nan": "unknown", "none": "unknown"})
        )

    for col in NUMERIC_COLUMNS:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    if "order_date_dateorders" in df.columns:
        df["order_date_dateorders"] = pd.to_datetime(
            df["order_date_dateorders"],
            errors="coerce"
        )
        df["order_date_dateorders"] = df["order_date_dateorders"].astype(str)

    if "sales" in df.columns:
        df["high_value_order"] = df["sales"] >= 500
        df["sales_band"] = pd.cut(
            df["sales"],
            bins=[-0.01, 100, 500, float("inf")],
            labels=["low", "standard", "high"],
        ).astype(str)

    if "days_for_shipping_real" in df.columns and "days_for_shipment_scheduled" in df.columns:
        df["shipping_delay_days"] = (
            df["days_for_shipping_real"] - df["days_for_shipment_scheduled"]
        )
        df["is_delayed"] = df["shipping_delay_days"] > 0

    return df.fillna("unknown")


def validate_records(df: pd.DataFrame) -> tuple[list[dict], list[dict]]:
    valid_records: list[dict] = []
    invalid_records: list[dict] = []

    for record in df.to_dict(orient="records"):
        try:
            DatacoRecord(**record)
            valid_records.append(record)
        except ValidationError as error:
            invalid_records.append({
                "record": record,
                "error": str(error)
            })

    return valid_records, invalid_records


def clean_data() -> None:
    db = get_db()

    logger.info("Starting cleaning process")

    raw_records = list(db[settings.raw_collection].find({}, {"_id": 0}))
    df = pd.DataFrame(raw_records)

    original_count = len(df)
    transformed_df = transform_dataframe(df)
    valid_records, invalid_records = validate_records(transformed_df)

    db[settings.clean_collection].delete_many({})
    db[settings.bad_records_collection].delete_many({})

    if valid_records:
        db[settings.clean_collection].insert_many(valid_records)

    if invalid_records:
        db[settings.bad_records_collection].insert_many(invalid_records)

    db[settings.checkpoint_collection].update_one(
        {"stage": "cleaning"},
        {
            "$set": {
                "stage": "cleaning",
                "raw_rows": original_count,
                "clean_rows": len(valid_records),
                "invalid_rows": len(invalid_records),
                "status": "complete",
            }
        },
        upsert=True,
    )

    logger.info("Original rows: %s", original_count)
    logger.info("Clean rows inserted: %s", len(valid_records))
    logger.info("Invalid rows captured: %s", len(invalid_records))

    print(f"Original rows: {original_count}")
    print(f"Clean rows inserted: {len(valid_records)}")
    print(f"Invalid rows captured: {len(invalid_records)}")
