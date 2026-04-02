import uuid

import pytest

BENCHMARK_BASE = "/api/v1/benchmarks"
COMPARE_URL = "/api/v1/comparisons"

_SMALL_MODEL = {
    "name": "Llama3-7B FP16 (compare)",
    "model_family": "llama3",
    "model_size_b": 7.0,
    "precision": "FP16",
    "memory_footprint_gb": 7.0,
    "compute_intensity": "MEDIUM",
    "runtime_engine": "VLLM",
    "supports_dynamic_batching": True,
}


@pytest.fixture
async def two_simulated_scenarios(client, workload_profile_data, infra_profile_data, policy_profile_data):
    """시뮬레이션까지 완료된 시나리오 2개의 ID를 반환."""
    w = (await client.post("/api/v1/profiles/workloads", json=workload_profile_data)).json()["data"]
    m = (await client.post("/api/v1/profiles/models", json=_SMALL_MODEL)).json()["data"]
    i = (await client.post("/api/v1/profiles/infra", json=infra_profile_data)).json()["data"]
    p = (await client.post("/api/v1/profiles/policies", json=policy_profile_data)).json()["data"]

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

    scenario_ids = []
    for name in ["비교 시나리오 A", "비교 시나리오 B"]:
        payload = {
            "name": name,
            "workload_profile_id": w["id"],
            "model_profile_id": m["id"],
            "infra_profile_id": i["id"],
            "policy_profile_id": p["id"],
            "objective": "BALANCED",
            "sla_target_p95_ms": 500,
        }
        scenario = (await client.post("/api/v1/scenarios", json=payload)).json()["data"]
        await client.post(f"/api/v1/scenarios/{scenario['id']}/simulate")
        scenario_ids.append(scenario["id"])

    return scenario_ids


# ── 정상 케이스 ───────────────────────────────────────────────────────────────

async def test_compare_scenarios(client, two_simulated_scenarios):
    resp = await client.post(COMPARE_URL, json={
        "name": "A vs B 비교",
        "scenario_ids": two_simulated_scenarios,
    })
    assert resp.status_code == 200
    data = resp.json()["data"]

    assert data["comparison_name"] == "A vs B 비교"
    assert len(data["scenarios"]) == 2

    for item in data["scenarios"]:
        assert item["scenario_name"] in ["비교 시나리오 A", "비교 시나리오 B"]
        assert item["latency_p95_ms"] is not None
        assert item["cost_per_hour"] is not None
        assert item["sla_violation_probability"] is not None


async def test_compare_best_by_populated(client, two_simulated_scenarios):
    resp = await client.post(COMPARE_URL, json={
        "name": "best_by 검증",
        "scenario_ids": two_simulated_scenarios,
    })
    assert resp.status_code == 200
    best_by = resp.json()["data"]["best_by"]

    assert best_by["cost"] is not None
    assert best_by["latency"] is not None
    assert best_by["sla_safety"] is not None

    valid_ids = set(two_simulated_scenarios)
    assert best_by["cost"] in valid_ids
    assert best_by["latency"] in valid_ids
    assert best_by["sla_safety"] in valid_ids


async def test_compare_scenario_without_simulation(client, workload_profile_data, infra_profile_data, policy_profile_data):
    """시뮬레이션 결과가 없는 시나리오도 null 값으로 정상 반환."""
    w = (await client.post("/api/v1/profiles/workloads", json=workload_profile_data)).json()["data"]
    m = (await client.post("/api/v1/profiles/models", json=_SMALL_MODEL)).json()["data"]
    i = (await client.post("/api/v1/profiles/infra", json=infra_profile_data)).json()["data"]
    p = (await client.post("/api/v1/profiles/policies", json=policy_profile_data)).json()["data"]

    scenario_ids = []
    for name in ["결과 없는 시나리오 1", "결과 없는 시나리오 2"]:
        payload = {
            "name": name,
            "workload_profile_id": w["id"],
            "model_profile_id": m["id"],
            "infra_profile_id": i["id"],
            "policy_profile_id": p["id"],
            "objective": "BALANCED",
        }
        s = (await client.post("/api/v1/scenarios", json=payload)).json()["data"]
        scenario_ids.append(s["id"])

    resp = await client.post(COMPARE_URL, json={
        "name": "결과 없는 비교",
        "scenario_ids": scenario_ids,
    })
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert len(data["scenarios"]) == 2
    for item in data["scenarios"]:
        assert item["latency_p95_ms"] is None
        assert item["cost_per_hour"] is None


# ── 에러 케이스 ───────────────────────────────────────────────────────────────

async def test_compare_scenario_not_found(client):
    resp = await client.post(COMPARE_URL, json={
        "name": "존재하지 않는 시나리오",
        "scenario_ids": [str(uuid.uuid4()), str(uuid.uuid4())],
    })
    assert resp.status_code == 404


async def test_compare_single_scenario_rejected(client, two_simulated_scenarios):
    """시나리오 1개만 입력 시 422."""
    resp = await client.post(COMPARE_URL, json={
        "name": "단일 시나리오",
        "scenario_ids": [two_simulated_scenarios[0]],
    })
    assert resp.status_code == 422


async def test_compare_empty_name_rejected(client, two_simulated_scenarios):
    resp = await client.post(COMPARE_URL, json={
        "name": "",
        "scenario_ids": two_simulated_scenarios,
    })
    assert resp.status_code == 422
