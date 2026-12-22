"""update database models

Revision ID: 0b0b526a8463
Revises: db6feca6241c
Create Date: 2026-12-22 10:30:04.726143

"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = '0b0b526a8463'
down_revision: Union[str, Sequence[str], None] = 'db6feca6241c'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Align index names and remove indexes duplicated by product constraints."""
    op.execute("ALTER INDEX idx_product_variants_product_id RENAME TO ix_product_variants_product_id")
    op.create_index("ix_product_variants_id", "product_variants", ["id"])
    # products_pkey and uq_products_product_code still enforce uniqueness.
    op.drop_index("ix_products_id", table_name="products")
    op.drop_index("ix_products_product_id", table_name="products")


def downgrade() -> None:
    op.create_index("ix_products_product_id", "products", ["product_id"], unique=True)
    op.create_index("ix_products_id", "products", ["id"])
    op.drop_index("ix_product_variants_id", table_name="product_variants")
    op.execute("ALTER INDEX ix_product_variants_product_id RENAME TO idx_product_variants_product_id")
