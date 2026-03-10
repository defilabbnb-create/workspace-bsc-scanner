# Patterns and Anti-Patterns - Colima Control Center

## 目标
沉淀团队协作中的高价值经验，让闭环不是每次都重学一遍。

## Patterns
### 1. Task Pack First
先把任务包写清，再派工。能显著降低越界修改与理解偏差。

### 2. Running Proof Early
ACK 后尽快给出开工证据，让 `chanpin` 能判断是真开工还是假运行。

### 3. Delivery Package Before Done
没有交付包，不宣布 done。避免“做了但不可复验”。

### 4. Ceshi as Triage Judge
`ceshi` 不只测通过/失败，还负责 defect 分类、owner 建议、blocker 判断。

### 5. Protocol State Is Productive State
状态文件不是装饰，而是团队编排底座。所有状态都必须可审计、可回放。

## Anti-Patterns
### 1. ACK 成功 ≠ 任务完成
只 ACK 不继续执行，必须记为 `invalid_completion`。

### 2. 把 JSON 对象直接塞进 `write.content`
这是典型 `protocol_tooling_failure`，必须统一用序列化或 safe writer。

### 3. 没有 delivery package 就宣布 done
这是伪完成，后续无法稳定复验。

### 4. 测试失败但不给结构化 defect
这会让回流判断失真，团队无法持续变强。

### 5. 前端擅自发明字段 / 后端偷偷改契约
这是 `contract_mismatch` 高发源。

### 6. Chanpin 只排期不做 gate
这会让团队回到“有人在忙，但没人收口”的低效状态。

## 本项目已验证的关键经验
- ACK-only completion 必须作为异常治理，而不是临时容忍
- `protocol_safe_writer.py` 能显著降低协议写入自毁概率
- `ceshi -> chanpin -> repair -> retest -> verified` 比“失败后随手修”更稳定
- owner scope + ownership map 能有效抑制并行双写冲突
