
"""Add shop code to shops

Revision ID: 85f7ca7988fd
Revises: db2f3033df14
"""

from alembic import op
import sqlalchemy as sa


revision = "85f7ca7988fd"
down_revision = "db2f3033df14"

branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "shops",
        sa.Column("shop_code", sa.String(length=20), nullable=True),
    )

    op.create_unique_constraint(
        "uq_shops_shop_code",
        "shops",
        ["shop_code"],
    )


def downgrade() -> None:
    op.drop_constraint(
        "uq_shops_shop_code",
        "shops",
        type_="unique",
    )

    op.drop_column("shops", "shop_code")
