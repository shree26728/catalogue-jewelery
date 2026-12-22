
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.modules.users.models import User
from app.modules.users.dependencies import get_current_user

from app.modules.cart.schema import (
    CartItemCreate,
    CartItemUpdate,
    CartResponse,
)

from app.modules.cart import service


router = APIRouter(
    prefix="/cart",
    tags=["Cart"],
)


# --------------------------------------------------
# GET USER CART
# --------------------------------------------------

@router.get(
    "/",
    response_model=CartResponse,
    status_code=status.HTTP_200_OK,
)
def get_cart(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    return service.get_user_cart(
        db=db,
        user=current_user,
    )


# --------------------------------------------------
# ADD ITEM TO CART
# --------------------------------------------------

@router.post(
    "/items",
    response_model=CartResponse,
    status_code=status.HTTP_200_OK,
)
def add_item(
    data: CartItemCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    return service.add_cart_item(
        db=db,
        user=current_user,
        data=data,
    )


# --------------------------------------------------
# UPDATE CART ITEM
# --------------------------------------------------

@router.put(
    "/items/{cart_item_id}",
    response_model=CartResponse,
    status_code=status.HTTP_200_OK,
)
def update_item(
    cart_item_id: int,
    data: CartItemUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    return service.update_cart_item(
        db=db,
        user=current_user,
        cart_item_id=cart_item_id,
        data=data,
    )


# --------------------------------------------------
# DELETE CART ITEM
# --------------------------------------------------

@router.delete(
    "/items/{cart_item_id}",
    response_model=CartResponse,
    status_code=status.HTTP_200_OK,
)
def delete_item(
    cart_item_id: int,
    save_for_later: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    return service.delete_cart_item(
        save_for_later=save_for_later,
        db=db,
        user=current_user,
        cart_item_id=cart_item_id,
    )


# --------------------------------------------------
# CLEAR CART
# --------------------------------------------------

@router.delete(
    "/clear",
    response_model=CartResponse,
    status_code=status.HTTP_200_OK,
)
def clear_cart(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    return service.clear_user_cart(
        db=db,
        user=current_user,
    )
