
import secrets

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.users.models import Shop


# Excludes confusing characters: I, O, 0 and 1
SHOP_CODE_CHARACTERS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def generate_unique_shop_code(db: Session) -> str:
    """
    Generate a unique shop code.

    Format: SHOP-XXXXXX
    """

    max_attempts = 10

    for _ in range(max_attempts):
        random_part = "".join(
            secrets.choice(SHOP_CODE_CHARACTERS)
            for _ in range(6)
        )

        shop_code = f"SHOP-{random_part}"

        existing_shop = db.scalar(
            select(Shop.id).where(
                Shop.shop_code == shop_code
            )
        )

        if existing_shop is None:
            return shop_code

    raise RuntimeError(
        "Unable to generate a unique shop code. Please try again."
    )
