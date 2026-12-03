
"""Create user management tables.

Revision ID: 0001_user_management
Revises:
Create Date: 2026-11-24
"""

from alembic import op
import sqlalchemy as sa


# Revision identifiers
revision = "0001_user_management"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:

    # 1. Create shops table first.
    # Shop approver/rejecter foreign keys are added after users exists.

    op.create_table(
        "shops",

        sa.Column(
            "id",
            sa.Uuid(as_uuid=True),
            primary_key=True,
            nullable=False,
        ),

        sa.Column("shop_name", sa.String(200), nullable=False),

        sa.Column(
            "approval_status",
            sa.String(20),
            nullable=False,
        ),

        sa.Column("approved_by", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column(
            "approved_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),

        sa.Column("rejected_by", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column(
            "rejected_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
        sa.Column("rejection_reason", sa.Text(), nullable=True),

        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),

        sa.CheckConstraint(
            "approval_status IN ('PENDING', 'APPROVED', 'REJECTED')",
            name="ck_shops_approval_status",
        ),

        sa.CheckConstraint(
            """
            (approval_status != 'APPROVED'
                OR (approved_by IS NOT NULL AND approved_at IS NOT NULL))
            AND
            (approval_status != 'REJECTED'
                OR (rejected_by IS NOT NULL AND rejected_at IS NOT NULL))
            """,
            name="ck_shops_approval_details",
        ),
    )

    # 2. Create users table.

    op.create_table(
        "users",

        sa.Column(
            "id",
            sa.Uuid(as_uuid=True),
            primary_key=True,
            nullable=False,
        ),

        sa.Column(
            "firebase_uid",
            sa.String(128),
            nullable=False,
        ),

        sa.Column("full_name", sa.String(150), nullable=False),
        sa.Column("mobile_number", sa.String(20), nullable=False),
        sa.Column("email", sa.String(255), nullable=False),

        sa.Column("shop_id", sa.Uuid(as_uuid=True), nullable=True),

        sa.Column("role", sa.String(20), nullable=False),
        sa.Column("approval_status", sa.String(20), nullable=False),

        sa.Column(
            "mobile_verified_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
        sa.Column(
            "email_verified_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),

        sa.Column("approved_by", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column(
            "approved_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),

        sa.Column("rejected_by", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column(
            "rejected_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
        sa.Column("rejection_reason", sa.Text(), nullable=True),

        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),

        sa.UniqueConstraint("firebase_uid"),
        sa.UniqueConstraint("mobile_number"),

        sa.ForeignKeyConstraint(
            ["shop_id"],
            ["shops.id"],
            ondelete="RESTRICT",
        ),

        sa.ForeignKeyConstraint(
            ["approved_by"],
            ["users.id"],
            ondelete="RESTRICT",
        ),

        sa.ForeignKeyConstraint(
            ["rejected_by"],
            ["users.id"],
            ondelete="RESTRICT",
        ),

        sa.CheckConstraint(
            "role IN ('OWNER', 'SHOP_ADMIN', 'STAFF')",
            name="ck_users_role",
        ),

        sa.CheckConstraint(
            "approval_status IN ('PENDING', 'APPROVED', 'REJECTED')",
            name="ck_users_approval_status",
        ),

        sa.CheckConstraint(
            """
            (
                role = 'OWNER'
                AND shop_id IS NULL
                AND approval_status = 'APPROVED'
            )
            OR
            (
                role IN ('SHOP_ADMIN', 'STAFF')
                AND shop_id IS NOT NULL
            )
            """,
            name="ck_users_role_shop",
        ),

        sa.CheckConstraint(
            """
            (
                role = 'OWNER'
                OR approval_status != 'APPROVED'
                OR (approved_by IS NOT NULL AND approved_at IS NOT NULL)
            )
            AND
            (
                approval_status != 'REJECTED'
                OR (rejected_by IS NOT NULL AND rejected_at IS NOT NULL)
            )
            """,
            name="ck_users_approval_details",
        ),
    )

    # Case-insensitive unique email index.

    op.create_index(
        "uq_users_email_lower",
        "users",
        [sa.text("lower(email)")],
        unique=True,
    )

    # 3. Add Shop approver/rejecter foreign keys.
    # This resolves the circular Shop <-> User relationship.

    op.create_foreign_key(
        None,
        "shops",
        "users",
        ["approved_by"],
        ["id"],
        ondelete="RESTRICT",
    )

    op.create_foreign_key(
        None,
        "shops",
        "users",
        ["rejected_by"],
        ["id"],
        ondelete="RESTRICT",
    )

    # 4. Create approval history table.

    op.create_table(
        "approval_history",

        sa.Column(
            "id",
            sa.Uuid(as_uuid=True),
            primary_key=True,
            nullable=False,
        ),

        sa.Column("user_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("shop_id", sa.Uuid(as_uuid=True), nullable=True),

        sa.Column("action", sa.String(20), nullable=False),

        sa.Column(
            "performed_by",
            sa.Uuid(as_uuid=True),
            nullable=True,
        ),

        sa.Column("remarks", sa.Text(), nullable=True),

        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),

        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            ondelete="RESTRICT",
        ),

        sa.ForeignKeyConstraint(
            ["shop_id"],
            ["shops.id"],
            ondelete="RESTRICT",
        ),

        sa.ForeignKeyConstraint(
            ["performed_by"],
            ["users.id"],
            ondelete="RESTRICT",
        ),

        sa.CheckConstraint(
            "action IN ('SUBMITTED', 'APPROVED', 'REJECTED')",
            name="ck_approval_history_action",
        ),

        sa.CheckConstraint(
            """
            (user_id IS NOT NULL AND shop_id IS NULL)
            OR
            (user_id IS NULL AND shop_id IS NOT NULL)
            """,
            name="ck_approval_history_single_target",
        ),
    )


def downgrade() -> None:

    # Drop tables in reverse dependency order.

    op.drop_table("approval_history")

    # Drop Shop -> User circular foreign keys before dropping users.

    op.drop_constraint(
        "shops_approved_by_fkey",
        "shops",
        type_="foreignkey",
    )

    op.drop_constraint(
        "shops_rejected_by_fkey",
        "shops",
        type_="foreignkey",
    )

    op.drop_index(
        "uq_users_email_lower",
        table_name="users",
    )

    op.drop_table("users")
    op.drop_table("shops")
