
import uuid

from datetime import datetime
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import select, func
from sqlalchemy.orm import Session, selectinload
from app.modules.products.product_variant import ProductVariant

from app.modules.orders.models import (
    Order,
    OrderItem,
    OrderStatusHistory,
)

from app.modules.cart.models import Cart, CartItem

from app.modules.users.models import User


ALLOWED_ORDER_STATUSES = {
    "CONFIRMED",
    "PROCESSING",
    "COMPLETED",
    "CANCELLED",
}


def generate_order_number():
    date_part = datetime.now().strftime("%Y%m%d")
    unique_part = uuid.uuid4().hex[:8].upper()

    return f"ORD-{date_part}-{unique_part}"


def get_order_query():
    return (
        select(Order)
        .options(
            selectinload(Order.items),
            selectinload(Order.status_history),
        )
    )


def get_variant_snapshot(variant):
    """
    Capture variant information at order creation time.
    """

    product = variant.product

    def master_snapshot(attribute):
        master = getattr(variant, attribute, None)

        if master is None:
            return None

        return {
            "id": master.id,
            "name": getattr(master, "name", None),
        }

    return {
        "product_code": product.product_id,
        "carat": master_snapshot("carat"),
        "color": master_snapshot("color"),
        "size": master_snapshot("size"),
        "style": master_snapshot("style"),
        "gross_weight": str(variant.gross_weight),
        "net_weight": str(variant.net_weight),
    }


def create_order(
    db: Session,
    current_user: User,
    common_remarks: str | None = None,
):
    """
    Create an order from the authenticated user's cart.

    All calculations are performed by the backend.
    """

    if current_user.role == "OWNER" or current_user.shop_id is None:
        raise HTTPException(
            status_code=400,
            detail="A shop account is required to create an order.",
        )

    try:
        # Lock the cart row to prevent simultaneous order creation
        # from the same user's cart.
        cart = db.scalar(
            select(Cart)
            .where(Cart.user_id == current_user.id)
            .with_for_update()
        )

        if cart is None:
            raise HTTPException(
                status_code=404,
                detail="Cart not found.",
            )

        cart_items = db.scalars(
            select(CartItem)
            .where(CartItem.cart_id == cart.id)
          .options(
    selectinload(CartItem.variant)
    .selectinload(ProductVariant.product)
)
            .order_by(CartItem.id)
        ).all()

        if not cart_items:
            raise HTTPException(
                status_code=400,
                detail="Your cart is empty.",
            )

        order = Order(
            order_number=generate_order_number(),
            user_id=current_user.id,
            shop_id=current_user.shop_id,
            status="CONFIRMED",
            common_remarks=common_remarks,
            total_items=0,
            total_gross_weight=Decimal("0.000"),
            total_net_weight=Decimal("0.000"),
        )

        total_items = 0
        total_gross = Decimal("0.000")
        total_net = Decimal("0.000")

        for cart_item in cart_items:

            variant = cart_item.variant

            if variant is None or variant.product is None:
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid product variant in cart item {cart_item.id}.",
                )

            product = variant.product

            if not product.is_active:
                raise HTTPException(
                    status_code=400,
                    detail=f"Product {product.product_id} is inactive.",
                )

            gross_weight = Decimal(str(variant.gross_weight))
            net_weight = Decimal(str(variant.net_weight))

            if (
                gross_weight <= 0
                or net_weight <= 0
                or gross_weight < net_weight
            ):
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid weight for product {product.product_id}.",
                )

            if cart_item.quantity <= 0:
                raise HTTPException(
                    status_code=400,
                    detail="Invalid cart quantity.",
                )

            item = OrderItem(
                product_id=product.id,
                variant_id=variant.id,
                product_code=product.product_id,
                variant_snapshot=get_variant_snapshot(variant),
                quantity=cart_item.quantity,
                gross_weight=gross_weight,
                net_weight=net_weight,
                remarks=cart_item.remarks,
            )

            order.items.append(item)

            total_items += cart_item.quantity

            total_gross += gross_weight * cart_item.quantity
            total_net += net_weight * cart_item.quantity

        order.total_items = total_items
        order.total_gross_weight = total_gross
        order.total_net_weight = total_net

        db.add(order)

        # Initial order history.
        order.status_history.append(
            OrderStatusHistory(
                old_status=None,
                new_status="CONFIRMED",
                changed_by=current_user.id,
                remarks="Order created.",
            )
        )

        # Clear only the authenticated user's cart.
        for cart_item in cart_items:
            db.delete(cart_item)

        db.commit()

        db.refresh(order)

        return order

    except HTTPException:
        db.rollback()
        raise

    except Exception:
        db.rollback()
        raise


def get_my_orders(
    db: Session,
    current_user: User,
    page: int = 1,
    page_size: int = 20,
):
    query = select(Order).where(
        Order.user_id == current_user.id
    )

    total = db.scalar(
        select(func.count())
        .select_from(Order)
        .where(Order.user_id == current_user.id)
    )

    orders = db.scalars(
        query
        .order_by(Order.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    return {
        "total": total or 0,
        "page": page,
        "page_size": page_size,
        "orders": orders,
    }


def get_order_by_id(
    db: Session,
    order_id: uuid.UUID,
    current_user: User,
):
    order = db.scalar(
        get_order_query().where(Order.id == order_id)
    )

    if order is None:
        raise HTTPException(
            status_code=404,
            detail="Order not found.",
        )

    # OWNER can access all orders.
    # SHOP_ADMIN can access orders belonging to their shop.
    # STAFF can access only their own orders.
    if current_user.role == "OWNER":
        return order

    if current_user.role == "SHOP_ADMIN":
        if order.shop_id == current_user.shop_id:
            return order

    if order.user_id == current_user.id:
        return order

    raise HTTPException(
        status_code=403,
        detail="You do not have permission to view this order.",
    )


def cancel_order(
    db: Session,
    order_id: uuid.UUID,
    current_user: User,
    remarks: str | None = None,
):
    order = db.scalar(
        select(Order)
        .where(Order.id == order_id)
        .with_for_update()
    )

    if order is None:
        raise HTTPException(
            status_code=404,
            detail="Order not found.",
        )

    if order.user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You cannot cancel another user's order.",
        )

    if order.status != "CONFIRMED":
        raise HTTPException(
            status_code=400,
            detail="Only confirmed orders can be cancelled.",
        )

    try:
        old_status = order.status
        order.status = "CANCELLED"

        order.status_history.append(
            OrderStatusHistory(
                old_status=old_status,
                new_status="CANCELLED",
                changed_by=current_user.id,
                remarks=remarks or "Order cancelled by user.",
            )
        )

        db.commit()
        db.refresh(order)

        return order

    except Exception:
        db.rollback()
        raise


def update_order_status(
    db: Session,
    order_id: uuid.UUID,
    new_status: str,
    current_user: User,
    remarks: str | None = None,
):
    new_status = new_status.strip().upper()

    if new_status not in ALLOWED_ORDER_STATUSES:
        raise HTTPException(
            status_code=400,
            detail="Invalid order status.",
        )

    order = db.scalar(
        select(Order)
        .where(Order.id == order_id)
        .with_for_update()
    )

    if order is None:
        raise HTTPException(
            status_code=404,
            detail="Order not found.",
        )

    if current_user.role != "OWNER":
        if order.shop_id != current_user.shop_id:
            raise HTTPException(
                status_code=403,
                detail="You cannot update another shop's order.",
            )

    old_status = order.status

    if old_status == new_status:
        raise HTTPException(
            status_code=400,
            detail="Order already has this status.",
        )

    # Terminal statuses cannot be changed.
    if old_status in {"CANCELLED", "COMPLETED"}:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot change an order with status {old_status}.",
        )

    # Allowed transitions.
    allowed_transitions = {
        "CONFIRMED": {"PROCESSING", "CANCELLED"},
        "PROCESSING": {"COMPLETED", "CANCELLED"},
    }

    if new_status not in allowed_transitions.get(old_status, set()):
        raise HTTPException(
            status_code=400,
            detail=f"Cannot change order from {old_status} to {new_status}.",
        )

    try:
        order.status = new_status

        order.status_history.append(
            OrderStatusHistory(
                old_status=old_status,
                new_status=new_status,
                changed_by=current_user.id,
                remarks=remarks,
            )
        )

        db.commit()
        db.refresh(order)

        return order

    except Exception:
        db.rollback()
        raise


def get_order_history(
    db: Session,
    order_id: uuid.UUID,
    current_user: User,
):
    order = db.scalar(
        select(Order)
        .options(selectinload(Order.status_history))
        .where(Order.id == order_id)
    )

    if order is None:
        raise HTTPException(
            status_code=404,
            detail="Order not found.",
        )

    if current_user.role == "OWNER":
        return order.status_history

    if current_user.role == "SHOP_ADMIN":
        if order.shop_id == current_user.shop_id:
            return order.status_history

    if order.user_id == current_user.id:
        return order.status_history

    raise HTTPException(
        status_code=403,
        detail="You do not have permission to view this history.",
    )


def get_shop_orders(
    db: Session,
    current_user: User,
    page: int = 1,
    page_size: int = 20,
    order_status: str | None = None,
):
    query = select(Order)

    count_query = select(func.count()).select_from(Order)

    if current_user.role != "OWNER":
        query = query.where(
            Order.shop_id == current_user.shop_id
        )
        count_query = count_query.where(
            Order.shop_id == current_user.shop_id
        )

    if order_status:
        order_status = order_status.strip().upper()
        query = query.where(Order.status == order_status)
        count_query = count_query.where(Order.status == order_status)

    total = db.scalar(count_query)

    orders = db.scalars(
        query
        .order_by(Order.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    return {
        "total": total or 0,
        "page": page,
        "page_size": page_size,
        "orders": orders,
    }
