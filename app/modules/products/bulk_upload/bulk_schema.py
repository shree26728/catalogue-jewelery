
from pydantic import BaseModel, Field
from typing import Any


class BulkRowError(BaseModel):
    sheet: str
    row_number: int
    product_id: str | None = None
    column: str | None = None
    message: str


class BulkProductPreview(BaseModel):
    row_number: int
    product_id: str | None = None
    data: dict[str, Any]
    is_valid: bool
    errors: list[BulkRowError] = Field(default_factory=list)


class BulkVariantPreview(BaseModel):
    row_number: int
    product_id: str | None = None
    data: dict[str, Any]
    is_valid: bool
    errors: list[BulkRowError] = Field(default_factory=list)


class BulkPreviewResponse(BaseModel):
    total_products: int
    total_variants: int

    valid_products: int
    invalid_products: int

    valid_variants: int
    invalid_variants: int

    products: list[BulkProductPreview] = Field(default_factory=list)
    variants: list[BulkVariantPreview] = Field(default_factory=list)

    errors: list[BulkRowError] = Field(default_factory=list)


class BulkImportResponse(BaseModel):
    total_products: int
    imported_products: int
    failed_products: int

    total_variants: int
    imported_variants: int

    errors: list[BulkRowError] = Field(default_factory=list)
