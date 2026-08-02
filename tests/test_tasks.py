"""宣称 L4：任务派生 + exact 过滤。"""
from lsebench.tasks import derive_tasks, filter_exact, exact_rate, Task


def test_derive_1000_tasks():
    tasks = derive_tasks(1000, seed=0)
    assert len(tasks) == 1000


def test_all_exact():
    """L4：派生任务 100% exact=True（无 float 输出）。"""
    tasks = derive_tasks(500, seed=1)
    assert exact_rate(tasks) == 1.0
    assert all(t.exact for t in tasks)


def test_no_float_outputs():
    """float 被剔除：expected 全部 int/str/list[int]/bool。"""
    tasks = derive_tasks(500, seed=2)
    for t in tasks:
        assert not isinstance(t.expected, float)


def test_deterministic_derivation():
    """派生确定性：同 seed → 同任务集（重放可重建）。"""
    a = derive_tasks(100, seed=42)
    b = derive_tasks(100, seed=42)
    assert [t.task_id for t in a] == [t.task_id for t in b]
    assert [t.expected for t in a] == [t.expected for t in b]


def test_filter_removes_float():
    tasks = [Task("t1", "add", [1, 2], 3), Task("t2", "f", [1], 1.5)]
    kept = filter_exact(tasks)
    assert len(kept) == 1 and kept[0].task_id == "t1"


def test_task_run_matches_expected():
    tasks = derive_tasks(200, seed=3)
    for t in tasks:
        assert t.run() == t.expected
