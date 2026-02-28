#!/usr/bin/env python3
"""下载公开 function calling 数据集并转换为 Qwen 训练格式"""
import json
import sys
import random
from pathlib import Path

sys.stdout.reconfigure(line_buffering=True)
DATA_DIR = Path(__file__).parent / "data"
DATA_DIR.mkdir(exist_ok=True)


def convert_glaive(max_samples=2000):
    """转换 glaive-function-calling-v2"""
    from datasets import load_dataset
    print(f"[glaive] 下载数据集...")
    ds = load_dataset("glaiveai/glaive-function-calling-v2", split="train")
    print(f"[glaive] 共 {len(ds)} 条，采样 {max_samples} 条")

    indices = random.sample(range(len(ds)), min(max_samples, len(ds)))
    results = []

    for idx in indices:
        row = ds[idx]
        system_text = row.get("system", "")
        chat_text = row.get("chat", "")
        if not chat_text:
            continue

        messages = [{"role": "system", "content": system_text.replace("SYSTEM: ", "")}]
        parts = chat_text.split("\n\n\n")
        for part in parts:
            part = part.strip()
            if not part:
                continue
            if part.startswith("USER: "):
                messages.append({"role": "user", "content": part[6:]})
            elif part.startswith("ASSISTANT: "):
                content = part[11:]
                # 检查是否是 function call
                if content.startswith("{") and '"name"' in content:
                    messages.append({"role": "assistant", "content": content})
                else:
                    messages.append({"role": "assistant", "content": content})
            elif part.startswith("FUNCTION RESPONSE: "):
                messages.append({"role": "tool", "content": part[19:]})

        if len(messages) >= 3:
            results.append({"messages": messages})

    out = DATA_DIR / "glaive_fc.jsonl"
    with open(out, "w") as f:
        for r in results:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"[glaive] 写入 {len(results)} 条 → {out}")
    return len(results)


def convert_xlam(max_samples=1000):
    """转换 Salesforce/xlam-function-calling-60k"""
    from datasets import load_dataset
    print(f"[xlam] 下载数据集...")
    ds = load_dataset("Salesforce/xlam-function-calling-60k", split="train")
    print(f"[xlam] 共 {len(ds)} 条，采样 {max_samples} 条")

    indices = random.sample(range(len(ds)), min(max_samples, len(ds)))
    results = []

    for idx in indices:
        row = ds[idx]
        query = row.get("query", "")
        tools_str = row.get("tools", "[]")
        answers_str = row.get("answers", "[]")

        try:
            tools = json.loads(tools_str) if isinstance(tools_str, str) else tools_str
            answers = json.loads(answers_str) if isinstance(answers_str, str) else answers_str
        except json.JSONDecodeError:
            continue

        if not query or not answers:
            continue

        # 构建 system prompt with tools
        tools_desc = json.dumps(tools, indent=2, ensure_ascii=False)
        system = f"You have access to the following tools:\n\n{tools_desc}\n\nCall the appropriate tool to answer the user's question."

        # 构建 assistant response (tool calls)
        assistant_content = json.dumps(answers, ensure_ascii=False)

        messages = [
            {"role": "system", "content": system},
            {"role": "user", "content": query},
            {"role": "assistant", "content": assistant_content},
        ]
        results.append({"messages": messages})

    out = DATA_DIR / "xlam_fc.jsonl"
    with open(out, "w") as f:
        for r in results:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"[xlam] 写入 {len(results)} 条 → {out}")
    return len(results)


def generate_openclaw_tool_data():
    """生成 OpenClaw 工具调用训练数据（手工构造高质量示例）"""
    examples = [
        # write 工具 - 正确用法
        {"messages": [
            {"role": "system", "content": "You are a coding assistant. Use the write tool to create files."},
            {"role": "user", "content": "创建 /tmp/hello.py，内容是打印 hello world"},
            {"role": "assistant", "content": "", "tool_calls": [{"type": "function", "function": {"name": "write", "arguments": json.dumps({"path": "/tmp/hello.py", "content": "print('hello world')\n"})}}]},
            {"role": "tool", "content": "Successfully wrote 22 bytes to /tmp/hello.py"},
            {"role": "assistant", "content": "文件已创建。"},
        ]},
        # write 工具 - 多行内容
        {"messages": [
            {"role": "system", "content": "You are a coding assistant. Use the write tool to create files."},
            {"role": "user", "content": "写一个 Python 配置文件 /tmp/config.py，包含 DB_PATH 和 API_URL 两个常量"},
            {"role": "assistant", "content": "", "tool_calls": [{"type": "function", "function": {"name": "write", "arguments": json.dumps({"path": "/tmp/config.py", "content": '"""配置常量"""\n\nDB_PATH = "data/app.db"\nAPI_URL = "https://api.example.com/v1"\n'})}}]},
            {"role": "tool", "content": "Successfully wrote 89 bytes to /tmp/config.py"},
            {"role": "assistant", "content": "配置文件已创建，包含 DB_PATH 和 API_URL。"},
        ]},
        # read 工具
        {"messages": [
            {"role": "system", "content": "You are a coding assistant. Use the read tool to view files."},
            {"role": "user", "content": "读取 /tmp/config.py 的内容"},
            {"role": "assistant", "content": "", "tool_calls": [{"type": "function", "function": {"name": "read", "arguments": json.dumps({"path": "/tmp/config.py"})}}]},
            {"role": "tool", "content": '"""配置常量"""\n\nDB_PATH = "data/app.db"\nAPI_URL = "https://api.example.com/v1"'},
            {"role": "assistant", "content": "文件内容如上，包含两个配置常量。"},
        ]},
        # exec 工具
        {"messages": [
            {"role": "system", "content": "You are a coding assistant. Use the exec tool to run commands."},
            {"role": "user", "content": "运行 python3 /tmp/hello.py"},
            {"role": "assistant", "content": "", "tool_calls": [{"type": "function", "function": {"name": "exec", "arguments": json.dumps({"command": "python3 /tmp/hello.py", "timeout": 10})}}]},
            {"role": "tool", "content": "hello world\n\n(Command exited with code 0)"},
            {"role": "assistant", "content": "运行成功，输出 hello world。"},
        ]},
        # 多步任务：写文件 → 测试
        {"messages": [
            {"role": "system", "content": "You are a coding assistant. Complete tasks step by step using tools."},
            {"role": "user", "content": "写一个 /tmp/add.py 包含 add(a,b) 函数，然后测试它"},
            {"role": "assistant", "content": "先写文件，再测试。", "tool_calls": [{"type": "function", "function": {"name": "write", "arguments": json.dumps({"path": "/tmp/add.py", "content": "def add(a, b):\n    return a + b\n"})}}]},
            {"role": "tool", "content": "Successfully wrote 32 bytes to /tmp/add.py"},
            {"role": "assistant", "content": "", "tool_calls": [{"type": "function", "function": {"name": "exec", "arguments": json.dumps({"command": "python3 -c \"from add import add; print(add(2,3))\"", "workdir": "/tmp", "timeout": 10})}}]},
            {"role": "tool", "content": "5\n\n(Command exited with code 0)"},
            {"role": "assistant", "content": "函数写好并测试通过，add(2,3) = 5。"},
        ]},
        # 简洁回答 - 不废话
        {"messages": [
            {"role": "user", "content": "Python 中 list 和 tuple 的区别？"},
            {"role": "assistant", "content": "list 可变，tuple 不可变。list 用 []，tuple 用 ()。性能上 tuple 更快、占内存更少。"},
        ]},
        # 拒绝不相关请求
        {"messages": [
            {"role": "system", "content": "You are a coding assistant focused on BSC smart contract scanning."},
            {"role": "user", "content": "帮我写一首诗"},
            {"role": "assistant", "content": "我是 BSC 合约扫描助手，写诗不是我的专长。有合约安全相关的问题可以问我。"},
        ]},
    ]

    # 复制并变体扩展到 ~50 条
    variants = []
    tool_tasks = [
        ("写一个 /tmp/fib.py，包含计算斐波那契数列的函数", "fib.py", "def fib(n):\n    if n <= 1:\n        return n\n    return fib(n-1) + fib(n-2)\n"),
        ("创建 /tmp/sort.py，实现冒泡排序", "sort.py", "def bubble_sort(arr):\n    n = len(arr)\n    for i in range(n):\n        for j in range(0, n-i-1):\n            if arr[j] > arr[j+1]:\n                arr[j], arr[j+1] = arr[j+1], arr[j]\n    return arr\n"),
        ("写 /tmp/counter.py，一个简单的计数器类", "counter.py", "class Counter:\n    def __init__(self):\n        self.count = 0\n\n    def increment(self):\n        self.count += 1\n\n    def get(self):\n        return self.count\n"),
    ]
    for task, fname, code in tool_tasks:
        variants.append({"messages": [
            {"role": "system", "content": "You are a coding assistant. Use the write tool to create files."},
            {"role": "user", "content": task},
            {"role": "assistant", "content": "", "tool_calls": [{"type": "function", "function": {"name": "write", "arguments": json.dumps({"path": f"/tmp/{fname}", "content": code})}}]},
            {"role": "tool", "content": f"Successfully wrote {len(code)} bytes to /tmp/{fname}"},
            {"role": "assistant", "content": "文件已创建。"},
        ]})

    all_examples = examples + variants
    out = DATA_DIR / "openclaw_tools.jsonl"
    with open(out, "w") as f:
        for ex in all_examples:
            f.write(json.dumps(ex, ensure_ascii=False) + "\n")
    print(f"[openclaw] 写入 {len(all_examples)} 条 → {out}")
    return len(all_examples)


def merge_all():
    """合并所有训练数据"""
    all_data = []
    for f in DATA_DIR.glob("*.jsonl"):
        if f.name == "train_merged.jsonl":
            continue
        with open(f) as fh:
            for line in fh:
                line = line.strip()
                if line:
                    all_data.append(line)

    random.shuffle(all_data)

    # 分割 train/valid (95/5)
    split = int(len(all_data) * 0.95)
    train = all_data[:split]
    valid = all_data[split:]

    train_path = DATA_DIR / "train.jsonl"
    valid_path = DATA_DIR / "valid.jsonl"

    with open(train_path, "w") as f:
        f.write("\n".join(train) + "\n")
    with open(valid_path, "w") as f:
        f.write("\n".join(valid) + "\n")

    print(f"\n📊 合并完成:")
    print(f"  总数据: {len(all_data)}")
    print(f"  训练集: {len(train)} → {train_path}")
    print(f"  验证集: {len(valid)} → {valid_path}")


if __name__ == "__main__":
    total = 0

    # 1. OpenClaw 工具调用（手工构造，最高质量）
    total += generate_openclaw_tool_data()

    # 2. 公开数据集（需要 datasets 库）
    try:
        total += convert_glaive(max_samples=2000)
    except Exception as e:
        print(f"[glaive] 跳过: {e}")

    try:
        total += convert_xlam(max_samples=1000)
    except Exception as e:
        print(f"[xlam] 跳过: {e}")

    # 3. 合并
    merge_all()
    print(f"\n✅ 总计 {total} 条训练数据")
