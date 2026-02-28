"""BSC 智能合约扫描仪表盘 - Streamlit UI"""
import streamlit as st
import plotly.express as px
import pandas as pd
import json
from datetime import datetime
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.db import Database
from src.scanner import Scanner
from src.report import ReportGenerator

st.set_page_config(
    page_title="BSC 合约扫描仪表盘",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded"
)

SEV_ICON = {"critical": "🔴", "high": "🟠", "medium": "🟡", "low": "🔵", "informational": "⚪"}


def get_db():
    if "db" not in st.session_state:
        st.session_state.db = Database()
    return st.session_state.db


def get_scanner(use_ai: bool):
    """复用 scanner 实例"""
    if "scanner" not in st.session_state:
        st.session_state.scanner = Scanner()
    return st.session_state.scanner


def render_sidebar():
    """侧边栏配置"""
    with st.sidebar:
        st.header("⚙️ 配置")
        use_ai = st.checkbox("AI 审计", value=True, help="启用本地 Qwen 深度分析（~30s）")
        st.divider()

        st.header("📋 快速扫描")
        quick = {
            "USDT": "0x55d398326f99059ff775485246999027b319efbf",
            "BUSD": "0xe9e7cea3dedca5984780bafc599bd69add087d56",
            "WBNB": "0xbb4cdb9cbd36b01bd1cbaebf2de08d9173bc095c",
            "PancakeRouter": "0x10ed43c718714eb63d5aa57b78b54704e256024e",
        }
        for name, addr in quick.items():
            if st.button(f"🔍 {name}", key=f"q_{addr}", use_container_width=True):
                st.session_state["scan_addr"] = addr
    return use_ai


def render_scan_result(report: dict):
    """渲染扫描结果"""
    risk = report["risk_score"]
    level = report["risk_level"]
    color = "#dc3545" if risk >= 75 else "#fd7e14" if risk >= 50 else "#ffc107" if risk >= 25 else "#28a745"

    st.markdown(f"### 扫描结果: <span style='color:{color}'>{risk}/100 ({level})</span>",
                unsafe_allow_html=True)

    c1, c2, c3, c4 = st.columns(4)
    s = report.get("summary", {})
    c1.metric("🔴 Critical", s.get("critical", 0))
    c2.metric("🟠 High", s.get("high", 0))
    c3.metric("🟡 Medium", s.get("medium", 0))
    c4.metric("🔵 Low", s.get("low", 0))

    # Findings
    if report.get("findings"):
        st.markdown("#### 发现详情")
        for i, f in enumerate(report["findings"], 1):
            icon = SEV_ICON.get(f.get("severity", ""), "⚪")
            with st.expander(f"{icon} [{f['severity'].upper()}] {f['rule_id']}"):
                st.write(f["description"])
                if f.get("code"):
                    st.code(f["code"], language="solidity")
                if f.get("recommendation"):
                    st.info(f["recommendation"])

    # 导出
    c1, c2 = st.columns(2)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    addr_short = report["address"][:10]
    c1.download_button("📥 JSON", ReportGenerator.to_json(report),
                       f"scan_{addr_short}_{ts}.json", "application/json")
    c2.download_button("📥 Markdown", ReportGenerator.to_markdown(report),
                       f"scan_{addr_short}_{ts}.md", "text/markdown")


def render_stats():
    """统计卡片 + 图表"""
    stats = get_db().get_stats()

    c1, c2, c3 = st.columns(3)
    c1.metric("总扫描数", stats["total"])
    c2.metric("高危合约", stats["high_risk"])
    c3.metric("平均风险分", stats["avg_risk"])

    if stats["total"] == 0:
        st.info("暂无数据，先扫描一些合约吧")
        return

    col1, col2 = st.columns(2)

    with col1:
        d = stats["risk_dist"]
        labels = ["Critical", "High", "Medium", "Low", "Safe"]
        values = [d["critical"], d["high"], d["medium"], d["low"], d["safe"]]
        colors = ["#dc3545", "#fd7e14", "#ffc107", "#28a745", "#6c757d"]
        fig = px.pie(values=values, names=labels, title="风险分布",
                     color_discrete_sequence=colors)
        fig.update_traces(textposition="inside", textinfo="percent+label")
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        if stats["trend"]:
            df = pd.DataFrame(stats["trend"])
            df["date"] = pd.to_datetime(df["date"])
            fig = px.line(df, x="date", y="count", title="最近 7 天扫描趋势", markers=True)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("暂无趋势数据")


def render_leaderboard():
    """风险排行榜"""
    data = get_db().get_leaderboard(20)
    if not data:
        st.info("暂无数据")
        return

    df = pd.DataFrame(data)
    # 简化地址显示
    df["地址"] = df["address"].apply(lambda x: x[:10] + "..." + x[-6:])
    df["合约"] = df["contract_name"].fillna("Unknown")
    df["风险"] = df["risk_score"]
    df["发现"] = df["total_findings"]
    df["🔴"] = df["critical_count"]
    df["🟠"] = df["high_count"]
    df["时间"] = df["scan_time"]

    st.dataframe(
        df[["地址", "合约", "风险", "发现", "🔴", "🟠", "时间"]],
        use_container_width=True,
        hide_index=True,
    )


def main():
    st.title("🔍 BSC 智能合约扫描仪表盘")

    use_ai = render_sidebar()

    # 扫描输入
    col1, col2 = st.columns([4, 1])
    with col1:
        address = st.text_input("合约地址", placeholder="0x...",
                                value=st.session_state.pop("scan_addr", ""))
    with col2:
        st.write("")  # 对齐
        scan_btn = st.button("🚀 扫描", type="primary", use_container_width=True)

    if scan_btn and address:
        with st.spinner("扫描中..."):
            try:
                scanner = get_scanner(use_ai)
                report = scanner.scan(address.strip(), use_ai=use_ai, save=True)
                render_scan_result(report)
            except Exception as e:
                st.error(f"扫描失败: {e}")

    st.divider()

    tab1, tab2 = st.tabs(["📊 统计概览", "🏆 风险排行榜"])
    with tab1:
        render_stats()
    with tab2:
        render_leaderboard()


if __name__ == "__main__":
    main()
