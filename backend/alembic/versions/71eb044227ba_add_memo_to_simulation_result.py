"""add_memo_to_simulation_result

Revision ID: 71eb044227ba
Revises: b7f3e9d1a2c4
Create Date: 2026-04-02

"""
from alembic import op
import sqlalchemy as sa

revision = '71eb044227ba'
down_revision = 'b7f3e9d1a2c4'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('simulation_results', sa.Column('memo', sa.String(), nullable=True))


def downgrade() -> None:
    op.drop_column('simulation_results', 'memo')
