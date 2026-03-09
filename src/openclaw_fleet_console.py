"""纯 OpenClaw Fleet Console 第五阶段页面。

运行方式：
    streamlit run src/openclaw_fleet_console.py --server.port 8510
"""
from __future__ import annotations

import os
import time
from datetime import datetime, timezone

import pandas as pd
import requests
import streamlit as st

API_BASE = os.getenv("OPENCLAW_FLEET_API", "http://127.0.0.1:8765")
AUTO_REFRESH_SECONDS = int(os.getenv("OPENCLAW_FLEET_REFRESH", "45"))
HTTP = requests.Session()
HTTP.trust_env = False

st.set_page_config(
    page_title="OpenClaw 多机控制台",
    page_icon="🛰️",
    layout="wide",
    initial_sidebar_state="expanded",
)


PAGE_STATUS = "状态总览"
PAGE_CHAT = "聊天面板"
PAGE_MACHINES = "机器资产"
PAGE_INFRA = "基础设施"
PAGE_OPTIONS = [PAGE_STATUS, PAGE_CHAT, PAGE_MACHINES, PAGE_INFRA]
STATUS_LABELS = {
    "online": "在线",
    "offline": "离线",
    "degraded": "降级",
    "running": "运行中",
    "stopped": "已停止",
    "ok": "正常",
    "error": "异常",
    "unknown": "未知",
    "active": "活跃",
    "idle": "空闲",
    "host": "主机",
    "test": "测试机",
    "local": "本机",
    "simulated": "模拟",
    "shared-host": "共享宿主",
    "remote-forward": "远端转发",
    "remote-placeholder": "占位回退",
}


def zh(value: object) -> str:
    if value is None:
        return "未知"
    text = str(value)
    return STATUS_LABELS.get(text, text)


def inject_styles() -> None:
    st.markdown(
        """
        <style>
        :root {
            --bg-0: #060816;
            --bg-1: #0b1220;
            --bg-2: #111a2e;
            --panel: rgba(10, 16, 30, 0.86);
            --panel-strong: rgba(15, 23, 42, 0.96);
            --border: rgba(148, 163, 184, 0.12);
            --border-strong: rgba(96, 165, 250, 0.28);
            --text-1: #f8fafc;
            --text-2: #dbe6f4;
            --text-3: #8ea2c3;
            --brand: linear-gradient(135deg, #38bdf8 0%, #6366f1 55%, #8b5cf6 100%);
            --ok: #22c55e;
            --warn: #f59e0b;
            --bad: #ef4444;
        }
        .stApp {
            background:
                radial-gradient(circle at top left, rgba(56,189,248,.12), transparent 28%),
                radial-gradient(circle at top right, rgba(139,92,246,.10), transparent 22%),
                linear-gradient(180deg, var(--bg-0) 0%, var(--bg-1) 42%, var(--bg-2) 100%);
            color: var(--text-1);
        }
        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #09111f 0%, #0c1425 100%);
            border-right: 1px solid rgba(148, 163, 184, 0.12);
        }
        .block-container {
            padding-top: 1rem;
            max-width: 1500px;
        }
        .hero-card, .panel-card, .metric-card, .glass-note {
            background: var(--panel);
            border: 1px solid var(--border);
            border-radius: 20px;
            padding: 1rem 1.1rem;
            margin-bottom: 1rem;
            backdrop-filter: blur(14px);
            box-shadow: 0 12px 36px rgba(0, 0, 0, 0.22);
        }
        .hero-card {
            background: linear-gradient(135deg, rgba(56,189,248,.14), rgba(99,102,241,.12) 45%, rgba(139,92,246,.14));
            border-color: var(--border-strong);
            padding: 1.3rem 1.25rem;
        }
        .metric-card {
            background: linear-gradient(180deg, rgba(15,23,42,.92), rgba(15,23,42,.78));
            min-height: 118px;
        }
        .panel-title {
            font-size: 1.06rem;
            font-weight: 800;
            color: var(--text-1);
            margin-bottom: .28rem;
        }
        .hero-title {
            font-size: 1.55rem;
            font-weight: 900;
            margin-bottom: .35rem;
        }
        .muted {
            color: var(--text-3);
            font-size: .92rem;
            line-height: 1.55;
        }
        .metric-label {
            color: var(--text-3);
            font-size: .88rem;
            margin-bottom: .35rem;
        }
        .metric-value {
            color: var(--text-1);
            font-size: 2rem;
            font-weight: 900;
            line-height: 1.1;
        }
        .metric-sub {
            color: var(--text-3);
            font-size: .85rem;
            margin-top: .35rem;
        }
        .pill {
            display: inline-block;
            padding: .35rem .72rem;
            border-radius: 999px;
            font-size: .78rem;
            margin-right: .45rem;
            margin-bottom: .38rem;
            border: 1px solid rgba(148,163,184,.14);
            background: rgba(15,23,42,.92);
            color: var(--text-2);
        }
        .pill.ok { border-color: rgba(34,197,94,.32); color: #bbf7d0; }
        .pill.warn { border-color: rgba(245,158,11,.32); color: #fde68a; }
        .pill.bad { border-color: rgba(239,68,68,.32); color: #fecaca; }
        .machine-card {
            background: linear-gradient(180deg, rgba(15,23,42,.96), rgba(15,23,42,.82));
            border: 1px solid rgba(96,165,250,.12);
            border-radius: 22px;
            padding: 1rem 1.05rem;
            margin-bottom: 1rem;
            position: relative;
            overflow: hidden;
        }
        .machine-card::after {
            content: "";
            position: absolute;
            inset: 0;
            background: linear-gradient(90deg, transparent, rgba(56,189,248,.04), transparent);
            pointer-events: none;
        }
        .glass-note {
            background: linear-gradient(180deg, rgba(8,13,25,.88), rgba(8,13,25,.72));
            border: 1px solid rgba(148,163,184,.12);
            border-radius: 18px;
            padding: .95rem 1rem;
            margin-bottom: 1rem;
        }
        .workflow-grid {
            display: grid;
            grid-template-columns: repeat(4, minmax(0, 1fr));
            gap: .9rem;
            margin-bottom: 1rem;
        }
        .workflow-card {
            background: linear-gradient(180deg, rgba(12,19,34,.96), rgba(13,20,36,.78));
            border: 1px solid rgba(96,165,250,.14);
            border-radius: 20px;
            padding: 1rem 1rem .95rem;
            min-height: 132px;
            box-shadow: 0 12px 30px rgba(0,0,0,.18);
        }
        .workflow-step {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            width: 2rem;
            height: 2rem;
            border-radius: 999px;
            background: rgba(56,189,248,.14);
            color: #93c5fd;
            font-weight: 900;
            margin-bottom: .65rem;
        }
        .workflow-title {
            color: var(--text-1);
            font-size: 1rem;
            font-weight: 800;
            margin-bottom: .35rem;
        }
        .workflow-desc {
            color: var(--text-3);
            font-size: .85rem;
            line-height: 1.6;
        }
        .insight-strip {
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: .85rem;
            margin-bottom: 1rem;
        }
        .insight-card {
            background: linear-gradient(180deg, rgba(15,23,42,.90), rgba(15,23,42,.72));
            border: 1px solid rgba(148,163,184,.10);
            border-radius: 18px;
            padding: .95rem 1rem;
        }
        .insight-title {
            color: var(--text-2);
            font-size: .88rem;
            font-weight: 800;
            margin-bottom: .35rem;
        }
        .insight-body {
            color: var(--text-3);
            font-size: .84rem;
            line-height: 1.6;
        }
        @media (max-width: 1100px) {
            .workflow-grid, .insight-strip, .status-strip {
                grid-template-columns: 1fr;
            }
        }
        .status-mini-label {
            color: var(--text-3);
            font-size: .82rem;
            margin-bottom: .25rem;
        }
        .status-mini-value {
            color: var(--text-1);
            font-size: 1.2rem;
            font-weight: 800;
            word-break: break-all;
        }
        .chat-shell {
            background: linear-gradient(180deg, rgba(9,15,28,.96), rgba(11,18,32,.86));
            border: 1px solid rgba(96,165,250,.10);
            border-radius: 22px;
            padding: .9rem 1rem;
            margin-bottom: 1rem;
        }
        .chat-head {
            display:flex;
            align-items:center;
            justify-content:space-between;
            gap:.8rem;
            margin-bottom:.7rem;
        }
        .chat-head-title {
            font-size:1rem;
            font-weight:800;
            color:var(--text-1);
        }
        .chat-head-sub {
            font-size:.84rem;
            color:var(--text-3);
        }
        .session-card {
            background: rgba(15,23,42,.84);
            border: 1px solid rgba(148,163,184,.10);
            border-radius: 16px;
            padding: .8rem .9rem;
            margin-bottom: .7rem;
        }
        .session-title {
            color: var(--text-1);
            font-weight: 700;
            font-size: .92rem;
            margin-bottom: .2rem;
        }
        .session-sub {
            color: var(--text-3);
            font-size: .82rem;
        }
        .floating-note {
            border-left: 3px solid rgba(56,189,248,.8);
            padding-left: .8rem;
            margin-bottom: .85rem;
        }
        .machine-name {
            font-size: 1.05rem;
            font-weight: 800;
            margin-bottom: .3rem;
        }
        .row-note {
            color: var(--text-3);
            font-size: .86rem;
        }
        div[data-testid="stMetric"] {
            background: linear-gradient(180deg, rgba(15,23,42,.90), rgba(15,23,42,.72));
            border: 1px solid rgba(148,163,184,.10);
            border-radius: 18px;
            padding: .8rem 1rem;
        }
        div[data-testid="stMetric"] label {
            color: var(--text-3) !important;
        }
        div.stButton > button,
        div[data-testid="stBaseButton-secondary"] > button,
        div[data-testid="stBaseButton-primary"] > button {
            background: var(--brand) !important;
            color: white !important;
            border: 0 !important;
            border-radius: 14px !important;
            font-weight: 800 !important;
            min-height: 2.8rem;
            box-shadow: 0 8px 24px rgba(59, 130, 246, 0.28);
        }
        div.stButton > button:hover {
            filter: brightness(1.05);
            transform: translateY(-1px);
        }
        div[data-baseweb="select"] > div,
        div[data-baseweb="input"] > div,
        textarea, input {
            background: rgba(15,23,42,.82) !important;
            border-radius: 14px !important;
            color: var(--text-1) !important;
        }
        div[data-testid="stChatMessage"] {
            border-radius: 18px;
            border: 1px solid rgba(148,163,184,.10);
            background: rgba(15,23,42,.70);
            padding: .3rem .2rem;
        }
        div[data-testid="stAlert"] {
            border-radius: 16px;
            border: 1px solid rgba(148,163,184,.12);
        }
        header[data-testid="stHeader"] {
            background: transparent !important;
        }
        .stAppDeployButton { display: none !important; }
        button[kind="header"] { opacity: .15 !important; }
        .page-tip-title {
            font-weight: 800;
            color: var(--text-1);
            margin-bottom: .25rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def hero(title: str, desc: str) -> None:
    st.markdown(
        f'<div class="hero-card"><div class="hero-title">{title}</div><div class="muted">{desc}</div></div>',
        unsafe_allow_html=True,
    )


def page_tip(title: str, desc: str) -> None:
    st.markdown(
        f'<div class="glass-note"><div class="page-tip-title">{title}</div><div class="muted">{desc}</div></div>',
        unsafe_allow_html=True,
    )


def panel(title: str, desc: str = "") -> None:
    desc_block = f'<div class="muted">{desc}</div>' if desc else ""
    st.markdown(
        f'<div class="panel-card"><div class="panel-title">{title}</div>{desc_block}</div>',
        unsafe_allow_html=True,
    )


@st.cache_data(ttl=8, show_spinner=False)
def cached_get(path: str) -> dict:
    response = HTTP.get(f"{API_BASE}{path}", timeout=6)
    response.raise_for_status()
    return response.json()


def safe_get(path: str) -> dict:
    try:
        return cached_get(path)
    except Exception as exc:
        return {"error": str(exc)}


def safe_post(path: str, payload: dict | None = None) -> dict:
    try:
        response = HTTP.post(f"{API_BASE}{path}", json=payload or {}, timeout=120)
        response.raise_for_status()
        return response.json()
    except Exception as exc:
        return {"error": str(exc)}


def get_machine_options() -> list[dict]:
    data = safe_get("/api/fleet/machines")
    if not data.get("error"):
        return data.get("machines", [])
    fallback = st.session_state.get("fleet_last_good_machines")
    return fallback or []


def time_ago(value: str) -> str:
    if not value:
        return "未知"
    try:
        ts = datetime.fromisoformat(value)
        now = datetime.now(timezone.utc).astimezone(ts.tzinfo)
        delta = int((now - ts).total_seconds())
        if delta < 60:
            return f"{delta} 秒前"
        if delta < 3600:
            return f"{delta // 60} 分钟前"
        return f"{delta // 3600} 小时前"
    except Exception:
        return value


def maybe_auto_refresh(page: str) -> None:
    if page != PAGE_STATUS:
        return
    if not st.session_state.get("fleet_auto_refresh", False):
        return
    last = st.session_state.get("fleet_last_refresh_ts", 0.0)
    now = time.time()
    if now - last >= AUTO_REFRESH_SECONDS:
        st.session_state["fleet_last_refresh_ts"] = now
        cached_get.clear()
        if st.session_state.get("fleet_first_render_done"):
            st.rerun()
        st.session_state["fleet_first_render_done"] = True


def machine_flags(machine: dict) -> list[str]:
    tags = machine.get("tags", []) or []
    flags: list[str] = []
    if "simulated" in tags:
        flags.append("模拟环境")
    if "shared-host" in tags:
        flags.append("共享宿主")
    if machine.get("machine_id") in {"a1-test", "a2-test"}:
        flags.append("非独立物理机")
    return flags


def issue_badge(online_status: str, warn: int, critical: int) -> str:
    if critical > 0 or online_status == "offline":
        return "bad"
    if warn > 0 or online_status == "degraded":
        return "warn"
    return "ok"


def build_conflict_findings(machines: list[dict]) -> list[str]:
    findings: list[str] = []
    simulated = [m for m in machines if "simulated" in (m.get("tags") or [])]
    shared_host = [m for m in machines if "shared-host" in (m.get("tags") or [])]
    loopback = [m for m in machines if str((m.get("provider") or {}).get("base_url") or "").startswith("http://127.0.0.1")]

    if len(shared_host) >= 2:
        findings.append(
            "检测到多台共享宿主测试机：" + "、".join(m.get("machine_name", "unknown") for m in shared_host)
            + "。这些实例共享同一宿主资源，不能代表真实物理隔离。"
        )
    elif shared_host:
        findings.append(
            f"{shared_host[0].get('machine_name')} 当前为共享宿主实例，适合联调，不适合作为真实独立机器结论。"
        )

    if simulated:
        findings.append(
            "模拟节点已启用：" + "、".join(m.get("machine_id", "unknown") for m in simulated)
            + "。请在正式切换前迁移到独立物理机或独立虚拟机。"
        )

    if len(loopback) >= 2:
        findings.append(
            "多台 Fleet 节点当前使用 127.0.0.1 回环地址作为 API 基址，说明它们仍处于本机多实例模式。"
        )

    if not findings:
        findings.append("当前未发现明显的共享宿主或模拟节点冲突信号。")
    return findings


def render_video_learning_brief() -> None:
    st.markdown("### 🎥 深度学习：自动化开发视频要点")
    st.markdown(
        """
        <div class='workflow-grid'>
            <div class='workflow-card'>
                <div class='workflow-step'>1</div>
                <div class='workflow-title'>先搭小队，不先堆模型</div>
                <div class='workflow-desc'>视频核心是让多个代理形成协作链，而不是让单个模型硬扛所有开发动作。要先拆角色，再定协同边界。</div>
            </div>
            <div class='workflow-card'>
                <div class='workflow-step'>2</div>
                <div class='workflow-title'>自动化开发真正难点是上下文</div>
                <div class='workflow-desc'>踩坑重点不在代码生成，而在任务切换、状态同步、结果验收、失败回滚。前端需要把这些状态明确展示出来。</div>
            </div>
            <div class='workflow-card'>
                <div class='workflow-step'>3</div>
                <div class='workflow-title'>流程必须可观测</div>
                <div class='workflow-desc'>要看到谁在执行、做到了哪一步、哪里阻塞、是否完成闭环。否则“自动化”只是看起来忙，实际不可控。</div>
            </div>
            <div class='workflow-card'>
                <div class='workflow-step'>4</div>
                <div class='workflow-title'>结论：面板要产品化</div>
                <div class='workflow-desc'>控制台不能只摆接口和 JSON，要把任务流、风险、进度、最近动作、人工接管点做成一眼能扫懂的操作面板。</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <div class='insight-strip'>
            <div class='insight-card'>
                <div class='insight-title'>视频标题</div>
                <div class='insight-body'>《我的Openclaw龙虾小队学会了合作》</div>
            </div>
            <div class='insight-card'>
                <div class='insight-title'>本期主旨</div>
                <div class='insight-body'>分享让多代理实现全自动开发时踩过的坑，以及从“能跑”进化到“能协作、能交付”的关键领悟。</div>
            </div>
            <div class='insight-card'>
                <div class='insight-title'>对前端的直接要求</div>
                <div class='insight-body'>状态页必须像 NOC，总览页要有流程卡片，聊天页要更像 IM，基础设施页要能看懂并接管。</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_status_page() -> None:
    summary = safe_get("/api/fleet/summary")
    data = safe_get("/api/fleet/machines")
    hero("状态总览", "统一查看主机、测试机、正式机的 OpenClaw 健康状态，突出异常、在线率与最近心跳。")
    page_tip("刷新策略", "状态页默认不自动刷新，避免整页频繁重载。需要时可在左侧手动开启自动刷新。")
    render_video_learning_brief()
    if data.get("error"):
        st.error(data["error"])
        return
    st.session_state["fleet_last_good_machines"] = data.get("machines", [])

    fleet = summary.get("fleet", {}) if not summary.get("error") else {}
    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("机器总数", data.get("total", 0))
    col2.metric("在线", data.get("online", 0))
    col3.metric("降级", data.get("degraded", 0))
    col4.metric("离线", data.get("offline", 0))
    col5.metric("告警机器", fleet.get("alerting", 0))

    st.markdown(
        f"<div class='status-strip'>"
        f"<div class='status-mini'><div class='status-mini-label'>主控接口</div><div class='status-mini-value'>{API_BASE}</div></div>"
        f"<div class='status-mini'><div class='status-mini-label'>当前模式</div><div class='status-mini-value'>三机联调</div></div>"
        f"<div class='status-mini'><div class='status-mini-label'>共享宿主测试机</div><div class='status-mini-value'>{sum(1 for m in data.get('machines', []) if 'shared-host' in (m.get('tags') or []))}</div></div>"
        f"<div class='status-mini'><div class='status-mini-label'>最近生成</div><div class='status-mini-value'>{time_ago(data.get('generated_at', ''))}</div></div>"
        f"</div>",
        unsafe_allow_html=True,
    )

    if not summary.get("error") and summary.get("alerting_machines"):
        st.markdown("### 告警机器")
        for item in summary.get("alerting_machines", []):
            st.warning(
                f"{item.get('machine_name')}（{zh(item.get('role'))}）· 最近可见 {time_ago(item.get('last_seen', ''))} · "
                + "；".join(item.get("issues", []))
            )

    st.markdown("### 共享宿主 / 模拟冲突检查")
    for finding in build_conflict_findings(data.get("machines", [])):
        st.info(finding)

    for machine in data.get("machines", []):
        badge = issue_badge(
            machine.get("online_status", "unknown"),
            machine.get("security", {}).get("warn", 0),
            machine.get("security", {}).get("critical", 0),
        )
        flags = machine_flags(machine)
        flag_html = ''.join([f"<span class='pill warn'>{flag}</span>" for flag in flags])
        st.markdown(
            f"<div class='machine-card'>"
            f"<div class='machine-name'>{machine.get('machine_name')}</div>"
            f"<span class='pill {badge}'>状态：{zh(machine.get('online_status'))}</span>"
            f"<span class='pill'>角色：{zh(machine.get('role'))}</span>"
            f"<span class='pill'>网关：{zh(machine.get('gateway', {}).get('status'))}</span>"
            f"<span class='pill'>节点：{zh(machine.get('node', {}).get('status'))}</span>"
            f"<span class='pill'>模型：{machine.get('provider', {}).get('model')}</span>"
            f"{flag_html}"
            f"<div class='row-note'>最近心跳：{time_ago(machine.get('last_seen', ''))} ｜ 活跃会话：{machine.get('sessions', {}).get('active_count', 0)} ｜ 风险：告警 {machine.get('security', {}).get('warn', 0)} / 严重 {machine.get('security', {}).get('critical', 0)}</div>"
            f"</div>",
            unsafe_allow_html=True,
        )
        with st.expander(f"查看 {machine.get('machine_name')} 详细信息"):
            st.json(machine)


def render_machines_page() -> None:
    data = safe_get("/api/fleet/machines")
    hero("机器资产", "集中查看每台 OpenClaw 机器的地址、角色、模型、沙箱与安全状态。")
    page_tip("资产视图", "这里偏静态展示，适合查看机器标签、角色和部署属性，不需要频繁自动刷新。")
    if data.get("error"):
        st.error(data["error"])
        return
    st.session_state["fleet_last_good_machines"] = data.get("machines", [])

    for machine in data.get("machines", []):
        badge = issue_badge(
            machine.get("online_status", "unknown"),
            machine.get("security", {}).get("warn", 0),
            machine.get("security", {}).get("critical", 0),
        )
        flags = machine_flags(machine)
        flag_html = ''.join([f"<span class='pill warn'>{flag}</span>" for flag in flags])
        st.markdown(
            f"<div class='machine-card'>"
            f"<div class='machine-name'>{machine.get('machine_name')}</div>"
            f"<span class='pill {badge}'>{zh(machine.get('online_status'))}</span>"
            f"<span class='pill'>编号：{machine.get('machine_id')}</span>"
            f"<span class='pill'>角色：{zh(machine.get('role'))}</span>"
            f"<span class='pill'>所有者：{zh(machine.get('owner'))}</span>"
            f"{flag_html}"
            f"<div class='row-note'>面板地址：{machine.get('gateway', {}).get('dashboard_url')}</div>"
            f"<div class='row-note'>模型：{machine.get('provider', {}).get('model')} ｜ 上下文：{machine.get('provider', {}).get('context_window')} ｜ 沙箱：{zh(machine.get('sandbox', {}).get('status'))}</div>"
            f"<div class='row-note'>安全告警：{machine.get('security', {}).get('warn')} ｜ 严重问题：{machine.get('security', {}).get('critical')} ｜ 最近可见：{time_ago(machine.get('last_seen', ''))}</div>"
            f"</div>",
            unsafe_allow_html=True,
        )


def render_chat_page() -> None:
    hero("聊天面板", "支持按机器切换会话，查看消息历史，并把消息直接发到目标机器。")
    page_tip("使用建议", "聊天页不做整页自动刷新，避免输入时被打断。发送消息后会只刷新当前会话。")
    machines = get_machine_options()
    if not machines:
        st.error("无法加载机器列表")
        return
    st.session_state["fleet_last_good_machines"] = machines

    machine_map = {m["machine_name"]: m for m in machines}
    selected_machine_name = st.selectbox("选择目标机器", list(machine_map.keys()))
    selected_machine = machine_map[selected_machine_name]
    machine_id = selected_machine["machine_id"]
    agent_name = selected_machine.get("agent_name", "main")

    agents = safe_get(f"/api/fleet/machines/{machine_id}/agents")
    sessions = safe_get(f"/api/fleet/machines/{machine_id}/agents/{agent_name}/sessions")

    left, middle, right = st.columns([1.0, 1.15, 2.7])
    with left:
        panel("目标机器", "这里显示当前所选机器、角色、在线状态与模型信息。")
        st.markdown(
            "<div class='chat-shell'><div class='chat-head'><div><div class='chat-head-title'>当前会话目标</div><div class='chat-head-sub'>先选机器，再选会话，最后发送消息</div></div></div>",
            unsafe_allow_html=True,
        )
        flags = machine_flags(selected_machine)
        if flags:
            st.warning("该目标属于模拟/共享宿主环境，适合联调，不代表真实独立物理机。")
        flag_html = ''.join([f"<span class='pill warn'>{flag}</span>" for flag in flags])
        st.markdown(
            f"<span class='pill'>{selected_machine.get('machine_name')}</span>"
            f"<span class='pill'>{zh(selected_machine.get('role'))}</span>"
            f"<span class='pill'>{zh(selected_machine.get('online_status'))}</span>"
            f"{flag_html}",
            unsafe_allow_html=True,
        )
        if agents.get("error"):
            st.error(agents["error"])
        else:
            for agent in agents.get("agents", []):
                st.markdown(
                    f"<span class='pill'>智能体：{agent.get('agent_name')}</span><span class='pill'>模型：{agent.get('model')}</span>",
                    unsafe_allow_html=True,
                )
        st.markdown("</div>", unsafe_allow_html=True)
        
    session_items = sessions.get("sessions", []) if not sessions.get("error") else []
    session_map = {item["session_key"]: item for item in session_items}
    selected_session = st.session_state.get(f"fleet_selected_session_{machine_id}")
    if selected_session not in session_map:
        selected_session = session_items[0]["session_key"] if session_items else f"fleet:{machine_id}:main"
    st.session_state[f"fleet_selected_session_{machine_id}"] = selected_session

    with middle:
        panel("会话列表", "优先读取真实远端会话；如果远端无会话，会自动落到默认会话。")
        if session_items:
            meta0 = session_items[0]
            st.markdown(
                f"<div class='session-card'><div class='session-title'>当前默认会话</div><div class='session-sub'>{meta0.get('session_key')}</div></div>",
                unsafe_allow_html=True,
            )
        if sessions.get("error"):
            st.error(sessions["error"])
        else:
            choice = st.radio(
                "选择会话",
                list(session_map.keys()) or [selected_session],
                key=f"session_{machine_id}",
                label_visibility="visible",
            )
            st.session_state[f"fleet_selected_session_{machine_id}"] = choice
            selected_session = choice
            meta = session_map.get(choice, {})
            st.caption(
                f"状态：{zh(meta.get('status', 'unknown'))} ｜ 最近消息：{time_ago(meta.get('last_message_time', ''))}"
            )
            if meta.get("message_preview"):
                st.caption(f"预览：{meta.get('message_preview', '')}")

    with right:
        panel("对话内容", "发送消息后会立即写入目标会话，并自动刷新消息区。")
        st.markdown(
            "<div class='floating-note'><div class='page-tip-title'>对话区</div><div class='muted'>这里保留即时消息体验，不再做整页自动刷新。</div></div>",
            unsafe_allow_html=True,
        )
        messages = safe_get(f"/api/fleet/sessions/{selected_session}/messages")
        if messages.get("error"):
            st.error(messages["error"])
        else:
            for msg in messages.get("messages", []):
                role = msg.get("role", "assistant")
                display_role = {"user": "user", "assistant": "assistant", "system": "assistant"}.get(role, "assistant")
                with st.chat_message(display_role):
                    role_name = {"user": "你", "assistant": "助手", "system": "系统"}.get(role, role)
                    st.markdown(f"**{role_name}**")
                    st.markdown(msg.get("content", ""))
                    st.caption(time_ago(msg.get("time", "")))

        user_input = st.chat_input(f"发送消息到 {selected_machine.get('machine_name')}")
        if user_input:
            result = safe_post(f"/api/fleet/sessions/{selected_session}/messages", {"message": user_input})
            if result.get("error"):
                st.error(result["error"])
            else:
                st.success(f"发送成功｜模式：{zh(result.get('mode', 'unknown'))}")
                cached_get.clear()
                st.rerun()


def render_infra_page() -> None:
    hero("基础设施", "查看指定机器的 Colima、Docker、容器状态，并执行启动、停止、重启等控制。")
    page_tip("操作提示", "基础设施页涉及启动/停止动作，默认不自动刷新，避免页面在操作过程中跳动。")
    machines = get_machine_options()
    if not machines:
        st.error("无法加载机器列表")
        return
    st.session_state["fleet_last_good_machines"] = machines

    machine_map = {m["machine_name"]: m for m in machines}
    selected_machine_name = st.selectbox("选择基础设施机器", list(machine_map.keys()), key="infra_machine")
    selected_machine = machine_map[selected_machine_name]
    machine_id = selected_machine["machine_id"]

    controls = st.columns(4)
    action_labels = {
        "status": "状态检查",
        "start": "启动 Colima",
        "stop": "停止 Colima",
        "restart": "重启 Colima",
    }
    for idx, action in enumerate(["status", "start", "stop", "restart"]):
        if controls[idx].button(action_labels[action], width="stretch", key=f"infra_{machine_id}_{action}"):
            result = safe_post(f"/api/fleet/machines/{machine_id}/infra/colima/{action}")
            if result.get("error"):
                st.error(result["error"])
            else:
                st.success(
                    f"机器：{result.get('machine_id', machine_id)} ｜ 动作：{action_labels[action]} ｜ 模式：{zh(result.get('mode', 'unknown'))} ｜ 状态：{zh(result.get('status'))}"
                )

    data = safe_get(f"/api/fleet/machines/{machine_id}/infra/colima")
    if data.get("error"):
        st.error(data["error"])
        return
    st.session_state["fleet_last_good_machines"] = data.get("machines", [])

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("机器编号", machine_id)
    col2.metric("执行模式", zh(data.get("mode", "unknown")))
    col3.metric("Colima", "运行中" if data.get("colima", {}).get("running") else "未运行")
    col4.metric("Docker", "可用" if data.get("docker", {}).get("available") else "不可用")

    st.markdown("### Colima 状态")
    st.json(data.get("colima", {}))

    st.markdown("### Docker 状态")
    st.json(data.get("docker", {}))

    containers = data.get("containers", [])
    if containers:
        st.markdown("### 容器列表")
        st.dataframe(pd.DataFrame(containers), width="stretch", hide_index=True)

    oc_containers = data.get("openclaw_containers", [])
    if oc_containers:
        st.markdown("### OpenClaw 相关容器")
        st.dataframe(pd.DataFrame(oc_containers), width="stretch", hide_index=True)


inject_styles()

with st.sidebar:
    st.title("🛰️ OpenClaw 多机控制台")
    st.caption("纯 OpenClaw 多机控制面")
    page = st.radio("导航", PAGE_OPTIONS, label_visibility="collapsed")
    st.markdown("---")
    st.caption(f"接口地址：{API_BASE}")
    st.caption(f"自动刷新周期：{AUTO_REFRESH_SECONDS} 秒（仅状态页）")
    auto_refresh = st.toggle("开启自动刷新（仅状态页）", value=st.session_state.get("fleet_auto_refresh", False))
    st.session_state["fleet_auto_refresh"] = auto_refresh
    st.caption(datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    if st.button("立即刷新", width="stretch"):
        st.session_state["fleet_last_refresh_ts"] = time.time()
        cached_get.clear()
        st.rerun()

maybe_auto_refresh(page)

if page == PAGE_STATUS:
    render_status_page()
elif page == PAGE_CHAT:
    render_chat_page()
elif page == PAGE_MACHINES:
    render_machines_page()
else:
    render_infra_page()
