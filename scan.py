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
from src.report import ReportGenerator

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S"
)


def main():
    parser = argparse.ArgumentParser(description="BSC Smart Contract Scanner")
    parser.add_argument("address", nargs="?", help="合约地址")
    parser.add_argument("-b", "--batch", help="批量地址文件（每行一个）")
    parser.add_argument("--no-ai", action="store_true", help="跳过 AI 审计")
    parser.add_argument("-o", "--output", choices=["json", "md", "both"], default="both")
    parser.add_argument("--leaderboard", action="store_true", help="显示风险排行榜")
    parser.add_argument("--monitor", action="store_true", help="启动新合约部署监听")
    parser.add_argument("--min-balance", type=float, default=0.0,
                       help="监听模式：最小 BNB 余额阈值（默认：0）")
    
    # 批量并发扫描
    parser.add_argument("--batch-concurrent", action="store_true",
                       help="启用并发批量扫描（默认顺序扫描）")
    parser.add_argument("--concurrency", type=int, default=None,
                       help="并发数（默认：Config.MAX_CONCURRENT）")
    parser.add_argument("--rpc-delay", type=int, default=200,
                       help="RPC 调用间隔毫秒（默认：200，避免限流）")
    parser.add_argument("--new-contracts", type=int, dest="new_contracts_blocks",
                       help="从链上获取最近 N 个区块的新合约作为输入")
    
    args = parser.parse_args()
    
    # 监听模式
    if args.monitor:
        from src.monitor import monitor
        logging.info("Starting contract monitor...")
        try:
            asyncio.run(monitor(min_balance_bnb=args.min_balance))
        except KeyboardInterrupt:
            print("\nMonitor stopped")
        return
    
    scanner = Scanner()
    
    if args.leaderboard:
        board = scanner.get_leaderboard()
        if not board:
            print("暂无扫描记录")
            return
        print(f"{'排名':<4} {'地址':<44} {'合约':<20} {'风险':<6} {'等级':<10} {'发现':<6}")
        print("-" * 90)
        for i, r in enumerate(board, 1):
            print(f"{i:<4} {r['address']:<44} {r['contract_name'][:18]:<20} "
                  f"{r['risk_score']:<6} {r['risk_level']:<10} {r['total_findings']:<6}")
        return
    
    if not args.address and not args.batch:
        parser.print_help()
        return
    
    # 单个或批量
    if args.batch_concurrent:
        from src.batch_scanner import BatchScanner
        
        # 从文件读取地址
        if args.batch:
            addresses = BatchScanner.read_addresses_from_file(args.batch)
        # 从链上获取新合约
        elif args.new_contracts_blocks:
            batch_scanner = BatchScanner(
                max_concurrent=args.concurrency,
                rpc_delay_ms=args.rpc_delay,
                use_ai=not args.no_ai,
            )
            addresses = batch_scanner.get_new_contracts(
                blocks=args.new_contracts_blocks,
                min_balance=args.min_balance,
            )
            batch_scanner.close()
        else:
            print("错误：并发模式需要 --batch 或 --new-contracts")
            return
        
        if not addresses:
            print("无地址可扫描")
            return
        
        # 进度回调
        def progress(current, total, report):
            print(f"\r[{current}/{total}] {report.get('address', '')[:10]}...", end="")
        
        batch_scanner = BatchScanner(
            max_concurrent=args.concurrency,
            rpc_delay_ms=args.rpc_delay,
            use_ai=not args.no_ai,
        )
        reports = batch_scanner.scan_batch_sync(addresses, callback=progress)
        batch_scanner.close()
        
        # 汇总统计
        summary = batch_scanner.get_summary(reports)
        print(f"\n\n📊 批量扫描汇总:")
        print(f"   总数：{summary['total']} | 成功：{summary['succeeded']} | 失败：{summary['failed']}")
        print(f"   平均风险: {summary['average_risk']} | 最高风险: {summary['max_risk']} ({summary['max_risk_address'][:10]})")
        print(f"   发现: {summary['total_findings']} | 分布: {summary['risk_distribution']}")
    elif args.batch:
        with open(args.batch) as f:
            addresses = [line.strip() for line in f if line.strip() and line.strip().startswith("0x")]
        reports = scanner.scan_batch(addresses, use_ai=not args.no_ai)
    else:
        reports = [scanner.scan(args.address, use_ai=not args.no_ai)]
    
    # 输出
    for report in reports:
        if "error" in report:
            print(f"❌ {report['address']}: {report['error']}")
            continue
        
        if args.output in ("json", "both"):
            out_path = Path("data") / f"scan_{report['address'][:10]}.json"
            out_path.parent.mkdir(exist_ok=True)
            out_path.write_text(ReportGenerator.to_json(report))
            print(f"📄 JSON: {out_path}")
        
        if args.output in ("md", "both"):
            md = ReportGenerator.to_markdown(report)
            out_path = Path("data") / f"scan_{report['address'][:10]}.md"
            out_path.write_text(md)
            print(f"📝 MD: {out_path}")
        
        # 摘要
        s = report["summary"]
        print(f"\n🔍 {report['address']}")
        print(f"   合约: {report['contract_name']} | 风险: {report['risk_score']}/100 ({report['risk_level']})")
        print(f"   🔴{s['critical']} 🟠{s['high']} 🟡{s['medium']} 🔵{s['low']} ⚪{s['informational']}")


if __name__ == "__main__":
    main()
