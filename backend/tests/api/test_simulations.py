import uuid

import pytest


BENCHMARK_BASE = "/api/v1/benchmarks"

_SMALL_MODEL = {
    "name": "Llama3-7B FP16",
    "model_family": "llama3",
    "model_size_b": 7.0,
    "precision": "FP16",
    "memory_footprint_gb": 7.0,
    "compute_intensity": "MEDIUM",
    "runtime_engine": "VLLM",
    "supports_dynamic_batching": True,
}


@pytest.fixture
async def sim_scenario(client, workload_profile_data, infra_profile_data, policy_profile_data):
    """시뮬레이션 실행에 필요한 시나리오 + 벤치마크 3개를 생성하고 scenario_id를 반환."""
    w = (await client.post("/api/v1/profiles/workloads", json=workload_profile_data)).json()["data"]
    m = (await client.post("/api/v1/profiles/models", json=_SMALL_MODEL)).json()["data"]
    i = (await client.post("/api/v1/profiles/infra", json=infra_profile_data)).json()["data"]
    p = (await client.post("/api/v1/profiles/policies", json=policy_profile_data)).json()["data"]

    scenario_payload = {
        "name": "시뮬레이션 테스트 시나리오",
        "workload_profile_id": w["id"],
        "model_profile_id": m["id"],
        "infra_profile_id": i["id"],
        "policy_profile_id": p["id"],
        "objective": "BALANCED",
        "sla_target_p95_ms": 500,
    }
    scenario = (await client.post("/api/v1/scenarios", json=scenario_payload)).json()["data"]

    # PreValidator는 A100_80G + llama3 벤치마크 3개 이상 요구
    for batch in [4, 8, 16]:
        await client.post(BENCHMARK_BASE, json={
            "gpu_type": "A100_80G",
            "model_family": "llama3",
            "batch_size": batch,
            "concurrency": 4,
            "measured_latency_p95_ms": 30.0 + batch * 2,
            "measured_throughput_rps": 25.0,
            "measured_gpu_util_pct": 60.0,
            "measured_gpu_memory_pct": 40.0,
            "runtime_engine": "VLLM",
        })

    return scenario["id"]


# ── 시뮬레이션 실행 ─────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_run_simulation(client, sim_scenario):
    resp = await client.post(f"/api/v1/scenarios/{sim_scenario}/simulate")
    assert resp.status_code == 201
    data = resp.json()["data"]
    assert "simulation_result" in data
    assert "recommendations" in data

    result = data["simulation_result"]
    assert result["scenario_id"] == sim_scenario
    assert result["performance"]["latency_p95_ms"] is not None
    assert result["performance"]["throughput_rps"] is not None
    assert "confidence_score" in result


@pytest.mark.asyncio
async def test_run_simulation_generates_recommendations(client, sim_scenario):
    resp = await client.post(f"/api/v1/scenarios/{sim_scenario}/simulate")
    assert resp.status_code == 201
    recs = resp.json()["data"]["recommendations"]
    # 4가지 목표에 대해 추천이 생성되어야 함
    assert len(recs) >= 1
    for rec in recs:
        assert "recommendation_type" in rec
        assert "recommended_batch_size" in rec
        assert "rationale" in rec


@pytest.mark.asyncio
async def test_run_simulation_scenario_not_found(client):
    resp = await client.post(f"/api/v1/scenarios/{uuid.uuid4()}/simulate")
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "SCENARIO_NOT_FOUND"


@pytest.mark.asyncio
async def test_run_simulation_insufficient_benchmarks(client, workload_profile_data,
                                                       infra_profile_data, policy_profile_data):
    """벤치마크 없이 시뮬레이션 실행 시 400 반환."""
    w = (await client.post("/api/v1/profiles/workloads", json=workload_profile_data)).json()["data"]
    m = (await client.post("/api/v1/profiles/models", json=_SMALL_MODEL)).json()["data"]
    i = (await client.post("/api/v1/profiles/infra", json=infra_profile_data)).json()["data"]
    p = (await client.post("/api/v1/profiles/policies", json=policy_profile_data)).json()["data"]

    scenario = (await client.post("/api/v1/scenarios", json={
        "name": "벤치마크 없음",
        "workload_profile_id": w["id"],
        "model_profile_id": m["id"],
        "infra_profile_id": i["id"],
        "policy_profile_id": p["id"],
    })).json()["data"]

    resp = await client.post(f"/api/v1/scenarios/{scenario['id']}/simulate")
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "INSUFFICIENT_BENCHMARK"


# ── 결과 조회 ───────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_list_simulation_results(client, sim_scenario):
    await client.post(f"/api/v1/scenarios/{sim_scenario}/simulate")
    resp = await client.get(f"/api/v1/scenarios/{sim_scenario}/results")
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert len(data) >= 1
    assert "predicted_at" in data[0]
    assert "latency_p95_ms" in data[0]


@pytest.mark.asyncio
async def test_get_simulation_result(client, sim_scenario):
    run_resp = await client.post(f"/api/v1/scenarios/{sim_scenario}/simulate")
    result_id = run_resp.json()["data"]["simulation_result"]["id"]

    resp = await client.get(f"/api/v1/results/{result_id}")
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["simulation_result"]["id"] == result_id


@pytest.mark.asyncio
async def test_get_simulation_result_not_found(client):
    resp = await client.get(f"/api/v1/results/{uuid.uuid4()}")
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "SIMULATION_RESULT_NOT_FOUND"


# ── 피드백 ─────────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_create_feedback(client, sim_scenario):
    run_resp = await client.post(f"/api/v1/scenarios/{sim_scenario}/simulate")
    result_id = run_resp.json()["data"]["simulation_result"]["id"]

    feedback_payload = {
        "actual_latency_p95_ms": 120.0,
        "actual_throughput_rps": 22.0,
        "actual_gpu_util_pct": 58.0,
        "sla_violated": False,
        "source": "MANUAL",
    }
    resp = await client.post(f"/api/v1/simulations/{result_id}/feedback", json=feedback_payload)
    assert resp.status_code == 201
    data = resp.json()["data"]
    assert data["simulation_result_id"] == result_id
    assert data["actual_latency_p95_ms"] == 120.0
    assert data["latency_error_pct"] is not None


@pytest.mark.asyncio
async def test_create_feedback_drift_detected(client, sim_scenario):
    """예측 대비 실제 오차가 20% 초과하면 drift_detected=True."""
    run_resp = await client.post(f"/api/v1/scenarios/{sim_scenario}/simulate")
    result = run_resp.json()["data"]["simulation_result"]
    result_id = result["id"]
    predicted_latency = result["performance"]["latency_p95_ms"]

    # 예측값의 2배로 실제 latency 제출 → 오차 100% > 20%
    resp = await client.post(f"/api/v1/simulations/{result_id}/feedback", json={
        "actual_latency_p95_ms": predicted_latency * 2,
        "sla_violated": True,
        "source": "MANUAL",
    })
    assert resp.status_code == 201
    assert resp.json()["data"]["drift_detected"] is True


@pytest.mark.asyncio
async def test_list_feedback(client, sim_scenario):
    run_resp = await client.post(f"/api/v1/scenarios/{sim_scenario}/simulate")
    result_id = run_resp.json()["data"]["simulation_result"]["id"]

    await client.post(f"/api/v1/simulations/{result_id}/feedback", json={
        "actual_latency_p95_ms": 100.0,
        "source": "MANUAL",
    })
    resp = await client.get(f"/api/v1/simulations/{result_id}/feedback")
    assert resp.status_code == 200
    assert len(resp.json()["data"]) >= 1


@pytest.mark.asyncio
async def test_feedback_result_not_found(client):
    resp = await client.post(f"/api/v1/simulations/{uuid.uuid4()}/feedback", json={
        "source": "MANUAL",
    })
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "SIMULATION_RESULT_NOT_FOUND"
