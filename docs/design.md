# LSE-Bench 设计：单交换载荷基准

由灾变引擎（cataclysm-v3, run-v32-cross-protocol）导出的设计，本文档记录落地实现的核心机制。

## 1. 三协议唯一共同基元

MCP `tools/call`、A2A `task/send sync`、ACP `session/action` 的唯一共同交互模式 = **单次同步无状态交换**（2 条消息）。流式、会话态、多智能体委托各自至多存在于 3 协议中的 2 个——交集外任务按构造即协议绑定。

**推论**：任务 = 单次交换的载荷。消息数恒为 2，复杂度无上界（程序入/结果出）。

## 2. 载荷槽位映射

| 协议 | 槽位 | 请求语义 |
|---|---|---|
| MCP | `params.arguments` | tools/call |
| A2A | `params.message.parts` | tasks/send sync |
| ACP | `params.action.input` | session/action |

载荷（程序输入 + 任务元数据）**无语义解释**放入槽位——任务描述不绑定协议语义。

## 3. judge 外置（1 bit 下界的出路）

协议无关任务描述携带 0 bit 语义，完成判定 ≥1 bit 必须由任务外供给 → **ground truth 外置**：

- 判定 = 精确逐位相等（类型严格：bool≠int、int≠float）
- ±1e-9 仅显式豁免（默认豁免数 0；仅两侧 float 适用）
- judge 不感知协议——同一 judge 三协议复用（可移植性 100%）

## 4. trace = 消息流纯派生

无独立存储 schema——trace 字段全部由 (request, response) 消息流计算（f(msg) 纯函数）：
`req_hash / resp_hash / req_bytes / resp_bytes / latency_ms`——additive-only、可并行重放、可重建。

## 5. 投递矩阵 + ANOVA 可辨识性

- 3 协议 × 2 适配器 = 6 单元 × 2 重复 = **12 投递/任务**
- 每协议 ≥2 独立适配器 → σ²_adapter 与 σ²_protocol 可分离（单适配器秩亏共线，数字不可发表）
- ISO 5725-2 方差分析：条件数 κ（协议效应/适配器效应比）≥10 时可辨识

## 6. 任务派生与过滤

- 程序入/结果出（add/sub/mul/gcd/is_prime/reverse_str/sort_ints/count_vowels）
- **exact 过滤**：float 输出被剔除（±1e-9 不可复现风险）——任务集 100% exact=True
- 确定性派生（同 seed → 同任务集，重放可重建）

## 7. 硬边界（不可绕过）

- 交集基数 = 1（集合论事实）：多轮/流式/会话态任务不可三协议同分
- 判定 1 bit 下界（信息论事实）：0 < 1，判定信息必然外溢任务
- 这两条不是参数，是数学事实——方案只能在边界内构造（载荷承载 + judge 外置 + 纯派生追踪）
