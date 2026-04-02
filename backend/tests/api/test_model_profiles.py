import pytest


BASE = "/api/v1/profiles/models"


@pytest.mark.asyncio
async def test_create_model_profile(client, model_profile_data):
    resp = await client.post(BASE, json=model_profile_data)
    assert resp.status_code == 201
    data = resp.json()["data"]
    assert data["model_family"] == "llama3"
    assert data["supports_dynamic_batching"] is True


@pytest.mark.asyncio
async def test_create_model_profile_invalid_precision(client):
    resp = await client.post(BASE, json={
        "name": "테스트",
        "model_family": "llama3",
        "model_size_b": 7.0,
        "precision": "FP8",
        "memory_footprint_gb": 7.0,
        "compute_intensity": "HIGH",
        "runtime_engine": "VLLM",
    })
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_get_model_profile(client, model_profile_data):
    create_resp = await client.post(BASE, json=model_profile_data)
    pid = create_resp.json()["data"]["id"]
    resp = await client.get(f"{BASE}/{pid}")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_update_model_profile(client, model_profile_data):
    create_resp = await client.post(BASE, json=model_profile_data)
    pid = create_resp.json()["data"]["id"]
    resp = await client.put(f"{BASE}/{pid}", json={"name": "수정됨"})
    assert resp.status_code == 200
    assert resp.json()["data"]["name"] == "수정됨"


@pytest.mark.asyncio
async def test_delete_model_profile(client, model_profile_data):
    create_resp = await client.post(BASE, json=model_profile_data)
    pid = create_resp.json()["data"]["id"]
    resp = await client.delete(f"{BASE}/{pid}")
    assert resp.status_code == 204
