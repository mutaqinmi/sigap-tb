"""rename programmer role enum

Revision ID: 18bb13ecb9d1
Revises: 9596e2205eed, a6c2f9d1e4b7
Create Date: 2026-12-30 21:20:07.063749

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '18bb13ecb9d1'
down_revision: Union[str, Sequence[str], None] = ('9596e2205eed', 'a6c2f9d1e4b7')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
