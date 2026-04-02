import pytest


BASE = "/api/v1/profiles/policies"


@pytest.mark.asyncio
async def test_create_policy_profile(client, policy_profile_data):
    resp = await client.post(BASE, json=policy_profile_data)
    assert resp.status_code == 201
    data = resp.json()["data"]
    assert data["replica_min"] == 2
    assert data["replica_max"] == 8


@pytest.mark.asyncio
async def test_create_policy_profile_replica_range_invalid(client):
    resp = await client.post(BASE, json={
        "name": "실패",
        "replica_min": 8,
        "replica_max": 2,
        "hpa_metric": "GPU_UTIL",
        "hpa_threshold": 75.0,
    })
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_create_policy_profile_threshold_range(client):
    resp = await client.post(BASE, json={
        "name": "실패",
        "replica_min": 1,
        "replica_max": 4,
        "hpa_metric": "CPU",
        "hpa_threshold": 110.0,
    })
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_get_update_delete_policy_profile(client, policy_profile_data):
    create_resp = await client.post(BASE, json=policy_profile_data)
    pid = create_resp.json()["data"]["id"]

    resp = await client.get(f"{BASE}/{pid}")
    assert resp.status_code == 200

    resp = await client.put(f"{BASE}/{pid}", json={"batch_size": 32})
    assert resp.status_code == 200
    assert resp.json()["data"]["batch_size"] == 32

    resp = await client.delete(f"{BASE}/{pid}")
    assert resp.status_code == 204


@pytest.mark.asyncio
async def test_delete_profile_in_use(client, workload_profile_data, model_profile_data,
                                     infra_profile_data, policy_profile_data):
    """시나리오에 연결된 프로파일 삭제 시 409 반환"""
    w = (await client.post("/api/v1/profiles/workloads", json=workload_profile_data)).json()["data"]
    m = (await client.post("/api/v1/profiles/models", json=model_profile_data)).json()["data"]
    i = (await client.post("/api/v1/profiles/infra", json=infra_profile_data)).json()["data"]
    p = (await client.post(BASE, json=policy_profile_data)).json()["data"]

    # 시나리오 생성 (Phase 6에서 API가 없으므로 직접 DB에 넣을 수 없어 Skip 가능)
    # 이 테스트는 Phase 6 이후 활성화
    # scenario = await client.post("/api/v1/scenarios", json={...})
    # resp = await client.delete(f"{BASE}/{p['id']}")
    # assert resp.status_code == 409
