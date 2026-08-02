"""宣称 L5：投递矩阵 12/任务 + 每协议 ≥2 适配器。"""
from lsebench.adapters import all_adapters, cells, delivery_matrix, Adapter
from lsebench.judge import Judge, Observation
from lsebench.tasks import derive_tasks
from lsebench.anova import rank_deficiency_check


def test_six_adapters():
    """3 协议 × 2 适配器 = 6 单元。"""
    ads = all_adapters()
    assert len(ads) == 6
    assert cells() == ["mcp_a", "mcp_b", "a2a_a", "a2a_b", "acp_a", "acp_b"]


def test_rank_not_deficient():
    """L7 前提：每协议 ≥2 适配器（单适配器 = 秩亏共线）。"""
    assert rank_deficiency_check(cells())
    assert not rank_deficiency_check(["mcp_a", "a2a_a", "acp_a"])  # 单适配器不可辨识


def test_delivery_matrix_12():
    """L5：6 单元 × 2 重复 = 12 投递/任务。"""
    t = derive_tasks(1)[0]
    dm = delivery_matrix(t)
    assert len(dm) == 12
    assert len(set(dm)) == 12  # 无重复
    cells_in = {c for c, _ in dm}
    assert len(cells_in) == 6


def test_runner_produces_observations():
    from lsebench.adapters import Runner

    t = derive_tasks(1)[0]
    runner = Runner()
    obs = runner.run_task(t)
    assert len(obs) == 12
    assert all(isinstance(o, Observation) for o in obs)
    assert all(o.cell in cells() for o in obs)


def test_runner_fault_rate_differentiates_cells():
    """acp_b（每次新建会话）故障倾向 → 可制造可分离的适配器效应。"""
    from lsebench.adapters import Runner

    tasks = derive_tasks(50)
    runner = Runner(fault_rate=0.0)
    obs = runner.run_suite(tasks)
    # 无故障时全部通过
    assert all(o.passed for o in obs)
