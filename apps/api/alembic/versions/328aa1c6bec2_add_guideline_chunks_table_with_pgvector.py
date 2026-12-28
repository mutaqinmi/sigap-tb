"""add guideline_chunks table with pgvector

Revision ID: 328aa1c6bec2
Revises: e3e7e2dd9d40
Create Date: 2026-12-20 23:11:09.458706

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
import pgvector.sqlalchemy

# revision identifiers, used by Alembic.
revision: str = '328aa1c6bec2'
down_revision: Union[str, Sequence[str], None] = 'e3e7e2dd9d40'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Intentionally no-op: guideline tables are outside migration scope."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
