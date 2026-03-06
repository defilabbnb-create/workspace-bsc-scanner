"""兼容入口：统一转发到增强版业务前端。
Schema convergence: today_scans, contract_name, capability_coverage 已在 dashboard_enhanced 中实现。
"""
from src.dashboard_enhanced import *  # noqa: F401,F403
