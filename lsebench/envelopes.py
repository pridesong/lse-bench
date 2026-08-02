"""三协议消息信封（宣称 L1/L2）：载荷槽位映射。

三协议唯一共同基元 = 单次同步无状态交换（2 条消息）：
- MCP `tools/call`      → arguments 槽位（JSON-RPC 2.0）
- A2A  `task/send sync` → input 槽位（Message parts）
- ACP  `session/action` → input 槽位（JSON 可承载）

L1：程序入/结果出载荷可无语义解释地放入任一协议槽位。
L2：请求+响应 = 2 条消息（ACP 的 session/new 是一次性摊销，摊销后每任务恒 2 条）。
"""
from __future__ import annotations

import json

PROTOCOLS = ("mcp", "a2a", "acp")


def build_request(protocol: str, payload: dict) -> dict:
    """payload → 协议请求信封（载荷放入槽位，不解释语义）。"""
    if protocol == "mcp":
        return {
            "jsonrpc": "2.0",
            "method": "tools/call",
            "params": {"name": payload.get("program", "run"), "arguments": payload["input"]},
            "id": payload["task_id"],
        }
    if protocol == "a2a":
        return {
            "jsonrpc": "2.0",
            "method": "tasks/send",
            "params": {
                "sync": True,
                "message": {"role": "user", "parts": [{"type": "text", "text": json.dumps(payload)}]},
            },
            "id": payload["task_id"],
        }
    if protocol == "acp":
        return {
            "jsonrpc": "2.0",
            "method": "session/action",
            "params": {"session_id": "sess", "action": {"name": payload.get("program", "run"), "input": payload["input"]}},
            "id": payload["task_id"],
        }
    raise ValueError(f"unknown protocol: {protocol}")


def build_response(protocol: str, result: object) -> dict:
    """执行结果 → 协议响应信封（结果放入槽位）。"""
    if protocol == "mcp":
        return {"jsonrpc": "2.0", "result": {"content": [{"type": "text", "text": json.dumps(result)}]}}
    if protocol == "a2a":
        return {
            "jsonrpc": "2.0",
            "result": {
                "status": "completed",
                "artifacts": [{"name": "result", "parts": [{"type": "text", "text": json.dumps(result)}]}],
            },
        }
    if protocol == "acp":
        return {"jsonrpc": "2.0", "result": {"status": "completed", "outcome": result}}
    raise ValueError(f"unknown protocol: {protocol}")


def extract_result(protocol: str, response: dict) -> object:
    """响应 → 结果（judge 消费）。"""
    if protocol == "mcp":
        txt = response["result"]["content"][0]["text"]
        return json.loads(txt)
    if protocol == "a2a":
        txt = response["result"]["artifacts"][0]["parts"][0]["text"]
        return json.loads(txt)
    if protocol == "acp":
        return response["result"]["outcome"]
    raise ValueError(f"unknown protocol: {protocol}")


def message_count(protocol: str, session_amortized: bool = True) -> int:
    """L2：单次同步交换 = 2 条消息（请求+响应）；ACP 会话摊销后恒 2。"""
    if protocol == "acp" and not session_amortized:
        return 3  # session/new + request + response
    return 2


def load_slot_name(protocol: str) -> str:
    """L1：载荷槽位名。"""
    return {"mcp": "arguments", "a2a": "input", "acp": "input"}[protocol]
