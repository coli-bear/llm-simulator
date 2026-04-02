import uuid

import pytest

BASE = "/api/v1/benchmarks"

BENCHMARK_DATA = {
    "gpu_type": "A100_80G",
    "model_family": "llama3",
    "batch_size": 8,
    "concurrency": 4,
    "measured_latency_p95_ms": 55.0,
    "measured_throughput_rps": 20.0,
    "measured_gpu_util_pct": 65.0,
    "measured_gpu_memory_pct": 45.0,
    "runtime_engine": "VLLM",
}


# ── 생성 ───────────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_create_benchmark(client):
    resp = await client.post(BASE, json=BENCHMARK_DATA)
    assert resp.status_code == 201
    data = resp.json()["data"]
    assert data["gpu_type"] == "A100_80G"
    assert data["model_family"] == "llama3"
    assert data["batch_size"] == 8
    assert "id" in data


@pytest.mark.asyncio
async def test_create_benchmark_validation_error(client):
    resp = await client.post(BASE, json={
        "gpu_type": "A100_80G",
        "model_family": "llama3",
        # batch_size, concurrency, measured_* 누락
    })
    assert resp.status_code == 422


# ── 조회 ───────────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_list_benchmarks(client):
    await client.post(BASE, json=BENCHMARK_DATA)
    resp = await client.get(BASE)
    assert resp.status_code == 200
    body = resp.json()
    assert body["meta"]["total"] >= 1
    assert len(body["data"]) >= 1


@pytest.mark.asyncio
async def test_list_benchmarks_filter_gpu_type(client):
    await client.post(BASE, json=BENCHMARK_DATA)
    resp = await client.get(BASE, params={"gpu_type": "A100_80G"})
    assert resp.status_code == 200
    for item in resp.json()["data"]:
        assert item["gpu_type"] == "A100_80G"


@pytest.mark.asyncio
async def test_list_benchmarks_filter_model_family(client):
    await client.post(BASE, json=BENCHMARK_DATA)
    resp = await client.get(BASE, params={"model_family": "llama3"})
    assert resp.status_code == 200
    for item in resp.json()["data"]:
        assert item["model_family"] == "llama3"


@pytest.mark.asyncio
async def test_list_benchmarks_pagination(client):
    for i in range(3):
        payload = {**BENCHMARK_DATA, "batch_size": 4 * (i + 1)}
        await client.post(BASE, json=payload)
    resp = await client.get(BASE, params={"page": 1, "size": 2})
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["data"]) <= 2
    assert body["meta"]["page"] == 1
    assert body["meta"]["size"] == 2


# ── 삭제 ───────────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_delete_benchmark(client):
    create_resp = await client.post(BASE, json=BENCHMARK_DATA)
    bid = create_resp.json()["data"]["id"]

    resp = await client.delete(f"{BASE}/{bid}")
    assert resp.status_code == 204


@pytest.mark.asyncio
async def test_delete_benchmark_not_found(client):
    resp = await client.delete(f"{BASE}/{uuid.uuid4()}")
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "BENCHMARK_RECORD_NOT_FOUND"
