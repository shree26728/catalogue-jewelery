
from fastapi import Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.modules.users.models import User, Shop
from app.core.firebase_auth import get_current_firebase_user


def get_current_user(
    firebase_token: dict = Depends(get_current_firebase_user),
    db: Session = Depends(get_db),
) -> User:
    """
    Authenticate Firebase identity and retrieve the
    corresponding approved PostgreSQL user.
    """

    firebase_uid = firebase_token.get("uid")

    if not firebase_uid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Firebase user identity",
        )

    # Find user using Firebase UID
    statement = select(User).where(
        User.firebase_uid == firebase_uid
    )

    user = db.scalar(statement)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User is not registered in the application",
        )

    # Check user approval
    if user.approval_status == "PENDING":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account is awaiting approval",
        )

    if user.approval_status == "REJECTED":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account registration was rejected",
        )

    if user.approval_status != "APPROVED":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account is not active",
        )

    # OWNER does not belong to a shop
    if user.role != "OWNER":

        shop = db.get(Shop, user.shop_id)

        if shop is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Associated shop not found",
            )

        if shop.approval_status != "APPROVED":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Your shop is not approved",
            )

    return user


def require_roles(*allowed_roles: str):
    """
    Reusable role-based authorization dependency.

    Example:
        Depends(require_roles("OWNER"))
        Depends(require_roles("OWNER", "SHOP_ADMIN"))
    """

    def role_checker(
        current_user: User = Depends(get_current_user),
    ) -> User:

        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to perform this action",
            )

        return current_user

    return role_checker
