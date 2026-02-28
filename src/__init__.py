# BSC Smart Contract Scanner
# 项目结构:
# src/
#   scanner.py      - 主扫描器入口
#   bscscan_api.py  - BscScan API 交互
#   static_analyzer.py - Slither 静态分析集成
#   ai_auditor.py   - LLM 智能审计
#   report.py       - 报告生成
#   db.py           - SQLite 存储
#   config.py       - 配置管理

from .config import Config
from .scanner import Scanner

__all__ = ["Config", "Scanner"]
