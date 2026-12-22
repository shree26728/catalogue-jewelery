
from decimal import Decimal

from pydantic import AliasPath, BaseModel, ConfigDict, Field


# --------------------------------------------------
# INITIAL VARIANT CREATE SCHEMA
# --------------------------------------------------

class InitialVariantCreate(BaseModel):

    # Variant attributes are independent of product defaults.
    carat_id: int | None = Field(default=None, gt=0)
    color_id: int | None = Field(default=None, gt=0)
    size_id: int | None = Field(default=None, gt=0)
    style_id: int | None = Field(default=None, gt=0)

    # If omitted, product default weights will be used.
    gross_weight: Decimal | None = Field(default=None, gt=0)
    net_weight: Decimal | None = Field(default=None, gt=0)


# --------------------------------------------------
# PRODUCT CREATE SCHEMA
# --------------------------------------------------

class ProductCreate(BaseModel):

    # Product identification
    product_id: str = Field(
        min_length=1,
        max_length=50
    )

    # Master table references
    metal_id: int = Field(gt=0)
    project_id: int = Field(gt=0)
    product_type_id: int = Field(gt=0)

    category_id: int = Field(gt=0)
    subcategory_id: int = Field(gt=0)

    collection_id: int = Field(gt=0)
    subcollection_id: int = Field(gt=0)

    gender_id: int = Field(gt=0)
    uom_id: int = Field(gt=0)

    # Product default attributes
    default_carat_id: int | None = Field(default=None, gt=0)
    default_color_id: int | None = Field(default=None, gt=0)
    default_size_id: int | None = Field(default=None, gt=0)
    default_style_id: int | None = Field(default=None, gt=0)

    # Product default weights
    default_gross_weight: Decimal = Field(gt=0)
    default_net_weight: Decimal = Field(gt=0)

    # Initial variant
    # If omitted, applicable product defaults are used
    # for the initial variant.
    initial_variant: InitialVariantCreate | None = None

    # Other product details
    wastage: Decimal = Field(ge=0)

    keywords: list[str] = Field(
        default_factory=list
    )

    is_active: bool = True


# --------------------------------------------------
# PRODUCT VARIANT RESPONSE SCHEMA
# --------------------------------------------------

class ProductVariantResponse(BaseModel):
    carat_name: str | None = Field(default=None, validation_alias=AliasPath("carat", "name"))
    size_name: str | None = Field(default=None, validation_alias=AliasPath("size", "name"))
    color_name: str | None = Field(default=None, validation_alias=AliasPath("color", "name"))
    style_name: str | None = Field(default=None, validation_alias=AliasPath("style", "name"))
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: int
    product_id: int

    carat_id: int | None
    color_id: int | None
    size_id: int | None
    style_id: int | None

    gross_weight: Decimal
    net_weight: Decimal



# --------------------------------------------------
# PRODUCT RESPONSE SCHEMA
# --------------------------------------------------

class ProductResponse(BaseModel):
    category_name: str | None = Field(default=None, validation_alias=AliasPath("category", "name"))
    subcategory_name: str | None = Field(default=None, validation_alias=AliasPath("subcategory", "name"))
    metal_name: str | None = Field(default=None, validation_alias=AliasPath("metal", "name"))
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: int
    product_id: str

    # Master IDs
    metal_id: int
    project_id: int
    product_type_id: int

    category_id: int
    subcategory_id: int

    collection_id: int
    subcollection_id: int

    gender_id: int
    uom_id: int

    # Product default attributes
    default_carat_id: int | None
    default_color_id: int | None
    default_size_id: int | None
    default_style_id: int | None

    # Product default weights
    default_gross_weight: Decimal
    default_net_weight: Decimal

    # Other details
    wastage: Decimal
    keywords: list[str]
    is_active: bool

    # Variants
    variants: list[ProductVariantResponse]


from pydantic import BaseModel, ConfigDict
from decimal import Decimal


class DashboardCard(BaseModel):
    id: int
    code: str
    name: str
    product_count: int


class ProductDashboardResponse(BaseModel):
    total_products: int
    metals: list[DashboardCard]
    projects: list[DashboardCard]
    categories: list[DashboardCard]



class ProductDashboardItem(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: str

    metal_id: int
    metal_name: str

    project_id: int
    project_name: str

    category_id: int
    category_name: str

    subcategory_id: int
    subcategory_name: str

    default_gross_weight: Decimal
    default_net_weight: Decimal
    wastage: Decimal

    variant_count: int
    is_active: bool


class ProductDashboardPagination(BaseModel):
    page: int
    page_size: int
    total_records: int
    total_pages: int
    has_next: bool
    has_previous: bool


class ProductDashboardProductsResponse(BaseModel):
    pagination: ProductDashboardPagination
    products: list[ProductDashboardItem]
