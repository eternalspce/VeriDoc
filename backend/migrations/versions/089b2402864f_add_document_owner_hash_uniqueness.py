"""add document owner hash uniqueness

Revision ID: 089b2402864f
Revises: 80da1eeb5d76
Create Date: 2026-12-14 23:09:55.242493

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '089b2402864f'
down_revision: Union[str, Sequence[str], None] = '80da1eeb5d76'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_unique_constraint(
        "uq_documents_uploaded_by_sha256",
        "documents",
        ["uploaded_by", "sha256"],
    )


def downgrade() -> None:
    op.drop_constraint(
        "uq_documents_uploaded_by_sha256",
        "documents",
        type_="unique",
    )