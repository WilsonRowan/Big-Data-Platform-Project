from app.models.schemas import DatacoRecord

def test_valid_dataco_schema() -> None:
    record = DatacoRecord(
        type="debit",
        days_for_shipping_real=3,
        days_for_shipment_scheduled=2,
        benefit_per_order=25.5,
        sales_per_customer=200.0,
        delivery_status="late delivery",
        late_delivery_risk=1,
        category_id=10,
        category_name="sporting goods",
        customer_city="new york",
        customer_country="usa",
        customer_email="test@example.com",
        customer_id=123,
        customer_segment="consumer",
        department_id=5,
        department_name="fitness",
        latitude=40.7,
        longitude=-74.0,
        market="usca",
        order_city="new york",
        order_country="usa",
        order_customer_id=123,
        order_date_dateorders="2024-01-01",
        order_id=999,
        sales=200.0,
        order_item_total=200.0,
        order_item_quantity=1,
        order_profit_per_order=50.0,
        order_region="east",
        order_status="complete"
    )

    assert record.sales == 200.0
    assert record.category_name == "sporting goods"
