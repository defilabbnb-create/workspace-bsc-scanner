# SearXNG 接入方案 - Colima Control Center 多角色协作

## 目标
把 SearXNG 接入为 `chanpin / houduan / qianduan / ceshi` 的统一外网搜索底座，用于查找最佳实践、协议范式、实现参考与测试方法。

## 为什么接入
当前问题：
- 现有外网搜索能力不稳定
- API key 依赖会卡住最佳实践检索
- 角色在方案收敛时缺少统一搜索源

SearXNG 可提供：
- 多引擎聚合
- 自托管可控性
- 技术问题搜索覆盖更广
- 作为团队统一检索入口

## 推荐定位
不要把 SearXNG 当“万能搜索替代品”，而是当：
- **团队统一研究层**
- **最佳实践检索层**
- **协议/实现/验收补充证据源**

## 角色使用策略
### `chanpin`
适合搜索：
- 多代理协作协议
- task lifecycle / retry / dead-letter / watchdog
- incident loop / release gate / defect triage
- 项目管理与工程协作最佳实践

禁止：
- 直接依据零散搜索结果改业务实现
- 代替 `houduan / qianduan / ceshi` 做具体技术裁决

### `houduan`
适合搜索：
- FastAPI 最佳实践
- 后端控制台 API 设计
- watchdog / queue / retry / degrade 模式
- subprocess / system probe / error envelope 设计

禁止：
- 用不可靠博客直接覆盖本地契约设计
- 未经验证就引入复杂基础设施

### `qianduan`
适合搜索：
- 运维控制台 UI 模式
- alerts / empty / error / loading 设计
- 日志抽屉 / action feedback / dashboard 信息密度
- 单文件前端和轻量控制台交互方案

禁止：
- 为了抄现成 UI 而破坏单文件架构约束
- 擅自扩展后端契约

### `ceshi`
适合搜索：
- 验收 checklist 模板
- 缺陷分诊模板
- release gate / blocker 分级
- 控制台产品测试维度

禁止：
- 用外部模板直接替代本项目实际用例
- 不结合本地协议就判定 blocker

## 搜索结果质量控制
### 优先级
1. 官方文档
2. GitHub / 官方 issue / RFC / 规范
3. 高质量技术博客
4. 社区讨论
5. 聚合转载站（最低优先级）

### 过滤规则
- 去重
- 优先近 2 年内容
- 避免内容农场 / 低质量转载
- 需要至少 2 个独立来源支撑关键结论
- 涉及架构决策时，必须回写本地文档，不允许只停留在搜索结果

## 团队使用流程
1. 角色发现本地信息不足
2. 使用 SearXNG 做定向搜索
3. 整理成候选方案
4. 结合本项目约束筛选
5. 将结论沉淀到：
   - `dispatch_protocol.md`
   - `team_playbook.md`
   - `test-plan.md`
   - 相关 report / defects

## 建议接入方式
### 方案 A：作为浏览器检索入口
- 直接打开内部 SearXNG 页面
- 适合人工辅助与快速研究

### 方案 B：作为 OpenClaw 搜索后备源
- 优先使用一方搜索工具
- 不可用时回退到 SearXNG
- 适合稳定编排

### 方案 C：为角色定义固定搜索模版
例如：
- `chanpin`: `site:github.com OR site:docs.* multi-agent orchestration watchdog retry dead letter`
- `houduan`: `FastAPI control API error envelope background job retry best practices`
- `qianduan`: `operations dashboard alerts empty error loading drawer ux`
- `ceshi`: `test plan defect triage release gate checklist template`

## 风险
- 搜索结果噪音过高
- 角色过度依赖外部资料，反而弱化本地上下文
- 低质量内容污染协议决策

## 约束
- 搜索只用于增强决策，不替代本地事实
- 本地代码 / 协议 / 当前状态文件仍是第一事实源
- 关键架构结论必须落地成文档和状态，不允许停在“我搜到过”

## 对当前项目的直接价值
最有价值的搜索主题：
- dispatch / retry / watchdog / dead-letter 协议
- release gate / failed_in_verification / ready_for_retest 流程
- 运维控制台 UI 模式
- 测试回流与缺陷分诊模板

## 下一步建议
1. 先把 SearXNG 作为团队统一 research layer 接入
2. 再给四个角色分别定义搜索白名单主题
3. 最后把高价值结论沉淀回本地协议文档
