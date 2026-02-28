#!/usr/bin/env python3
"""从 Claude 审查修正中自动生成微调训练数据

用法:
  python3 gen_training_data.py add --task "写一个数据库模块" --bad bad_code.py --good good_code.py
  python3 gen_training_data.py add-qa --question "如何处理 SQLite 并发？" --answer "用 WAL 模式..."
  python3 gen_training_data.py export --output data/train.jsonl
  python3 gen_training_data.py stats
"""
import json
import argparse
import sqlite3
from pathlib import Path
from datetime import datetime

DB_PATH = Path(__file__).parent / "training.db"
SYSTEM_PROMPT = "你是一个高效的 Python 开发者，专注于 BSC 智能合约安全扫描工具开发。你写简洁、安全、可测试的代码。"

def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute("PRAGMA journal_mode = WAL")
    conn.row_factory = sqlite3.Row
    conn.execute("""CREATE TABLE IF NOT EXISTS training_pairs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        category TEXT NOT NULL,
        task TEXT NOT NULL,
        bad_response TEXT,
        good_response TEXT NOT NULL,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )""")
    return conn

def cmd_add(args):
    bad = Path(args.bad).read_text() if args.bad else None
    good = Path(args.good).read_text()
    with get_db() as conn:
        conn.execute(
            "INSERT INTO training_pairs (category, task, bad_response, good_response) VALUES (?, ?, ?, ?)",
            (args.category, args.task, bad, good)
        )
    print(f"✅ 添加训练对: {args.task[:50]}...")

def cmd_add_qa(args):
    with get_db() as conn:
        conn.execute(
            "INSERT INTO training_pairs (category, task, good_response) VALUES (?, ?, ?)",
            ("qa", args.question, args.answer)
        )
    print(f"✅ 添加 QA: {args.question[:50]}...")

def cmd_export(args):
    conn = get_db()
    rows = conn.execute("SELECT * FROM training_pairs").fetchall()
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)

    count = 0
    with open(output, "w", encoding="utf-8") as f:
        for row in rows:
            messages = [{"role": "system", "content": SYSTEM_PROMPT}]
            messages.append({"role": "user", "content": row["task"]})
            messages.append({"role": "assistant", "content": row["good_response"]})
            f.write(json.dumps({"messages": messages}, ensure_ascii=False) + "\n")
            count += 1

    print(f"✅ 导出 {count} 条到 {output}")

def cmd_stats(args):
    conn = get_db()
    total = conn.execute("SELECT COUNT(*) FROM training_pairs").fetchone()[0]
    cats = conn.execute("SELECT category, COUNT(*) as cnt FROM training_pairs GROUP BY category").fetchall()
    print(f"总计: {total} 条训练数据")
    for c in cats:
        print(f"  {c['category']}: {c['cnt']} 条")

def main():
    parser = argparse.ArgumentParser(description="微调训练数据生成器")
    sub = parser.add_subparsers(dest="command", required=True)

    p_add = sub.add_parser("add", help="添加代码修正对")
    p_add.add_argument("--task", required=True, help="任务描述")
    p_add.add_argument("--bad", help="修正前的代码文件")
    p_add.add_argument("--good", required=True, help="修正后的代码文件")
    p_add.add_argument("--category", default="code-fix", help="类别")
    p_add.set_defaults(func=cmd_add)

    p_qa = sub.add_parser("add-qa", help="添加 QA 对")
    p_qa.add_argument("--question", required=True)
    p_qa.add_argument("--answer", required=True)
    p_qa.set_defaults(func=cmd_add_qa)

    p_export = sub.add_parser("export", help="导出 JSONL")
    p_export.add_argument("--output", default="data/train.jsonl")
    p_export.set_defaults(func=cmd_export)

    p_stats = sub.add_parser("stats", help="统计")
    p_stats.set_defaults(func=cmd_stats)

    args = parser.parse_args()
    args.func(args)

if __name__ == "__main__":
    main()
