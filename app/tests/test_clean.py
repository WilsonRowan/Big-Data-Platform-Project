import pandas as pd

from app.cleaning.clean_data import transform_dataframe, validate_records


def test_cleaning_removes_duplicates_and_adds_business_fields() -> None:
    df = pd.DataFrame({
        "Type": [" DEBIT ", " DEBIT "],
        "Delivery Status": ["Late delivery", "Late delivery"],
        "Late Delivery Risk": [1, 1],
        "Category Id": [10, 10],
        "Category Name": [" Sporting Goods ", " Sporting Goods "],
        "Customer Id": [123, 123],
        "Customer Segment": ["Consumer", "Consumer"],
        "Customer Country": ["USA", "USA"],
        "Department Id": [5, 5],
        "Department Name": ["Fitness", "Fitness"],
        "Market": ["USCA", "USCA"],
        "Order Region": ["East", "East"],
        "Order Country": ["USA", "USA"],
        "Order Status": ["COMPLETE", "COMPLETE"],
        "Order Date DateOrders": ["2024-01-01", "2024-01-01"],
        "Order Id": [1, 1],
        "Order Customer Id": [123, 123],
        "Sales": [600.0, 600.0],
        "Order Item Total": [600.0, 600.0],
        "Order Item Quantity": [1, 1],
        "Order Profit Per Order": [90.0, 90.0],
        "Days For Shipping Real": [5, 5],
        "Days For Shipment Scheduled": [3, 3],
    })

    cleaned = transform_dataframe(df)

    assert len(cleaned) == 1
    assert cleaned.iloc[0]["category_name"] == "sporting goods"
    assert bool(cleaned.iloc[0]["high_value_order"]) is True
    assert cleaned.iloc[0]["shipping_delay_days"] == 2


def test_validation_captures_bad_records() -> None:
    df = pd.DataFrame({
        "type": ["debit"],
        "delivery_status": ["late delivery"],
        "late_delivery_risk": [3],
        "category_id": [10],
        "category_name": ["sporting goods"],
        "customer_id": [123],
        "customer_segment": ["consumer"],
        "customer_country": ["usa"],
        "department_id": [5],
        "department_name": ["fitness"],
        "market": ["usca"],
        "order_region": ["east"],
        "order_country": ["usa"],
        "order_status": ["complete"],
        "order_date_dateorders": ["2024-01-01"],
        "order_id": [1],
        "order_customer_id": [123],
        "sales": [100.0],
        "order_item_total": [100.0],
        "order_item_quantity": [1],
        "order_profit_per_order": [10.0],
        "days_for_shipping_real": [3],
        "days_for_shipment_scheduled": [2],
    })

    valid_records, invalid_records = validate_records(df)

    assert valid_records == []
    assert len(invalid_records) == 1
