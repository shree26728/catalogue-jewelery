
from fastapi import (
    APIRouter,
    Depends,
    UploadFile,
    File,
    HTTPException,
    Query,
)

from sqlalchemy.orm import Session

from app.database import get_db

from app.modules.products.product_service import (
    create_product,
    get_products,
    get_product_by_id,
    get_product_dashboard,
    get_dashboard_products,
)

from app.modules.products.product_schema import (
    ProductCreate,
    ProductResponse,
    ProductDashboardResponse,
    ProductDashboardProductsResponse,
)

from app.modules.products.bulk_upload.bulk_schema import (
    BulkPreviewResponse,
)

from app.modules.products.bulk_upload.bulk_validation import (
    validate_bulk_workbook,
)

from app.modules.users.dependencies import require_roles
from app.modules.users.models import User


# --------------------------------------------------
# ROUTER DECLARATION
# --------------------------------------------------

router = APIRouter(
    prefix="/api/products",
    tags=["Products"]
)


# --------------------------------------------------
# PRODUCT DASHBOARD SUMMARY
# OWNER, SHOP_ADMIN, STAFF
# --------------------------------------------------

@router.get(
    "/dashboard",
    response_model=ProductDashboardResponse,
)
def product_dashboard(
    metal_id: int | None = Query(None, ge=1),
    project_id: int | None = Query(None, ge=1),

    db: Session = Depends(get_db),

    current_user: User = Depends(
        require_roles("OWNER", "SHOP_ADMIN", "STAFF")
    ),
):
    return get_product_dashboard(
        db=db,
        metal_id=metal_id,
        project_id=project_id,
    )


# --------------------------------------------------
# PRODUCT DASHBOARD - PAGINATED PRODUCTS
# OWNER, SHOP_ADMIN, STAFF
# --------------------------------------------------

@router.get(
    "/dashboard/products",
    response_model=ProductDashboardProductsResponse,
)
def product_dashboard_products(
    metal_id: int | None = Query(None, ge=1),
    project_id: int | None = Query(None, ge=1),
    category_id: int | None = Query(None, ge=1),

    search: str | None = Query(None),

    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),

    db: Session = Depends(get_db),

    current_user: User = Depends(
        require_roles("OWNER", "SHOP_ADMIN", "STAFF")
    ),
):
    return get_dashboard_products(
        db=db,
        metal_id=metal_id,
        project_id=project_id,
        category_id=category_id,
        search=search,
        page=page,
        page_size=page_size,
    )


# --------------------------------------------------
# GET PRODUCT CATALOGUE
# OWNER, SHOP_ADMIN, STAFF
# --------------------------------------------------

@router.get("/", response_model=list[ProductResponse])
def list_products(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),

    db: Session = Depends(get_db),

    current_user: User = Depends(
        require_roles("OWNER", "SHOP_ADMIN", "STAFF")
    ),
):
    return get_products(
        db=db,
        skip=skip,
        limit=limit,
    )


# --------------------------------------------------
# BULK UPLOAD PREVIEW
# OWNER ONLY
# --------------------------------------------------

@router.post("/preview", response_model=BulkPreviewResponse)
def preview_product_bulk_upload(
    file: UploadFile = File(...),

    db: Session = Depends(get_db),

    current_user: User = Depends(
        require_roles("OWNER")
    ),
):
    if not file.filename or not file.filename.lower().endswith(".xlsx"):
        raise HTTPException(
            status_code=400,
            detail="Only .xlsx Excel files are supported."
        )

    file_content = file.file.read()

    if not file_content:
        raise HTTPException(
            status_code=400,
            detail="Uploaded Excel file is empty."
        )

    result = validate_bulk_workbook(db, file_content)

    valid_products = sum(
        1 for product in result["products"]
        if product["is_valid"]
    )

    invalid_products = (
        result["total_products"] - valid_products
    )

    valid_variants = sum(
        1 for variant in result["variants"]
        if not variant["errors"]
    )

    invalid_variants = (
        result["total_variants"] - valid_variants
    )

    return BulkPreviewResponse(
        total_products=result["total_products"],
        total_variants=result["total_variants"],
        valid_products=valid_products,
        invalid_products=invalid_products,
        valid_variants=valid_variants,
        invalid_variants=invalid_variants,
        errors=result["errors"]
    )


# --------------------------------------------------
# GET PRODUCT BY DATABASE ID
# OWNER, SHOP_ADMIN, STAFF
# --------------------------------------------------

@router.get("/{product_db_id}", response_model=ProductResponse)
def retrieve_product(
    product_db_id: int,

    db: Session = Depends(get_db),

    current_user: User = Depends(
        require_roles("OWNER", "SHOP_ADMIN", "STAFF")
    ),
):
    return get_product_by_id(
        db=db,
        product_db_id=product_db_id,
    )


# --------------------------------------------------
# CREATE PRODUCT
# OWNER ONLY
# --------------------------------------------------

@router.post("/", response_model=ProductResponse)
def add_product(
    data: ProductCreate,

    db: Session = Depends(get_db),

    current_user: User = Depends(
        require_roles("OWNER")
    ),
):
    return create_product(db, data)
