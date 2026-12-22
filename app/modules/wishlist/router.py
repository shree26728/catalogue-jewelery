from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.modules.users.dependencies import get_current_user
from app.modules.users.models import User
from app.modules.wishlist.service import save_product, saved_ids, unsave_product

router = APIRouter(prefix="/api/wishlist", tags=["Wishlist"])


@router.get("/")
def wishlist(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> list[int]:
    return saved_ids(db, user.id)


@router.put("/{product_id}")
def save(product_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> list[int]:
    save_product(db, user.id, product_id)
    result = saved_ids(db, user.id)
    db.commit()
    return result


@router.delete("/{product_id}")
def remove(product_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> list[int]:
    unsave_product(db, user.id, product_id)
    result = saved_ids(db, user.id)
    db.commit()
    return result
