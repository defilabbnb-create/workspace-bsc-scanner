---
name: mlx-finetune
description: MLX LoRA fine-tuning for large MoE models on Apple Silicon (M3/M4 Ultra 512GB). Use when fine-tuning Qwen3.5-122B or similar large quantized models locally. Covers OOM prevention, optimal parameters, data format, fuse, and deployment.
---

# MLX LoRA Fine-Tuning (Apple Silicon)

## Prerequisites

```bash
pip install mlx-lm>=0.30.7
```

## Before Training

1. Stop vLLM/inference server: `launchctl unload ~/Library/LaunchAgents/com.vllm-mlx.server.plist`
2. Set GPU memory limit (requires sudo, one-time per boot):
   ```bash
   sudo sysctl iogpu.wired_limit_mb=480000  # 512GB机器留10%给系统
   ```
3. Kill residual processes: `pkill -9 -f mlx_lm; pkill -9 -f vllm`
4. Wait 30s for memory reclaim

## Data Format

`finetune/data/` 目录下放 `train.jsonl` + `valid.jsonl`，每行格式：

```json
{"messages": [{"role": "system", "content": "..."}, {"role": "user", "content": "..."}, {"role": "assistant", "content": "..."}]}
```

### 数据注意事项

- **禁止 tool_calls 字段** — Qwen chat_template 不支持，会触发 Jinja `items()` 错误。把 tool_calls 转成 assistant content 纯文本
- **不要自定义 LoRA keys** — MoE 模型层名特殊（不是标准 self_attn.q_proj），让 mlx-lm 自动匹配
- **不要设 scale 字段** — 除非确认 mlx-lm 版本需要，否则触发 KeyError

## Optimal Parameters (122B 9bit MoE on 512GB)

| 参数 | 值 | 说明 |
|------|-----|------|
| batch_size | 1 | >1 必 OOM |
| num_layers | 8 | 8层够用，>12 OOM 风险 |
| rank | 8 | 16 也行但更慢 |
| learning_rate | 1e-5 | 保守稳定 |
| max_seq_length | 2048 | 512 太短数据截断严重 |
| grad_checkpoint | true | 必须开，省 ~40GB |
| mask_prompt | true | 只训练 assistant 回复 |
| val_batches | 5 | 25 太多浪费时间 |
| steps_per_eval | 200 | 减少 eval 频率省时间 |
| iters | 200 | 2000+ 数据集够用 |

## Run Training

使用一键脚本：`scripts/finetune.sh`

或手动：

```bash
source /path/to/mlx-venv/bin/activate
python3 -m mlx_lm lora \
  --model <model_path> \
  --data <data_dir> \
  --train \
  -c <config.json>
```

## After Training

1. Fuse adapter:
   ```bash
   python3 -m mlx_lm fuse \
     --model <original_model> \
     --adapter-path <adapter_dir> \
     --save-path <fused_output>
   ```
2. Update vLLM plist model path → fused model
3. Restart: `launchctl load ~/Library/LaunchAgents/com.vllm-mlx.server.plist`
4. Test: `curl http://127.0.0.1:1234/v1/models`

## Pitfalls (踩坑记录)

1. **OOM 连环崩** — 多次 OOM 后内存不释放，必须 `pkill -9` 所有残留进程 + 等 30s
2. **iogpu.wired_limit_mb** — macOS 默认 GPU 内存限制 ~75%，不设这个 122B 必崩
3. **batch_size=2 + num_layers=12** — 峰值 >400GB，会 OOM
4. **batch_size=4** — 直接 SIGKILL，别试
5. **去掉 grad_checkpoint** — 峰值从 233GB 涨到 310GB+，有 OOM 风险
6. **自定义 keys: ["self_attn.q_proj"]** — MoE 模型只匹配到 0.001% 参数，loss 全 NaN
7. **max_seq_length=512** — 大量数据被截断，配合自定义 keys 导致 val loss NaN
8. **tool_calls 字段** — Jinja 模板报 `Can only get item pairs from a mapping`
9. **adamw + 无 grad_checkpoint** — 内存持续增长，最终 OOM
10. **fuse 时 --de-quantize false** — 参数不存在，直接 fuse 不加这个参数
