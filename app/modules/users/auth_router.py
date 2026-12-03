
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.modules.users.dependencies import get_current_user
from app.modules.users.models import User, Shop
from app.core.firebase_auth import get_current_firebase_user


router = APIRouter(
    prefix="/api/v1/auth",
    tags=["Authentication"]
)


@router.get("/me")
def get_my_profile(
    current_user: User = Depends(get_current_user),
):
    """
    Return the authenticated and approved user's profile.
    """

    return {
        "success": True,
        "message": "User authenticated successfully",
        "data": {
            "id": str(current_user.id),
            "firebase_uid": current_user.firebase_uid,
            "full_name": current_user.full_name,
            "email": current_user.email,
            "mobile_number": current_user.mobile_number,
            "role": current_user.role,
            "approval_status": current_user.approval_status,
            "shop_id": (
                str(current_user.shop_id)
                if current_user.shop_id else None
            ),
        }
    }


@router.get("/registration-status")
def get_registration_status(
    firebase_token: dict = Depends(get_current_firebase_user),
    db: Session = Depends(get_db),
):
    """
    Check registration and approval status.
    Accessible to pending, approved and rejected users.
    """

    firebase_uid = firebase_token.get("uid")

    if not firebase_uid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Firebase user identity"
        )

    user = db.scalar(
        select(User).where(User.firebase_uid == firebase_uid)
    )

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User is not registered in the application"
        )

    shop = None

    if user.shop_id:
        shop = db.get(Shop, user.shop_id)

        if shop is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Associated shop not found"
            )

    return {
        "success": True,
        "message": "Registration status retrieved successfully",
        "data": {
            "user_id": str(user.id),
            "full_name": user.full_name,
            "email": user.email,
            "role": user.role,
            "user_status": user.approval_status,
            "rejection_reason": user.rejection_reason,
            "shop": {
                "shop_id": str(shop.id),
                "shop_name": shop.shop_name,
                "shop_code": shop.shop_code,
                "shop_status": shop.approval_status
            } if shop else None,
            "access_granted": (
                user.approval_status == "APPROVED"
                and (
                    user.role == "OWNER"
                    or (
                        shop is not None
                        and shop.approval_status == "APPROVED"
                    )
                )
            )
        }
    }
