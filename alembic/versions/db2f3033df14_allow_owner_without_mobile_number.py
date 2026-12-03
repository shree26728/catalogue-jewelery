
"""Allow owner without mobile number

Revision ID: db2f3033df14
Revises: 0001_user_management
"""

from alembic import op
import sqlalchemy as sa

revision = "db2f3033df14"
down_revision = "0001_user_management"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Allow NULL mobile number for the Main Owner.
    op.alter_column(
        "users",
        "mobile_number",
        existing_type=sa.String(length=20),
        nullable=True,
    )

    # Require mobile number for SHOP_ADMIN and STAFF.
    op.create_check_constraint(
        "ck_users_mobile_required_for_shop_users",
        "users",
        "role = 'OWNER' OR mobile_number IS NOT NULL",
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_users_mobile_required_for_shop_users",
        "users",
        type_="check",
    )

    op.alter_column(
        "users",
        "mobile_number",
        existing_type=sa.String(length=20),
        nullable=False,
    )
