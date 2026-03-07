"""兼容入口：统一转发到增强版业务前端。
Schema convergence: today_scans, contract_name, capability_coverage 已在 dashboard_enhanced 中实现。
展示层约定：优先读取 observed_contracts.metadata.latest_scan；scans.report_json 仅作归档/兼容用途。
"""
from src.dashboard_enhanced import *  # noqa: F401,F403
