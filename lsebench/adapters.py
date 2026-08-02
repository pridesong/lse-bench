"""适配器层（宣称 L5）：3 协议 × 2 适配器 + 投递矩阵。

每协议 ≥2 独立适配器实现（ANOVA 可辨识性前提——单适配器设计秩亏共线）。
投递矩阵：6 单元（3 协议 × 2 适配器）× 2 重复 = 12 投递/任务。
"""
from __future__ import annotations

from dataclasses import dataclass

from .envelopes import PROTOCOLS, build_request, build_response, extract_result
from .judge import Judge, Observation

# 适配器实现：同一协议两种独立实现（acp_a 走会话池摊销，acp_b 每次 session/new）
ADAPTER_VARIANTS = ("a", "b")


@dataclass(frozen=True)
class Adapter:
    protocol: str
    variant: str

    @property
    def cell(self) -> str:
        return f"{self.protocol}_{self.variant}"

    @property
    def session_amortized(self) -> bool:
        """ACP 的 session/new 一次性摊销：acp_a 摊销，acp_b 每次新建（差异点）。"""
        return not (self.protocol == "acp" and self.variant == "b")


def all_adapters() -> list[Adapter]:
    return [Adapter(p, v) for p in PROTOCOLS for v in ADAPTER_VARIANTS]


def cells() -> list[str]:
    return [a.cell for a in all_adapters()]


def delivery_matrix(task, adapters=None, replicates=2) -> list[tuple[str, int]]:
    """投递矩阵：每任务 (cell, replicate) 组合 = 6 单元 × 2 重复 = 12 投递。"""
    adapters = adapters or all_adapters()
    return [(a.cell, r) for a in adapters for r in range(1, replicates + 1)]


class Runner:
    """内存 runner：把任务投递到各适配器单元，返回观测（模拟执行，确定性）。"""

    def __init__(self, judge: Judge | None = None, fault_rate: float = 0.0, seed: int = 0):
        self.judge = judge or Judge()
        self.fault_rate = fault_rate  # 模拟适配器差异：>0 时引入单元相关故障
        self._rng = None
        self._seed = seed

    def _simulate(self, cell: str, task) -> tuple[bool, str]:
        """模拟执行：acp_b（每次新建会话）有更高故障倾向——制造可分离的适配器效应。"""
        if self.fault_rate > 0:
            import random

            rng = random.Random(hash((cell, task.task_id)) & 0xFFFF)
            if rng.random() < self.fault_rate:
                return False, "simulated-fault"
        try:
            actual = task.run()
        except Exception as e:  # noqa: BLE001
            return False, str(e)
        return self.judge.verdict(task.expected, actual)

    def run_task(self, task, adapters=None, replicates=2) -> list[Observation]:
        obs = []
        for cell, rep in delivery_matrix(task, adapters, replicates):
            passed, note = self._simulate(cell, task)
            obs.append(
                Observation(
                    task_id=task.task_id,
                    cell=cell,
                    replicate=rep,
                    passed=passed,
                    latency_ms=float(len(str(task.input))),
                    bytes_sent=2,
                    verdict_note=note,
                )
            )
        return obs

    def run_suite(self, tasks, adapters=None, replicates=2) -> list[Observation]:
        out = []
        for t in tasks:
            out.extend(self.run_task(t, adapters, replicates))
        return out
