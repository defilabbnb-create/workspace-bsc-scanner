"""批量扫描器 - 支持进度追踪、断点续传、结果导出"""
import logging
import json
import csv
import time
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional, Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, asdict
import threading

from .scanner import Scanner
from .db import Database

log = logging.getLogger(__name__)


@dataclass
class ScanProgress:
    """扫描进度"""
    total: int = 0
    completed: int = 0
    failed: int = 0
    high_risk: int = 0
    critical_risk: int = 0
    start_time: float = 0
    current_address: str = ""
    
    @property
    def progress_percent(self) -> float:
        return (self.completed / self.total * 100) if self.total > 0 else 0
    
    @property
    def elapsed_time(self) -> float:
        return time.time() - self.start_time if self.start_time > 0 else 0
    
    @property
    def eta_seconds(self) -> float:
        if self.completed == 0:
            return 0
        avg_time = self.elapsed_time / self.completed
        remaining = self.total - self.completed
        return avg_time * remaining
    
    def to_dict(self) -> dict:
        return {
            **asdict(self),
            'progress_percent': self.progress_percent,
            'elapsed_time': self.elapsed_time,
            'eta_seconds': self.eta_seconds
        }


class BatchScanner:
    """批量扫描器"""
    
    def __init__(self, max_workers: int = 3):
        self.scanner = Scanner()
        self.db = Database()
        self.max_workers = max_workers
        self.progress = ScanProgress()
        self._lock = threading.Lock()
        self._callbacks: List[Callable] = []
        
    def add_progress_callback(self, callback: Callable):
        """添加进度回调函数"""
        self._callbacks.append(callback)
    
    def _notify_progress(self):
        """通知进度更新"""
        for callback in self._callbacks:
            try:
                callback(self.progress)
            except Exception as e:
                log.error(f"Progress callback error: {e}")
    
    def scan_from_file(
        self,
        file_path: str,
        use_ai: bool = True,
        resume: bool = True,
        output_dir: Optional[str] = None
    ) -> Dict:
        """从文件批量扫描
        
        Args:
            file_path: 地址列表文件（txt/csv，每行一个地址）
            use_ai: 是否启用 AI 审计
            resume: 是否断点续传（跳过已扫描地址）
            output_dir: 结果输出目录
        
        Returns:
            扫描结果摘要
        """
        # 读取地址列表
        addresses = self._load_addresses(file_path)
        log.info(f"📋 加载 {len(addresses)} 个地址")
        
        # 断点续传：过滤已扫描地址
        if resume:
            scanned = set(self.db.get_scanned_addresses())
            before = len(addresses)
            addresses = [addr for addr in addresses if addr not in scanned]
            skipped = before - len(addresses)
            if skipped > 0:
                log.info(f"⏭️  跳过 {skipped} 个已扫描地址")
        
        if not addresses:
            log.info("✅ 所有地址已扫描完成")
            return {"status": "completed", "total": 0}
        
        # 初始化进度
        self.progress = ScanProgress(
            total=len(addresses),
            start_time=time.time()
        )
        
        # 创建输出目录
        if output_dir:
            output_path = Path(output_dir)
            output_path.mkdir(parents=True, exist_ok=True)
        else:
            output_path = Path("output") / datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path.mkdir(parents=True, exist_ok=True)
        
        # 并发扫描
        results = []
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            futures = {
                executor.submit(self._scan_one, addr, use_ai): addr
                for addr in addresses
            }
            
            for future in as_completed(futures):
                addr = futures[future]
                try:
                    result = future.result()
                    results.append(result)
                    
                    # 更新进度
                    with self._lock:
                        self.progress.completed += 1
                        if result.get("error"):
                            self.progress.failed += 1
                        else:
                            risk_score = result.get("risk_score", 0)
                            if risk_score >= 80:
                                self.progress.critical_risk += 1
                            elif risk_score >= 60:
                                self.progress.high_risk += 1
                        
                        self._notify_progress()
                        
                        # 实时保存结果
                        self._save_result(result, output_path)
                        
                except Exception as e:
                    log.error(f"扫描失败 {addr}: {e}")
                    with self._lock:
                        self.progress.completed += 1
                        self.progress.failed += 1
                        self._notify_progress()
        
        # 生成汇总报告
        summary = self._generate_summary(results, output_path)
        
        log.info(f"✅ 批量扫描完成: {len(results)} 个地址")
        log.info(f"📊 高危: {self.progress.critical_risk}, 中危: {self.progress.high_risk}, 失败: {self.progress.failed}")
        log.info(f"📁 结果保存至: {output_path}")
        
        return summary
    
    def _scan_one(self, address: str, use_ai: bool) -> Dict:
        """扫描单个地址"""
        with self._lock:
            self.progress.current_address = address
            self._notify_progress()
        
        try:
            result = self.scanner.scan(address, use_ai=use_ai, save=True)
            return result
        except Exception as e:
            log.error(f"扫描失败 {address}: {e}")
            return {
                "address": address,
                "error": str(e),
                "scan_time": datetime.now().isoformat()
            }
    
    def _load_addresses(self, file_path: str) -> List[str]:
        """加载地址列表"""
        addresses = []
        path = Path(file_path)
        
        if not path.exists():
            raise FileNotFoundError(f"文件不存在: {file_path}")
        
        # 支持 txt 和 csv
        if path.suffix.lower() == '.csv':
            with open(path, 'r', encoding='utf-8') as f:
                reader = csv.reader(f)
                for row in reader:
                    if row and row[0].strip():
                        addr = row[0].strip().lower()
                        if addr.startswith('0x') and len(addr) == 42:
                            addresses.append(addr)
        else:
            with open(path, 'r', encoding='utf-8') as f:
                for line in f:
                    addr = line.strip().lower()
                    if addr.startswith('0x') and len(addr) == 42:
                        addresses.append(addr)
        
        # 去重
        addresses = list(dict.fromkeys(addresses))
        return addresses
    
    def _save_result(self, result: Dict, output_dir: Path):
        """实时保存单个结果"""
        address = result.get("address", "unknown")
        
        # 保存 JSON
        json_file = output_dir / f"{address}.json"
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        
        # 追加到 CSV
        csv_file = output_dir / "results.csv"
        is_new = not csv_file.exists()
        
        with open(csv_file, 'a', encoding='utf-8', newline='') as f:
            writer = csv.writer(f)
            
            if is_new:
                writer.writerow([
                    'Address', 'Contract Name', 'Risk Score', 'Risk Level',
                    'Total Findings', 'Critical', 'High', 'Medium', 'Low',
                    'Scan Time', 'Error'
                ])
            
            if result.get("error"):
                writer.writerow([
                    address, '', '', '', '', '', '', '', '',
                    result.get("scan_time", ""), result.get("error", "")
                ])
            else:
                summary = result.get("summary", {})
                writer.writerow([
                    address,
                    result.get("contract_name", ""),
                    result.get("risk_score", 0),
                    result.get("risk_level", ""),
                    result.get("total_findings", 0),
                    summary.get("critical", 0),
                    summary.get("high", 0),
                    summary.get("medium", 0),
                    summary.get("low", 0),
                    result.get("scan_time", ""),
                    ""
                ])
    
    def _generate_summary(self, results: List[Dict], output_dir: Path) -> Dict:
        """生成汇总报告"""
        summary = {
            "total": len(results),
            "successful": len([r for r in results if not r.get("error")]),
            "failed": len([r for r in results if r.get("error")]),
            "critical_risk": self.progress.critical_risk,
            "high_risk": self.progress.high_risk,
            "elapsed_time": self.progress.elapsed_time,
            "output_dir": str(output_dir),
            "timestamp": datetime.now().isoformat()
        }
        
        # 高危地址列表
        high_risk_addresses = [
            {
                "address": r["address"],
                "risk_score": r.get("risk_score", 0),
                "risk_level": r.get("risk_level", ""),
                "total_findings": r.get("total_findings", 0)
            }
            for r in results
            if not r.get("error") and r.get("risk_score", 0) >= 60
        ]
        high_risk_addresses.sort(key=lambda x: x["risk_score"], reverse=True)
        summary["high_risk_addresses"] = high_risk_addresses
        
        # 保存汇总
        summary_file = output_dir / "summary.json"
        with open(summary_file, 'w', encoding='utf-8') as f:
            json.dump(summary, f, ensure_ascii=False, indent=2)
        
        # 生成 Markdown 报告
        self._generate_markdown_report(summary, results, output_dir)
        
        return summary
    
    def _generate_markdown_report(self, summary: Dict, results: List[Dict], output_dir: Path):
        """生成 Markdown 报告"""
        md_file = output_dir / "REPORT.md"
        
        with open(md_file, 'w', encoding='utf-8') as f:
            f.write(f"# BSC 合约批量扫描报告\n\n")
            f.write(f"**扫描时间**: {summary['timestamp']}\n\n")
            f.write(f"**耗时**: {summary['elapsed_time']:.1f} 秒\n\n")
            
            f.write(f"## 📊 扫描统计\n\n")
            f.write(f"- 总数: {summary['total']}\n")
            f.write(f"- 成功: {summary['successful']}\n")
            f.write(f"- 失败: {summary['failed']}\n")
            f.write(f"- 🔴 严重风险: {summary['critical_risk']}\n")
            f.write(f"- 🟡 高风险: {summary['high_risk']}\n\n")
            
            if summary['high_risk_addresses']:
                f.write(f"## 🚨 高危合约列表\n\n")
                f.write(f"| 地址 | 风险分 | 风险等级 | 漏洞数 |\n")
                f.write(f"|------|--------|---------|--------|\n")
                
                for addr_info in summary['high_risk_addresses'][:20]:
                    f.write(f"| `{addr_info['address']}` | {addr_info['risk_score']} | {addr_info['risk_level']} | {addr_info['total_findings']} |\n")
                
                f.write(f"\n")
            
            f.write(f"## 📁 输出文件\n\n")
            f.write(f"- `results.csv` - 所有结果汇总\n")
            f.write(f"- `summary.json` - 统计摘要\n")
            f.write(f"- `<address>.json` - 每个合约的详细报告\n")
        
        log.info(f"📄 Markdown 报告已生成: {md_file}")


def main():
    """命令行入口"""
    import argparse
    
    parser = argparse.ArgumentParser(description="BSC 合约批量扫描器")
    parser.add_argument("file", help="地址列表文件（txt/csv）")
    parser.add_argument("--workers", type=int, default=3, help="并发数（默认 3）")
    parser.add_argument("--no-ai", action="store_true", help="禁用 AI 审计")
    parser.add_argument("--no-resume", action="store_true", help="不使用断点续传")
    parser.add_argument("--output", help="输出目录")
    
    args = parser.parse_args()
    
    # 进度回调
    def print_progress(progress: ScanProgress):
        print(f"\r进度: {progress.completed}/{progress.total} ({progress.progress_percent:.1f}%) | "
              f"高危: {progress.critical_risk} | 失败: {progress.failed} | "
              f"ETA: {progress.eta_seconds:.0f}s", end="")
    
    scanner = BatchScanner(max_workers=args.workers)
    scanner.add_progress_callback(print_progress)
    
    summary = scanner.scan_from_file(
        args.file,
        use_ai=not args.no_ai,
        resume=not args.no_resume,
        output_dir=args.output
    )
    
    print(f"\n\n✅ 扫描完成！")
    if summary:
        print(f"📊 成功: {summary.get('successful', 0)}, 失败: {summary.get('failed', 0)}")
        print(f"🔴 严重风险: {summary.get('critical_risk', 0)}, 🟡 高风险: {summary.get('high_risk', 0)}")
        print(f"📁 结果保存至: {summary.get('output_dir', 'N/A')}")


if __name__ == "__main__":
    main()
