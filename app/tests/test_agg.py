import pandas as pd

from app.aggregations.aggregations import build_aggregations


def test_category_sales_aggregation() -> None:
    df = pd.DataFrame({
        "category_name": ["fitness", "fitness", "technology"],
        "market": ["usca", "usca", "europe"],
        "order_region": ["east", "east", "west"],
        "delivery_status": ["late delivery", "advance shipping", "late delivery"],
        "sales": [100.0, 200.0, 50.0],
        "order_profit_per_order": [20.0, 40.0, 10.0],
        "order_id": [1, 2, 3],
        "late_delivery_risk": [1, 0, 1],
        "days_for_shipping_real": [5, 2, 7],
        "days_for_shipment_scheduled": [3, 3, 4],
    })

    result = build_aggregations(df)["category_sales"]

    fitness_sales = result[result["category_name"] == "fitness"]["total_sales"].iloc[0]

    assert fitness_sales == 300.0


def test_delivery_risk_rate_aggregation() -> None:
    df = pd.DataFrame({
        "category_name": ["fitness", "fitness"],
        "market": ["usca", "usca"],
        "order_region": ["east", "east"],
        "delivery_status": ["late delivery", "late delivery"],
        "sales": [100.0, 200.0],
        "order_profit_per_order": [20.0, 40.0],
        "order_id": [1, 2],
        "late_delivery_risk": [1, 0],
        "days_for_shipping_real": [5, 3],
        "days_for_shipment_scheduled": [3, 3],
    })

    result = build_aggregations(df)["delivery_risk"]

    assert result.iloc[0]["late_risk_rate"] == 0.5
