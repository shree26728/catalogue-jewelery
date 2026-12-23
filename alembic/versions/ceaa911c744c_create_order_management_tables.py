
"""create order management tables

Revision ID: ceaa911c744c
Revises: db6feca6241c
Create Date: 2026-12-22 21:50:06.085223
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "ceaa911c744c"
down_revision: Union[str, Sequence[str], None] = "db6feca6241c"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # No schema changes are included yet.
    # We will add the order tables after resolving
    # why Alembic did not detect the order models.
    pass


def downgrade() -> None:
    pass
