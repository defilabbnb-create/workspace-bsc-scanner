"""增强版仪表盘 - 业务控制台重构版"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.batch_scanner import BatchScanner, ScanProgress
from src.db import Database
from src.scanner import Scanner

APP_ROOT = "/Users/v188/workspace-bsc-scanner"

st.set_page_config(
    page_title="BSC Scanner Console",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_resource
def init_components():
    return Scanner(), Database(), BatchScanner(max_workers=3)


scanner, db, batch_scanner = init_components()


def inject_styles() -> None:
    st.markdown(
        """
        <style>
        :root {
            --bg-0: #0b1020;
            --bg-1: #0f172a;
            --bg-2: #111827;
            --panel: rgba(15, 23, 42, 0.78);
            --panel-strong: rgba(15, 23, 42, 0.9);
            --border: rgba(148, 163, 184, 0.14);
            --border-strong: rgba(96, 165, 250, 0.28);
            --text-1: #f8fafc;
            --text-2: #cbd5e1;
            --text-3: #94a3b8;
            --accent: #60a5fa;
            --accent-soft: rgba(96, 165, 250, 0.12);
            --danger: #f87171;
            --success: #34d399;
            --warning: #fbbf24;
            --radius-lg: 18px;
            --radius-md: 16px;
        }
        .stApp {
            background: linear-gradient(180deg, var(--bg-0) 0%, var(--bg-2) 40%, var(--bg-1) 100%);
            color: #e5e7eb;
        }
        [data-testid="stSidebar"] {
            background: #0b1220;
            border-right: 1px solid rgba(148, 163, 184, 0.18);
        }
        .block-container {
            padding-top: 1rem;
            padding-bottom: 2rem;
            max-width: 1440px;
        }
        .hero-card {
            background: linear-gradient(135deg, rgba(30,41,59,.88), rgba(15,23,42,.96));
            border: 1px solid var(--border-strong);
            border-radius: var(--radius-lg);
            padding: 1.15rem 1.25rem;
            margin-bottom: 1rem;
            box-shadow: 0 18px 48px rgba(0,0,0,.24);
            backdrop-filter: blur(12px);
        }
        .section-card {
            background: var(--panel);
            border: 1px solid var(--border);
            border-radius: var(--radius-md);
            padding: 1rem 1.05rem;
            margin-bottom: 1rem;
            backdrop-filter: blur(10px);
            transition: transform .18s ease, border-color .18s ease, box-shadow .18s ease;
        }
        .section-card:hover {
            transform: translateY(-1px);
            border-color: rgba(96, 165, 250, 0.22);
            box-shadow: 0 16px 30px rgba(2, 6, 23, 0.24);
        }
        .section-title {
            font-size: 1.02rem;
            font-weight: 700;
            color: var(--text-1);
            margin-bottom: .25rem;
            letter-spacing: .01em;
        }
        .section-desc {
            color: var(--text-3);
            font-size: .92rem;
            margin-bottom: .8rem;
        }
        .small-muted {
            color: var(--text-3);
            font-size: .88rem;
        }
        div[data-testid="stMetric"] {
            background: linear-gradient(180deg, rgba(15, 23, 42, 0.92), rgba(15, 23, 42, 0.78));
            border: 1px solid var(--border);
            border-radius: var(--radius-md);
            padding: .85rem 1rem;
            box-shadow: inset 0 1px 0 rgba(255,255,255,.02);
        }
        div[data-testid="stMetric"] label,
        div[data-testid="stMetric"] [data-testid="stMetricLabel"] {
            color: var(--text-3);
        }
        div[data-testid="stMetricValue"] {
            color: var(--text-1);
        }
        .status-pill {
            display: inline-block;
            padding: .22rem .55rem;
            border-radius: 999px;
            font-size: .78rem;
            margin-right: .35rem;
            margin-bottom: .35rem;
            border: 1px solid rgba(148,163,184,.18);
            background: rgba(30,41,59,.8);
            color: var(--text-2);
        }
        div[data-baseweb="select"] > div,
        div[data-testid="stTextInputRootElement"] > div,
        div[data-testid="stNumberInput"] input {
            background: rgba(15, 23, 42, 0.9);
        }
        .stButton > button {
            border-radius: 12px;
            border: 1px solid rgba(96, 165, 250, .24);
            transition: transform .16s ease, box-shadow .16s ease, border-color .16s ease;
        }
        .stButton > button:hover {
            transform: translateY(-1px);
            border-color: rgba(96, 165, 250, .42);
            box-shadow: 0 10px 24px rgba(30, 64, 175, .18);
        }
        div[data-testid="stAlert"] {
            border-radius: 14px;
            border: 1px solid rgba(148, 163, 184, 0.12);
        }
        @media (max-width: 768px) {
            .block-container {
                padding-top: .8rem;
                padding-left: .8rem;
                padding-right: .8rem;
            }
            .hero-card,
            .section-card {
                padding: .95rem;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


inject_styles()


PAGE_OPTIONS = [
    "🏠 仪表盘",
    "📡 实时采集",
    "⏱️ 批次分析",
    "🔍 单个扫描",
    "🗃️ 历史采集",
    "📋 批量扫描",
    "📊 扫描历史",
    "📦 合约分类",
]


with st.sidebar:
    st.title("⚡ BSC Scanner")
    st.caption("多阶段合约采集 / 分析 / 风险控制台")
    page = st.radio("导航", PAGE_OPTIONS, label_visibility="collapsed")
    st.markdown("---")
    st.caption(f"🕐 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")


def section(title: str, desc: str = "") -> None:
    desc_block = f'<div class="section-desc">{desc}</div>' if desc else ""
    st.markdown(
        f'<div class="section-card"><div class="section-title">{title}</div>{desc_block}</div>',
        unsafe_allow_html=True,
    )


def short_address(address: str | None, head: int = 10, tail: int = 6) -> str:
    value = (address or "").strip()
    if len(value) <= head + tail + 3:
        return value or "-"
    return f"{value[:head]}...{value[-tail:]}"


def severity_icon(level: str | None) -> str:
    mapping = {
        "CRITICAL": "🔴",
        "HIGH": "🟠",
        "MEDIUM": "🟡",
        "LOW": "🟢",
        "SAFE": "🔵",
    }
    return mapping.get((level or "").upper(), "⚪")


def hero(title: str, desc: str) -> None:
    st.markdown(
        f'<div class="hero-card"><div class="section-title">{title}</div>'
        f'<div class="section-desc">{desc}</div></div>',
        unsafe_allow_html=True,
    )


def safe_float_bnb(balance_wei: str | int | None) -> float:
    try:
        return int(balance_wei or 0) / 10**18
    except Exception:
        return 0.0


def status_badge(text: str) -> str:
    return f'<span class="status-pill">{text}</span>'


def render_contract_meta(item: dict) -> None:
    meta = item.get("metadata", {}) or {}
    latest_scan = meta.get("latest_scan") or {}
    badges = [
        status_badge(meta.get("broad_category", "unknown")),
        status_badge(meta.get("subtype", "-")),
        status_badge(item.get("scan_status", "unknown")),
        status_badge("开源" if item.get("is_opensource") else "未开源"),
    ]
    st.markdown("".join(badges), unsafe_allow_html=True)

    top_left, top_right = st.columns(2)
    with top_left:
        st.caption(f"地址: {short_address(item.get('address'), 12, 8)}")
        st.caption(f"区块: {item.get('first_seen_block', '-')}")
        st.caption(f"余额: {safe_float_bnb(item.get('balance_wei')):.6f} BNB")
    with top_right:
        st.caption(f"发现时间: {item.get('observed_at', '-')}")
        st.caption(f"优先级: {meta.get('priority', 'NORMAL')}")
        st.caption(f"生命周期: {meta.get('lifecycle_state', '-')}")

    recheck_next = meta.get("source_recheck_next_due_at")
    recheck_last = meta.get("source_recheck_last_checked_at")
    recheck_attempts = meta.get("source_recheck_attempts")
    if recheck_next or recheck_last or recheck_attempts is not None:
        r1, r2, r3 = st.columns(3)
        r1.caption(f"下次回查: {recheck_next or '-'}")
        r2.caption(f"上次回查: {recheck_last or '-'}")
        r3.caption(f"回查次数: {recheck_attempts if recheck_attempts is not None else 0}")

    if latest_scan:
        c1, c2, c3 = st.columns(3)
        c1.metric("最新风险分", latest_scan.get("risk_score", 0))
        c2.metric("最新等级", latest_scan.get("risk_level", "UNKNOWN"))
        c3.metric("漏洞数", latest_scan.get("total_findings", 0))
        st.caption(
            f"{severity_icon(latest_scan.get('risk_level'))} priority={latest_scan.get('priority_level', meta.get('priority', 'NORMAL'))} | "
            f"scan_time={latest_scan.get('scan_time', latest_scan.get('timestamp', '-'))}"
        )
        if latest_scan.get("contract_name") or meta.get("contract_name"):
            st.caption(f"合约名: {latest_scan.get('contract_name') or meta.get('contract_name')}")
        capability_coverage = latest_scan.get("capability_coverage") or {}
        if capability_coverage:
            st.caption(f"能力覆盖: {', '.join(capability_coverage.keys())}")
        degraded_flags = latest_scan.get("degraded_flags") or []
        if degraded_flags:
            st.caption(f"降级标记: {', '.join(map(str, degraded_flags))}")
        summary = latest_scan.get("summary") or {}
        if summary:
            st.caption(
                "漏洞摘要: "
                f"C={summary.get('critical', 0)} | "
                f"H={summary.get('high', 0)} | "
                f"M={summary.get('medium', 0)} | "
                f"L={summary.get('low', 0)}"
            )
        if latest_scan.get("priority_reason"):
            st.caption(f"优先原因: {latest_scan.get('priority_reason')}")



def render_pipeline_diagram() -> None:
    # Get real counts from database
    obs_stats = db.get_observed_contracts_stats() or {}
    lifecycle = db.get_lifecycle_stats() or {}
    scan_stats = db.get_stats() or {}

    total_observed = obs_stats.get("total", 0)
    pending_source = lifecycle.get("pending_source", 0)
    source_ready = lifecycle.get("source_ready", 0)
    scanned = obs_stats.get("scanned", 0)
    high_risk = scan_stats.get("high_risk", 0)

    # Calculate flow values (use max(1, ...) to avoid zero-width links)
    flow_discovered = max(1, total_observed)
    flow_to_pending = max(1, pending_source)
    flow_to_ready = max(1, source_ready)
    flow_analyzed = max(1, scanned)
    flow_high_risk = max(1, high_risk)

    labels = [
        "新合约发现",
        "全量入库",
        "pending-source",
        "source-ready",
        "小时批次分析",
        "深度扫描",
        "报告/告警",
    ]
    fig = go.Figure(
        go.Sankey(
            arrangement="snap",
            node=dict(
                pad=18,
                thickness=20,
                line=dict(color="rgba(255,255,255,0.08)", width=1),
                label=labels,
                color=[
                    "#2563eb",
                    "#0ea5e9",
                    "#f59e0b",
                    "#10b981",
                    "#8b5cf6",
                    "#ef4444",
                    "#22c55e",
                ],
            ),
            link=dict(
                source=[0, 1, 1, 2, 3, 4, 5],
                target=[1, 2, 3, 4, 4, 5, 6],
                value=[
                    flow_discovered,
                    flow_to_pending,
                    flow_to_ready,
                    flow_to_pending,
                    flow_to_ready,
                    flow_analyzed,
                    flow_high_risk,
                ],
                color=[
                    "rgba(37,99,235,.35)",
                    "rgba(245,158,11,.35)",
                    "rgba(16,185,129,.35)",
                    "rgba(139,92,246,.35)",
                    "rgba(139,92,246,.35)",
                    "rgba(239,68,68,.35)",
                    "rgba(34,197,94,.35)",
                ],
            ),
        )
    )
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=10, r=10, t=10, b=10),
        height=300,
    )
    st.plotly_chart(fig, width="stretch")



def run_command(args: list[str], timeout: int = 300) -> tuple[bool, str]:
    try:
        result = subprocess.run(
            args,
            cwd=APP_ROOT,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        output = (result.stdout or "") + ("\n" + result.stderr if result.stderr else "")
        return result.returncode == 0, output.strip()
    except Exception as e:
        return False, str(e)


if page == "🏠 仪表盘":
    hero("BSC 安全控制台", "统一查看采集、分析、风险与生命周期进度；减少碎片页面和视觉噪音。")

    stats = db.get_stats() or {}
    lifecycle = db.get_lifecycle_stats() or {}
    risk_distribution = stats.get("risk_distribution") or {"critical": 0, "high": 0, "medium": 0, "low": 0, "safe": 0}

    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("总扫描数", stats.get("total", 0))
    m2.metric("高危合约", stats.get("high_risk", 0))
    m3.metric("平均风险分", f"{float(stats.get('avg_risk', 0) or 0):.1f}")
    m4.metric("今日扫描", stats.get("today_scans", 0))
    m5.metric("Pending-Source", lifecycle.get("pending_source", 0))

    col1, col2 = st.columns([1.2, 1])
    with col1:
        section("分析流程图", "显示新合约从发现到报告输出的当前业务路径。")
        render_pipeline_diagram()
    with col2:
        section("风险分布", "近期开启扫描后的风险等级分布。")
        fig = go.Figure(
            data=[go.Pie(
                labels=["严重", "高", "中", "低", "安全"],
                values=[
                    risk_distribution["critical"],
                    risk_distribution["high"],
                    risk_distribution["medium"],
                    risk_distribution["low"],
                    risk_distribution["safe"],
                ],
                hole=0.56,
                marker=dict(colors=["#ef4444", "#f97316", "#eab308", "#22c55e", "#38bdf8"]),
            )]
        )
        fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", height=300, margin=dict(l=0, r=0, t=10, b=0))
        st.plotly_chart(fig, width="stretch")

    section("高危合约排行榜", "优先关注已经输出高风险结果的地址。")
    leaderboard = db.get_leaderboard(limit=10)
    if leaderboard:
        df = pd.DataFrame(leaderboard)
        df["地址"] = df["address"].fillna("").apply(lambda x: short_address(x, 8, 6))
        df["合约名"] = df["contract_name"] if "contract_name" in df.columns else pd.Series([""] * len(df), index=df.index)
        df["风险"] = df.apply(lambda row: f"{severity_icon(row.get('risk_level'))} {row.get('risk_level', 'UNKNOWN')}", axis=1)
        st.dataframe(df[["地址", "合约名", "risk_score", "风险", "total_findings", "scan_time"]], width="stretch", hide_index=True)
    else:
        st.info("📊 暂无扫描数据，开始第一次扫描吧")

    section("最近扫描", "最新结果与回写状态。")
    recent_scans = db.get_recent_scans(limit=5)
    if recent_scans:
        for scan in recent_scans:
            address_value = (scan or {}).get("address", "")
            if not address_value:
                continue
            observed_item = db.get_observed_contract(address_value)
            observed_meta = (observed_item or {}).get("metadata", {}) or {}
            latest_scan = observed_meta.get("latest_scan") or {}
            contract_name = latest_scan.get("contract_name") or observed_meta.get("contract_name") or scan.get("name", "Unknown")
            risk_level = scan.get("risk_level", latest_scan.get("risk_level", "UNKNOWN"))
            addr_short = short_address(address_value)
            sync_text = "未同步"
            if observed_item:
                sync_text = (
                    f"{observed_item.get('scan_status', '-')} · "
                    f"{observed_meta.get('lifecycle_state', '-')} · "
                    f"{latest_scan.get('priority_level', observed_meta.get('priority', 'NORMAL'))}"
                )
            summary = latest_scan.get("summary") or {}
            summary_text = (
                f"C={summary.get('critical', 0)} / H={summary.get('high', 0)} / "
                f"M={summary.get('medium', 0)} / L={summary.get('low', 0)}"
            ) if summary else "无漏洞摘要"
            with st.expander(f"{severity_icon(risk_level)} {addr_short} · {contract_name} · {scan.get('risk_score', 0)}分"):
                top1, top2 = st.columns(2)
                top1.metric("扫描时间", scan.get("scanned_at", "N/A"))
                top2.metric("同步状态", "已同步" if observed_item else "未同步")
                st.caption(f"状态: {sync_text}")
                st.caption(f"摘要: {summary_text}")
                detail_parts = []
                capability_coverage = latest_scan.get("capability_coverage") or {}
                if capability_coverage:
                    detail_parts.append(f"能力覆盖: {', '.join(capability_coverage.keys())}")
                degraded_flags = latest_scan.get("degraded_flags") or []
                if degraded_flags:
                    detail_parts.append(f"降级标记: {', '.join(map(str, degraded_flags))}")
                if latest_scan.get("priority_reason"):
                    detail_parts.append(f"优先原因: {latest_scan.get('priority_reason')}")
                if latest_scan.get("scan_time") or latest_scan.get("timestamp"):
                    detail_parts.append(f"latest_scan_time: {latest_scan.get('scan_time', latest_scan.get('timestamp', '-'))}")
                if detail_parts:
                    with st.expander("查看扩展字段"):
                        for part in detail_parts:
                            st.caption(part)
    else:
        st.info("🔍 暂无扫描记录，尝试扫描新合约")

elif page == "📡 实时采集":
    hero("实时采集", "聚焦新合约进入系统后的状态、优先级、源码生命周期与当前排队情况。")
    obs_stats = db.get_observed_contracts_stats() or {}
    lifecycle_stats = db.get_lifecycle_stats() or {}
    pending_source_contracts = db.get_pending_source_contracts(limit=10)
    top_priority_contracts = db.get_top_priority_contracts(limit=10)
    recent = db.get_recent_observed_contracts(limit=12)

    row1 = st.columns(3)
    row1[0].metric("总发现", obs_stats.get("total", 0))
    row1[1].metric("待分析", obs_stats.get("pending", 0))
    row1[2].metric("已扫描", obs_stats.get("scanned", 0))
    row2 = st.columns(3)
    opensource_total = obs_stats.get("opensource", 0)
    total_observed = obs_stats.get("total", 0)
    row2[0].metric("开源率", f"{opensource_total / max(1, total_observed) * 100:.1f}%")
    row2[1].metric("Pending-Source", lifecycle_stats.get("pending_source", 0))
    row2[2].metric("TOP_PRIORITY", lifecycle_stats.get("top_priority", 0))

    ready_count = lifecycle_stats.get("source_ready_unscanned", 0)
    scanned_count = lifecycle_stats.get("source_ready_scanned", 0)
    conversion_rate = (scanned_count / max(1, lifecycle_stats.get("source_ready", 0)) * 100) if lifecycle_stats.get("source_ready", 0) else 0.0
    st.caption(f"Source-Ready {lifecycle_stats.get('source_ready', 0)} · 待深扫 {ready_count} · 已完成 {scanned_count} · 转化 {conversion_rate:.1f}%")

    col1, col2 = st.columns(2)
    with col1:
        section("回查队列", "待源码回查。")
        if pending_source_contracts:
            for item in pending_source_contracts:
                with st.expander(f"{short_address(item.get('address'))} · pending-source"):
                    render_contract_meta(item)
                    meta = item.get("metadata", {}) or {}
                    schedule = meta.get("source_recheck_schedule", [])
                    extra = [
                        f"计划 {', '.join(schedule)}" if schedule else "计划 none",
                        f"下次 {meta.get('source_recheck_next_due_at', '-')}",
                        f"上次 {meta.get('source_recheck_last_checked_at', '-')}",
                    ]
                    st.caption(" · ".join(extra))
        else:
            st.info("暂无 pending-source 合约")
    with col2:
        section("高优先级合约", "优先深扫。")
        if top_priority_contracts:
            for item in top_priority_contracts:
                with st.expander(f"⭐ {short_address(item.get('address'))} · TOP_PRIORITY"):
                    render_contract_meta(item)
                    st.caption(f"原因: {(item.get('metadata', {}) or {}).get('priority_reason', '-')}")
        else:
            st.info("暂无 TOP_PRIORITY 合约")

    section("最近发现", "最新入库合约。")
    if recent:
        for item in recent:
            category = (item.get('metadata', {}) or {}).get('broad_category', 'unknown')
            with st.expander(f"{short_address(item.get('address'))} · {category} · {item.get('scan_status', '-')}"):
                render_contract_meta(item)
    else:
        st.info("暂无新合约")

    source_ready_items = [
        item for item in recent
        if ((item.get("metadata", {}) or {}).get("lifecycle_state") == "source-ready")
    ]
    section("Source-Ready 转化", "观察是否及时深扫。")
    if source_ready_items:
        for item in source_ready_items[:8]:
            meta = item.get("metadata", {}) or {}
            latest_scan = meta.get("latest_scan") or {}
            state = "已扫描" if item.get("scan_status") == "scanned" else "待深扫"
            summary = latest_scan.get("summary") or {}
            summary_text = (
                f"C={summary.get('critical', 0)} / H={summary.get('high', 0)} / "
                f"M={summary.get('medium', 0)} / L={summary.get('low', 0)}"
            ) if summary else "无漏洞摘要"
            title = (
                f"{short_address(item.get('address'))} · {meta.get('broad_category', 'unknown')} · "
                f"{state} · {latest_scan.get('risk_score', '-') if latest_scan else '-'}分"
            )
            with st.expander(title):
                st.caption(
                    f"优先级 {meta.get('priority', 'NORMAL')} · "
                    f"scan_time {latest_scan.get('scan_time', latest_scan.get('timestamp', '-')) if latest_scan else '-'}"
                )
                st.caption(f"摘要: {summary_text}")
                detail_parts = []
                if latest_scan.get("contract_name") or meta.get("contract_name"):
                    detail_parts.append(f"合约名 {latest_scan.get('contract_name') or meta.get('contract_name')}")
                capability_coverage = latest_scan.get("capability_coverage") or {}
                if capability_coverage:
                    detail_parts.append(f"能力覆盖 {', '.join(capability_coverage.keys())}")
                degraded_flags = latest_scan.get("degraded_flags") or []
                if degraded_flags:
                    detail_parts.append(f"降级 {', '.join(map(str, degraded_flags))}")
                if latest_scan.get("priority_reason"):
                    detail_parts.append(f"原因 {latest_scan.get('priority_reason')}")
                if detail_parts:
                    with st.expander("查看扩展字段"):
                        for part in detail_parts:
                            st.caption(part)
    else:
        st.caption("最近记录中暂无 source-ready 项")

elif page == "⏱️ 批次分析":
    hero("小时批次分析", "分类队列 + 一键触发批次分析；减少日志噪音，突出可执行操作。")
    obs_stats = db.get_observed_contracts_stats() or {}
    pending_source_contracts = db.get_pending_source_contracts(limit=8)

    a1, a2, a3, a4 = st.columns(4)
    a1.metric("待分析总数", obs_stats.get("pending", 0))
    a2.metric("Token", obs_stats.get("by_category", {}).get("token", 0))
    a3.metric("DApp", obs_stats.get("by_category", {}).get("dapp", 0))
    a4.metric("Other", obs_stats.get("by_category", {}).get("other", 0))

    col1, col2 = st.columns([1.2, 1])
    with col1:
        section("执行控制", "运行每小时批次分析脚本，并直接查看日志。")
        if st.button("🚀 立即触发批次分析", type="primary", width="stretch"):
            ok, output = run_command(["./venv/bin/python", "scripts/hourly_contract_analyzer.py"], timeout=600)
            if ok:
                st.success("批次分析完成")
            else:
                st.error("批次分析失败")
            st.text_area("执行日志", output, height=320)
    with col2:
        section("源码回查关注", "辅助判断当前深扫瓶颈是否来自未开源合约。")
        if pending_source_contracts:
            for item in pending_source_contracts:
                meta = item.get("metadata", {}) or {}
                st.caption(
                    f"• {item['address'][:10]}... | {meta.get('priority', 'NORMAL')} | "
                    f"next={meta.get('source_recheck_next_due_at', '-')} | attempts={meta.get('source_recheck_attempts', 0)}"
                )
        else:
            st.caption("暂无 pending-source")

elif page == "🔍 单个扫描":
    hero("单地址扫描", "输入目标地址后直接触发扫描，并把结果同步回 observed_contracts。")
    col1, col2, col3 = st.columns([3, 1, 1])
    with col1:
        address = st.text_input("合约地址", placeholder="0x...")
    with col2:
        use_ai = st.checkbox("启用 AI", value=True)
    with col3:
        network = st.selectbox("网络", ["bsc_mainnet", "bsc_testnet"])

    if st.button("开始扫描", type="primary", width="stretch"):
        if not address or len(address) != 42 or not address.startswith("0x"):
            st.error("请输入有效合约地址")
        else:
            with st.spinner("扫描中..."):
                try:
                    result = scanner.scan(address, use_ai=use_ai, save=True, network=network)
                    if not result:
                        st.error("扫描未返回结果，请检查日志后重试")
                    else:
                        s1, s2, s3 = st.columns(3)
                        s1.metric("风险分", result.get("risk_score", 0))
                        s2.metric("风险等级", result.get("risk_level", "UNKNOWN"))
                        s3.metric("漏洞数", result.get("total_findings", 0))
                        st.caption(f"priority={result.get('priority_level', 'NORMAL')} | degraded={result.get('degraded_flags', [])}")
                        if result.get("contract_name"):
                            st.caption(f"contract_name={result.get('contract_name')}")
                        capability_coverage = result.get("capability_coverage") or {}
                        if capability_coverage:
                            st.caption(f"能力覆盖: {', '.join(capability_coverage.keys())}")
                        if result.get("priority_reason"):
                            st.caption(f"priority_reason={result.get('priority_reason')}")
                        findings = result.get("findings", [])
                        if findings:
                            section("漏洞详情")
                            for idx, finding in enumerate(findings, 1):
                                with st.expander(f"{idx}. {finding.get('rule_id', 'unknown')} | {finding.get('severity', 'unknown')}"):
                                    st.write(finding.get("description", ""))
                                    if finding.get("recommendation"):
                                        st.info(finding["recommendation"])
                                    if finding.get("code"):
                                        st.code(finding["code"], language="solidity")
                        st.download_button(
                            "下载 JSON 报告",
                            data=json.dumps(result, ensure_ascii=False, indent=2),
                            file_name=f"{address.lower()}_report.json",
                            mime="application/json",
                            width="stretch",
                        )
                except Exception as e:
                    st.error(f"扫描失败: {e}")

elif page == "🗃️ 历史采集":
    hero("历史采集控制台", "把历史回填从脚本操作转成可视化控制，减少误操作。")
    c1, c2, c3 = st.columns(3)
    with c1:
        start_date = st.date_input("开始日期", value=datetime.now().date() - timedelta(days=7))
    with c2:
        end_date = st.date_input("结束日期", value=datetime.now().date())
    with c3:
        min_value = st.number_input("最小价值(BNB)", min_value=0.0, value=0.0, step=0.1)

    st.caption("点击按钮后将显示执行日志；失败时可展开查看错误详情。")
    left, right = st.columns(2)
    with left:
        if st.button("启动历史索引", type="primary", width="stretch"):
            ok, output = run_command([
                "./venv/bin/python", "src/historical_scanner.py",
                "--index",
                "--start-date", start_date.strftime("%Y-%m-%d"),
                "--end-date", end_date.strftime("%Y-%m-%d"),
                "--min-value", str(min_value),
            ], timeout=1800)
            lines = output.splitlines() if output else []
            if ok:
                st.success("历史索引完成")
            else:
                st.error("历史索引失败")
                if lines:
                    with st.expander("查看错误详情"):
                        st.code("\n".join(lines[-3:]) if len(lines) > 3 else output)
            st.caption(f"输出行数: {len(lines)}")
            st.text_area("索引输出", output, height=400)
    with right:
        scan_limit = st.number_input("历史扫描数量", min_value=1, value=100, step=50)
        if st.button("启动历史扫描", width="stretch"):
            ok, output = run_command([
                "./venv/bin/python", "src/historical_scanner.py",
                "--scan",
                "--limit", str(scan_limit),
                "--min-value", str(min_value),
            ], timeout=1800)
            lines = output.splitlines() if output else []
            if ok:
                st.success("历史扫描完成")
            else:
                st.error("历史扫描失败")
                if lines:
                    with st.expander("查看错误详情"):
                        st.code("\n".join(lines[-3:]) if len(lines) > 3 else output)
            st.caption(f"输出行数: {len(lines)}")
            st.text_area("扫描输出", output, height=400)

elif page == "📋 批量扫描":
    hero("批量扫描", "保持批处理能力，但收敛信息密度，突出进度与结果。")
    uploaded_file = st.file_uploader("上传地址列表", type=["txt", "csv"])
    col1, col2, col3 = st.columns(3)
    use_ai = col1.checkbox("启用 AI 审计", value=True, key="batch_ai")
    resume = col2.checkbox("断点续传", value=True)
    max_workers = col3.slider("并发数", 1, 5, 3)

    if uploaded_file:
        temp_file = Path("temp") / uploaded_file.name
        temp_file.parent.mkdir(exist_ok=True)
        temp_file.write_bytes(uploaded_file.getbuffer())
        preview_lines = temp_file.read_text(errors="ignore").splitlines()
        preview = preview_lines[:10]
        st.caption(f"共 {len(preview_lines)} 行，预览前 {len(preview)} 行")
        st.text_area("文件预览", "\n".join(preview), height=200)

        if st.button("开始批量扫描", type="primary", width="stretch"):
            progress_bar = st.progress(0)
            status_text = st.empty()
            metric_row_1 = st.columns(2)
            metric_row_2 = st.columns(2)

            def update_progress(progress: ScanProgress):
                progress_bar.progress(progress.progress_percent / 100)
                status_text.markdown(
                    f"进度 {progress.completed}/{progress.total}  \\n"
                    f"ETA {progress.eta_seconds:.0f}s · 高危 {progress.critical_risk} · 失败 {progress.failed}"
                )
                metric_row_1[0].metric("已完成", progress.completed)
                metric_row_1[1].metric("高危", progress.critical_risk)
                metric_row_2[0].metric("中危", progress.high_risk)
                metric_row_2[1].metric("失败", progress.failed)

            batch_scanner.max_workers = max_workers
            batch_scanner.add_progress_callback(update_progress)
            try:
                summary = batch_scanner.scan_from_file(str(temp_file), use_ai=use_ai, resume=resume)
                st.success("批量扫描完成")
                s1, s2 = st.columns(2)
                s3, s4 = st.columns(2)
                s1.metric("总数", summary["total"])
                s2.metric("成功", summary["successful"])
                s3.metric("严重风险", summary["critical_risk"])
                s4.metric("高风险", summary["high_risk"])
            except Exception as e:
                st.error(f"批量扫描失败: {e}")

elif page == "📊 扫描历史":
    hero("扫描历史", "查看地址历史扫描结果，并联动 observed_contracts 生命周期。")
    search_address = st.text_input("搜索地址", placeholder="0x...")
    if search_address:
        history = db.get_scan_history(search_address.lower())
        observed_item = db.get_observed_contract(search_address.lower())
        observed_meta = (observed_item or {}).get("metadata", {}) or {}
        latest_scan = observed_meta.get("latest_scan") or {}
        if history:
            for record in history[:5]:
                risk_score = record.get("risk_score", 0)
                risk_level = record.get("risk_level", "UNKNOWN")
                total_findings = record.get("total_findings", 0)
                current_summary = latest_scan.get("summary") or record.get("summary") or {}
                summary_text = (
                    f"C={current_summary.get('critical', 0)} / "
                    f"H={current_summary.get('high', 0)} / "
                    f"M={current_summary.get('medium', 0)} / "
                    f"L={current_summary.get('low', 0)}"
                ) if current_summary else "无漏洞摘要"
                sync_text = "未同步 observed_contracts"
                if observed_item:
                    sync_text = (
                        f"状态 {observed_item.get('scan_status', '-')} · "
                        f"生命周期 {observed_meta.get('lifecycle_state', '-')} · "
                        f"优先级 {latest_scan.get('priority_level', observed_meta.get('priority', 'NORMAL'))}"
                    )
                with st.expander(
                    f"{severity_icon(risk_level)} #{record.get('id', '-')} · {record.get('scan_time', '-')} · {risk_score}分"
                ):
                    h1, h2 = st.columns(2)
                    h3, h4 = st.columns(2)
                    h1.metric("风险分", risk_score)
                    h2.metric("风险等级", risk_level)
                    h3.metric("漏洞数", total_findings)
                    h4.metric("同步状态", "已同步" if observed_item else "未同步")
                    st.caption(f"摘要: {summary_text}")
                    st.caption(sync_text)
                    detail_parts = []
                    if latest_scan.get("contract_name") or observed_meta.get("contract_name"):
                        detail_parts.append(f"合约名 {latest_scan.get('contract_name') or observed_meta.get('contract_name')}")
                    capability_coverage = latest_scan.get("capability_coverage") or {}
                    if capability_coverage:
                        detail_parts.append(f"能力 {', '.join(capability_coverage.keys())}")
                    degraded_flags = latest_scan.get("degraded_flags") or []
                    if degraded_flags:
                        detail_parts.append(f"降级 {', '.join(map(str, degraded_flags))}")
                    if latest_scan.get("priority_reason"):
                        detail_parts.append(f"原因 {latest_scan.get('priority_reason')}")
                    if detail_parts:
                        with st.expander("查看扩展字段"):
                            for part in detail_parts:
                                st.caption(part)
            if len(history) > 5:
                st.caption(f"仅展示最近 5 条记录，剩余 {len(history) - 5} 条可后续继续收敛展示。")
        else:
            st.info("📭 未找到该地址的扫描记录，可前往「🔍 单个扫描」页面扫描")
    else:
        leaderboard = db.get_leaderboard(limit=20)
        if leaderboard:
            st.dataframe(pd.DataFrame(leaderboard), width="stretch", hide_index=True)
        else:
            st.info("暂无扫描历史")

elif page == "📦 合约分类":
    hero("合约分类", "按类别、开源状态、扫描状态浏览合约，并直接触发扫描。")
    obs_stats = db.get_observed_contracts_stats() or {}
    f1, f2, f3 = st.columns(3)
    category_filter = f1.selectbox("类别", ["全部", "token", "dapp", "other"])
    opensource_filter = f2.selectbox("开源状态", ["全部", "开源", "未开源"])
    status_filter = f3.selectbox("扫描状态", ["全部", "collected", "scanned"])

    m1, m2, m3 = st.columns(3)
    m1.metric("Token", obs_stats.get("by_category", {}).get("token", 0))
    m2.metric("DApp", obs_stats.get("by_category", {}).get("dapp", 0))
    m3.metric("Other", obs_stats.get("by_category", {}).get("other", 0))

    contracts = db.get_contracts_by_category(category_filter, 100) if category_filter != "全部" else db.get_recent_observed_contracts(100)
    contracts = contracts or []
    if opensource_filter != "全部":
        want_open = opensource_filter == "开源"
        contracts = [c for c in contracts if bool(c.get("is_opensource", 0)) is want_open]
    if status_filter != "全部":
        contracts = [c for c in contracts if c.get("scan_status") == status_filter]

    st.caption(f"当前筛选结果: {len(contracts)} 个")
    if contracts:
        for contract in contracts[:50]:
            contract_address = (contract or {}).get("address", "")
            if not contract_address:
                continue
            contract_meta = (contract.get("metadata", {}) or {})
            contract_status = contract.get("scan_status", "-")
            with st.expander(f"{short_address(contract_address)} · {contract_meta.get('broad_category', 'unknown')} · {contract_status}"):
                render_contract_meta(contract)
                if contract_status == "collected":
                    if st.button("立即扫描", key=f"scan_{contract_address}", width="stretch"):
                        try:
                            result = scanner.scan(contract_address, use_ai=(contract_meta.get("broad_category") == "dapp"), save=True)
                            st.success(f"扫描完成，风险分 {result.get('risk_score', 0)}")
                        except Exception as e:
                            st.error(f"扫描失败: {e}")
    else:
        st.info("暂无符合条件的合约")
