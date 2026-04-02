import pytest


BASE = "/api/v1/profiles/workloads"


@pytest.mark.asyncio
async def test_create_workload_profile(client, workload_profile_data):
    resp = await client.post(BASE, json=workload_profile_data)
    assert resp.status_code == 201
    data = resp.json()["data"]
    assert data["name"] == "LLM 일반 트래픽"
    assert data["workload_type"] == "LLM_INFERENCE"
    assert "id" in data


@pytest.mark.asyncio
async def test_create_workload_profile_validation_error(client):
    resp = await client.post(BASE, json={
        "name": "실패 테스트",
        "workload_type": "LLM_INFERENCE",
        "request_rate_rps": 10.0,
        "timeout_ms": 3000,
        # input_token_length, output_token_length 누락
    })
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "VALIDATION_ERROR"


@pytest.mark.asyncio
async def test_create_workload_profile_invalid_rate(client):
    resp = await client.post(BASE, json={
        "name": "테스트",
        "workload_type": "EMBEDDING",
        "request_rate_rps": 0,
        "timeout_ms": 3000,
    })
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_list_workload_profiles(client, workload_profile_data):
    await client.post(BASE, json=workload_profile_data)
    resp = await client.get(BASE)
    assert resp.status_code == 200
    body = resp.json()
    assert body["meta"]["total"] >= 1
    assert len(body["data"]) >= 1


@pytest.mark.asyncio
async def test_list_workload_profiles_with_filter(client, workload_profile_data):
    await client.post(BASE, json=workload_profile_data)
    await client.post(BASE, json={
        "name": "임베딩",
        "workload_type": "EMBEDDING",
        "request_rate_rps": 10.0,
        "timeout_ms": 3000,
    })

    resp = await client.get(BASE, params={"workload_type": "EMBEDDING"})
    assert resp.status_code == 200
    for item in resp.json()["data"]:
        assert item["workload_type"] == "EMBEDDING"


@pytest.mark.asyncio
async def test_get_workload_profile(client, workload_profile_data):
    create_resp = await client.post(BASE, json=workload_profile_data)
    profile_id = create_resp.json()["data"]["id"]

    resp = await client.get(f"{BASE}/{profile_id}")
    assert resp.status_code == 200
    assert resp.json()["data"]["id"] == profile_id


@pytest.mark.asyncio
async def test_get_workload_profile_not_found(client):
    import uuid
    resp = await client.get(f"{BASE}/{uuid.uuid4()}")
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "WORKLOAD_PROFILE_NOT_FOUND"


@pytest.mark.asyncio
async def test_update_workload_profile(client, workload_profile_data):
    create_resp = await client.post(BASE, json=workload_profile_data)
    profile_id = create_resp.json()["data"]["id"]

    resp = await client.put(f"{BASE}/{profile_id}", json={"name": "수정됨", "request_rate_rps": 100.0})
    assert resp.status_code == 200
    assert resp.json()["data"]["name"] == "수정됨"
    assert resp.json()["data"]["request_rate_rps"] == 100.0


@pytest.mark.asyncio
async def test_delete_workload_profile(client, workload_profile_data):
    create_resp = await client.post(BASE, json=workload_profile_data)
    profile_id = create_resp.json()["data"]["id"]

    resp = await client.delete(f"{BASE}/{profile_id}")
    assert resp.status_code == 204

    resp2 = await client.get(f"{BASE}/{profile_id}")
    assert resp2.status_code == 404


@pytest.mark.asyncio
async def test_delete_workload_profile_not_found(client):
    import uuid
    resp = await client.delete(f"{BASE}/{uuid.uuid4()}")
    assert resp.status_code == 404
