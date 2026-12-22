from fastapi import HTTPException
from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert

from app.modules.products.product import Product
from app.modules.wishlist.models import WishlistItem


def saved_ids(db, user_id):
    return db.scalars(
        select(WishlistItem.product_id)
        .join(Product)
        .where(WishlistItem.user_id == user_id, Product.is_active.is_(True))
        .order_by(WishlistItem.created_at.desc(), WishlistItem.product_id.desc())
    ).all()


def save_product(db, user_id, product_id):
    active = db.scalar(select(Product.id).where(Product.id == product_id, Product.is_active.is_(True)))
    if active is None:
        raise HTTPException(404, "Product unavailable")
    db.execute(insert(WishlistItem).values(
        user_id=user_id, product_id=product_id
    ).on_conflict_do_nothing())


def unsave_product(db, user_id, product_id):
    db.execute(delete(WishlistItem).where(
        WishlistItem.user_id == user_id, WishlistItem.product_id == product_id
    ))
