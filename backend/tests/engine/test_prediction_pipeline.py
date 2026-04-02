"""SimulationRunner 통합 테스트.

HTTP 레이어를 통하는 test_simulations.py와 달리,
SimulationRunner.run()을 직접 호출하여 파이프라인 내부 동작과
경계 케이스를 검증한다.
"""
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.enums import ScenarioStatus
from app.engine.simulation_runner import SimulationRunner
from app.repositories.scenario_repo import ScenarioRepository
from app.repositories.simulation_result_repo import SimulationResultRepository

# ── 공통 픽스처 데이터 ─────────────────────────────────────────────────────────

BENCHMARK_BASE = "/api/v1/benchmarks"

_SMALL_MODEL = {
    "name": "Llama3-7B FP16 (pipeline)",
    "model_family": "llama3",
    "model_size_b": 7.0,
    "precision": "FP16",
    "memory_footprint_gb": 7.0,
    "compute_intensity": "MEDIUM",
    "runtime_engine": "VLLM",
    "supports_dynamic_batching": True,
}

_BASE_POLICY = {
    "name": "Pipeline 테스트 정책",
    "replica_min": 2,
    "replica_max": 8,
    "hpa_metric": "GPU_UTIL",
    "hpa_threshold": 75.0,
    "scale_up_cooldown_sec": 60,
    "scale_down_cooldown_sec": 300,
    "batch_size": 16,
    "concurrency_per_replica": 4,
    "routing_policy": "LEAST_CONN",
}


async def _create_profiles(client, workload_data=None, policy_data=None, model_data=None, infra_data=None):
    """프로파일 4개를 생성하고 ID dict를 반환."""
    if workload_data is None:
        workload_data = {
            "name": "Pipeline 워크로드",
            "workload_type": "LLM_INFERENCE",
            "request_rate_rps": 50.0,
            "burstiness": 2.5,
            "input_token_length": 512,
            "output_token_length": 256,
            "timeout_ms": 3000,
        }
    if model_data is None:
        model_data = _SMALL_MODEL
    if infra_data is None:
        infra_data = {
            "name": "Pipeline 인프라",
            "gpu_type": "A100_80G",
            "gpu_count_per_node": 4,
            "mig_enabled": False,
            "cpu_cores_per_node": 96,
            "memory_gb_per_node": 512,
            "node_count": 2,
            "cost_per_hour": 12.0,
        }
    if policy_data is None:
        policy_data = _BASE_POLICY

    w = (await client.post("/api/v1/profiles/workloads", json=workload_data)).json()["data"]
    m = (await client.post("/api/v1/profiles/models", json=model_data)).json()["data"]
    i = (await client.post("/api/v1/profiles/infra", json=infra_data)).json()["data"]
    p = (await client.post("/api/v1/profiles/policies", json=policy_data)).json()["data"]
    return {"workload": w["id"], "model": m["id"], "infra": i["id"], "policy": p["id"]}


async def _seed_benchmarks(client, count: int = 3, base_latency: float = 30.0,
                            base_throughput: float = 25.0):
    """benchmark 레코드를 count개 등록하고 사용된 batch_size 목록을 반환."""
    batches = [4, 8, 16, 32, 64][:count]
    for batch in batches:
        await client.post(BENCHMARK_BASE, json={
            "gpu_type": "A100_80G",
            "model_family": "llama3",
            "batch_size": batch,
            "concurrency": 4,
            "measured_latency_p95_ms": base_latency + batch * 2,
            "measured_throughput_rps": base_throughput,
            "measured_gpu_util_pct": 60.0,
            "measured_gpu_memory_pct": 40.0,
            "runtime_engine": "VLLM",
        })
    return batches


async def _create_scenario(client, profile_ids: dict, **overrides) -> str:
    payload = {
        "name": "Pipeline 통합 테스트",
        "workload_profile_id": profile_ids["workload"],
        "model_profile_id": profile_ids["model"],
        "infra_profile_id": profile_ids["infra"],
        "policy_profile_id": profile_ids["policy"],
        "objective": "BALANCED",
        "sla_target_p95_ms": 500,
        **overrides,
    }
    return (await client.post("/api/v1/scenarios", json=payload)).json()["data"]["id"]


# ── 기본 파이프라인 통합 ────────────────────────────────────────────────────────

class TestPipelineOutputShape:
    """SimulationRunner가 반환하는 결과의 형태와 필드 완전성을 검증."""

    async def test_all_performance_fields_populated(self, client, db_session):
        profiles = await _create_profiles(client)
        await _seed_benchmarks(client)
        scenario_id = await _create_scenario(client, profiles)

        runner = SimulationRunner(db_session)
        sim_result, _ = await runner.run(__import__("uuid").UUID(scenario_id))

        assert sim_result.latency_p50_ms is not None and sim_result.latency_p50_ms > 0
        assert sim_result.latency_p95_ms is not None and sim_result.latency_p95_ms > 0
        assert sim_result.latency_p99_ms is not None and sim_result.latency_p99_ms > 0
        assert sim_result.throughput_rps is not None and sim_result.throughput_rps > 0
        assert sim_result.queue_wait_ms is not None and sim_result.queue_wait_ms >= 0
        assert sim_result.scaling_response_sec is not None and sim_result.scaling_response_sec > 0

    async def test_all_resource_fields_populated(self, client, db_session):
        profiles = await _create_profiles(client)
        await _seed_benchmarks(client)
        scenario_id = await _create_scenario(client, profiles)

        runner = SimulationRunner(db_session)
        sim_result, _ = await runner.run(__import__("uuid").UUID(scenario_id))

        assert 0 <= sim_result.gpu_utilization_pct <= 100
        assert 0 <= sim_result.gpu_memory_usage_pct
        assert 0 <= sim_result.cpu_utilization_pct <= 100

    async def test_all_cost_fields_populated(self, client, db_session):
        profiles = await _create_profiles(client)
        await _seed_benchmarks(client)
        scenario_id = await _create_scenario(client, profiles)

        runner = SimulationRunner(db_session)
        sim_result, _ = await runner.run(__import__("uuid").UUID(scenario_id))

        assert sim_result.cost_per_hour is not None and sim_result.cost_per_hour > 0
        assert sim_result.cost_per_request is not None and sim_result.cost_per_request > 0
        assert sim_result.over_provisioning_cost is not None and sim_result.over_provisioning_cost >= 0

    async def test_risk_fields_populated(self, client, db_session):
        profiles = await _create_profiles(client)
        await _seed_benchmarks(client)
        scenario_id = await _create_scenario(client, profiles)

        runner = SimulationRunner(db_session)
        sim_result, _ = await runner.run(__import__("uuid").UUID(scenario_id))

        assert sim_result.oom_risk is not None
        assert sim_result.scaling_miss_risk is not None
        assert sim_result.instability_risk is not None
        assert 0.0 <= sim_result.sla_violation_probability <= 1.0

    async def test_confidence_score_range(self, client, db_session):
        profiles = await _create_profiles(client)
        await _seed_benchmarks(client)
        scenario_id = await _create_scenario(client, profiles)

        runner = SimulationRunner(db_session)
        sim_result, _ = await runner.run(__import__("uuid").UUID(scenario_id))

        assert 0.1 <= sim_result.confidence_score <= 1.0

    async def test_recommendations_generated(self, client, db_session):
        profiles = await _create_profiles(client)
        await _seed_benchmarks(client)
        scenario_id = await _create_scenario(client, profiles)

        runner = SimulationRunner(db_session)
        _, recommendations = await runner.run(__import__("uuid").UUID(scenario_id))

        assert len(recommendations) >= 1
        for rec in recommendations:
            assert rec.recommended_batch_size is not None
            assert rec.recommended_replica_count is not None
            assert rec.rationale


# ── 시나리오 상태 전이 ─────────────────────────────────────────────────────────

class TestScenarioStatusTransitions:
    """SimulationRunner 실행 전후 시나리오 상태 변화를 검증."""

    async def test_status_becomes_completed_on_success(self, client, db_session):
        profiles = await _create_profiles(client)
        await _seed_benchmarks(client)
        scenario_id = await _create_scenario(client, profiles)

        import uuid as _uuid
        sid = _uuid.UUID(scenario_id)
        runner = SimulationRunner(db_session)
        await runner.run(sid)

        scenario_repo = ScenarioRepository(db_session)
        scenario = await scenario_repo.get(sid)
        assert scenario.status == ScenarioStatus.COMPLETED

    async def test_status_becomes_failed_on_insufficient_benchmark(self, client, db_session):
        """벤치마크가 없으면 ValidationException → 상태 FAILED."""
        profiles = await _create_profiles(client)
        # 벤치마크 미등록
        scenario_id = await _create_scenario(client, profiles)

        import uuid as _uuid
        from app.core.exceptions import ValidationException

        sid = _uuid.UUID(scenario_id)
        runner = SimulationRunner(db_session)
        with pytest.raises(ValidationException):
            await runner.run(sid)

        scenario_repo = ScenarioRepository(db_session)
        scenario = await scenario_repo.get(sid)
        assert scenario.status == ScenarioStatus.FAILED

    async def test_result_persisted_to_db(self, client, db_session):
        profiles = await _create_profiles(client)
        await _seed_benchmarks(client)
        scenario_id = await _create_scenario(client, profiles)

        import uuid as _uuid
        sid = _uuid.UUID(scenario_id)
        runner = SimulationRunner(db_session)
        sim_result, _ = await runner.run(sid)

        result_repo = SimulationResultRepository(db_session)
        fetched = await result_repo.get(sim_result.id)
        assert fetched is not None
        assert fetched.scenario_id == sid


# ── 신뢰도 점수 경계 ──────────────────────────────────────────────────────────

class TestConfidenceScore:
    """벤치마크 수에 따른 신뢰도 점수 변화를 검증."""

    async def test_minimum_benchmark_lowers_confidence(self, client, db_session):
        """벤치마크 3개(최소치) → 신뢰도 감소."""
        profiles = await _create_profiles(client)
        await _seed_benchmarks(client, count=3)
        scenario_id = await _create_scenario(client, profiles)

        import uuid as _uuid
        runner = SimulationRunner(db_session)
        sim_result, _ = await runner.run(_uuid.UUID(scenario_id))
        confidence_min = sim_result.confidence_score

        assert confidence_min < 1.0

    async def test_more_benchmarks_yield_higher_confidence(self, client, db_session):
        """벤치마크 5개 > 3개 → 신뢰도가 같거나 높아야 함."""
        profiles_3 = await _create_profiles(client, model_data={**_SMALL_MODEL, "name": "Model-3bm"})
        await _seed_benchmarks(client, count=3)
        scenario_3 = await _create_scenario(client, profiles_3, name="3벤치마크 시나리오")

        profiles_5 = await _create_profiles(client, model_data={**_SMALL_MODEL, "name": "Model-5bm"})
        await _seed_benchmarks(client, count=5)
        scenario_5 = await _create_scenario(client, profiles_5, name="5벤치마크 시나리오")

        import uuid as _uuid
        runner = SimulationRunner(db_session)
        r3, _ = await runner.run(_uuid.UUID(scenario_3))
        r5, _ = await runner.run(_uuid.UUID(scenario_5))

        assert r5.confidence_score >= r3.confidence_score


# ── Saturation (과부하) 경로 ──────────────────────────────────────────────────

class TestSaturationPath:
    """request_rate가 처리 용량을 초과하는 포화 상태에서의 파이프라인 동작을 검증."""

    async def test_saturated_system_has_high_latency(self, client, db_session):
        """request_rate >> throughput 시 latency 급증."""
        # 처리량이 낮은 벤치마크 세팅 (throughput 1 RPS)
        profiles = await _create_profiles(client, workload_data={
            "name": "과부하 워크로드",
            "workload_type": "LLM_INFERENCE",
            "request_rate_rps": 500.0,   # 매우 높은 요청률
            "burstiness": 3.0,
            "input_token_length": 512,
            "output_token_length": 256,
            "timeout_ms": 3000,
        })
        for batch in [4, 8, 16]:
            await client.post(BENCHMARK_BASE, json={
                "gpu_type": "A100_80G",
                "model_family": "llama3",
                "batch_size": batch,
                "concurrency": 4,
                "measured_latency_p95_ms": 100.0,
                "measured_throughput_rps": 5.0,  # 낮은 처리량
                "measured_gpu_util_pct": 95.0,
                "measured_gpu_memory_pct": 85.0,
                "runtime_engine": "VLLM",
            })

        scenario_id = await _create_scenario(client, profiles, name="과부하 시나리오")

        import uuid as _uuid
        runner = SimulationRunner(db_session)
        sim_result, _ = await runner.run(_uuid.UUID(scenario_id))

        # 포화 상태 → latency가 비정상적으로 높아야 함
        assert sim_result.latency_p95_ms > 100.0

    async def test_saturated_system_has_high_queue_wait(self, client, db_session):
        """포화 상태에서 queue_wait_ms 급증."""
        profiles = await _create_profiles(client, workload_data={
            "name": "과부하 워크로드 Q",
            "workload_type": "LLM_INFERENCE",
            "request_rate_rps": 500.0,
            "burstiness": 3.0,
            "input_token_length": 512,
            "output_token_length": 256,
            "timeout_ms": 3000,
        })
        for batch in [4, 8, 16]:
            await client.post(BENCHMARK_BASE, json={
                "gpu_type": "A100_80G",
                "model_family": "llama3",
                "batch_size": batch,
                "concurrency": 4,
                "measured_latency_p95_ms": 100.0,
                "measured_throughput_rps": 5.0,
                "measured_gpu_util_pct": 95.0,
                "measured_gpu_memory_pct": 85.0,
                "runtime_engine": "VLLM",
            })
        scenario_id = await _create_scenario(client, profiles, name="과부하 큐 시나리오")

        import uuid as _uuid
        runner = SimulationRunner(db_session)
        sim_result, _ = await runner.run(_uuid.UUID(scenario_id))

        assert sim_result.queue_wait_ms > 0


# ── 비용 계산 ─────────────────────────────────────────────────────────────────

class TestCostCalculation:
    """비용 추정 로직의 경계 케이스를 검증."""

    async def test_cost_per_request_consistent_with_cost_per_hour(self, client, db_session):
        """cost_per_request ≈ cost_per_hour / (throughput_rps × 3600)."""
        profiles = await _create_profiles(client)
        await _seed_benchmarks(client)
        scenario_id = await _create_scenario(client, profiles)

        import uuid as _uuid
        runner = SimulationRunner(db_session)
        sim_result, _ = await runner.run(_uuid.UUID(scenario_id))

        expected_cost_per_req = (
            sim_result.cost_per_hour / (sim_result.throughput_rps * 3600)
        )
        assert sim_result.cost_per_request == pytest.approx(expected_cost_per_req, rel=0.01)

    async def test_cost_per_hour_positive(self, client, db_session):
        profiles = await _create_profiles(client)
        await _seed_benchmarks(client)
        scenario_id = await _create_scenario(client, profiles)

        import uuid as _uuid
        runner = SimulationRunner(db_session)
        sim_result, _ = await runner.run(_uuid.UUID(scenario_id))

        assert sim_result.cost_per_hour > 0
        assert sim_result.over_provisioning_cost >= 0


# ── 파이프라인 순서 / 엔진 버전 ───────────────────────────────────────────────

class TestEngineMetadata:
    async def test_engine_version_recorded(self, client, db_session):
        profiles = await _create_profiles(client)
        await _seed_benchmarks(client)
        scenario_id = await _create_scenario(client, profiles)

        import uuid as _uuid
        from app.engine.simulation_runner import ENGINE_VERSION
        runner = SimulationRunner(db_session)
        sim_result, _ = await runner.run(_uuid.UUID(scenario_id))

        assert sim_result.engine_version == ENGINE_VERSION

    async def test_scenario_version_recorded(self, client, db_session):
        """시뮬레이션 결과에 시나리오의 현재 버전이 기록된다."""
        profiles = await _create_profiles(client)
        await _seed_benchmarks(client)
        scenario_id = await _create_scenario(client, profiles)

        import uuid as _uuid
        runner = SimulationRunner(db_session)
        sim_result, _ = await runner.run(_uuid.UUID(scenario_id))

        # 최초 생성이면 버전 1
        assert sim_result.scenario_version == 1

    async def test_multiple_runs_create_multiple_results(self, client, db_session):
        """같은 시나리오를 두 번 실행하면 결과가 2개 저장된다."""
        profiles = await _create_profiles(client)
        await _seed_benchmarks(client)
        scenario_id = await _create_scenario(client, profiles)

        import uuid as _uuid
        sid = _uuid.UUID(scenario_id)
        runner = SimulationRunner(db_session)
        await runner.run(sid)
        await runner.run(sid)

        result_repo = SimulationResultRepository(db_session)
        results = await result_repo.list_by_scenario(sid)
        assert len(results) == 2
