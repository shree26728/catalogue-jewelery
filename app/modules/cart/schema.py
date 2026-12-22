from pydantic import field_validator, model_validator
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


# --------------------------------------------------
# CART VARIANT RESPONSE
# --------------------------------------------------

class CartVariantResponse(BaseModel):

    cart_item_id: int
    variant_id: int

    carat_id: int | None
    color_id: int | None
    size_id: int | None
    style_id: int | None

    gross_weight: Decimal
    net_weight: Decimal

    quantity: int
    remarks: str | None


# --------------------------------------------------
# CART PRODUCT RESPONSE
# --------------------------------------------------

class CartProductResponse(BaseModel):

    id: int
    product_id: str

    variants: list[CartVariantResponse] = Field(
        default_factory=list
    )


# --------------------------------------------------
# CART RESPONSE
# --------------------------------------------------

class CartResponse(BaseModel):

    id: UUID
    user_id: UUID

    products: list[CartProductResponse] = Field(
        default_factory=list
    )

    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

class CartItemCreate(BaseModel):
    from_wishlist: bool = False
    variant_id: int = Field(gt=0)
    quantity: int = Field(default=1, gt=0)
    remarks: str | None = Field(default=None, max_length=500)

    @field_validator("remarks")
    @classmethod
    def normalize_remarks(cls, value):
        if value is None:
            return None

        value = value.strip()
        return value if value else None


class CartItemUpdate(BaseModel):
    quantity: int | None = Field(default=None, gt=0)
    remarks: str | None = Field(default=None, max_length=500)

    @field_validator("remarks")
    @classmethod
    def normalize_remarks(cls, value):
        if value is None:
            return None

        value = value.strip()
        return value if value else None

    @model_validator(mode="after")
    def validate_update_fields(self):
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided.")

        return self
