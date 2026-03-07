# BSC Scanner Skills Summary

## 核心能力与适用场景

### 1. smart-contract-audit (智能合约审计)
**核心能力**: 系统性地识别和修复智能合约漏洞，提供专业级审计报告
**适用场景**: 
- 新合约部署前的安全审查
- 发现异常交易后的漏洞排查
- 审计框架集成到 CI/CD 流程

### 2. db-mastery (数据库精通)
**核心能力**: 高效查询、优化和分析数据库数据，提供数据洞察
**适用场景**:
- 大规模数据分析和报表生成
- 数据库性能调优和故障排查
- 数据迁移和备份恢复

### 3. dev-standards (开发规范)
**核心能力**: 建立和维护开发规范，提供代码质量保障
**适用场景**:
- 团队开发规范制定和强制执行
- 代码审查和自动化检查集成
- 开发流程优化和标准化

### 4. perf-debug (性能调试)
**核心能力**: 诊断和修复性能问题，提供性能优化建议
**适用场景**:
- 高负载系统性能瓶颈分析
- 内存泄漏和 CPU 密集型问题排查
- 性能基准测试和优化验证

### 5. self-improving (自我改进)
**核心能力**: 持续学习和改进，提供自我优化建议
**适用场景**:
- 个人技能提升和知识管理
- 团队学习和经验分享
- 持续改进流程和方法论

### 6. data-viz (数据可视化)
**核心能力**: 将数据转换为直观的可视化图表，提供数据洞察
**适用场景**:
- 数据分析和报表生成
- 数据趋势和模式识别
- 数据故事讲述和演示

### 8. ci-cd-automation (CI/CD 自动化)
**核心能力**: 自动化测试、部署、回归验证，建立持续集成流程
**适用场景**:
- 提交前自动验证
- 发布前回归测试
- Foundry / Python 双栈 CI
- 自动部署和健康检查

### 9. monitoring-alerting (监控告警)
**核心能力**: 实时监控系统、RPC、资源和日志，异常自动告警
**适用场景**:
- 生产运行健康检查
- RPC 可用性与延迟监控
- 错误日志异常检测
- Telegram / Prometheus / Grafana 告警

### 10. backup-recovery (数据备份恢复)
**核心能力**: 自动备份数据库和配置，支持恢复演练与云端留存
**适用场景**:
- 部署前数据保护
- 定期数据库备份
- 灾难恢复演练
- 本地 + 云端多副本保存

### 11. performance-optimization (性能优化)
**核心能力**: 分析性能瓶颈，优化数据库、缓存、并发和内存
**适用场景**:
- 扫描变慢或吞吐不足
- 数据库慢查询优化
- 缓存层设计
- benchmark 与性能回归

### 12. security-hardening (安全加固)
**核心能力**: 加固 secrets、依赖、访问控制与日志脱敏
**适用场景**:
- 配置安全审查
- 依赖漏洞扫描
- API 鉴权与白名单
- 敏感信息保护

### 13. auto-docs (文档生成)
**核心能力**: 自动生成 API 文档、架构图、变更日志和 README 统计
**适用场景**:
- 代码变更后同步文档
- 发布前生成 changelog
- 自动维护架构图
- 构建 MkDocs 文档站点


## smart-contract-audit 漏洞分类体系

### 10 大类及子类:

#### 1. Reentrancy (重入攻击)
- **C1 Single Function**: 单一函数内的重入攻击
- **C2 Cross Function**: 跨函数的重入攻击
- **C3 Cross Contract**: 跨合约的重入攻击
- **C4 Cross Chain**: 跨链的重入攻击
- **C5 Dynamic**: 动态重入攻击
- **C6 Read-Only**: 只读重入攻击

#### 2. Precision Errors (精度错误)
- **C1 Token Decimals**: 代币小数位精度错误
- **C2 Floating Point**: 浮点数精度错误
- **C3 Rounding**: 四舍五入精度错误
- **C4 Division by Zero**: 除以零错误
- **C5 Time-Based**: 时间相关精度错误

#### 3. Arithmetic Errors (算术错误)
- **C1 Overflow and Underflow**: 溢出和下溢错误
- **C2 Sign Extension**: 符号扩展错误
- **C3 Truncation in Type Casting**: 类型转换截断错误
- **C4 Misuse of Environment Variables**: 环境变量误用

#### 4. Bad Access Control (访问控制不当)
- **C1 Using tx.origin for Authorization**: 使用 tx.origin 进行授权
- **C2 Unrestricted Role Assignment**: 不受限制的角色分配
- **C3 Lack of Multi-Signature**: 缺乏多重签名

#### 5. Logic Errors (逻辑错误)
- **C1 Boundary Misalignment**: 边界对齐错误
- **C2 Incorrect Conditionals**: 条件判断错误
- **C3 Improper State Transitions**: 状态转换不当
- **C4 Misordered Calculations**: 计算顺序错误
- **C5 Event Misreporting**: 事件报告错误

#### 6. Unchecked Returns (未检查返回值)
- **C1 Unchecked Call Return**: 未检查调用返回值
- **C2 Unchecked Transfer Return**: 未检查转账返回值
- **C3 Silent Fail**: 静默失败
- **C4 False Positive Success Assumption**: 错误成功假设
- **C5 Partial Execution with No Rollback**: 部分执行无回滚
- **C6 False Contract Existence Assumption**: 错误合约存在假设

#### 7. Proxy Insecurities (代理不安全)
- **C1 delegatecall Storage Collision**: delegatecall 存储冲突
- **C2 Function Selector Collision**: 函数选择器冲突
- **C3 Centralized Update Control**: 集中式更新控制
- **C4 Uninitialized Proxy**: 未初始化代理

#### 8. Slippage (滑点)
- **C1 Price Manipulation**: 价格操纵
- **C2 Front-Running**: 抢跑攻击
- **C3 Insufficient Liquidity**: 流动性不足
- **C4 Unexpected Gas Increase**: 意外 Gas 增加

#### 9. Unbounded Loops (无界循环)
- **C1 Dynamic Array**: 动态数组
- **C2 Unrestricted Mapping**: 不受限制的映射
- **C3 Recursive Calls**: 递归调用
- **C4 Reentrancy Loops**: 重入循环
- **C5 Nested Loops**: 嵌套循环

#### 10. Oracle Manipulation (预言机操纵)
- **C1 Incorrect Compounding Mechanism**: 错误的复利机制
- **C2 Price Drift**: 价格漂移
- **C3 Manipulation Through External Markets**: 外部市场操纵
- **C4 Time Lags**: 时间滞后

## 如何应用到 BSC Scanner 项目

### 1. smart-contract-audit
- **集成到扫描流程**: 将审计框架集成到扫描流程中，自动识别常见漏洞
- **AI 辅助审计**: 使用 AI 生成审计报告，提供漏洞修复建议
- **持续监控**: 持续监控已部署合约，发现新漏洞时自动告警

### 2. db-mastery
- **数据查询优化**: 优化数据库查询，提高扫描效率
- **数据洞察**: 分析扫描数据，发现潜在风险和趋势
- **性能监控**: 监控数据库性能，及时发现瓶颈

### 3. dev-standards
- **代码规范**: 建立项目代码规范，提高代码质量
- **自动化检查**: 集成自动化检查工具，强制执行规范
- **文档管理**: 维护项目文档，提高可维护性

### 4. perf-debug
- **性能分析**: 分析扫描性能，发现瓶颈
- **内存优化**: 优化内存使用，减少资源消耗
- **并发优化**: 优化并发处理，提高扫描速度

### 5. self-improving
- **知识管理**: 建立知识库，积累扫描经验
- **持续学习**: 持续学习新技术，提高扫描能力
- **经验分享**: 分享扫描经验，提高团队能力

### 6. data-viz
- **数据可视化**: 将扫描数据转换为直观的图表
- **趋势分析**: 分析数据趋势，发现潜在风险
- **报告生成**: 生成扫描报告，提供数据洞察

### 7. prompt-optimize
- **AI 提示词优化**: 优化 AI 提示词，提高审计质量
- **AI 辅助扫描**: 使用 AI 辅助扫描，提高扫描效率
- **AI 报告生成**: 使用 AI 生成扫描报告，提高报告质量

## 具体改进建议

### 1. AI 审计提示词
参考 forefy 的框架，建立专业的 AI 审计提示词:
```
你是一名专业的智能合约审计员，请系统性地识别和修复以下漏洞:

[合约代码]

请按照以下步骤进行审计:
1. 识别漏洞类型 (10 大类及子类)
2. 分析漏洞影响范围和严重程度
3. 提供修复建议
4. 生成审计报告

请提供详细的审计报告，包括漏洞描述、影响范围、修复建议等。
```

### 2. 数据库查询优化
- 使用索引优化查询性能
- 使用批量查询减少网络开销
- 使用缓存提高查询速度

### 3. 代码规范
- 建立项目代码规范
- 使用自动化检查工具强制执行规范
- 定期审查代码，提高代码质量

### 4. 性能优化
- 分析扫描性能，发现瓶颈
- 优化内存使用，减少资源消耗
- 优化并发处理，提高扫描速度

### 5. 知识库
- 建立知识库，积累扫描经验
- 持续学习新技术，提高扫描能力
- 分享扫描经验，提高团队能力

### 6. 数据可视化
- 将扫描数据转换为直观的图表
- 分析数据趋势，发现潜在风险
- 生成扫描报告，提供数据洞察

### 7. AI 提示词优化
- 优化 AI 提示词，提高审计质量
- 使用 AI 辅助扫描，提高扫描效率
- 使用 AI 生成扫描报告，提高报告质量