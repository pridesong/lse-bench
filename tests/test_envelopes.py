"""宣称 L1/L2：三协议载荷槽位 + 2 消息。"""
import json

from lsebench.envelopes import (
    build_request,
    build_response,
    extract_result,
    message_count,
    load_slot_name,
    PROTOCOLS,
)


def test_slot_names():
    assert load_slot_name("mcp") == "arguments"
    assert load_slot_name("a2a") == "input"
    assert load_slot_name("acp") == "input"


def test_payload_fits_all_protocols():
    """L1：程序入/结果出载荷可放入三协议任一槽位。"""
    payload = {"task_id": "t00001", "program": "add", "input": [3, 4]}
    for p in PROTOCOLS:
        req = build_request(p, payload)
        assert "jsonrpc" in req  # 三协议都走 JSON-RPC 2.0
        assert req["id"] == "t00001"


def test_program_and_result_roundtrip():
    """程序输入放入槽位 → 结果提取回判。"""
    payload = {"task_id": "t00002", "program": "mul", "input": [6, 7]}
    for p in PROTOCOLS:
        req = build_request(p, payload)
        resp = build_response(p, 42)
        assert extract_result(p, resp) == 42


def test_message_count_two():
    """L2：单次同步交换 = 2 条消息；ACP 会话摊销后恒 2。"""
    for p in PROTOCOLS:
        assert message_count(p, session_amortized=True) == 2
    # ACP 未摊销：session/new + req + resp = 3
    assert message_count("acp", session_amortized=False) == 3


def test_payload_no_semantic_interpretation():
    """载荷无语义解释：程序输入原样放入槽位（无协议语义翻译）。"""
    payload = {"task_id": "t3", "program": "is_prime", "input": 17}
    req = build_request("mcp", payload)
    assert req["params"]["arguments"] == 17
