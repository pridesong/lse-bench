"""外部 judge（宣称 L3）：ground truth 外置，零协议依赖。

判定 = 精确逐位相等（主判据）；±1e-9 仅作显式豁免回退，默认豁免数 0。
judge 不感知协议——同一 judge 用于三协议（可移植性 100%）。
"""
from __future__ import annotations

from dataclasses import dataclass, field

TOLERANCE_DEFAULT = 1e-9


def _eq_exact(a, b) -> bool:
    if isinstance(a, bool) or isinstance(b, bool):
        return a is b
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_eq_exact(x, y) for x, y in zip(a, b))
    return type(a) == type(b) and a == b


@dataclass
class Judge:
    """外置 judge：任务 → 期望输出，与协议/适配器无关。"""

    tolerance: float = TOLERANCE_DEFAULT
    exemptions: int = 0  # 显式豁免计数（默认 0——exact 主判据）

    def verdict(self, expected: object, actual: object) -> tuple[bool, str]:
        if _eq_exact(expected, actual):
            return True, "exact"
        # ±1e-9 显式豁免回退（默认不启用）：仅两侧均为 float 时适用（浮点精度问题），
        # int/float 混合类型走严格 exact（类型不同即 mismatch）
        if (
            isinstance(expected, float)
            and isinstance(actual, float)
            and abs(expected - actual) <= self.tolerance
        ):
            self.exemptions += 1
            return True, f"tolerance={self.tolerance}"
        return False, "mismatch"


@dataclass
class Observation:
    """一次投递的观测（ANOVA 输入）。"""

    task_id: str
    cell: str          # 协议×适配器单元，如 mcp_a
    replicate: int     # 1/2
    passed: bool
    latency_ms: float = 0.0
    bytes_sent: int = 0
    verdict_note: str = field(default="")
