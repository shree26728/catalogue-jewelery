
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.modules.products.product import Product
from app.modules.products.product_variant import ProductVariant
from app.modules.products.product_schema import ProductCreate

from app.modules.master.master import (
    Metal,
    Project,
    ProductType,
    Category,
    Subcategory,
    Collection,
    Subcollection,
    Gender,
    UOM,
    Carat,
    Color,
    Size,
    Style,
)

from app.modules.master.category_attribute_config import (
    CategoryAttributeConfig,
)


# --------------------------------------------------
# MASTER VALIDATION CONFIGURATION
# --------------------------------------------------

MASTER_FIELDS = {
    "metal_id": Metal,
    "project_id": Project,
    "product_type_id": ProductType,
    "category_id": Category,
    "subcategory_id": Subcategory,
    "collection_id": Collection,
    "subcollection_id": Subcollection,
    "gender_id": Gender,
    "uom_id": UOM,
}


ATTRIBUTE_FIELDS = {
    "CARAT": {
        "default_field": "default_carat_id",
        "variant_field": "carat_id",
        "master": Carat,
    },
    "COLOR": {
        "default_field": "default_color_id",
        "variant_field": "color_id",
        "master": Color,
    },
    "SIZE": {
        "default_field": "default_size_id",
        "variant_field": "size_id",
        "master": Size,
    },
    "STYLE": {
        "default_field": "default_style_id",
        "variant_field": "style_id",
        "master": Style,
    },
}


# --------------------------------------------------
# VALIDATE MASTER RECORDS
# --------------------------------------------------

def validate_master_records(db: Session, data: ProductCreate):

    for field_name, model in MASTER_FIELDS.items():

        record_id = getattr(data, field_name)

        record = db.get(model, record_id)

        if record is None:
            raise HTTPException(
                status_code=404,
                detail=f"{field_name} {record_id} does not exist",
            )

        if not record.is_active:
            raise HTTPException(
                status_code=400,
                detail=f"{field_name} {record_id} is inactive",
            )

    subcategory = db.get(Subcategory, data.subcategory_id)

    if subcategory.category_id != data.category_id:
        raise HTTPException(
            status_code=400,
            detail="Selected subcategory does not belong to the selected category",
        )

    subcollection = db.get(
        Subcollection,
        data.subcollection_id,
    )

    if subcollection.collection_id != data.collection_id:
        raise HTTPException(
            status_code=400,
            detail="Selected subcollection does not belong to the selected collection",
        )


# --------------------------------------------------
# GET CATEGORY ATTRIBUTE CONFIGURATION
# --------------------------------------------------

def get_category_attribute_configurations(
    db: Session,
    category_id: int,
):

    configurations = db.scalars(
        select(CategoryAttributeConfig).where(
            CategoryAttributeConfig.category_id == category_id
        )
    ).all()

    # Only active configurations are applicable.
    return {
        config.attribute_name: config
        for config in configurations
        if config.is_active
    }


# --------------------------------------------------
# VALIDATE PRODUCT DEFAULT ATTRIBUTES
# --------------------------------------------------

def validate_product_default_attributes(
    db: Session,
    data: ProductCreate,
    config_map: dict,
):

    for attribute_name, fields in ATTRIBUTE_FIELDS.items():

        config = config_map.get(attribute_name)

        default_value = getattr(
            data,
            fields["default_field"],
        )

        # Missing or inactive configuration means
        # the attribute is not applicable.
        if config is None:

            if default_value is not None:
                raise HTTPException(
                    status_code=400,
                    detail=f"{attribute_name} is not applicable for this category",
                )

            continue

        if (
            not config.product_default_applicable
            and default_value is not None
        ):
            raise HTTPException(
                status_code=400,
                detail=f"{attribute_name} is not applicable as a product default",
            )

        if (
            config.product_default_required
            and default_value is None
        ):
            raise HTTPException(
                status_code=400,
                detail=f"{attribute_name} is required as a product default",
            )

        if default_value is not None:

            attribute_record = db.get(
                fields["master"],
                default_value,
            )

            if attribute_record is None:
                raise HTTPException(
                    status_code=404,
                    detail=f"Selected {attribute_name} does not exist",
                )

            if not attribute_record.is_active:
                raise HTTPException(
                    status_code=400,
                    detail=f"Selected {attribute_name} is inactive",
                )


# --------------------------------------------------
# VALIDATE INITIAL VARIANT ATTRIBUTES
# --------------------------------------------------

def validate_initial_variant(
    db: Session,
    data: ProductCreate,
    config_map: dict,
):

    initial_variant = data.initial_variant

    variant_data = {}

    for attribute_name, fields in ATTRIBUTE_FIELDS.items():

        config = config_map.get(attribute_name)

        variant_field = fields["variant_field"]
        default_field = fields["default_field"]

        # Read separately supplied initial variant value.
        supplied_value = (
            getattr(initial_variant, variant_field)
            if initial_variant is not None
            else None
        )

        # If no separate value is supplied,
        # use the product default only when applicable.
        if supplied_value is None:
            supplied_value = getattr(data, default_field)

        # Missing configuration means not applicable.
        if config is None:

            if supplied_value is not None:
                raise HTTPException(
                    status_code=400,
                    detail=f"{attribute_name} is not applicable for this category",
                )

            variant_data[variant_field] = None
            continue

        # Variant applicability
        if not config.variant_applicable:

            if supplied_value is not None:
                raise HTTPException(
                    status_code=400,
                    detail=f"{attribute_name} is not applicable for variants in this category",
                )

            variant_data[variant_field] = None
            continue

        # Variant required validation
        if config.variant_required and supplied_value is None:
            raise HTTPException(
                status_code=400,
                detail=f"{attribute_name} is required for the initial variant",
            )

        # Validate selected variant master record
        if supplied_value is not None:

            attribute_record = db.get(
                fields["master"],
                supplied_value,
            )

            if attribute_record is None:
                raise HTTPException(
                    status_code=404,
                    detail=f"Selected variant {attribute_name} does not exist",
                )

            if not attribute_record.is_active:
                raise HTTPException(
                    status_code=400,
                    detail=f"Selected variant {attribute_name} is inactive",
                )

        variant_data[variant_field] = supplied_value

    return variant_data


# --------------------------------------------------
# CREATE INITIAL VARIANT
# --------------------------------------------------

def create_initial_variant(
    product: Product,
    data: ProductCreate,
    variant_data: dict,
):

    initial_variant = data.initial_variant

    gross_weight = (
        initial_variant.gross_weight
        if initial_variant is not None
        and initial_variant.gross_weight is not None
        else data.default_gross_weight
    )

    net_weight = (
        initial_variant.net_weight
        if initial_variant is not None
        and initial_variant.net_weight is not None
        else data.default_net_weight
    )

    if gross_weight < net_weight:
        raise HTTPException(
            status_code=400,
            detail="Variant gross weight must be greater than or equal to net weight",
        )

    return ProductVariant(
        product_id=product.id,
        **variant_data,
        gross_weight=gross_weight,
        net_weight=net_weight,
    )


# --------------------------------------------------
# CREATE PRODUCT
# --------------------------------------------------

def create_product(db: Session, data: ProductCreate):

    try:

        existing = db.scalar(
            select(Product).where(
                Product.product_id == data.product_id
            )
        )

        if existing:
            raise HTTPException(
                status_code=409,
                detail="Product ID already exists",
            )

        # 1. Validate required master records.
        validate_master_records(db, data)

        # 2. Load category-specific attribute configuration.
        config_map = get_category_attribute_configurations(
            db,
            data.category_id,
        )

        # 3. Validate product defaults.
        validate_product_default_attributes(
            db,
            data,
            config_map,
        )

        # 4. Validate initial variant attributes.
        variant_data = validate_initial_variant(
            db,
            data,
            config_map,
        )

        # 5. Validate product default weights.
        if data.default_gross_weight < data.default_net_weight:
            raise HTTPException(
                status_code=400,
                detail="Product default gross weight must be greater than or equal to net weight",
            )

        # 6. Prepare product data.
        product_data = data.model_dump(
            exclude={"initial_variant"}
        )

        product = Product(**product_data)

        db.add(product)
        db.flush()

        # 7. Create initial variant.
        variant = create_initial_variant(
            product,
            data,
            variant_data,
        )

        db.add(variant)

        # 8. Commit both records together.
        db.commit()

        # 9. Return product with variants.
        created_product = db.scalar(
            select(Product)
            .options(selectinload(Product.variants))
            .where(Product.id == product.id)
        )

        return created_product

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Product creation failed due to a database constraint or duplicate value",
        )

    except Exception:
        db.rollback()
        raise


# --------------------------------------------------
# GET PRODUCT CATALOGUE
# --------------------------------------------------

def get_products(
    db: Session,
    skip: int = 0,
    limit: int = 20,
):

    statement = (
        select(Product)
        .options(selectinload(Product.variants))
        .where(Product.is_active.is_(True))
        .order_by(Product.id.desc())
        .offset(skip)
        .limit(limit)
    )

    return db.scalars(statement).all()


# --------------------------------------------------
# GET SINGLE PRODUCT
# --------------------------------------------------

def get_product_by_id(
    db: Session,
    product_db_id: int,
):

    statement = (
        select(Product)
        .options(selectinload(Product.variants))
        .where(
            Product.id == product_db_id,
            Product.is_active.is_(True),
        )
    )

    product = db.scalar(statement)

    if product is None:
        raise HTTPException(
            status_code=404,
            detail="Product not found",
        )

    return product
