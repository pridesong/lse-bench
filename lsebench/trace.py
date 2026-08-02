"""trace 纯派生（宣称 L6）：TraceFields = f(消息流)，无独立存储 schema。

派生函数无副作用、可并行重放——同一消息流必得同一 trace（additive-only，可重放重建）。
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


@dataclass(frozen=True)
class TraceFields:
    """由消息流纯派生——不存储独立 schema，只存原始消息 + 派生视图。"""

    run_id: str
    task_id: str
    cell: str
    replicate: int
    req_hash: str
    resp_hash: str
    req_bytes: int
    resp_bytes: int
    latency_ms: float

    def to_json(self) -> dict:
        return {
            "run_id": self.run_id,
            "task_id": self.task_id,
            "cell": self.cell,
            "replicate": self.replicate,
            "req_hash": self.req_hash,
            "resp_hash": self.resp_hash,
            "req_bytes": self.req_bytes,
            "resp_bytes": self.resp_bytes,
            "latency_ms": self.latency_ms,
        }


def derive_trace(run_id: str, task_id: str, cell: str, replicate: int, request: dict, response: dict, latency_ms: float) -> TraceFields:
    """纯派生：trace 字段全部由 (request, response) 消息流计算，无外部状态。"""
    req_bytes = json.dumps(request, sort_keys=True).encode("utf-8")
    resp_bytes = json.dumps(response, sort_keys=True).encode("utf-8")
    return TraceFields(
        run_id=run_id,
        task_id=task_id,
        cell=cell,
        replicate=replicate,
        req_hash=_sha256(req_bytes),
        resp_hash=_sha256(resp_bytes),
        req_bytes=len(req_bytes),
        resp_bytes=len(resp_bytes),
        latency_ms=latency_ms,
    )


def replay_rebuild(messages: list[tuple[dict, dict]], run_id: str, task_id: str, cell: str, replicate: int, latencies: list[float]) -> list[TraceFields]:
    """重放：同一消息流 → 同一 trace 视图（可重建性验证）。"""
    return [
        derive_trace(run_id, task_id, cell, replicate, req, resp, lat)
        for (req, resp), lat in zip(messages, latencies)
    ]
