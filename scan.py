#!/usr/bin/env python3
"""BSC Scanner CLI - Scan contracts on BSC chain."""
import argparse
import sys
from pathlib import Path

from src.scanner import Scanner
from src.monitor import ContractMonitor
from src.batch_scanner import BatchScanner
from src.db import Database


def main():
    parser = argparse.ArgumentParser(
        description="BSC Scanner CLI - Scan contracts on BSC chain",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s scan 0x123... --no-ai          # Scan single contract without AI
  %(prog)s batch addresses.txt           # Batch scan from file
  %(prog)s batch --recent 10             # Scan last 10 blocks
  %(prog)s monitor --min-balance 1.0     # Start WebSocket monitoring
  %(prog)s leaderboard --limit 20        # Show risk leaderboard
  %(prog)s stats                         # Show statistics
        """
    )
    
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Enable verbose output"
    )
    
    parser.add_argument(
        "--no-ai",
        action="store_true",
        help="Skip AI analysis"
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    # scan command
    scan_parser = subparsers.add_parser(
        "scan",
        help="Scan single contract"
    )
    scan_parser.add_argument(
        "address",
        help="Contract address to scan"
    )
    scan_parser.add_argument(
        "--no-ai",
        action="store_true",
        help="Skip AI analysis for this contract"
    )
    
    # batch command
    batch_parser = subparsers.add_parser(
        "batch",
        help="Batch scan from file or recent blocks"
    )
    batch_parser.add_argument(
        "file",
        nargs="?",
        help="File containing addresses (for batch scan)"
    )
    batch_parser.add_argument(
        "--concurrent",
        type=int,
        default=5,
        help="Number of concurrent scans (default: 5)"
    )
    batch_parser.add_argument(
        "--recent",
        type=int,
        help="Scan last N blocks for new contracts"
    )
    
    # monitor command
    monitor_parser = subparsers.add_parser(
        "monitor",
        help="Start WebSocket monitoring"
    )
    monitor_parser.add_argument(
        "--min-balance",
        type=float,
        help="Minimum balance for monitoring"
    )
    
    # leaderboard command
    leaderboard_parser = subparsers.add_parser(
        "leaderboard",
        help="Show risk leaderboard"
    )
    leaderboard_parser.add_argument(
        "--limit",
        type=int,
        default=20,
        help="Number of results (default: 20)"
    )
    
    # stats command
    stats_parser = subparsers.add_parser(
        "stats",
        help="Show statistics"
    )
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        sys.exit(0)
    
    # Execute command
    if args.command == "scan":
        scanner = Scanner()
        scanner.scan(args.address, no_ai=args.no_ai)
        
    elif args.command == "batch":
        if args.recent:
            scanner = BatchScanner()
            scanner.scan_recent(args.recent)
        elif args.file:
            scanner = BatchScanner()
            scanner.batch_scan(args.file, concurrent=args.concurrent)
        else:
            batch_parser.print_help()
            sys.exit(1)
            
    elif args.command == "monitor":
        monitor = ContractMonitor()
        monitor.start(min_balance=args.min_balance)
        
    elif args.command == "leaderboard":
        scanner = Scanner()
        scanner.show_leaderboard(limit=args.limit)
        
    elif args.command == "stats":
        scanner = Scanner()
        scanner.show_stats()
        
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()