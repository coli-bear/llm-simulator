"""add currency to infra profile

Revision ID: c3f4a8b2d1e5
Revises: 71eb044227ba
Create Date: 2026-04-02
"""
from alembic import op
import sqlalchemy as sa

revision = 'c3f4a8b2d1e5'
down_revision = '71eb044227ba'
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.add_column(
        'infra_profiles',
        sa.Column('currency', sa.String(3), nullable=False, server_default='USD')
    )

def downgrade() -> None:
    op.drop_column('infra_profiles', 'currency')
