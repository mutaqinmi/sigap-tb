"""rename programmer enum value

Revision ID: f7ea04f47c27
Revises: 18bb13ecb9d1
Create Date: 2026-12-30 21:22:29.670324

"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = 'f7ea04f47c27'
down_revision: Union[str, Sequence[str], None] = '18bb13ecb9d1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        "ALTER TYPE user_role RENAME VALUE 'programer_tb' TO 'programer'"
    )


def downgrade() -> None:
    op.execute(
        "ALTER TYPE user_role RENAME VALUE 'programer' TO 'programer_tb'"
    )
