#!/usr/bin/env python3
"""BSC Scanner CLI"""
import sys
import json
import logging
import argparse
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
    args = parser.parse_args()
    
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
    if args.batch:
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
