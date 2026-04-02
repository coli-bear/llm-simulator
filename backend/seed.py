"""
데모용 시드 데이터 스크립트
  - BenchmarkRecord: GPU 4종 × 모델 6종 × 다양한 batch/concurrency 조합
  - WorkloadProfile: 5가지 트래픽 패턴
  - ModelProfile: 6가지 모델
  - InfraProfile: 6가지 인프라 구성
  - PolicyProfile: 5가지 정책
  - Scenario: 10개 데모 시나리오

실행:
  docker-compose exec backend python seed.py
"""

import asyncio
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.domain.models.benchmark_record import BenchmarkRecord
from app.domain.models.infra_profile import InfraProfile
from app.domain.models.model_profile import ModelProfile
from app.domain.models.policy_profile import PolicyProfile
from app.domain.models.scenario import Scenario
from app.domain.models.workload_profile import WorkloadProfile

# ── 벤치마크 데이터 ──────────────────────────────────────────────────────────

# fmt: off
BENCHMARKS = [
    # ── A100_40G × llama-2-7b (vLLM) ──────────────────────────────────────
    dict(gpu="A100_40G", model="llama-2-7b",   engine="VLLM",   tag="prod-a100-40g",
         bs=1,  cc=1, lat=42.0,  thr=23.0,  util=32.0, mem=38.0),
    dict(gpu="A100_40G", model="llama-2-7b",   engine="VLLM",   tag="prod-a100-40g",
         bs=4,  cc=4, lat=68.0,  thr=52.0,  util=58.0, mem=42.0),
    dict(gpu="A100_40G", model="llama-2-7b",   engine="VLLM",   tag="prod-a100-40g",
         bs=8,  cc=8, lat=98.0,  thr=78.0,  util=74.0, mem=48.0),
    dict(gpu="A100_40G", model="llama-2-7b",   engine="VLLM",   tag="prod-a100-40g",
         bs=16, cc=8, lat=165.0, thr=92.0,  util=84.0, mem=55.0),
    dict(gpu="A100_40G", model="llama-2-7b",   engine="VLLM",   tag="prod-a100-40g",
         bs=32, cc=8, lat=290.0, thr=100.0, util=91.0, mem=65.0),
    dict(gpu="A100_40G", model="llama-2-7b",   engine="VLLM",   tag="prod-a100-40g",
         bs=64, cc=8, lat=520.0, thr=104.0, util=95.0, mem=78.0),

    # ── A100_40G × llama-2-13b (vLLM) ─────────────────────────────────────
    dict(gpu="A100_40G", model="llama-2-13b",  engine="VLLM",   tag="prod-a100-40g",
         bs=1,  cc=1, lat=80.0,  thr=12.0,  util=52.0, mem=62.0),
    dict(gpu="A100_40G", model="llama-2-13b",  engine="VLLM",   tag="prod-a100-40g",
         bs=4,  cc=4, lat=125.0, thr=28.0,  util=70.0, mem=70.0),
    dict(gpu="A100_40G", model="llama-2-13b",  engine="VLLM",   tag="prod-a100-40g",
         bs=8,  cc=4, lat=210.0, thr=36.0,  util=84.0, mem=80.0),
    dict(gpu="A100_40G", model="llama-2-13b",  engine="VLLM",   tag="prod-a100-40g",
         bs=16, cc=4, lat=380.0, thr=40.0,  util=92.0, mem=90.0),

    # ── A100_40G × gpt2-xl (Triton) ────────────────────────────────────────
    dict(gpu="A100_40G", model="gpt2-xl",      engine="TRITON", tag="prod-a100-40g",
         bs=8,  cc=4,  lat=20.0, thr=180.0, util=45.0, mem=18.0),
    dict(gpu="A100_40G", model="gpt2-xl",      engine="TRITON", tag="prod-a100-40g",
         bs=16, cc=8,  lat=30.0, thr=300.0, util=65.0, mem=22.0),
    dict(gpu="A100_40G", model="gpt2-xl",      engine="TRITON", tag="prod-a100-40g",
         bs=32, cc=8,  lat=48.0, thr=420.0, util=80.0, mem=28.0),
    dict(gpu="A100_40G", model="gpt2-xl",      engine="TRITON", tag="prod-a100-40g",
         bs=64, cc=8,  lat=85.0, thr=500.0, util=90.0, mem=35.0),

    # ── A100_40G × mistral-7b (vLLM) ───────────────────────────────────────
    dict(gpu="A100_40G", model="mistral-7b",   engine="VLLM",   tag="prod-a100-40g",
         bs=1,  cc=1,  lat=38.0,  thr=26.0,  util=30.0, mem=36.0),
    dict(gpu="A100_40G", model="mistral-7b",   engine="VLLM",   tag="prod-a100-40g",
         bs=8,  cc=8,  lat=88.0,  thr=82.0,  util=72.0, mem=46.0),
    dict(gpu="A100_40G", model="mistral-7b",   engine="VLLM",   tag="prod-a100-40g",
         bs=16, cc=8,  lat=152.0, thr=97.0,  util=83.0, mem=53.0),
    dict(gpu="A100_40G", model="mistral-7b",   engine="VLLM",   tag="prod-a100-40g",
         bs=32, cc=8,  lat=268.0, thr=105.0, util=90.0, mem=62.0),

    # ── A100_80G × llama-2-70b (vLLM) ──────────────────────────────────────
    dict(gpu="A100_80G", model="llama-2-70b",  engine="VLLM",   tag="prod-a100-80g",
         bs=1,  cc=1,  lat=210.0, thr=4.5,  util=60.0, mem=72.0),
    dict(gpu="A100_80G", model="llama-2-70b",  engine="VLLM",   tag="prod-a100-80g",
         bs=4,  cc=4,  lat=380.0, thr=10.2, util=78.0, mem=80.0),
    dict(gpu="A100_80G", model="llama-2-70b",  engine="VLLM",   tag="prod-a100-80g",
         bs=8,  cc=4,  lat=620.0, thr=12.8, util=88.0, mem=88.0),
    dict(gpu="A100_80G", model="llama-2-70b",  engine="VLLM",   tag="prod-a100-80g",
         bs=16, cc=4,  lat=980.0, thr=14.5, util=94.0, mem=93.0),

    # ── A100_80G × llama-2-13b (vLLM) ──────────────────────────────────────
    dict(gpu="A100_80G", model="llama-2-13b",  engine="VLLM",   tag="prod-a100-80g",
         bs=1,  cc=1,  lat=72.0,  thr=13.5, util=44.0, mem=28.0),
    dict(gpu="A100_80G", model="llama-2-13b",  engine="VLLM",   tag="prod-a100-80g",
         bs=8,  cc=8,  lat=118.0, thr=64.0, util=68.0, mem=38.0),
    dict(gpu="A100_80G", model="llama-2-13b",  engine="VLLM",   tag="prod-a100-80g",
         bs=16, cc=8,  lat=195.0, thr=80.0, util=80.0, mem=46.0),
    dict(gpu="A100_80G", model="llama-2-13b",  engine="VLLM",   tag="prod-a100-80g",
         bs=32, cc=8,  lat=340.0, thr=88.0, util=88.0, mem=55.0),

    # ── A100_80G × codellama-13b (TGI) ─────────────────────────────────────
    dict(gpu="A100_80G", model="codellama-13b", engine="TGI",   tag="prod-a100-80g",
         bs=1,  cc=1,  lat=95.0,  thr=10.0, util=48.0, mem=30.0),
    dict(gpu="A100_80G", model="codellama-13b", engine="TGI",   tag="prod-a100-80g",
         bs=4,  cc=4,  lat=148.0, thr=24.0, util=64.0, mem=38.0),
    dict(gpu="A100_80G", model="codellama-13b", engine="TGI",   tag="prod-a100-80g",
         bs=8,  cc=8,  lat=230.0, thr=35.0, util=78.0, mem=46.0),
    dict(gpu="A100_80G", model="codellama-13b", engine="TGI",   tag="prod-a100-80g",
         bs=16, cc=8,  lat=410.0, thr=42.0, util=88.0, mem=56.0),

    # ── H100 × llama-2-70b (vLLM) ──────────────────────────────────────────
    dict(gpu="H100",     model="llama-2-70b",  engine="VLLM",   tag="prod-h100",
         bs=1,  cc=1,  lat=120.0, thr=8.0,  util=52.0, mem=68.0),
    dict(gpu="H100",     model="llama-2-70b",  engine="VLLM",   tag="prod-h100",
         bs=4,  cc=4,  lat=195.0, thr=18.5, util=70.0, mem=75.0),
    dict(gpu="H100",     model="llama-2-70b",  engine="VLLM",   tag="prod-h100",
         bs=8,  cc=8,  lat=320.0, thr=24.0, util=82.0, mem=82.0),
    dict(gpu="H100",     model="llama-2-70b",  engine="VLLM",   tag="prod-h100",
         bs=16, cc=8,  lat=520.0, thr=28.5, util=90.0, mem=88.0),

    # ── H100 × mistral-7b (vLLM) ────────────────────────────────────────────
    dict(gpu="H100",     model="mistral-7b",   engine="VLLM",   tag="prod-h100",
         bs=1,  cc=1,  lat=18.0,  thr=55.0, util=22.0, mem=18.0),
    dict(gpu="H100",     model="mistral-7b",   engine="VLLM",   tag="prod-h100",
         bs=8,  cc=8,  lat=42.0,  thr=185.0, util=58.0, mem=32.0),
    dict(gpu="H100",     model="mistral-7b",   engine="VLLM",   tag="prod-h100",
         bs=16, cc=16, lat=72.0,  thr=240.0, util=74.0, mem=40.0),
    dict(gpu="H100",     model="mistral-7b",   engine="VLLM",   tag="prod-h100",
         bs=32, cc=16, lat=128.0, thr=260.0, util=84.0, mem=48.0),

    # ── H100 × llama-2-13b (vLLM) ───────────────────────────────────────────
    dict(gpu="H100",     model="llama-2-13b",  engine="VLLM",   tag="prod-h100",
         bs=1,  cc=1,  lat=42.0,  thr=23.0, util=35.0, mem=22.0),
    dict(gpu="H100",     model="llama-2-13b",  engine="VLLM",   tag="prod-h100",
         bs=8,  cc=8,  lat=75.0,  thr=105.0, util=65.0, mem=35.0),
    dict(gpu="H100",     model="llama-2-13b",  engine="VLLM",   tag="prod-h100",
         bs=16, cc=8,  lat=130.0, thr=138.0, util=78.0, mem=43.0),
    dict(gpu="H100",     model="llama-2-13b",  engine="VLLM",   tag="prod-h100",
         bs=32, cc=8,  lat=220.0, thr=152.0, util=86.0, mem=52.0),

    # ── V100 × llama-2-7b (TGI) ─────────────────────────────────────────────
    dict(gpu="V100",     model="llama-2-7b",   engine="TGI",    tag="legacy-v100",
         bs=1,  cc=1,  lat=88.0,  thr=11.0, util=55.0, mem=52.0),
    dict(gpu="V100",     model="llama-2-7b",   engine="TGI",    tag="legacy-v100",
         bs=4,  cc=4,  lat=145.0, thr=24.0, util=72.0, mem=60.0),
    dict(gpu="V100",     model="llama-2-7b",   engine="TGI",    tag="legacy-v100",
         bs=8,  cc=4,  lat=235.0, thr=32.0, util=84.0, mem=70.0),
    dict(gpu="V100",     model="llama-2-7b",   engine="TGI",    tag="legacy-v100",
         bs=16, cc=4,  lat=420.0, thr=36.0, util=92.0, mem=82.0),

    # ── V100 × gpt2-xl (Triton) ──────────────────────────────────────────────
    dict(gpu="V100",     model="gpt2-xl",      engine="TRITON", tag="legacy-v100",
         bs=8,  cc=4,  lat=38.0,  thr=95.0, util=60.0, mem=24.0),
    dict(gpu="V100",     model="gpt2-xl",      engine="TRITON", tag="legacy-v100",
         bs=16, cc=8,  lat=58.0,  thr=155.0, util=75.0, mem=30.0),
    dict(gpu="V100",     model="gpt2-xl",      engine="TRITON", tag="legacy-v100",
         bs=32, cc=8,  lat=95.0,  thr=210.0, util=87.0, mem=38.0),

    # ── V100 × mistral-7b (TGI) ──────────────────────────────────────────────
    dict(gpu="V100",     model="mistral-7b",   engine="TGI",    tag="legacy-v100",
         bs=1,  cc=1,  lat=82.0,  thr=12.0, util=52.0, mem=50.0),
    dict(gpu="V100",     model="mistral-7b",   engine="TGI",    tag="legacy-v100",
         bs=4,  cc=4,  lat=138.0, thr=26.0, util=70.0, mem=58.0),
    dict(gpu="V100",     model="mistral-7b",   engine="TGI",    tag="legacy-v100",
         bs=8,  cc=4,  lat=225.0, thr=34.0, util=82.0, mem=68.0),
]
# fmt: on


# ── 프로파일 정의 ─────────────────────────────────────────────────────────────

WORKLOAD_PROFILES = [
    dict(
        name="LLM 일반 트래픽 30RPS",
        workload_type="LLM_INFERENCE",
        request_rate_rps=30.0,
        burstiness=1.5,
        payload_size_kb=4.0,
        input_token_length=512,
        output_token_length=256,
        timeout_ms=3000,
    ),
    dict(
        name="LLM 고부하 100RPS (버스트 있음)",
        workload_type="LLM_INFERENCE",
        request_rate_rps=100.0,
        burstiness=3.0,
        payload_size_kb=8.0,
        input_token_length=1024,
        output_token_length=512,
        timeout_ms=5000,
    ),
    dict(
        name="코드 어시스턴트 20RPS",
        workload_type="LLM_INFERENCE",
        request_rate_rps=20.0,
        burstiness=2.0,
        payload_size_kb=12.0,
        input_token_length=2048,
        output_token_length=1024,
        timeout_ms=10000,
    ),
    dict(
        name="임베딩 배치 150RPS",
        workload_type="EMBEDDING",
        request_rate_rps=150.0,
        burstiness=1.2,
        payload_size_kb=2.0,
        input_token_length=256,
        output_token_length=0,
        timeout_ms=1000,
    ),
    dict(
        name="야간 저부하 5RPS",
        workload_type="LLM_INFERENCE",
        request_rate_rps=5.0,
        burstiness=1.0,
        payload_size_kb=3.0,
        input_token_length=512,
        output_token_length=256,
        timeout_ms=3000,
    ),
]

MODEL_PROFILES = [
    dict(
        name="LLaMA-2 7B FP16 (vLLM)",
        model_family="llama-2-7b",
        model_size_b=7.0,
        precision="FP16",
        memory_footprint_gb=14.0,
        compute_intensity="HIGH",
        runtime_engine="VLLM",
        supports_dynamic_batching=True,
    ),
    dict(
        name="LLaMA-2 13B FP16 (vLLM)",
        model_family="llama-2-13b",
        model_size_b=13.0,
        precision="FP16",
        memory_footprint_gb=26.0,
        compute_intensity="HIGH",
        runtime_engine="VLLM",
        supports_dynamic_batching=True,
    ),
    dict(
        name="LLaMA-2 70B FP16 (vLLM) — 멀티노드",
        model_family="llama-2-70b",
        model_size_b=70.0,
        precision="FP16",
        memory_footprint_gb=140.0,
        compute_intensity="HIGH",
        runtime_engine="VLLM",
        supports_dynamic_batching=True,
    ),
    dict(
        name="Mistral 7B FP16 (vLLM)",
        model_family="mistral-7b",
        model_size_b=7.0,
        precision="FP16",
        memory_footprint_gb=14.0,
        compute_intensity="HIGH",
        runtime_engine="VLLM",
        supports_dynamic_batching=True,
    ),
    dict(
        name="CodeLLaMA 13B FP16 (TGI)",
        model_family="codellama-13b",
        model_size_b=13.0,
        precision="FP16",
        memory_footprint_gb=26.0,
        compute_intensity="HIGH",
        runtime_engine="TGI",
        supports_dynamic_batching=True,
    ),
    dict(
        name="GPT-2 XL FP32 (Triton)",
        model_family="gpt2-xl",
        model_size_b=1.5,
        precision="FP32",
        memory_footprint_gb=6.0,
        compute_intensity="MEDIUM",
        runtime_engine="TRITON",
        supports_dynamic_batching=False,
    ),
]

INFRA_PROFILES = [
    dict(
        name="A100 40G × 1 (단일 노드, 저비용)",
        gpu_type="A100_40G",
        gpu_count_per_node=1,
        mig_enabled=False,
        cpu_cores_per_node=32,
        memory_gb_per_node=128,
        node_count=1,
        network_bandwidth_gbps=25.0,
        cost_per_hour=3.50,
    ),
    dict(
        name="A100 40G × 4 (4-GPU 노드)",
        gpu_type="A100_40G",
        gpu_count_per_node=4,
        mig_enabled=False,
        cpu_cores_per_node=64,
        memory_gb_per_node=256,
        node_count=1,
        network_bandwidth_gbps=100.0,
        cost_per_hour=14.00,
    ),
    dict(
        name="A100 80G × 8 (멀티노드 클러스터)",
        gpu_type="A100_80G",
        gpu_count_per_node=8,
        mig_enabled=False,
        cpu_cores_per_node=128,
        memory_gb_per_node=512,
        node_count=2,
        network_bandwidth_gbps=400.0,
        cost_per_hour=64.00,
    ),
    dict(
        name="H100 × 8 (최고 성능 클러스터)",
        gpu_type="H100",
        gpu_count_per_node=8,
        mig_enabled=False,
        cpu_cores_per_node=128,
        memory_gb_per_node=512,
        node_count=1,
        network_bandwidth_gbps=800.0,
        cost_per_hour=32.00,
    ),
    dict(
        name="V100 × 2 (레거시, 저비용)",
        gpu_type="V100",
        gpu_count_per_node=2,
        mig_enabled=False,
        cpu_cores_per_node=32,
        memory_gb_per_node=128,
        node_count=1,
        network_bandwidth_gbps=25.0,
        cost_per_hour=6.00,
    ),
    dict(
        name="A100 80G × 4 (중형 클러스터)",
        gpu_type="A100_80G",
        gpu_count_per_node=4,
        mig_enabled=False,
        cpu_cores_per_node=96,
        memory_gb_per_node=384,
        node_count=1,
        network_bandwidth_gbps=200.0,
        cost_per_hour=24.00,
    ),
]

POLICY_PROFILES = [
    dict(
        name="절약형 (최소 replica=1, batch=16)",
        replica_min=1,
        replica_max=4,
        hpa_metric="GPU_UTIL",
        hpa_threshold=80.0,
        scale_up_cooldown_sec=120,
        scale_down_cooldown_sec=600,
        batch_size=16,
        concurrency_per_replica=4,
        routing_policy="ROUND_ROBIN",
    ),
    dict(
        name="균형형 (replica=2~8, batch=8)",
        replica_min=2,
        replica_max=8,
        hpa_metric="GPU_UTIL",
        hpa_threshold=75.0,
        scale_up_cooldown_sec=60,
        scale_down_cooldown_sec=300,
        batch_size=8,
        concurrency_per_replica=4,
        routing_policy="ROUND_ROBIN",
    ),
    dict(
        name="성능형 (replica=4~16, batch=4, 빠른 스케일)",
        replica_min=4,
        replica_max=16,
        hpa_metric="GPU_UTIL",
        hpa_threshold=65.0,
        scale_up_cooldown_sec=30,
        scale_down_cooldown_sec=180,
        batch_size=4,
        concurrency_per_replica=8,
        routing_policy="LEAST_CONN",
    ),
    dict(
        name="고처리량 배치 (replica=2~6, batch=32)",
        replica_min=2,
        replica_max=6,
        hpa_metric="GPU_UTIL",
        hpa_threshold=85.0,
        scale_up_cooldown_sec=90,
        scale_down_cooldown_sec=300,
        batch_size=32,
        concurrency_per_replica=2,
        routing_policy="ROUND_ROBIN",
    ),
    dict(
        name="안전형 (replica=3~12, 낮은 임계값)",
        replica_min=3,
        replica_max=12,
        hpa_metric="GPU_UTIL",
        hpa_threshold=60.0,
        scale_up_cooldown_sec=45,
        scale_down_cooldown_sec=240,
        batch_size=8,
        concurrency_per_replica=6,
        routing_policy="LEAST_CONN",
    ),
]

# ── 시나리오 정의 ─────────────────────────────────────────────────────────────
# (workload_idx, model_idx, infra_idx, policy_idx) — 0-based
SCENARIOS = [
    dict(
        name="[데모] LLaMA-2 7B · A100 40G · 30RPS 균형",
        description="소규모 LLM 서비스의 기본 구성. 비용과 성능을 균형 있게 유지.",
        wi=0, mi=0, ii=0, pi=1,
        objective="BALANCED",
        sla_ms=300, cost_limit=10.0,
    ),
    dict(
        name="[데모] LLaMA-2 7B · A100 40G × 4 · 100RPS 고부하",
        description="이벤트성 급증 트래픽 대응. 버스트 3× 조건에서 p95 500ms 이내 목표.",
        wi=1, mi=0, ii=1, pi=2,
        objective="SLA_FIRST",
        sla_ms=500, cost_limit=None,
    ),
    dict(
        name="[데모] LLaMA-2 13B · A100 80G × 4 · 비용 최소화",
        description="13B 모델을 최소 비용으로 운영. 시간당 $25 이하 제약.",
        wi=0, mi=1, ii=5, pi=0,
        objective="COST_MINIMIZE",
        sla_ms=600, cost_limit=25.0,
    ),
    dict(
        name="[데모] Mistral 7B · H100 · 성능 극대화",
        description="H100 클러스터에서 Mistral 7B 최대 처리량. latency 최소화 목표.",
        wi=1, mi=3, ii=3, pi=2,
        objective="PERF_MAXIMIZE",
        sla_ms=200, cost_limit=None,
    ),
    dict(
        name="[데모] LLaMA-2 70B · A100 80G × 8 클러스터",
        description="70B 대형 모델 서빙. 멀티노드 환경에서 SLA 준수 가능 여부 검증.",
        wi=0, mi=2, ii=2, pi=1,
        objective="SLA_FIRST",
        sla_ms=1000, cost_limit=70.0,
    ),
    dict(
        name="[데모] CodeLLaMA 13B · A100 80G · 코드 어시스턴트",
        description="긴 컨텍스트(2048 token) 코드 완성 요청. 10초 타임아웃 허용.",
        wi=2, mi=4, ii=5, pi=1,
        objective="BALANCED",
        sla_ms=5000, cost_limit=30.0,
    ),
    dict(
        name="[데모] GPT-2 XL · V100 · 임베딩 고처리량",
        description="레거시 V100에서 경량 GPT-2 XL 임베딩 서빙. 배치 처리량 최대화.",
        wi=3, mi=5, ii=4, pi=3,
        objective="PERF_MAXIMIZE",
        sla_ms=100, cost_limit=8.0,
    ),
    dict(
        name="[데모] Mistral 7B · A100 40G · 야간 저부하",
        description="새벽 저트래픽 시간대 최소 비용 운영. replica=1로도 충분한지 검증.",
        wi=4, mi=3, ii=0, pi=0,
        objective="COST_MINIMIZE",
        sla_ms=500, cost_limit=5.0,
    ),
    dict(
        name="[데모] LLaMA-2 70B · H100 × 8 · 최고 성능",
        description="가장 빠른 인프라에서 70B 모델 서빙 가능성 탐색.",
        wi=1, mi=2, ii=3, pi=2,
        objective="PERF_MAXIMIZE",
        sla_ms=800, cost_limit=None,
    ),
    dict(
        name="[데모] LLaMA-2 13B · A100 40G × 4 · SLA 우선",
        description="13B 모델에서 p95 400ms SLA 달성 가능 최적 구성 탐색.",
        wi=0, mi=1, ii=1, pi=4,
        objective="SLA_FIRST",
        sla_ms=400, cost_limit=20.0,
    ),
]


async def seed(session: AsyncSession) -> None:
    now = datetime.now(timezone.utc)

    # ── 1. BenchmarkRecord ──────────────────────────────────────────────────
    print(f"벤치마크 데이터 삽입 중... ({len(BENCHMARKS)}개)")
    for b in BENCHMARKS:
        session.add(BenchmarkRecord(
            gpu_type=b["gpu"],
            model_family=b["model"],
            batch_size=b["bs"],
            concurrency=b["cc"],
            measured_latency_p95_ms=b["lat"],
            measured_throughput_rps=b["thr"],
            measured_gpu_util_pct=b["util"],
            measured_gpu_memory_pct=b["mem"],
            runtime_engine=b["engine"],
            environment_tag=b["tag"],
            measured_at=now,
        ))
    await session.flush()
    print(f"  ✓ 벤치마크 {len(BENCHMARKS)}개 추가됨")

    # ── 2. Workload Profiles ────────────────────────────────────────────────
    print(f"워크로드 프로파일 삽입 중... ({len(WORKLOAD_PROFILES)}개)")
    workloads = []
    for w in WORKLOAD_PROFILES:
        obj = WorkloadProfile(**w)
        session.add(obj)
        workloads.append(obj)
    await session.flush()
    print(f"  ✓ 워크로드 프로파일 {len(workloads)}개 추가됨")

    # ── 3. Model Profiles ───────────────────────────────────────────────────
    print(f"모델 프로파일 삽입 중... ({len(MODEL_PROFILES)}개)")
    models = []
    for m in MODEL_PROFILES:
        obj = ModelProfile(**m)
        session.add(obj)
        models.append(obj)
    await session.flush()
    print(f"  ✓ 모델 프로파일 {len(models)}개 추가됨")

    # ── 4. Infra Profiles ───────────────────────────────────────────────────
    print(f"인프라 프로파일 삽입 중... ({len(INFRA_PROFILES)}개)")
    infras = []
    for i in INFRA_PROFILES:
        obj = InfraProfile(**i)
        session.add(obj)
        infras.append(obj)
    await session.flush()
    print(f"  ✓ 인프라 프로파일 {len(infras)}개 추가됨")

    # ── 5. Policy Profiles ──────────────────────────────────────────────────
    print(f"정책 프로파일 삽입 중... ({len(POLICY_PROFILES)}개)")
    policies = []
    for p in POLICY_PROFILES:
        obj = PolicyProfile(**p)
        session.add(obj)
        policies.append(obj)
    await session.flush()
    print(f"  ✓ 정책 프로파일 {len(policies)}개 추가됨")

    # ── 6. Scenarios ────────────────────────────────────────────────────────
    print(f"시나리오 삽입 중... ({len(SCENARIOS)}개)")
    for s in SCENARIOS:
        scenario = Scenario(
            name=s["name"],
            description=s["description"],
            status="READY",
            workload_profile_id=workloads[s["wi"]].id,
            model_profile_id=models[s["mi"]].id,
            infra_profile_id=infras[s["ii"]].id,
            policy_profile_id=policies[s["pi"]].id,
            objective=s["objective"],
            sla_target_p95_ms=s["sla_ms"],
            cost_limit_per_hour=s["cost_limit"],
        )
        session.add(scenario)
    await session.flush()
    print(f"  ✓ 시나리오 {len(SCENARIOS)}개 추가됨")

    await session.commit()

    print("\n" + "=" * 60)
    print("시드 데이터 삽입 완료!")
    print("=" * 60)
    print(f"  벤치마크   : {len(BENCHMARKS)}개 (GPU 4종 × 모델 6종)")
    print(f"  워크로드   : {len(workloads)}개")
    print(f"  모델       : {len(models)}개")
    print(f"  인프라     : {len(infras)}개")
    print(f"  정책       : {len(policies)}개")
    print(f"  시나리오   : {len(SCENARIOS)}개")
    print("\n  → http://localhost:3000/scenarios 에서 확인 후 시뮬레이션 실행!")


async def main() -> None:
    engine = create_async_engine(settings.database_url)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with async_session() as session:
        await seed(session)
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
