
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from typing import Annotated


Remarks = Annotated[str, StringConstraints(max_length=500)]


class OrderCreate(BaseModel):
    common_remarks: Remarks | None = None


class OrderStatusUpdate(BaseModel):
    status: str = Field(
        ...,
        min_length=1,
        max_length=30,
    )
    remarks: str | None = None


class OrderItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    product_id: int | None
    variant_id: int | None
    product_code: str
    variant_snapshot: dict
    quantity: int
    gross_weight: Decimal
    net_weight: Decimal
    remarks: str | None
    created_at: datetime


class OrderStatusHistoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    old_status: str | None
    new_status: str
    changed_by: UUID | None
    remarks: str | None
    created_at: datetime


class OrderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    order_number: str
    user_id: UUID
    shop_id: UUID
    status: str
    total_items: int
    total_gross_weight: Decimal
    total_net_weight: Decimal
    common_remarks: str | None
    created_at: datetime
    updated_at: datetime


class OrderDetailResponse(OrderResponse):
    items: list[OrderItemResponse]
    status_history: list[OrderStatusHistoryResponse]


class OrderListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    orders: list[OrderResponse]
