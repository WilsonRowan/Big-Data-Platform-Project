from pprint import pprint

from app.cleaning.clean_data import transform_dataframe, validate_records
from app.db.mongo_client import get_db
from app.config import settings
import pandas as pd


def main() -> None:
    bad_record = {
        "type": "debit",
        "delivery_status": "late delivery",
        "late_delivery_risk": 7,
        "category_id": 73,
        "category_name": "sporting goods",
        "customer_id": 20755,
        "customer_segment": "consumer",
        "customer_country": "puerto rico",
        "department_id": 2,
        "department_name": "fitness",
        "market": "pacific asia",
        "order_region": "southeast asia",
        "order_country": "indonesia",
        "order_status": "complete",
        "order_date_dateorders": "not-a-date",
        "order_id": 77202,
        "order_customer_id": 20755,
        "sales": -327.75,
        "order_item_total": 314.64,
        "order_item_quantity": 0,
        "order_profit_per_order": 91.25,
        "days_for_shipping_real": 3,
        "days_for_shipment_scheduled": 4,
    }

    transformed = transform_dataframe(pd.DataFrame([bad_record]))
    valid_records, invalid_records = validate_records(transformed)

    db = get_db()
    if invalid_records:
        db[settings.bad_records_collection].insert_many(invalid_records)

    print("Reliability failure demo")
    print(f"Valid records: {len(valid_records)}")
    print(f"Invalid records captured: {len(invalid_records)}")
    print(f"Destination collection: {settings.bad_records_collection}")
    if invalid_records:
        pprint(invalid_records[0]["error"])


if __name__ == "__main__":
    main()
