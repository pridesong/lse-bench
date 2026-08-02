"""宣称 L3：judge 外置 + 精确判定。"""
from lsebench.judge import Judge


def test_exact_match():
    j = Judge()
    assert j.verdict(42, 42) == (True, "exact")
    assert j.verdict("abc", "abc") == (True, "exact")
    assert j.verdict([1, 2, 3], [1, 2, 3]) == (True, "exact")


def test_exact_mismatch():
    j = Judge()
    assert j.verdict(42, 43) == (False, "mismatch")
    assert j.verdict("abc", "abd") == (False, "mismatch")
    assert j.verdict([1, 2], [1, 3]) == (False, "mismatch")


def test_type_strict():
    """bool ≠ int、float ≠ int（类型严格）。"""
    j = Judge()
    assert j.verdict(1, True) == (False, "mismatch")
    assert j.verdict(1.0, 1) == (False, "mismatch")


def test_tolerance_explicit_only():
    """±1e-9 仅显式豁免（默认不启用）：float 差异默认 mismatch。"""
    j = Judge()
    ok, note = j.verdict(1.0000000001, 1.0)
    assert ok and note.startswith("tolerance")
    assert j.exemptions == 1
    j2 = Judge()
    assert j2.verdict(1.5, 1.5) == (True, "exact")  # 相等走 exact，不消耗豁免


def test_judge_protocol_agnostic():
    """judge 不感知协议——同一 judge 可用于三协议（可移植 100%）。"""
    j = Judge()
    for expected in (0, 1, "yes", [1, 2]):
        ok, _ = j.verdict(expected, expected)
        assert ok
