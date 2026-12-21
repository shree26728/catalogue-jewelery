
from datetime import datetime
import uuid

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    Uuid,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class Shop(Base):
    __tablename__ = "shops"

    __table_args__ = (
        UniqueConstraint(
            "shop_code",
            name="uq_shops_shop_code",
        ),
        CheckConstraint(
            "approval_status IN ('PENDING', 'APPROVED', 'REJECTED')",
            name="ck_shops_approval_status",
        ),
        CheckConstraint(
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

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    shop_name: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )

    shop_code: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
    )

    approval_status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="PENDING",
    )

    approved_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=True,
    )

    approved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    rejected_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=True,
    )

    rejected_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    rejection_reason: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    users: Mapped[list["User"]] = relationship(
        "User",
        back_populates="shop",
        foreign_keys="User.shop_id",
    )

    approver: Mapped["User | None"] = relationship(
        "User",
        foreign_keys=[approved_by],
    )

    rejecter: Mapped["User | None"] = relationship(
        "User",
        foreign_keys=[rejected_by],
    )

    approval_history: Mapped[list["ApprovalHistory"]] = relationship(
        "ApprovalHistory",
        back_populates="shop",
    )


class User(Base):
    __tablename__ = "users"

    __table_args__ = (
        CheckConstraint(
            "role IN ('OWNER', 'SHOP_ADMIN', 'STAFF')",
            name="ck_users_role",
        ),
        CheckConstraint(
            "approval_status IN ('PENDING', 'APPROVED', 'REJECTED')",
            name="ck_users_approval_status",
        ),
        CheckConstraint(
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
        CheckConstraint(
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
        CheckConstraint(
            "role = 'OWNER' OR mobile_number IS NOT NULL",
            name="ck_users_mobile_required_for_shop_users",
        ),
        Index(
            "uq_users_email_lower",
            text("lower(email)"),
            unique=True,
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    firebase_uid: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
        unique=True,
    )

    full_name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    mobile_number: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
        unique=True,
    )

    email: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    shop_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("shops.id", ondelete="RESTRICT"),
        nullable=True,
    )

    role: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="STAFF",
    )

    approval_status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="PENDING",
    )

    mobile_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    email_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    approved_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=True,
    )

    approved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    rejected_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=True,
    )

    rejected_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    rejection_reason: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    shop: Mapped["Shop | None"] = relationship(
        "Shop",
        back_populates="users",
        foreign_keys=[shop_id],
    )

    approver: Mapped["User | None"] = relationship(
        "User",
        remote_side="User.id",
        foreign_keys=[approved_by],
    )

    rejecter: Mapped["User | None"] = relationship(
        "User",
        remote_side="User.id",
        foreign_keys=[rejected_by],
    )

    approval_history: Mapped[list["ApprovalHistory"]] = relationship(
        "ApprovalHistory",
        back_populates="user",
        foreign_keys="ApprovalHistory.user_id",
    )

    performed_actions: Mapped[list["ApprovalHistory"]] = relationship(
        "ApprovalHistory",
        back_populates="performed_by_user",
        foreign_keys="ApprovalHistory.performed_by",
    )
    cart: Mapped["Cart | None"] = relationship(
        "Cart",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class ApprovalHistory(Base):
    __tablename__ = "approval_history"

    __table_args__ = (
        CheckConstraint(
            "action IN ('SUBMITTED', 'APPROVED', 'REJECTED')",
            name="ck_approval_history_action",
        ),
        CheckConstraint(
            """
            (user_id IS NOT NULL AND shop_id IS NULL)
            OR
            (user_id IS NULL AND shop_id IS NOT NULL)
            """,
            name="ck_approval_history_single_target",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=True,
    )

    shop_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("shops.id", ondelete="RESTRICT"),
        nullable=True,
    )

    action: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    performed_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=True,
    )

    remarks: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    user: Mapped["User | None"] = relationship(
        "User",
        back_populates="approval_history",
        foreign_keys=[user_id],
    )

    shop: Mapped["Shop | None"] = relationship(
        "Shop",
        back_populates="approval_history",
    )

    performed_by_user: Mapped["User | None"] = relationship(
        "User",
        back_populates="performed_actions",
        foreign_keys=[performed_by],
    )
