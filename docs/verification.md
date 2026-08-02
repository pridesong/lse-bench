# 宣称验证

README 中的宣称 L1-L7 由 `tests/` 逐一验证。本文档记录验证结果与**落地过程中暴露的实现缺陷**（诚实记录）。

## 验证结果（29/29 通过）

| 宣称 | 测试 | 结果 |
|---|---|---|
| L1 三协议载荷槽位 | test_envelopes | ✅ MCP arguments / A2A input / ACP input 均可承载，无协议语义解释 |
| L2 单次交换 = 2 消息 | test_envelopes | ✅ 三协议恒 2；ACP 未摊销 3（session/new + 2） |
| L3 judge 外置 + 精确判定 | test_judge | ✅ 精确逐位相等、类型严格、tolerance 仅显式豁免 |
| L4 任务派生 100% exact | test_tasks | ✅ 无 float 输出、确定性派生、run()==expected |
| L5 投递矩阵 12/任务 | test_adapters | ✅ 6 单元 × 2 重复，无重复 |
| L6 trace 纯派生 | test_trace | ✅ f(msg) 无副作用、重放重建一致、additive-only |
| L7 ANOVA 可辨识 | test_anova | ✅ 协议效应可分离、单适配器秩亏被拦截 |

## 落地暴露的实现缺陷（修正记录）

| # | 缺陷 | 发现 | 修正 |
|---|---|---|---|
| 1 | sort_ints 参数解包 | input 是 list 被 `*args` 解包成多参数 | 单参数 list 任务嵌套生成 `[[...]]` |
| 2 | tolerance 误放行 bool/int | **bool 是 int 子类**：`isinstance(True,(int,float))` 为 True，1 vs True 被 tolerance 放行 | tolerance 限定两侧均为 float |
| 3 | int vs float 类型混淆 | `verdict(1.0, 1)` 被 tolerance 兜底放行（数值相等） | tolerance 仅 float/float；int/float 混合走严格 exact（mismatch） |
| 4 | IMPL 拼写 | `IMPL[program]` → NameError | 修正为 `IMPLS` |

缺陷 #2 是**类型系统陷阱**（bool 继承 int 的经典 Python 坑）；#3 是 exact 判据与 tolerance 的语义边界问题——都只有在实现 judge 时才暴露。

## 未验证项（诚实声明）

- 三协议官方 SDK 的实际 conformance（materialize 假设：FastMCP / a2a-python / acp-sdk 在 Python 3.11 生态可安装）——需要真实 SDK 环境
- 真实负载下的 12,000 交换全量运行 + 延迟/字节度量
- 跨运行时浮点可复现性（已通过 exact 过滤规避，未做跨平台实测）
