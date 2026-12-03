
from fastapi import (
    APIRouter,
    Depends,
    UploadFile,
    File,
    HTTPException,
)
from sqlalchemy.orm import Session

from app.database import get_db

from app.modules.products.product_service import (
    create_product,
    get_products,
    get_product_by_id,
)

from app.modules.products.product_schema import (
    ProductCreate,
    ProductResponse,
)

from app.modules.products.bulk_upload.bulk_schema import (
    BulkPreviewResponse,
)

from app.modules.products.bulk_upload.bulk_validation import (
    validate_bulk_workbook,
)

from app.modules.users.dependencies import require_roles
from app.modules.users.models import User


router = APIRouter(
    prefix="/api/products",
    tags=["Products"]
)


# --------------------------------------------------
# GET PRODUCT CATALOGUE
# OWNER, SHOP_ADMIN, STAFF
# --------------------------------------------------

@router.get("/", response_model=list[ProductResponse])
def list_products(
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("OWNER", "SHOP_ADMIN", "STAFF")
    ),
):
    if skip < 0:
        raise HTTPException(
            status_code=400,
            detail="Skip cannot be negative",
        )

    if limit < 1 or limit > 100:
        raise HTTPException(
            status_code=400,
            detail="Limit must be between 1 and 100",
        )

    return get_products(
        db=db,
        skip=skip,
        limit=limit,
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
