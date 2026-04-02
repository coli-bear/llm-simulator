"""add_scenario_versioning

Revision ID: b7f3e9d1a2c4
Revises: a12c12acc4ef
Create Date: 2026-03-30
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSON, UUID

revision = "b7f3e9d1a2c4"
down_revision = "a12c12acc4ef"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("scenarios", sa.Column("version", sa.Integer, nullable=False, server_default="1"))
    op.add_column("simulation_results", sa.Column("scenario_version", sa.Integer))
    op.create_table(
        "scenario_versions",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("scenario_id", UUID(as_uuid=True), sa.ForeignKey("scenarios.id", ondelete="CASCADE"), nullable=False),
        sa.Column("version", sa.Integer, nullable=False),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("description", sa.String),
        sa.Column("workload_profile_id", UUID(as_uuid=True), nullable=False),
        sa.Column("model_profile_id", UUID(as_uuid=True), nullable=False),
        sa.Column("infra_profile_id", UUID(as_uuid=True), nullable=False),
        sa.Column("policy_profile_id", UUID(as_uuid=True), nullable=False),
        sa.Column("objective", sa.String(20), nullable=False),
        sa.Column("sla_target_p95_ms", sa.Integer),
        sa.Column("cost_limit_per_hour", sa.Float),
        sa.Column("changes", JSON),  # list of {field, label, old_value, new_value}
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_index("ix_scenario_versions_scenario_id", "scenario_versions", ["scenario_id"])


def downgrade() -> None:
    op.drop_index("ix_scenario_versions_scenario_id")
    op.drop_table("scenario_versions")
    op.drop_column("simulation_results", "scenario_version")
    op.drop_column("scenarios", "version")
