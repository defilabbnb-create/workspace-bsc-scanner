"""
BSC Scanner - 统一主入口
"""

import sys
import argparse
import logging
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class BSCScanner:
    """BSC Scanner 主类"""
    
    def __init__(self):
        self.scanner = None
        self.monitor = None
        self.dashboard = None
        self.vuln_db = None
    
    def init_scanner(self):
        """初始化扫描器"""
        if not self.scanner:
            from src.scanner import Scanner
            self.scanner = Scanner()
        return self.scanner
    
    def init_monitor(self):
        """初始化监控器"""
        if not self.monitor:
            from src.monitor import EnhancedContractMonitor
            self.monitor = EnhancedContractMonitor(min_balance_bnb=0.0)
        return self.monitor
    
    def init_dashboard(self):
        """初始化 Dashboard"""
        if not self.dashboard:
            from src.dashboard_enhanced import main as dashboard_main
            self.dashboard = dashboard_main
        return self.dashboard
    
    def init_vuln_db(self):
        """初始化漏洞库"""
        if not self.vuln_db:
            from src.vulnerability_database import VulnerabilityDatabase
            self.vuln_db = VulnerabilityDatabase()
        return self.vuln_db
    
    def scan(self, address: str, use_ai: bool = True):
        """扫描单个合约"""
        scanner = self.init_scanner()
        return scanner.scan(address, use_ai=use_ai)
    
    def scan_batch(self, addresses: list, use_ai: bool = True):
        """批量扫描"""
        scanner = self.init_scanner()
        return scanner.scan_batch(addresses, use_ai=use_ai)
    
    def start_monitor(self):
        """启动实时监控"""
        import asyncio
        monitor = self.init_monitor()
        asyncio.run(monitor.run())
    
    def start_dashboard(self, port: int = 8502):
        """启动 Dashboard"""
        import subprocess
        cmd = [
            "streamlit", "run",
            "src/dashboard.py",
            "--server.port", str(port),
            "--server.headless", "true"
        ]
        subprocess.run(cmd)
    
    def update_vuln_db(self):
        """更新漏洞库"""
        vuln_db = self.init_vuln_db()
        vuln_db.update()
    
    def stress_test(self, scans: int = 50, workers: int = 5):
        """压力测试"""
        from tests.stress_test import StressTest
        tester = StressTest(num_workers=workers)
        return tester.run(num_scans=scans)


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="BSC Scanner - 智能合约安全扫描与监控系统"
    )
    
    subparsers = parser.add_subparsers(dest="command", help="命令")
    
    # scan 命令
    scan_parser = subparsers.add_parser("scan", help="扫描合约")
    scan_parser.add_argument("address", help="合约地址")
    scan_parser.add_argument("--no-ai", action="store_true", help="禁用 AI 审计")
    
    # batch 命令
    batch_parser = subparsers.add_parser("batch", help="批量扫描")
    batch_parser.add_argument("file", help="地址列表文件")
    batch_parser.add_argument("--no-ai", action="store_true", help="禁用 AI 审计")
    
    # monitor 命令
    monitor_parser = subparsers.add_parser("monitor", help="启动实时监控")
    
    # dashboard 命令
    dashboard_parser = subparsers.add_parser("dashboard", help="启动 Dashboard")
    dashboard_parser.add_argument("--port", type=int, default=8503, help="端口")
    
    # update 命令
    update_parser = subparsers.add_parser("update", help="更新漏洞库")
    
    # test 命令
    test_parser = subparsers.add_parser("test", help="压力测试")
    test_parser.add_argument("--scans", type=int, default=50, help="扫描次数")
    test_parser.add_argument("--workers", type=int, default=5, help="Workers 数量")
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    # 创建 BSCScanner 实例
    bsc = BSCScanner()
    
    # 执行命令
    if args.command == "scan":
        logger.info(f"扫描合约: {args.address}")
        result = bsc.scan(args.address, use_ai=not args.no_ai)
        print(f"\n风险等级: {result['risk_level']}")
        print(f"风险分数: {result['risk_score']}")
        print(f"漏洞数量: {result['total_findings']}")
    
    elif args.command == "batch":
        logger.info(f"批量扫描: {args.file}")
        with open(args.file, 'r') as f:
            addresses = [line.strip() for line in f if line.strip()]
        results = bsc.scan_batch(addresses, use_ai=not args.no_ai)
        print(f"\n扫描完成: {len(results)} 个合约")
    
    elif args.command == "monitor":
        logger.info("启动实时监控...")
        bsc.start_monitor()
    
    elif args.command == "dashboard":
        logger.info(f"启动 Dashboard (端口 {args.port})...")
        bsc.start_dashboard(port=args.port)
    
    elif args.command == "update":
        logger.info("更新漏洞库...")
        bsc.update_vuln_db()
    
    elif args.command == "test":
        logger.info(f"压力测试: {args.scans} 次扫描, {args.workers} workers")
        result = bsc.stress_test(scans=args.scans, workers=args.workers)
        print(f"\n成功率: {result['success']/result['total']*100:.1f}%")
        print(f"吞吐量: {result['throughput']:.2f} 个/秒")


if __name__ == "__main__":
    main()
