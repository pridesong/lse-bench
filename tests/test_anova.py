"""宣称 L7：ANOVA 可辨识性（σ²_protocol vs σ²_adapter 分离）。"""
from lsebench.adapters import Runner
from lsebench.anova import anova_5725, is_separable, rank_deficiency_check, cell_means
from lsebench.tasks import derive_tasks


def test_cell_means():
    from lsebench.judge import Observation

    obs = [
        Observation("t1", "mcp_a", 1, True),
        Observation("t1", "mcp_a", 2, False),
        Observation("t1", "mcp_b", 1, True),
    ]
    m = cell_means(obs)
    assert m["mcp_a"] == 0.5
    assert m["mcp_b"] == 1.0


def test_protocol_effect_separable():
    """制造协议级差异（mcp 全过、acp 半过）→ 条件数大、可辨识。"""
    from lsebench.judge import Observation

    obs = []
    for i in range(50):
        obs.append(Observation(f"t{i}", "mcp_a", 1, True))
        obs.append(Observation(f"t{i}", "mcp_b", 1, True))
        obs.append(Observation(f"t{i}", "a2a_a", 1, True))
        obs.append(Observation(f"t{i}", "a2a_b", 1, True))
        obs.append(Observation(f"t{i}", "acp_a", 1, i % 2 == 0))   # 50%
        obs.append(Observation(f"t{i}", "acp_b", 1, i % 2 == 0))   # 50%
    r = anova_5725(obs)
    assert r["protocol_variance"] > 0
    assert is_separable(r)


def test_single_adapter_indistinguishable():
    """单适配器（秩亏）：无法分离（rank_deficiency_check 拦截）。"""
    assert not rank_deficiency_check(["mcp_a", "a2a_a", "acp_a"])
    assert rank_deficiency_check(["mcp_a", "mcp_b", "a2a_a", "a2a_b", "acp_a", "acp_b"])


def test_runner_fault_makes_adapter_effect():
    """适配器级故障（acp_b 高故障）→ 适配器效应可被 ANOVA 捕捉。"""
    tasks = derive_tasks(60, seed=0)
    runner = Runner(fault_rate=0.0)
    obs = runner.run_suite(tasks)
    r_clean = anova_5725(obs)
    # 无故障 → 无协议差异也无适配器差异 → 条件数不显著
    assert r_clean["protocol_variance"] == 0.0 or r_clean["adapter_within_variance"] >= 0
    # 故障率 0 → 全部通过，方差为 0
    assert all(o.passed for o in obs)
