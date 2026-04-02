"""initial_schema

Revision ID: a12c12acc4ef
Revises:
Create Date: 2026-03-27
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSON, UUID

revision = "a12c12acc4ef"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # workload_profiles
    op.create_table(
        "workload_profiles",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("workload_type", sa.String(50), nullable=False),
        sa.Column("request_rate_rps", sa.Float, nullable=False),
        sa.Column("burstiness", sa.Float, nullable=False, server_default="1.0"),
        sa.Column("payload_size_kb", sa.Float),
        sa.Column("input_token_length", sa.Integer),
        sa.Column("output_token_length", sa.Integer),
        sa.Column("request_mix", JSON),
        sa.Column("timeout_ms", sa.Integer, nullable=False, server_default="3000"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )

    # model_profiles
    op.create_table(
        "model_profiles",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("model_family", sa.String(100), nullable=False),
        sa.Column("model_size_b", sa.Float, nullable=False),
        sa.Column("precision", sa.String(10), nullable=False),
        sa.Column("memory_footprint_gb", sa.Float, nullable=False),
        sa.Column("compute_intensity", sa.String(10), nullable=False),
        sa.Column("runtime_engine", sa.String(20), nullable=False),
        sa.Column("supports_dynamic_batching", sa.Boolean, nullable=False, server_default="false"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )

    # infra_profiles
    op.create_table(
        "infra_profiles",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("gpu_type", sa.String(20), nullable=False),
        sa.Column("gpu_count_per_node", sa.Integer, nullable=False),
        sa.Column("mig_enabled", sa.Boolean, nullable=False, server_default="false"),
        sa.Column("mig_profile", sa.String(50)),
        sa.Column("cpu_cores_per_node", sa.Integer, nullable=False),
        sa.Column("memory_gb_per_node", sa.Integer, nullable=False),
        sa.Column("node_count", sa.Integer, nullable=False, server_default="1"),
        sa.Column("network_bandwidth_gbps", sa.Float),
        sa.Column("cost_per_hour", sa.Float, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )

    # policy_profiles
    op.create_table(
        "policy_profiles",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("replica_min", sa.Integer, nullable=False, server_default="1"),
        sa.Column("replica_max", sa.Integer, nullable=False),
        sa.Column("hpa_metric", sa.String(20), nullable=False),
        sa.Column("hpa_threshold", sa.Float, nullable=False),
        sa.Column("scale_up_cooldown_sec", sa.Integer, nullable=False, server_default="60"),
        sa.Column("scale_down_cooldown_sec", sa.Integer, nullable=False, server_default="300"),
        sa.Column("batch_size", sa.Integer, nullable=False, server_default="1"),
        sa.Column("max_queue_delay_ms", sa.Integer),
        sa.Column("concurrency_per_replica", sa.Integer, nullable=False, server_default="1"),
        sa.Column("routing_policy", sa.String(20), nullable=False, server_default="ROUND_ROBIN"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )

    # scenarios
    op.create_table(
        "scenarios",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("description", sa.Text),
        sa.Column("status", sa.String(20), nullable=False, server_default="DRAFT"),
        sa.Column("workload_profile_id", UUID(as_uuid=True), sa.ForeignKey("workload_profiles.id"), nullable=False),
        sa.Column("model_profile_id", UUID(as_uuid=True), sa.ForeignKey("model_profiles.id"), nullable=False),
        sa.Column("infra_profile_id", UUID(as_uuid=True), sa.ForeignKey("infra_profiles.id"), nullable=False),
        sa.Column("policy_profile_id", UUID(as_uuid=True), sa.ForeignKey("policy_profiles.id"), nullable=False),
        sa.Column("objective", sa.String(20), nullable=False, server_default="BALANCED"),
        sa.Column("sla_target_p95_ms", sa.Integer),
        sa.Column("cost_limit_per_hour", sa.Float),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_index("idx_scenarios_status", "scenarios", ["status"])
    op.create_index("idx_scenarios_objective", "scenarios", ["objective"])
    op.create_index("idx_scenarios_created_at", "scenarios", ["created_at"])

    # simulation_results
    op.create_table(
        "simulation_results",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("scenario_id", UUID(as_uuid=True), sa.ForeignKey("scenarios.id", ondelete="CASCADE"), nullable=False),
        sa.Column("predicted_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("engine_version", sa.String(20), nullable=False),
        sa.Column("latency_p50_ms", sa.Float),
        sa.Column("latency_p95_ms", sa.Float),
        sa.Column("latency_p99_ms", sa.Float),
        sa.Column("throughput_rps", sa.Float),
        sa.Column("queue_wait_ms", sa.Float),
        sa.Column("scaling_response_sec", sa.Float),
        sa.Column("gpu_utilization_pct", sa.Float),
        sa.Column("gpu_memory_usage_pct", sa.Float),
        sa.Column("cpu_utilization_pct", sa.Float),
        sa.Column("memory_pressure_pct", sa.Float),
        sa.Column("cost_per_hour", sa.Float),
        sa.Column("cost_per_request", sa.Float),
        sa.Column("over_provisioning_cost", sa.Float),
        sa.Column("oom_risk", sa.String(10)),
        sa.Column("sla_violation_probability", sa.Float),
        sa.Column("scaling_miss_risk", sa.String(10)),
        sa.Column("instability_risk", sa.String(10)),
        sa.Column("bottlenecks", JSON),
        sa.Column("confidence_score", sa.Float),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_index("idx_sim_results_scenario_id", "simulation_results", ["scenario_id"])
    op.create_index("idx_sim_results_predicted_at", "simulation_results", ["predicted_at"])

    # recommendations
    op.create_table(
        "recommendations",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("simulation_result_id", UUID(as_uuid=True), sa.ForeignKey("simulation_results.id", ondelete="CASCADE"), nullable=False),
        sa.Column("recommendation_type", sa.String(20), nullable=False),
        sa.Column("recommended_batch_size", sa.Integer),
        sa.Column("recommended_replica_count", sa.Integer),
        sa.Column("recommended_hpa_threshold", sa.Float),
        sa.Column("recommended_mig_profile", sa.String(50)),
        sa.Column("expected_improvement", JSON),
        sa.Column("rationale", sa.Text),
        sa.Column("rank", sa.Integer, nullable=False, server_default="1"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_index("idx_recommendations_result_id", "recommendations", ["simulation_result_id"])
    op.create_index("idx_recommendations_type", "recommendations", ["recommendation_type"])

    # benchmark_records
    op.create_table(
        "benchmark_records",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("gpu_type", sa.String(20), nullable=False),
        sa.Column("model_family", sa.String(100), nullable=False),
        sa.Column("batch_size", sa.Integer, nullable=False),
        sa.Column("concurrency", sa.Integer, nullable=False),
        sa.Column("mig_profile", sa.String(50)),
        sa.Column("measured_latency_p95_ms", sa.Float, nullable=False),
        sa.Column("measured_throughput_rps", sa.Float, nullable=False),
        sa.Column("measured_gpu_util_pct", sa.Float, nullable=False),
        sa.Column("measured_gpu_memory_pct", sa.Float, nullable=False),
        sa.Column("runtime_engine", sa.String(20), nullable=False),
        sa.Column("environment_tag", sa.String(100)),
        sa.Column("measured_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_index("idx_benchmark_gpu_model", "benchmark_records", ["gpu_type", "model_family"])
    op.create_index("idx_benchmark_batch_concurrency", "benchmark_records", ["batch_size", "concurrency"])
    op.create_index("idx_benchmark_measured_at", "benchmark_records", ["measured_at"])

    # feedback_records
    op.create_table(
        "feedback_records",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("simulation_result_id", UUID(as_uuid=True), sa.ForeignKey("simulation_results.id"), nullable=False),
        sa.Column("actual_latency_p95_ms", sa.Float),
        sa.Column("actual_throughput_rps", sa.Float),
        sa.Column("actual_gpu_util_pct", sa.Float),
        sa.Column("actual_cost_per_hour", sa.Float),
        sa.Column("latency_error_pct", sa.Float),
        sa.Column("throughput_error_pct", sa.Float),
        sa.Column("sla_violated", sa.Boolean, nullable=False, server_default="false"),
        sa.Column("drift_detected", sa.Boolean, nullable=False, server_default="false"),
        sa.Column("source", sa.String(20), nullable=False, server_default="MANUAL"),
        sa.Column("collected_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_index("idx_feedback_result_id", "feedback_records", ["simulation_result_id"])
    op.create_index("idx_feedback_collected_at", "feedback_records", ["collected_at"])


def downgrade() -> None:
    op.drop_table("feedback_records")
    op.drop_table("benchmark_records")
    op.drop_table("recommendations")
    op.drop_table("simulation_results")
    op.drop_table("scenarios")
    op.drop_table("policy_profiles")
    op.drop_table("infra_profiles")
    op.drop_table("model_profiles")
    op.drop_table("workload_profiles")
