# BSC链智能合约漏洞扫描工具开发需求文档

## 1. 项目概述

### 1.1 项目背景
- 工具针对BSC（EVM兼容区块链）智能合约漏洞扫描，焦点：持有资金的DApp合约（e.g., DeFi池子、vault），常见漏洞如Reentrancy、Access Control、Flash Loan。
- 基于OpenClaw实现：AI代理支持技能扩展、LLM配合、自我迭代（减少假阳性>30%），学习顶尖工具算法（如Slither静态、Echidna动态）。
- 市场空白：现有工具（如Slither/Mythril）缺乏BSC优化和AI智能，本项目填补（漏洞数据库整合OWASP 2026 Top 10 + 192+类型）。

### 1.2 项目目标
- **主要目标**：高效AI扫描工具，支持静态/反编译/动态混合，输出结构化报告。
- **次要目标**：批量/监听DApp合约、资金分类、UI仪表盘、AI自我迭代。
- **量化指标**：
  - 漏洞覆盖：OWASP Top 10 100% + 100+类型
  - 准确率：假阳性 <10%、检测率 >92%
  - 性能：静态<10s/合约、动态<5min、批量<2min
  - AI效果：反馈10次后假阳性降30%
- **成功标准**：真实BSC合约测试通过；报告厂商可用；AI迭代验证；安全无攻击输出。

### 1.3 范围
- **在范围**：BSC主/测试网扫描、单个/批量输入、静态+反编译+动态混合、DApp/资金分类、监听新部署、多线程批量、UI仪表盘、报告导出、AI迭代。
- **不在范围**：其他链、攻击PoC生成、自动修复、非EVM合约、移动端、付费API、云部署。

### 1.4 术语
- BSC：Binance EVM链
- DApp：多合约去中心化应用（焦点，非Token）
- 资金合约：余额>0的合约，优先扫描
- 静态分析：不运行代码检测（如Slither AST）
- 字节码反编译：字节码转伪代码（如Heimdall-rs）
- 动态分析：模拟执行fuzz（如Echidna invariant）
- AI自我迭代：反馈优化规则
- 严重级别：Critical（资金威胁）~Informational

## 2. 需求分析

### 2.1 功能需求
- **输入** (Must)：单个/批量地址、协议批量、源码上传
- **过滤/分类** (Must)：余额检查、DApp vs Token过滤（AI模式匹配）、资金合约归类
- **分析引擎** (Must)：静态(Slither-like)、反编译(Heimdall-like)、漏洞检测(OWASP优先)、AI智能(规则调整)
- **动态模块** (Should)：Property fuzz + 并行campaign、输入变异、EVM模拟(Foundry fork BSC)
- **输出/报告** (Must)：结构化JSON/MD + 提示语 + 排行榜更新
- **UI/仪表盘** (Must)：统计可视化(饼图/线图) + 导出 + 动态进度
- **管理** (Should)：多线程批量、配置、反馈迭代

### 2.2 非功能需求
- 性能：静态<10s、动态<5min、监听<30s延迟
- 准确：检测>90%、假阳性<10%、路径覆盖>70%
- 安全：沙箱、无PoC、合规
- 可用：本地多平台、UI响应<5s
- 维护：技能热更新、开源

### 2.3 用户场景
- 开发者/审计师/项目方
- 场景：单个审计、批量协议、监听新DApp、AI迭代、报告厂商

## 3. 技术栈和架构

### 3.1 技术选型
- 框架：OpenClaw (技能 + agent loop + LLM)
- 语言：Python (web3.py/Slither模拟) + Rust (高性能fuzz)
- 交互：BscScan API、web_search
- UI：Streamlit
- 存储：SQLite

### 3.2 系统架构
- 层级：Gateway(命令入口) → Integration(BSC/WebSocket) → Execution(分析技能) → Intelligence(AI迭代)
- 模块：Input → Filter → Static/Decompile/Dynamic → AI Core → Output/UI → Persistence
- 数据流：地址 → 过滤 → 混合分析 → 报告

### 3.3 接口设计
- 命令：/bsc-scan-basic, /bsc-scan-advanced
- 报告JSON：{address, vulnerabilities: [{type, severity, ...}]}

## 4. 实施计划
- 阶段1 (1-2天)：基础技能(静态/报告)
- 阶段2 (2-3天)：高级技能(动态/监听/批量)
- 阶段3 (1-2天)：维护技能(更新/测试)
- 阶段4 (1天)：迭代测试+文档
- 总3-8天，1人+PC+LLM Key

## 5. 测试
- 单元：>85%覆盖
- E2E：真实BSC合约(smartbugs数据集)
- 基准：OWASP更新+准确率测试
- 安全：沙箱验证

## 6. 部署和维护
- 本地：复制skills文件夹+运行代理
- 更新：web_search新漏洞+热载技能
- 计划：每月AI检查+Issues反馈
