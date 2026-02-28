#!/usr/bin/env python3
"""BSC Scanner CLI"""
import sys
import json
import logging
import argparse
import asyncio
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.scanner import Scanner
from src.db import Database
from src.report import ReportGenerator


def cmd_scan(args):
    scanner = Scanner()
    use_ai = not args.no_ai
    report = scanner.scan(args.address, use_ai=use_ai, save=True)
    score = report.get("risk_score", 0)
    level = report.get("risk_level", "UNKNOWN")
    findings = report.get("findings", [])

    colors = {"CRITICAL": "\033[91m", "HIGH": "\033[91m", "MEDIUM": "\033[93m", "LOW": "\033[92m"}
    reset = "\033[0m"
    color = colors.get(level, "")

    print(f"\n{'='*60}")
    print(f"🔍 合约: {args.address}")
    print(f"📊 风险评分: {color}{score}/100 ({level}){reset}")
    print(f"🔎 发现: {len(findings)} 个问题")
    for f in findings:
        sev = f.get("severity", "?").upper()
        sc = colors.get(sev, "")
        print(f"  {sc}[{sev}]{reset} {f.get('rule_id', '?')}: {f.get('description', '')[:80]}")
    print(f"{'='*60}\n")

    if args.verbose:
        print(json.dumps(report, indent=2, ensure_ascii=False))


def cmd_batch(args):
    from src.batch_scanner import BatchScanner

    if args.recent:
        print(f"🔄 扫描最近 {args.recent} 个区块的新合约...")
        bs = BatchScanner()
        asyncio.run(bs.scan_recent_blocks(args.recent, use_ai=not args.no_ai))
    elif args.file:
        path = Path(args.file)
        if not path.exists():
            print(f"❌ 文件不存在: {args.file}")
            sys.exit(1)
        addresses = [l.strip() for l in path.read_text().splitlines() if l.strip() and not l.startswith("#")]
        print(f"📋 批量扫描 {len(addresses)} 个合约 (并发: {args.concurrent})")
        bs = BatchScanner()
        asyncio.run(bs.scan_batch(addresses, concurrent=args.concurrent, use_ai=not args.no_ai))
    else:
        print("❌ 需要指定 --recent N 或地址文件")
        sys.exit(1)


def cmd_monitor(args):
    from src.monitor import ContractMonitor
    print("👁️ 启动 BSC 新合约监听...")
    monitor = ContractMonitor()
    try:
        asyncio.run(monitor.start(min_balance=args.min_balance or 0))
    except KeyboardInterrupt:
        print("\n⏹️ 监听已停止")


def cmd_leaderboard(args):
    db = Database()
    rows = db.get_leaderboard(limit=args.limit)
    if not rows:
        print("📭 暂无扫描记录")
        return
    print(f"\n🏆 风险排行榜 (Top {args.limit})")
    print(f"{'排名':<4} {'地址':<44} {'评分':<6} {'等级':<8}")
    print("-" * 65)
    for i, r in enumerate(rows, 1):
        addr = r.get("address", "?")
        score = r.get("risk_score", 0)
        level = r.get("risk_level", "?")
        print(f"{i:<4} {addr:<44} {score:<6} {level:<8}")
    print()


def cmd_stats(args):
    db = Database()
    stats = db.get_stats()
    print(f"\n📊 扫描统计")
    print(f"  总扫描数: {stats.get('total', 0)}")
    print(f"  高危合约: {stats.get('high_risk', 0)}")
    print(f"  平均评分: {stats.get('avg_risk', 0):.1f}")
    if stats.get('risk_dist'):
        print(f"  风险分布: {stats['risk_dist']}")
    print()


def main():
    parser = argparse.ArgumentParser(
        description="🔍 BSC 智能合约安全扫描器",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="示例:\n  %(prog)s scan 0x10ED...024E\n  %(prog)s batch addrs.txt --concurrent 10\n  %(prog)s monitor --min-balance 1.0\n  %(prog)s leaderboard\n  %(prog)s stats"
    )
    parser.add_argument("-v", "--verbose", action="store_true", help="详细输出")
    parser.add_argument("--no-ai", action="store_true", help="跳过 AI 审计")

    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("scan", help="扫描单个合约")
    p.add_argument("address", help="合约地址")
    p.set_defaults(func=cmd_scan)

    p = sub.add_parser("batch", help="批量扫描")
    p.add_argument("file", nargs="?", help="地址文件（每行一个）")
    p.add_argument("--recent", type=int, help="扫描最近 N 个区块")
    p.add_argument("--concurrent", type=int, default=5, help="并发数 (默认 5)")
    p.set_defaults(func=cmd_batch)

    p = sub.add_parser("monitor", help="实时监听新合约")
    p.add_argument("--min-balance", type=float, default=0, help="最低余额过滤")
    p.set_defaults(func=cmd_monitor)

    p = sub.add_parser("leaderboard", help="风险排行榜")
    p.add_argument("--limit", type=int, default=20, help="显示数量")
    p.set_defaults(func=cmd_leaderboard)

    p = sub.add_parser("stats", help="统计信息")
    p.set_defaults(func=cmd_stats)

    args = parser.parse_args()
    if args.verbose:
        logging.basicConfig(level=logging.DEBUG, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    else:
        logging.basicConfig(level=logging.WARNING)

    args.func(args)


if __name__ == "__main__":
    main()
