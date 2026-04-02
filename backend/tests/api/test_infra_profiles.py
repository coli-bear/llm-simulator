import pytest


BASE = "/api/v1/profiles/infra"


@pytest.mark.asyncio
async def test_create_infra_profile(client, infra_profile_data):
    resp = await client.post(BASE, json=infra_profile_data)
    assert resp.status_code == 201
    data = resp.json()["data"]
    assert data["gpu_type"] == "A100_80G"
    assert data["mig_enabled"] is False


@pytest.mark.asyncio
async def test_create_infra_profile_mig_validation(client):
    resp = await client.post(BASE, json={
        "name": "MIG 실패",
        "gpu_type": "A100_80G",
        "gpu_count_per_node": 4,
        "mig_enabled": True,
        # mig_profile 없음
        "cpu_cores_per_node": 96,
        "memory_gb_per_node": 512,
        "cost_per_hour": 12.0,
    })
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_list_infra_profiles_filter_gpu_type(client, infra_profile_data):
    await client.post(BASE, json=infra_profile_data)
    resp = await client.get(BASE, params={"gpu_type": "A100_80G"})
    assert resp.status_code == 200
    assert resp.json()["meta"]["total"] >= 1


@pytest.mark.asyncio
async def test_get_update_delete_infra_profile(client, infra_profile_data):
    create_resp = await client.post(BASE, json=infra_profile_data)
    pid = create_resp.json()["data"]["id"]

    resp = await client.get(f"{BASE}/{pid}")
    assert resp.status_code == 200

    resp = await client.put(f"{BASE}/{pid}", json={"node_count": 4})
    assert resp.status_code == 200
    assert resp.json()["data"]["node_count"] == 4

    resp = await client.delete(f"{BASE}/{pid}")
    assert resp.status_code == 204
