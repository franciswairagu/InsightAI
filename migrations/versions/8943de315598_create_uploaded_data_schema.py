"""create uploaded data schema

Revision ID: 8943de315598
Revises: 7b9df103e457
Create Date: 2026-12-26 19:33:05.504110

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '8943de315598'
down_revision: Union[str, Sequence[str], None] = '7b9df103e457'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS uploaded_data")


def downgrade() -> None:
    op.execute("DROP SCHEMA IF EXISTS uploaded_data")
