from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class DatacoRecord(BaseModel):
    model_config = ConfigDict(extra="allow")

    type: str
    delivery_status: str
    late_delivery_risk: int = Field(ge=0, le=1)

    category_id: int
    category_name: str

    customer_id: int
    customer_segment: str
    customer_country: str

    department_id: int
    department_name: str

    market: str
    order_region: str
    order_country: str
    order_status: str

    order_date_dateorders: str
    order_id: int
    order_customer_id: int

    sales: float = Field(ge=0)
    order_item_total: float = Field(ge=0)
    order_item_quantity: int = Field(ge=1)
    order_profit_per_order: float

    days_for_shipping_real: float = Field(ge=0)
    days_for_shipment_scheduled: float = Field(ge=0)

    benefit_per_order: Optional[float] = None
    sales_per_customer: Optional[float] = None

    customer_city: Optional[str] = None
    customer_email: Optional[str] = None
    customer_fname: Optional[str] = None
    customer_lname: Optional[str] = None
    customer_password: Optional[str] = None
    customer_state: Optional[str] = None
    customer_street: Optional[str] = None
    customer_zipcode: Optional[str | float] = None

    latitude: Optional[float] = None
    longitude: Optional[float] = None

    order_city: Optional[str] = None
    order_item_cardprod_id: Optional[int] = None
    order_item_discount: Optional[float] = Field(default=None, ge=0)
    order_item_discount_rate: Optional[float] = Field(default=None, ge=0, le=1)
    order_item_id: Optional[int] = None
    order_item_product_price: Optional[float] = Field(default=None, ge=0)
    order_item_profit_ratio: Optional[float] = None
    order_state: Optional[str] = None
    order_zipcode: Optional[str | float] = None

    product_card_id: Optional[int] = None
    product_category_id: Optional[int] = None
    product_description: Optional[str] = None
    product_image: Optional[str] = None
    product_name: Optional[str] = None
    product_price: Optional[float] = Field(default=None, ge=0)
    product_status: Optional[int] = None

    shipping_date_dateorders: Optional[str] = None
    shipping_mode: Optional[str] = None
    delivery_delay_days: Optional[float] = None
    is_delayed: Optional[bool] = None
    synthetic_batch: Optional[int] = None

    high_value_order: Optional[bool] = None
    shipping_delay_days: Optional[float] = None
    sales_band: Optional[str] = None

    @field_validator(
        "type",
        "delivery_status",
        "category_name",
        "customer_segment",
        "customer_country",
        "department_name",
        "market",
        "order_region",
        "order_country",
        "order_status",
        mode="before",
    )
    @classmethod
    def non_empty_text(cls, value: object) -> object:
        if value is None or str(value).strip() == "":
            raise ValueError("required text field cannot be empty")
        return value
