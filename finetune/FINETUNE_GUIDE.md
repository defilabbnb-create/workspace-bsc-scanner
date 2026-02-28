# 本地模型微调完整方案

## 一、核心问题诊断

当前 Qwen3.5-122B-A10B-MLX-9bit 的问题：

### 1. 复读循环 (Repetition Loop)
- 表现：输出同一句话几十上百次
- 根因：9bit 量化精度损失 + 长 prompt 导致注意力退化
- 解法：
  - **推理侧**：vLLM-MLX 加 `--repetition-penalty 1.15`（或 1.1~1.2）
  - **训练侧**：训练数据中加入"简洁回答"的正例，让模型学会何时停止

### 2. 工具调用参数错误
- 表现：write 缺 content、edit 缺 oldText、参数名拼错
- 根因：模型对 OpenAI function calling schema 理解不够
- 解法：用大量正确的 tool calling 训练数据微调

### 3. 指令遵循差
- 表现：让它写文件它去读文件、让它测试它继续读
- 根因：instruction following 能力不足
- 解法：SFT 训练数据中强化"任务→行动"的映射

### 4. 卡死不动
- 表现：读完文件后不执行下一步
- 根因：多步推理能力弱，不知道下一步该做什么
- 解法：训练数据中加入完整的多步工作流示例

## 二、训练数据策略（重中之重）

### 数据来源（按优先级）

#### A. Tool Calling 数据（最关键，目标 2000+ 条）

1. **glaiveai/glaive-function-calling-v2** (HuggingFace)
   - 113K 条 function calling 对话
   - 格式：system + chat（含 FUNCTION RESPONSE）
   - 需转换为 Qwen chat_template 格式

2. **Salesforce/xlam-function-calling-60k** (HuggingFace)
   - 60K 条，经过三级验证（格式→执行→语义）
   - 人工评估 95%+ 正确率
   - 格式：query + tools + answers

3. **NousResearch/hermes-function-calling-v1** (HuggingFace)
   - XML tag 格式的 function calling
   - 多工具并行调用示例

4. **自制 OpenClaw 工具调用数据**（最重要！）
   - 从 Claude 的正确工具调用中提取
   - 包含 read/write/edit/exec 的正确参数格式
   - 这是模型实际要用的工具，必须有

#### B. 代码生成数据（目标 1000+ 条）

1. 已有 535 条（train_all.jsonl）
2. 持续抓取的 GitHub 代码（每天自动）
3. Claude review 的代码对（gen_training_data.py 收集）

#### C. 指令遵循数据（目标 500+ 条）

1. 简洁回答示例（问→答，不废话）
2. 多步任务执行示例（读文件→写代码→测试→报告）
3. "不要做什么"的负例（不要复读、不要读不相关文件）

### 数据格式

统一用 Qwen chat_template 的 messages 格式：

```jsonl
{"messages": [{"role": "system", "content": "..."}, {"role": "user", "content": "..."}, {"role": "assistant", "content": "..."}]}
```

对于 tool calling，用 Qwen3 原生格式：

```jsonl
{"messages": [{"role": "system", "content": "You have access to tools..."}, {"role": "user", "content": "写一个文件..."}, {"role": "assistant", "content": "", "tool_calls": [{"type": "function", "function": {"name": "write", "arguments": "{\"path\": \"...\", \"content\": \"...\"}"}}]}, {"role": "tool", "content": "Successfully wrote..."}, {"role": "assistant", "content": "文件已写好，测试一下..."}]}
```

## 三、训练方案

### 方案 A：MLX LoRA（首选，本地跑）

```bash
# 停 vLLM 服务
launchctl unload ~/Library/LaunchAgents/com.vllm-mlx.server.plist

# 安装/更新 mlx-lm（已迁移到独立仓库）
pip install -U mlx-lm

# LoRA 微调
python -m mlx_lm.lora \
  --model /Users/v188/.lmstudio/models/inferencerlabs/Qwen3.5-122B-A10B-MLX-9bit \
  --data finetune/data \
  --train \
  --batch-size 1 \
  --lora-layers 8 \
  --lora-rank 16 \
  --iters 200 \
  --learning-rate 1e-5 \
  --adapter-path finetune/adapters

# 测试
python -m mlx_lm.generate \
  --model /Users/v188/.lmstudio/models/inferencerlabs/Qwen3.5-122B-A10B-MLX-9bit \
  --adapter-path finetune/adapters \
  --prompt "写一个 Python 函数计算斐波那契数列"

# 合并 adapter（可选）
python -m mlx_lm.fuse \
  --model /Users/v188/.lmstudio/models/inferencerlabs/Qwen3.5-122B-A10B-MLX-9bit \
  --adapter-path finetune/adapters \
  --save-path /Users/v188/.lmstudio/models/qwen3.5-122b-finetuned

# 重启 vLLM
launchctl load ~/Library/LaunchAgents/com.vllm-mlx.server.plist
```

关键参数：
- `--batch-size 1`：122B MoE 模型内存紧张，batch=1 最安全
- `--lora-layers 8`：只微调最后 8 层，减少内存
- `--lora-rank 16`：rank 16 是性价比最优
- `--learning-rate 1e-5`：量化模型用小学习率，防止灾难性遗忘
- `--iters 200`：先跑 200 轮看效果，不够再加

### 方案 B：LLaMA-Factory（备选，功能更全）

LLaMA-Factory 支持 Qwen3 + LoRA/QLoRA，但需要 PyTorch 后端。
适合在有 CUDA GPU 的机器上跑，Apple Silicon 上不如 MLX 原生。

优势：
- 支持 DPO/RLHF（可以用 Claude 的输出做 preference 数据）
- 内置数据格式转换
- Web UI (LLaMA Board)

## 四、推理侧优化（立即可做）

### 1. Repetition Penalty

在 vLLM-MLX 启动参数中加：
```
--repetition-penalty 1.15
```

或在 OpenClaw config 中设置 sampling 参数。

### 2. 更短的 System Prompt

当前 AGENT_PROMPT.md 太长，触发复读。精简到 500 token 以内。

### 3. Stop Sequences

确保 vLLM 正确处理 stop token，避免无限生成。

## 五、数据收集脚本

### 新增：下载公开 function calling 数据集

```python
# finetune/download_fc_datasets.py
from datasets import load_dataset
import json

# 1. Glaive Function Calling V2
ds = load_dataset("glaiveai/glaive-function-calling-v2", split="train")
# 采样 2000 条高质量的
# 转换为 Qwen messages 格式

# 2. xLAM Function Calling 60K
ds = load_dataset("Salesforce/xlam-function-calling-60k", split="train")
# 采样 1000 条
# 转换格式

# 3. 自制 OpenClaw 工具调用数据
# 从 session history 中提取 Claude 的正确工具调用
```

### 新增：从 Claude session 提取训练数据

```python
# finetune/extract_from_sessions.py
# 读取 OpenClaw session 历史
# 提取 Claude 正确使用 read/write/edit/exec 的对话
# 转换为训练格式
```

## 六、评估指标

微调前后对比：
1. **工具调用正确率**：给 10 个任务，看参数是否正确
2. **复读率**：生成 1000 token，检查重复 n-gram 比例
3. **任务完成率**：给 5 个编码任务，看能否完成
4. **指令遵循率**：给 10 个指令，看是否按要求执行

## 七、执行计划

### 第一阶段：数据准备（今天）
1. 写 `download_fc_datasets.py` 下载公开数据集
2. 写 `extract_from_sessions.py` 提取 Claude 工具调用
3. 写 `convert_to_qwen.py` 统一转换为 Qwen 格式
4. 目标：3000+ 条混合训练数据

### 第二阶段：首次微调（明天白天）
1. 停 vLLM，跑 MLX LoRA（预计 2-4 小时）
2. 测试 adapter 效果
3. 如果效果好，合并 adapter

### 第三阶段：迭代优化（持续）
1. 每周收集新的训练数据（Claude review + 抓取）
2. 每周重新微调一次
3. A/B 测试：有 adapter vs 无 adapter

## 八、关键数据集链接

| 数据集 | 大小 | 用途 | 链接 |
|--------|------|------|------|
| glaive-function-calling-v2 | 113K | 工具调用 | huggingface.co/datasets/glaiveai/glaive-function-calling-v2 |
| xlam-function-calling-60k | 60K | 工具调用(验证过) | huggingface.co/datasets/Salesforce/xlam-function-calling-60k |
| hermes-function-calling-v1 | ~12K | 多工具并行 | huggingface.co/datasets/NousResearch/hermes-function-calling-v1 |
| 自制 OpenClaw 数据 | 目标500 | 实际工具调用 | 本地生成 |
| 已有代码数据 | 535 | 代码生成 | finetune/data/train_all.jsonl |
| 持续抓取 | 每天增长 | 代码理解 | finetune/continuous_scraper.py |
