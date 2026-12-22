
from fastapi import HTTPException
from sqlalchemy import delete, select, func, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.modules.cart.models import Cart, CartItem
from app.modules.wishlist.service import save_product, unsave_product
from app.modules.cart.schema import (
    CartItemCreate,
    CartItemUpdate,
    CartResponse,
)
from app.modules.users.models import User
from app.modules.products.product import Product
from app.modules.products.product_variant import ProductVariant


# --------------------------------------------------
# UPDATE CART TIMESTAMP
# --------------------------------------------------

def touch_cart(db: Session, cart_id):
    db.execute(
        update(Cart)
        .where(Cart.id == cart_id)
        .values(updated_at=func.now())
    )


# --------------------------------------------------
# GET OR CREATE USER CART
# --------------------------------------------------

def get_or_create_cart(db: Session, user: User) -> Cart:

    statement = (
        pg_insert(Cart)
        .values(user_id=user.id)
        .on_conflict_do_nothing(
            index_elements=[Cart.user_id]
        )
    )

    db.execute(statement)

    cart = db.scalar(
        select(Cart).where(Cart.user_id == user.id)
    )

    return cart


# --------------------------------------------------
# LOAD CART WITH PRODUCTS AND VARIANTS
# --------------------------------------------------

def load_cart(db: Session, user: User) -> Cart:

    cart = get_or_create_cart(db, user)

    statement = (
        select(Cart)
        .options(
            selectinload(Cart.items)
            .selectinload(CartItem.variant)
            .selectinload(ProductVariant.product)
        )
        .where(Cart.id == cart.id)
    )

    return db.scalar(statement)


# --------------------------------------------------
# BUILD GROUPED CART RESPONSE
# Products -> Variants[]
# --------------------------------------------------

def build_cart_response(cart: Cart) -> CartResponse:

    grouped_products = {}

    for item in cart.items:

        variant = item.variant
        product = variant.product

        if product.id not in grouped_products:

            grouped_products[product.id] = {
                "id": product.id,
                "product_id": product.product_id,
                "variants": [],
            }

        grouped_products[product.id]["variants"].append({
            "cart_item_id": item.id,
            "variant_id": variant.id,

            "carat_id": variant.carat_id,
            "color_id": variant.color_id,
            "size_id": variant.size_id,
            "style_id": variant.style_id,

            "gross_weight": variant.gross_weight,
            "net_weight": variant.net_weight,

            "quantity": item.quantity,
            "remarks": item.remarks,
        })

    return CartResponse(
        id=cart.id,
        user_id=cart.user_id,
        products=list(grouped_products.values()),
        created_at=cart.created_at,
        updated_at=cart.updated_at,
    )


# --------------------------------------------------
# GET USER CART
# --------------------------------------------------

def get_user_cart(
    db: Session,
    user: User,
):

    try:

        cart = load_cart(db, user)

        db.commit()

        return build_cart_response(cart)

    except Exception:
        db.rollback()
        raise


# --------------------------------------------------
# ADD ITEM TO CART
# --------------------------------------------------

def add_cart_item(
    db: Session,
    user: User,
    data: CartItemCreate,
):

    try:

        # 1. Validate variant and its product.
        variant = db.scalar(
            select(ProductVariant)
            .join(Product)
            .where(
                ProductVariant.id == data.variant_id,
                Product.is_active.is_(True),
            )
        )

        if variant is None:
            raise HTTPException(
                status_code=404,
                detail="Variant not found or its product is inactive",
            )

        # 2. Get or create user's cart.
        cart = get_or_create_cart(db, user)

        # 3. Insert or increase existing quantity.
        statement = pg_insert(CartItem).values(
            cart_id=cart.id,
            variant_id=data.variant_id,
            quantity=data.quantity,
            remarks=data.remarks,
        )

        statement = statement.on_conflict_do_update(
            constraint="uq_cart_items_variant_remarks",
            set_={
                "quantity": (
                    CartItem.quantity
                    + statement.excluded.quantity
                ),
                "updated_at": func.now(),
            },
        )

        db.execute(statement)

        if data.from_wishlist:
            unsave_product(db, user.id, variant.product_id)

        # 4. Update cart timestamp.
        touch_cart(db, cart.id)

        db.commit()

        # 5. Return updated cart.
        cart = load_cart(db, user)

        return build_cart_response(cart)

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Unable to add item due to a database constraint",
        )

    except Exception:
        db.rollback()
        raise


# --------------------------------------------------
# UPDATE CART ITEM
# Automatically merge duplicate lines
# --------------------------------------------------

def update_cart_item(
    db: Session,
    user: User,
    cart_item_id: int,
    data: CartItemUpdate,
):

    try:

        # 1. Find item belonging to logged-in user.
        item = db.scalar(
            select(CartItem)
            .join(Cart)
            .where(
                CartItem.id == cart_item_id,
                Cart.user_id == user.id,
            )
            .with_for_update()
        )

        if item is None:
            raise HTTPException(
                status_code=404,
                detail="Cart item not found",
            )

        # Save cart ID before any possible deletion.
        cart_id = item.cart_id

        update_data = data.model_dump(exclude_unset=True)

        # 2. Calculate the resulting quantity.
        new_quantity = update_data.get(
            "quantity",
            item.quantity,
        )

        # 3. Check whether remarks are being changed.
        if "remarks" in update_data:

            new_remarks = update_data["remarks"]

            # Find another line with the same variant
            # and the new remarks. NULL is compared safely.
            duplicate = db.scalar(
                select(CartItem)
                .where(
                    CartItem.cart_id == item.cart_id,
                    CartItem.variant_id == item.variant_id,
                    CartItem.remarks.is_not_distinct_from(
                        new_remarks
                    ),
                    CartItem.id != item.id,
                )
                .with_for_update()
            )

            if duplicate is not None:

                # 4. Merge quantities.
                duplicate.quantity += new_quantity

                # 5. Remove the original line.
                db.delete(item)

            else:

                item.quantity = new_quantity
                item.remarks = new_remarks

        else:

            item.quantity = new_quantity

        # 6. Update cart timestamp.
        touch_cart(db, cart_id)

        db.commit()

        # 7. Return updated cart.
        cart = load_cart(db, user)

        return build_cart_response(cart)

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Cart item update failed due to a database constraint",
        )

    except Exception:
        db.rollback()
        raise


# --------------------------------------------------
# DELETE CART ITEM
# --------------------------------------------------

def delete_cart_item(
    db: Session,
    user: User,
    cart_item_id: int,
    save_for_later: bool = False,
):

    try:

        item = db.scalar(
            select(CartItem)
            .join(Cart)
            .where(
                CartItem.id == cart_item_id,
                Cart.user_id == user.id,
            )
        )

        if item is None:
            raise HTTPException(
                status_code=404,
                detail="Cart item not found",
            )

        if save_for_later:
            save_product(db, user.id, item.variant.product_id)

        # Save cart ID before deleting the item.
        cart_id = item.cart_id

        db.delete(item)

        # Update cart timestamp.
        touch_cart(db, cart_id)

        db.commit()

        cart = load_cart(db, user)

        return build_cart_response(cart)

    except HTTPException:
        db.rollback()
        raise

    except Exception:
        db.rollback()
        raise


# --------------------------------------------------
# CLEAR USER CART
# --------------------------------------------------

def clear_user_cart(
    db: Session,
    user: User,
):

    try:

        cart = get_or_create_cart(db, user)

        db.execute(
            delete(CartItem).where(
                CartItem.cart_id == cart.id
            )
        )

        # Update cart timestamp.
        touch_cart(db, cart.id)

        db.commit()

        cart = load_cart(db, user)

        return build_cart_response(cart)

    except Exception:
        db.rollback()
        raise
