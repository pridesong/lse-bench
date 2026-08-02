"""任务派生（宣称 L4）：程序入/结果出载荷 + exact 可表示过滤。

任务 = 单次交换的载荷（程序输入 + 期望输出）。
- 输出必须精确可表示（exact=True 100%）：float 输出被剔除（±1e-9 不可复现风险）
- 消息数恒为 2（单次同步交换），复杂度无上界
"""
from __future__ import annotations

import json
from dataclasses import dataclass, asdict

PROGRAM_FUNCS = {
    # name: (实现, 生成器参数)
    "add": (lambda a, b: a + b, {"a": "int", "b": "int"}),
    "sub": (lambda a, b: a - b, {"a": "int", "b": "int"}),
    "mul": (lambda a, b: a * b, {"a": "int", "b": "int"}),
    "gcd": (None, {"a": "int", "b": "int"}),       # 实现见下
    "is_prime": (None, {"n": "int"}),
    "reverse_str": (None, {"s": "str"}),
    "sort_ints": (None, {"arr": "list[int]"}),
    "count_vowels": (None, {"s": "str"}),
}


def _gcd(a: int, b: int) -> int:
    while b:
        a, b = b, a % b
    return abs(a)


def _is_prime(n: int) -> bool:
    if n < 2:
        return False
    for i in range(2, int(n**0.5) + 1):
        if n % i == 0:
            return False
    return True


def _reverse_str(s: str) -> str:
    return s[::-1]


def _sort_ints(arr: list[int]) -> list[int]:
    return sorted(arr)


def _count_vowels(s: str) -> int:
    return sum(1 for ch in s.lower() if ch in "aeiou")


IMPLS = {
    "add": lambda a, b: a + b,
    "sub": lambda a, b: a - b,
    "mul": lambda a, b: a * b,
    "gcd": _gcd,
    "is_prime": _is_prime,
    "reverse_str": _reverse_str,
    "sort_ints": _sort_ints,
    "count_vowels": _count_vowels,
}


@dataclass(frozen=True)
class Task:
    task_id: str
    program: str          # 程序名（载荷 = 程序入/结果出）
    input: object         # 程序输入（JSON 可承载）
    expected: object      # 期望输出（必须精确可表示）
    exact: bool = True    # L4：100% exact

    def to_payload(self) -> dict:
        return {"task_id": self.task_id, "program": self.program, "input": self.input}

    def run(self) -> object:
        impl = IMPLS[self.program]
        args = self.input if isinstance(self.input, list) else [self.input]
        return impl(*args)


def _make_inputs(program: str, n: int, seed: int = 0):
    """确定性输入生成（重放可重建）。"""
    import random

    rng = random.Random(seed)
    out = []
    for _ in range(n):
        if program in ("add", "sub", "mul"):
            out.append([rng.randint(-1000, 1000), rng.randint(-1000, 1000)])
        elif program == "gcd":
            out.append([rng.randint(1, 10_000), rng.randint(1, 10_000)])
        elif program == "is_prime":
            out.append(rng.randint(2, 100_000))
        elif program in ("reverse_str", "count_vowels"):
            out.append("".join(rng.choice("abcdefghij ") for _ in range(rng.randint(1, 30))))
        elif program == "sort_ints":
            # 单参数是 list：input 作为参数列表需嵌套
            out.append([[rng.randint(-100, 100) for _ in range(rng.randint(1, 20))]])
    return out


def derive_tasks(count: int = 1000, seed: int = 0) -> list[Task]:
    """派生任务集：程序入/结果出，输出全部精确可表示（int/str/list[int]，无 float）。"""
    import random

    rng = random.Random(seed)
    programs = list(IMPLS.keys())
    tasks = []
    for i in range(count):
        prog = programs[i % len(programs)]
        inputs = _make_inputs(prog, 1, seed=i)
        inp = inputs[0]
        args = inp if isinstance(inp, list) else [inp]
        expected = IMPLS[prog](*args)
        # L4 过滤：expected 必须是精确可表示类型（int/str/bool/list[int]——无 float）
        if isinstance(expected, float):
            continue  # float 被剔除（±1e-9 不可复现）
        tasks.append(Task(task_id=f"t{i:05d}", program=prog, input=inp, expected=expected, exact=True))
    return tasks


def filter_exact(tasks: list[Task]) -> list[Task]:
    """精确可表示过滤：只保留 expected 为 int/str/bool/list[int]/None 的任务。"""
    def is_exact(v) -> bool:
        if isinstance(v, bool) or v is None:
            return True
        if isinstance(v, int):
            return True
        if isinstance(v, str):
            return True
        if isinstance(v, list):
            return all(is_exact(x) and not isinstance(x, float) for x in v)
        return False

    return [t for t in tasks if is_exact(t.expected)]


def exact_rate(tasks: list[Task]) -> float:
    if not tasks:
        return 0.0
    return sum(1 for t in tasks if t.exact) / len(tasks)


def save_tasks(tasks: list[Task], path: str) -> None:
    import os

    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"version": 1, "tasks": [asdict(t) for t in tasks]}, f, ensure_ascii=False)


def load_tasks(path: str) -> list[Task]:
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return [Task(**t) for t in data["tasks"]]
