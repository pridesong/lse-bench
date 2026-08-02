"""宣称 L6：trace 纯派生 f(msg)，重放可重建。"""
from lsebench.envelopes import build_request, build_response
from lsebench.trace import derive_trace, replay_rebuild


def test_derive_is_pure():
    """同输入必得同输出（纯函数无副作用）。"""
    req = build_request("mcp", {"task_id": "t1", "program": "add", "input": [1, 2]})
    resp = build_response("mcp", 3)
    a = derive_trace("run-1", "t1", "mcp_a", 1, req, resp, 12.5)
    b = derive_trace("run-1", "t1", "mcp_a", 1, req, resp, 12.5)
    assert a.to_json() == b.to_json()


def test_no_independent_schema():
    """trace 字段全部由消息流派生——无独立存储 schema。"""
    req = build_request("a2a", {"task_id": "t2", "program": "mul", "input": [2, 3]})
    resp = build_response("a2a", 6)
    t = derive_trace("run-2", "t2", "a2a_a", 1, req, resp, 3.1)
    j = t.to_json()
    # 所有字段 = f(消息流) 的派生量
    assert j["req_hash"] and j["resp_hash"]
    assert j["req_bytes"] > 0 and j["resp_bytes"] > 0


def test_replay_rebuild_identical():
    """重放：同一消息流 → 同一 trace 视图。"""
    reqs = [
        build_request("mcp", {"task_id": "t3", "program": "sub", "input": [9, 4]}),
        build_request("acp", {"task_id": "t3", "program": "sub", "input": [9, 4]}),
    ]
    resps = [build_response("mcp", 5), build_response("acp", 5)]
    msgs = list(zip(reqs, resps))
    r1 = replay_rebuild(msgs, "run-3", "t3", "mcp_a", 1, [1.0, 2.0])
    r2 = replay_rebuild(msgs, "run-3", "t3", "mcp_a", 1, [1.0, 2.0])
    assert [t.to_json() for t in r1] == [t.to_json() for t in r2]


def test_additive_only():
    """additive-only：字段是累计/派生的，不含外部状态。"""
    req = build_request("mcp", {"task_id": "t4", "program": "gcd", "input": [12, 8]})
    resp = build_response("mcp", 4)
    t = derive_trace("run-4", "t4", "mcp_b", 2, req, resp, 0.5)
    assert set(t.to_json().keys()) == {
        "run_id", "task_id", "cell", "replicate", "req_hash", "resp_hash",
        "req_bytes", "resp_bytes", "latency_ms",
    }
