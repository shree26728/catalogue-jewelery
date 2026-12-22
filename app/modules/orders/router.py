
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.session import get_db

from app.modules.users.models import User
from app.modules.users.dependencies import (
    get_current_user,
    require_roles,
)

from app.modules.orders.schemas import (
    OrderCreate,
    OrderStatusUpdate,
    OrderResponse,
    OrderDetailResponse,
    OrderListResponse,
    OrderStatusHistoryResponse,
)

from app.modules.orders import services


router = APIRouter(
    prefix="/api/orders",
    tags=["Order Management"],
)


# --------------------------------------------------
# CREATE ORDER
# --------------------------------------------------

@router.post(
    "/",
    response_model=OrderDetailResponse,
    status_code=201,
)
def create_order(
    payload: OrderCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return services.create_order(
        db=db,
        current_user=current_user,
        common_remarks=payload.common_remarks,
    )


# --------------------------------------------------
# MY ORDERS
# --------------------------------------------------

@router.get(
    "/",
    response_model=OrderListResponse,
)
def get_my_orders(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return services.get_my_orders(
        db=db,
        current_user=current_user,
        page=page,
        page_size=page_size,
    )


# --------------------------------------------------
# ORDER DETAILS
# --------------------------------------------------

@router.get(
    "/{order_id}",
    response_model=OrderDetailResponse,
)
def get_order_details(
    order_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return services.get_order_by_id(
        db=db,
        order_id=order_id,
        current_user=current_user,
    )


# --------------------------------------------------
# CANCEL ORDER
# --------------------------------------------------

@router.patch(
    "/{order_id}/cancel",
    response_model=OrderResponse,
)
def cancel_order(
    order_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return services.cancel_order(
        db=db,
        order_id=order_id,
        current_user=current_user,
    )


# --------------------------------------------------
# ORDER STATUS HISTORY
# --------------------------------------------------

@router.get(
    "/{order_id}/history",
    response_model=list[OrderStatusHistoryResponse],
)
def get_order_history(
    order_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return services.get_order_history(
        db=db,
        order_id=order_id,
        current_user=current_user,
    )


# --------------------------------------------------
# SHOP / ADMIN ORDER LIST
# --------------------------------------------------

@router.get(
    "/admin/all",
    response_model=OrderListResponse,
)
def get_shop_orders(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    order_status: str | None = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("OWNER", "SHOP_ADMIN")
    ),
):
    return services.get_shop_orders(
        db=db,
        current_user=current_user,
        page=page,
        page_size=page_size,
        order_status=order_status,
    )


# --------------------------------------------------
# UPDATE ORDER STATUS
# --------------------------------------------------

@router.patch(
    "/admin/{order_id}/status",
    response_model=OrderDetailResponse,
)
def update_order_status(
    order_id: UUID,
    payload: OrderStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("OWNER", "SHOP_ADMIN")
    ),
):
    return services.update_order_status(
        db=db,
        order_id=order_id,
        new_status=payload.status,
        current_user=current_user,
        remarks=payload.remarks,
    )
