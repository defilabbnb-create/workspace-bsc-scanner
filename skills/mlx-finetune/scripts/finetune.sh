#!/usr/bin/env bash
# MLX LoRA Fine-Tuning Script for Qwen3.5-122B on Apple Silicon (512GB)
# Usage: ./finetune.sh [--model PATH] [--data DIR] [--output NAME] [--iters N]
#
# 踩坑全避版 — 自动处理:
#   1. 停 vLLM 服务
#   2. 设 iogpu.wired_limit_mb (需要 sudo)
#   3. 清理残留进程 + 等内存回收
#   4. 修复训练数据 (去 tool_calls)
#   5. 用最优参数训练
#   6. Fuse adapter 到新模型
#   7. 更新 vLLM plist + 重启

set -euo pipefail

# ============ 默认配置 ============
MODEL="${MODEL:-/Users/v188/.lmstudio/models/inferencerlabs/Qwen3.5-122B-A10B-MLX-9bit}"
DATA_DIR="${DATA_DIR:-/Users/v188/workspace-bsc-scanner/finetune/data}"
ADAPTER_DIR="${ADAPTER_DIR:-/Users/v188/workspace-bsc-scanner/finetune/adapters}"
VENV="${VENV:-/Users/v188/mlx-venv}"
VLLM_PLIST="$HOME/Library/LaunchAgents/com.vllm-mlx.server.plist"
ITERS="${ITERS:-200}"
GPU_MEM_MB="${GPU_MEM_MB:-480000}"

# 解析参数
OUTPUT_SUFFIX="finetuned"
while [[ $# -gt 0 ]]; do
    case $1 in
        --model) MODEL="$2"; shift 2;;
        --data) DATA_DIR="$2"; shift 2;;
        --output) OUTPUT_SUFFIX="$2"; shift 2;;
        --iters) ITERS="$2"; shift 2;;
        --adapter-dir) ADAPTER_DIR="$2"; shift 2;;
        *) echo "Unknown: $1"; exit 1;;
    esac
done

FUSED_MODEL="${MODEL}-${OUTPUT_SUFFIX}"

echo "========================================="
echo "MLX LoRA Fine-Tuning"
echo "========================================="
echo "Model:   $MODEL"
echo "Data:    $DATA_DIR"
echo "Output:  $FUSED_MODEL"
echo "Iters:   $ITERS"
echo "========================================="

# ============ Step 1: 停 vLLM ============
echo ""
echo "[1/7] 停止 vLLM 服务..."
launchctl unload "$VLLM_PLIST" 2>/dev/null || true
sleep 2

# ============ Step 2: 设 GPU 内存限制 ============
echo "[2/7] 设置 GPU 内存限制 (${GPU_MEM_MB}MB)..."
echo "需要 sudo 密码:"
sudo sysctl iogpu.wired_limit_mb="$GPU_MEM_MB" 2>/dev/null || {
    echo "⚠️  设置失败，继续但可能 OOM"
}

# ============ Step 3: 清理残留进程 ============
echo "[3/7] 清理残留进程..."
pkill -9 -f mlx_lm 2>/dev/null || true
pkill -9 -f vllm-mlx 2>/dev/null || true
echo "等待 15s 内存回收..."
sleep 15

# ============ Step 4: 修复训练数据 ============
echo "[4/7] 检查并修复训练数据..."
source "$VENV/bin/activate"

python3 << 'PYFIX'
import json, os, sys

data_dir = os.environ.get("DATA_DIR", "finetune/data")
fixed_total = 0

for fname in ["train.jsonl", "valid.jsonl"]:
    fpath = os.path.join(data_dir, fname)
    if not os.path.exists(fpath):
        continue
    
    lines = []
    bad = 0
    with open(fpath) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            d = json.loads(line)
            msgs = d.get("messages", [])
            new_msgs = []
            for m in msgs:
                if "tool_calls" in m:
                    tc = m["tool_calls"]
                    content = m.get("content", "") or ""
                    tc_text = json.dumps(tc, ensure_ascii=False)
                    new_msgs.append({"role": m["role"], "content": (content + "\n" + tc_text).strip()})
                    bad += 1
                else:
                    new_msgs.append(m)
            d["messages"] = new_msgs
            lines.append(json.dumps(d, ensure_ascii=False))
    
    with open(fpath, "w") as f:
        f.write("\n".join(lines) + "\n")
    
    if bad > 0:
        print(f"  修复 {fname}: {bad} 个 tool_calls 转为纯文本")
    fixed_total += bad

if fixed_total == 0:
    print("  数据格式正常，无需修复")
PYFIX

# ============ Step 5: 生成配置 ============
CONFIG_FILE="$ADAPTER_DIR/train_config.json"
mkdir -p "$ADAPTER_DIR"

cat > "$CONFIG_FILE" << JSONEOF
{
    "lora_parameters": {
        "rank": 8,
        "alpha": 16,
        "dropout": 0.0
    },
    "batch_size": 1,
    "iters": $ITERS,
    "val_batches": 5,
    "learning_rate": 1e-5,
    "num_layers": 8,
    "steps_per_report": 10,
    "steps_per_eval": 200,
    "save_every": 200,
    "adapter_path": "$ADAPTER_DIR",
    "max_seq_length": 2048,
    "grad_checkpoint": true,
    "mask_prompt": true
}
JSONEOF

echo "[5/7] 开始训练 ($ITERS iters)..."
echo ""

python3 -m mlx_lm lora \
    --model "$MODEL" \
    --data "$DATA_DIR" \
    --train \
    -c "$CONFIG_FILE"

echo ""
echo "✅ 训练完成！"

# ============ Step 6: Fuse ============
echo "[6/7] Fuse adapter 到模型..."
python3 -m mlx_lm fuse \
    --model "$MODEL" \
    --adapter-path "$ADAPTER_DIR" \
    --save-path "$FUSED_MODEL"

echo "✅ Fuse 完成: $FUSED_MODEL"

# ============ Step 7: 更新 vLLM 并重启 ============
echo "[7/7] 更新 vLLM 配置并重启..."
if [[ -f "$VLLM_PLIST" ]]; then
    # 用 sed 替换模型路径
    sed -i '' "s|$MODEL|$FUSED_MODEL|g" "$VLLM_PLIST"
    launchctl load "$VLLM_PLIST"
    echo "等待 vLLM 启动 (30s)..."
    sleep 30
    
    # 验证
    if curl -s http://127.0.0.1:1234/v1/models | grep -q "model"; then
        echo "✅ vLLM 已启动，模型: $FUSED_MODEL"
    else
        echo "⚠️  vLLM 可能还在加载，手动检查: curl http://127.0.0.1:1234/v1/models"
    fi
else
    echo "⚠️  未找到 vLLM plist，请手动启动"
fi

echo ""
echo "========================================="
echo "🎉 微调全流程完成！"
echo "模型: $FUSED_MODEL"
echo "========================================="
