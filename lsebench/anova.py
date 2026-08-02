"""ANOVA（宣称 L7）：ISO 5725-2 方差分量可辨识性。

每协议 ≥2 独立适配器 → 协议效应与适配器效应可分离（单适配器秩亏共线）。
本实现用单因素随机效应模型按 cell 聚合，检验"适配器内一致性 vs 协议间差异"的可辨识性：
- 每个协议 2 个 cell（适配器 a/b）→ σ²_adapter 可估计
- 若 σ²_adapter 相对 σ²_protocol 可忽略 → 协议差异可归因（条件数 κ<10）
"""
from __future__ import annotations

import math


def cell_means(observations) -> dict[str, float]:
    """cell → 通过率（每 cell 聚合）。"""
    by_cell: dict[str, list[bool]] = {}
    for o in observations:
        by_cell.setdefault(o.cell, []).append(o.passed)
    return {c: (sum(1 for p in v if p) / len(v)) for c, v in by_cell.items()}


def anova_5725(observations, protocol_of: callable = None) -> dict:
    """ISO 5725-2 风格方差分析。

    返回：protocol_variance / adapter_within_variance / condition_number。
    可辨识性：condition_number = σ²_protocol / σ²_adapter（越大越可分离）。
    宣称阈值：κ<10（条件数）时两效应可分离。
    """
    from collections import defaultdict

    if protocol_of is None:
        protocol_of = lambda cell: cell.split("_")[0]  # noqa: E731

    means = cell_means(observations)
    prot_means: dict[str, list[float]] = defaultdict(list)
    for cell, m in means.items():
        prot_means[protocol_of(cell)].append(m)

    all_means = list(means.values())
    grand = sum(all_means) / len(all_means)

    # 协议间方差（各协议 cell 均值 → 协议均值）
    prot_var = 0.0
    for p, ms in prot_means.items():
        pm = sum(ms) / len(ms)
        prot_var += (pm - grand) ** 2
    prot_var /= len(prot_means)

    # 适配器内方差（同协议两适配器差异）
    within = 0.0
    for p, ms in prot_means.items():
        pm = sum(ms) / len(ms)
        within += sum((m - pm) ** 2 for m in ms)
    within /= max(1, sum(len(ms) - 1 for ms in prot_means.values()))

    if within == 0:
        cond = float("inf") if prot_var > 0 else 0.0
    else:
        cond = prot_var / within

    return {
        "protocol_variance": prot_var,
        "adapter_within_variance": within,
        "condition_number": cond,
        "separable": cond >= 10.0 or (cond == float("inf") and prot_var > 0),
        "cells": len(means),
    }


def is_separable(result: dict, threshold: float = 10.0) -> bool:
    """可辨识性：条件数 ≥10（协议效应 ≥10× 适配器效应）或纯协议差异。"""
    return result["separable"] or result["condition_number"] >= threshold


def rank_deficiency_check(cells: list[str]) -> bool:
    """L7：每协议 ≥2 适配器才可辨识（单适配器 = 秩亏共线）。"""
    from collections import Counter

    cnt = Counter(c.split("_")[0] for c in cells)
    return all(v >= 2 for v in cnt.values())
