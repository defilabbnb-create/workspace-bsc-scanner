# 本地模型微调方案

## 硬件条件
- Apple Silicon, 512GB 统一内存
- 模型: Qwen3.5-122B-A10B (MoE, 激活参数 ~10B)
- MLX 0.30.5 + mlx-lm 0.30.7
- 微调框架: mlx-lm 自带 LoRA/QLoRA

## 方案一: MLX LoRA 微调（推荐，本地完成）

### 原理
不改原始权重，只训练一个小的 adapter（几十MB），叠加到原模型上。
MoE 模型微调优势：只需训练激活的 expert，显存占用远小于 dense 模型。

### 步骤

#### 1. 准备训练数据
格式: JSONL，每行一个对话
```jsonl
{"messages": [{"role": "system", "content": "你是BSC智能合约安全审计专家..."}, {"role": "user", "content": "审计这个合约:\n```solidity\ncontract Token {...}```"}, {"role": "assistant", "content": "## 审计报告\n\n### 发现1: 重入漏洞\n- 严重性: CRITICAL\n..."}]}
{"messages": [{"role": "user", "content": "写一个 BSC 合约扫描器的数据库模块"}, {"role": "assistant", "content": "```python\nimport sqlite3\n...```"}]}
```

#### 2. 数据来源（全网最新）
- **Code Alpaca / CodeFeedback**: 高质量代码指令数据
- **Solidity 审计报告**: Trail of Bits, OpenZeppelin, Consensys 公开审计
- **你自己的项目代码**: 把 Claude 审查修正后的好代码做成训练对
- **forefy vulndb**: 已有的 5645 条漏洞数据转成 QA 对
- **GitHub Copilot 风格数据**: 从 The Stack v2 提取 Solidity/Python 片段

#### 3. 训练命令
```bash
# 安装（已有 mlx-lm）
# pip install mlx-lm  # 已装

# LoRA 微调
python -m mlx_lm.lora \
  --model /Users/v188/.lmstudio/models/inferencerlabs/Qwen3.5-122B-A10B-MLX-9bit \
  --data /Users/v188/workspace-bsc-scanner/finetune/data \
  --train \
  --batch-size 1 \
  --lora-layers 8 \
  --lora-rank 16 \
  --iters 200 \
  --learning-rate 1e-5 \
  --adapter-path /Users/v188/workspace-bsc-scanner/finetune/adapters

# 参数说明:
# --lora-layers 8: 只微调最后8层（省内存）
# --lora-rank 16: adapter 秩（越大越强但越慢）
# --batch-size 1: 122B 模型用 bs=1 安全
# --iters 200: 小数据集 200 轮够了
```

#### 4. 测试 adapter
```bash
python -m mlx_lm.generate \
  --model /Users/v188/.lmstudio/models/inferencerlabs/Qwen3.5-122B-A10B-MLX-9bit \
  --adapter-path /Users/v188/workspace-bsc-scanner/finetune/adapters \
  --prompt "审计以下 Solidity 合约的安全漏洞..."
```

#### 5. 合并 adapter 到模型（可选）
```bash
python -m mlx_lm.fuse \
  --model /Users/v188/.lmstudio/models/inferencerlabs/Qwen3.5-122B-A10B-MLX-9bit \
  --adapter-path /Users/v188/workspace-bsc-scanner/finetune/adapters \
  --save-path /Users/v188/.lmstudio/models/qwen3.5-122b-bsc-auditor
```

## 方案二: vLLM-MLX LoRA 热加载（训练后部署）

vLLM-MLX 0.2.6 可能还不支持 LoRA adapter 热加载。
两个选择:
1. fuse 合并后重启 vLLM（简单可靠）
2. 等 vLLM-MLX 支持 --lora-modules 参数（上游 vLLM 已支持）

## 方案三: 持续学习流水线（长期）

```
Claude 审查修正代码
       ↓
  自动提取 diff → 生成训练对
       ↓
  累积到 finetune/data/
       ↓
  每周跑一次 LoRA 微调
       ↓
  fuse → 重启 vLLM
```

这样本地模型会越来越强，因为它在学 Claude 的审查标准。

## 训练数据制作策略

### 高价值数据（优先做）
1. **Claude 修正对**: 本地模型写的代码 vs Claude 修正后的代码 → 最直接的提升
2. **项目代码 QA**: 把现有好代码做成"写一个XXX模块"的 QA 对
3. **审计报告**: forefy 漏洞库 → "这段代码有什么问题？" QA 对
4. **工具使用**: 正确的 write/read/exec 调用示例 → 减少工具参数错误

### 公开数据集
- HuggingFace: `bigcode/the-stack-v2` (Solidity/Python 子集)
- HuggingFace: `sahil2801/CodeAlpaca-20k`
- HuggingFace: `m-a-p/CodeFeedback-Filtered-Instruction`
- GitHub: Trail of Bits / OpenZeppelin 公开审计报告
- Etherscan: 已验证合约源码（爬取 + 标注）

### 数据量建议
- 最小可行: 200-500 条高质量 QA 对
- 理想: 2000-5000 条混合数据
- 质量 > 数量，一条好数据胜过十条垃圾

## 预估资源
- 训练时间: 122B MoE, 500条数据, ~2-4小时（512GB RAM 足够）
- Adapter 大小: ~50-200MB（取决于 rank 和 layers）
- 不影响原模型，adapter 可随时切换/删除
