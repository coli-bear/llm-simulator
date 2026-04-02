import uuid

import pytest


BASE = "/api/v1/scenarios"


@pytest.fixture
async def all_profiles(client, workload_profile_data, infra_profile_data, policy_profile_data):
    """4개 프로파일을 생성하고 ID를 반환 (GPU 메모리 검증 통과하도록 작은 모델 사용)"""
    w = (await client.post("/api/v1/profiles/workloads", json=workload_profile_data)).json()["data"]
    # memory_footprint_gb * concurrency(4) = 7*4 = 28GB < 80*4*0.95 = 304GB
    small_model = {
        "name": "Llama3-7B FP16",
        "model_family": "llama3",
        "model_size_b": 7.0,
        "precision": "FP16",
        "memory_footprint_gb": 7.0,
        "compute_intensity": "MEDIUM",
        "runtime_engine": "VLLM",
        "supports_dynamic_batching": True,
    }
    m = (await client.post("/api/v1/profiles/models", json=small_model)).json()["data"]
    i = (await client.post("/api/v1/profiles/infra", json=infra_profile_data)).json()["data"]
    p = (await client.post("/api/v1/profiles/policies", json=policy_profile_data)).json()["data"]
    return {
        "workload_profile_id": w["id"],
        "model_profile_id": m["id"],
        "infra_profile_id": i["id"],
        "policy_profile_id": p["id"],
    }


@pytest.fixture
def scenario_data(all_profiles):
    return {
        "name": "테스트 시나리오",
        "description": "A100 4GPU 노드에서 Llama3-70B 추론",
        **all_profiles,
        "objective": "BALANCED",
        "sla_target_p95_ms": 500,
    }


# ── 생성 ───────────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_create_scenario(client, scenario_data):
    resp = await client.post(BASE, json=scenario_data)
    assert resp.status_code == 201
    data = resp.json()["data"]
    assert data["name"] == "테스트 시나리오"
    assert data["status"] == "DRAFT"
    assert data["objective"] == "BALANCED"


@pytest.mark.asyncio
async def test_create_scenario_missing_profile(client, all_profiles):
    payload = {
        "name": "실패",
        **all_profiles,
        "workload_profile_id": str(uuid.uuid4()),  # 존재하지 않는 ID
    }
    resp = await client.post(BASE, json=payload)
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "WORKLOAD_PROFILE_NOT_FOUND"


@pytest.mark.asyncio
async def test_create_scenario_gpu_memory_exceeded(client, model_profile_data, infra_profile_data,
                                                    policy_profile_data, workload_profile_data):
    """GPU 메모리 초과 시 422 반환"""
    w = (await client.post("/api/v1/profiles/workloads", json=workload_profile_data)).json()["data"]
    # 모델 메모리를 극단적으로 높게 설정
    big_model = {**model_profile_data, "name": "초대형 모델", "memory_footprint_gb": 500.0}
    m = (await client.post("/api/v1/profiles/models", json=big_model)).json()["data"]
    # GPU 1개만
    small_infra = {**infra_profile_data, "name": "작은 인프라", "gpu_count_per_node": 1}
    i = (await client.post("/api/v1/profiles/infra", json=small_infra)).json()["data"]
    p = (await client.post("/api/v1/profiles/policies", json=policy_profile_data)).json()["data"]

    payload = {
        "name": "GPU 부족",
        "workload_profile_id": w["id"],
        "model_profile_id": m["id"],
        "infra_profile_id": i["id"],
        "policy_profile_id": p["id"],
    }
    resp = await client.post(BASE, json=payload)
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "GPU_MEMORY_EXCEEDED"


@pytest.mark.asyncio
async def test_create_scenario_invalid_replica_range(client, workload_profile_data,
                                                      model_profile_data, infra_profile_data):
    """replica_min > replica_max 시 422 반환 (Pydantic 레벨에서 검증)"""
    w = (await client.post("/api/v1/profiles/workloads", json=workload_profile_data)).json()["data"]
    m = (await client.post("/api/v1/profiles/models", json=model_profile_data)).json()["data"]
    i = (await client.post("/api/v1/profiles/infra", json=infra_profile_data)).json()["data"]
    # PolicyProfile 자체가 replica_min > replica_max 를 거부
    bad_policy = {
        "name": "잘못된 정책",
        "replica_min": 10,
        "replica_max": 2,
        "hpa_metric": "GPU_UTIL",
        "hpa_threshold": 75.0,
    }
    resp = await client.post("/api/v1/profiles/policies", json=bad_policy)
    assert resp.status_code == 422


# ── 조회 ───────────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_get_scenario_detail(client, scenario_data):
    """GET /scenarios/{id} 는 프로파일 상세 포함"""
    create_resp = await client.post(BASE, json=scenario_data)
    sid = create_resp.json()["data"]["id"]

    resp = await client.get(f"{BASE}/{sid}")
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["id"] == sid
    assert "workload_profile" in data
    assert "model_profile" in data
    assert "infra_profile" in data
    assert "policy_profile" in data


@pytest.mark.asyncio
async def test_get_scenario_not_found(client):
    resp = await client.get(f"{BASE}/{uuid.uuid4()}")
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "SCENARIO_NOT_FOUND"


@pytest.mark.asyncio
async def test_list_scenarios(client, scenario_data):
    await client.post(BASE, json=scenario_data)
    resp = await client.get(BASE)
    assert resp.status_code == 200
    body = resp.json()
    assert body["meta"]["total"] >= 1
    assert len(body["data"]) >= 1


@pytest.mark.asyncio
async def test_list_scenarios_filter_status(client, scenario_data):
    await client.post(BASE, json=scenario_data)
    resp = await client.get(BASE, params={"status": "DRAFT"})
    assert resp.status_code == 200
    for item in resp.json()["data"]:
        assert item["status"] == "DRAFT"


# ── 수정 ───────────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_update_scenario(client, scenario_data):
    create_resp = await client.post(BASE, json=scenario_data)
    sid = create_resp.json()["data"]["id"]

    resp = await client.put(f"{BASE}/{sid}", json={"name": "수정된 시나리오", "objective": "COST_MINIMIZE"})
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["name"] == "수정된 시나리오"
    assert data["objective"] == "COST_MINIMIZE"


@pytest.mark.asyncio
async def test_update_scenario_not_found(client):
    resp = await client.put(f"{BASE}/{uuid.uuid4()}", json={"name": "없음"})
    assert resp.status_code == 404


# ── 삭제 ───────────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_delete_scenario(client, scenario_data):
    create_resp = await client.post(BASE, json=scenario_data)
    sid = create_resp.json()["data"]["id"]

    resp = await client.delete(f"{BASE}/{sid}")
    assert resp.status_code == 204

    resp2 = await client.get(f"{BASE}/{sid}")
    assert resp2.status_code == 404


@pytest.mark.asyncio
async def test_delete_scenario_not_found(client):
    resp = await client.delete(f"{BASE}/{uuid.uuid4()}")
    assert resp.status_code == 404


# ── 프로파일 삭제 보호 ─────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_delete_profile_in_use_by_scenario(client, scenario_data, all_profiles):
    """시나리오에 연결된 프로파일 삭제 시 409"""
    await client.post(BASE, json=scenario_data)

    resp = await client.delete(f"/api/v1/profiles/workloads/{all_profiles['workload_profile_id']}")
    assert resp.status_code == 409
    assert resp.json()["error"]["code"] == "PROFILE_IN_USE"
