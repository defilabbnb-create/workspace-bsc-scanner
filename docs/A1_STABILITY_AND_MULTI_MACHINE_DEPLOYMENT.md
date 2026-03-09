# A1 稳定性测试与多机部署 Runbook

**更新时间**: 2026-03-09  
**适用范围**: BSC Scanner / A1 扫描链路 / 多机器正式部署

---

## 1. 当前基线结论

### 已验证通过
- Slither 路径问题已修复，当前优先使用 `venv/bin/slither`
- 已完成 1 小时正式压测
- 压测结果：`293/293 PASS`
- 失败：`0`
- 每轮配置：`50 scans / 5 workers`
- 累计扫描量：约 `14650`
- 最终状态：**基线稳定，可进入 A1 定向稳定性测试 + 正式机器部署阶段**

### 关键文件
- 正式压测脚本：`scripts/run_formal_stress_1h.sh`
- 压测入口：`tests/stress_test.py`
- 最新正式压测日志：`logs/formal_stress_1h_20260309_152018.log`
- 最新正式压测状态：`logs/formal_stress_1h_20260309_152018.state`
- 最新正式压测摘要：`logs/formal_stress_1h_20260309_152018.summary`

---

## 2. 下一阶段目标

围绕 **A1 稳定性** 做两条主线：

1. **稳定性测试线**
   - 验证 A1 在不同开关、不同负载、不同模型状态下是否持续稳定
   - 找出正式部署前的边界条件

2. **多机器部署线**
   - 把测试机上的部署步骤固化成可复用 Runbook
   - 后续正式机器按同一套步骤快速复制

---

## 3. A1 稳定性测试矩阵

### P0：必须先做

#### 3.1 Baseline 长跑
目标：确认当前修复后的基础链路长期稳定。

- 配置：`use_ai=False`
- workers：`5`
- scans/round：`50`
- 时长：`1h`
- 结果：**已完成，293/293 PASS**

命令：
```bash
chmod +x scripts/run_formal_stress_1h.sh
scripts/run_formal_stress_1h.sh
```

---

#### 3.2 A1 + AI 开启回归
目标：确认 A1 在启用 AI 审计路径后仍稳定，而不是只在 no-AI 路径稳定。

建议：
- 扫描规模：20~50
- workers：2~3（先保守）
- 时长：先短回归，再拉长到 30~60 分钟
- 关注项：
  - LLM 请求超时
  - 模型服务中断
  - token/context 异常
  - 扫描耗时抖动

建议命令模板：
```bash
./venv/bin/python tests/stress_test.py --scans 20 --workers 3
```

> 当前 `tests/stress_test.py` 默认 `use_ai=False`，正式做 A1+AI 稳定性时，建议新增独立脚本或参数开关，不要混改基线压测入口。

---

#### 3.3 A1 + PoA 开启回归
目标：确认生成 PoA/验证链路不会拖垮整体吞吐或引入异常。

建议：
- 单独验证 PoA 打开路径
- 与 AI 测试分开做，避免混淆瓶颈
- 记录生成耗时、失败率、超时率

---

### P1：部署前必须补齐

#### 3.4 多 workers 梯度测试
目标：找出最佳并发点。

测试梯度：
- 3 workers
- 5 workers
- 8 workers
- 10 workers

观察指标：
- 成功率
- 平均耗时
- 吞吐量
- CPU / 内存占用
- BSC RPC 错误率
- DB 锁冲突 / 写入失败

---

#### 3.5 模型服务波动测试
目标：确认 A1 在模型端出现抖动时是否能降级或恢复。

需要验证：
- 122B 服务已启动
- 122B 服务重启后扫描是否恢复
- 模型超时是否只影响单次扫描，不会拖死全局

模型服务参考：
```bash
bash scripts/start_all_models.sh
curl -s http://127.0.0.1:1234/v1/models
```

---

#### 3.6 RPC 故障切换测试
目标：确认 BSC RPC 不稳定时，系统仍能继续工作。

当前配置位置：`src/config.py`
- `BSC_RPCS`
- `BSC_WSS`
- `BSC_RPC`
- `BSC_WS`

测试方法：
- 临时屏蔽主 RPC
- 观察是否自动切到备选 RPC
- 记录恢复时间与失败率

---

### P2：正式上线前增强项

#### 3.7 混合真实流量测试
目标：比固定地址池更接近正式场景。

建议加入：
- 已验证源码合约
- 未开源字节码合约
- Token / Router / Pair / DApp 多类型
- 高复杂度合约

#### 3.8 长时运行测试（6h / 12h）
目标：验证内存泄漏、句柄泄漏、日志膨胀、数据库长期稳定性。

#### 3.9 恢复演练
目标：机器重启 / 进程中断后能快速恢复。

---

## 4. 正式机器部署总步骤

下面步骤是从测试机抽出的正式部署顺序，后续每台机器按此执行。

### 4.1 机器前置要求

- macOS / Apple Silicon 优先（当前模型与 MLX 路线基于此）
- Python 3.14
- 足够磁盘空间
- 足够内存（A1 + 122B 场景建议大内存机器）
- 已安装基础工具：
  - `python3`
  - `git`
  - `curl`
  - `streamlit`
  - `mlx_lm`

---

### 4.2 拉代码

```bash
cd /Users/v188
git clone <repo-url> workspace-bsc-scanner
cd workspace-bsc-scanner
```

如果是已有目录更新：
```bash
cd /Users/v188/workspace-bsc-scanner
git pull
```

---

### 4.3 创建虚拟环境并安装依赖

```bash
python3 -m venv venv
source venv/bin/activate
pip install -U pip
```

> 如果仓库后续补全 `requirements.txt`，统一使用：
```bash
pip install -r requirements.txt
```

当前至少保证以下依赖可用：
- web3
- streamlit
- requests
- slither-analyzer
- mlx-lm
- 其他扫描链路运行所需依赖

---

### 4.4 建目录

```bash
mkdir -p logs data config
```

---

### 4.5 配置环境变量

参考 `src/config.py`，至少配置：

```bash
export BSCSCAN_API_KEY="..."
export XIAOYU_API_KEY="..."
export BSC_RPC="https://bsc.publicnode.com"
export BSC_WS="wss://bsc.publicnode.com"
export LLM_BASE_URL="http://127.0.0.1:1234/v1"
export LLM_MODEL="qwen3.5-122b-a10b-mlx-finetuned"
```

如果有 Telegram 推送，再补：
```bash
export TG_BOT_TOKEN="..."
export TG_TARGET="..."
```

建议后续统一收敛为 `.env` 或专用启动脚本，不要靠手工 export。

---

### 4.6 启动本地模型服务

当前已有脚本：

```bash
bash scripts/start_all_models.sh
```

它会尝试启动：
- 122B: `127.0.0.1:1234`
- 32B: `127.0.0.1:1235`
- 9B: `127.0.0.1:1237`

启动后检查：
```bash
curl -s http://127.0.0.1:1234/v1/models
curl -s http://127.0.0.1:1235/v1/models
curl -s http://127.0.0.1:1237/v1/models
```

如果 LM Studio 占内存，先清理：
```bash
bash scripts/check_lm_studio.sh
```

---

### 4.7 校验 Slither

必须确认 Slither 可执行：

```bash
./venv/bin/python - <<'PY'
from src.slither_integration import SlitherAnalyzer
from src.agents.planning_agent import PlanningAgent
print('slither_integration_available=', SlitherAnalyzer().available)
print('planning_probe=', PlanningAgent()._detect_slither_capability())
PY
```

预期：
- `available=True`
- path 指向 `venv/bin/slither`

---

### 4.8 启动 Dashboard / 主服务

当前已有脚本：
```bash
bash start_all.sh
```

该脚本会：
- 检查 122B
- 启动 Dashboard（8502）
- 可选启动 Monitor

停止服务：
```bash
bash stop_all.sh
```

---

### 4.9 快速健康检查

编译检查：
```bash
./venv/bin/python -m py_compile src/slither_integration.py src/static_analyzer.py src/agents/planning_agent.py
```

快速压测：
```bash
./venv/bin/python tests/stress_test.py --scans 20 --workers 5
```

正式 1 小时压测：
```bash
chmod +x scripts/run_formal_stress_1h.sh
scripts/run_formal_stress_1h.sh
```

---

## 5. 多机器部署建议顺序

建议分成三类机器：

### A 类：测试机
用途：
- 新版本验证
- A1 稳定性测试
- 脚本/配置回归

要求：
- 和正式机尽量同构
- 允许频繁改动

### B 类：正式扫描机
用途：
- 跑正式扫描任务
- 提供稳定扫描结果

要求：
- 只接收经过测试机验证的版本
- 严禁直接热修
- 配置固定

### C 类：模型机（可独立）
用途：
- 专门承载 122B / 32B / 9B
- 给多个扫描机提供统一 LLM 服务

要求：
- 高内存
- 稳定网络
- 端口与访问策略固定

---

## 6. 推荐的多机复制流程

每新增一台机器，按以下顺序：

1. 准备系统环境
2. 拉取代码
3. 建 venv 并安装依赖
4. 配环境变量
5. 启动模型服务
6. 校验 Slither
7. 跑快速压测（20 scans）
8. 跑 1 小时正式压测
9. 通过后再加入正式集群

**准入门槛建议**：
- 快速压测：成功率 >= 95%
- 1 小时压测：成功率 >= 99%
- 无连续错误
- 无语法/导入错误
- 模型服务与 RPC 均稳定

---

## 7. 上线前必须固化的资料

建议统一沉淀到 `docs/`：

1. **A1 稳定性测试报告**
   - 基线结果
   - AI/PoA/并发梯度结果
   - 边界条件

2. **部署清单**
   - 依赖
   - 环境变量
   - 端口
   - 启停命令

3. **故障处理手册**
   - Slither 不可用
   - LLM 不响应
   - RPC 故障
   - Dashboard 不起
   - DB 锁冲突

4. **多机器初始化清单**
   - 新机器到位后的逐项检查表

---

## 8. 现在建议立刻执行的动作

### 第一优先级
1. 新增 **A1+AI 稳定性压测脚本**
2. 新增 **A1+PoA 稳定性压测脚本**
3. 做 **workers 梯度测试（3/5/8/10）**

### 第二优先级
4. 把当前文档继续细化成：
   - 单机部署 SOP
   - 多机部署 SOP
   - 故障处理 SOP

### 第三优先级
5. 为正式机器做统一启动脚本 / `.env` 模板 / 健康检查脚本

---

## 9. 当前结论

当前不是继续盲目加功能的时候，重点是两件事：

- **把 A1 稳定性测透**
- **把测试机部署经验沉淀成可复制的多机 Runbook**

这样后面正式扩机器时，不会一台台手工踩坑。
