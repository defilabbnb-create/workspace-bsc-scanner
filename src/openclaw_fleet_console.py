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
AUTO_REFRESH_SECONDS = int(os.getenv("OPENCLAW_FLEET_REFRESH", "20"))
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
        .hero-card, .panel-card, .metric-card {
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
            background: linear-gradient(180deg, rgba(15,23,42,.94), rgba(15,23,42,.82));
            border: 1px solid rgba(148,163,184,.12);
            border-radius: 22px;
            padding: 1rem 1.05rem;
            margin-bottom: 1rem;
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


def panel(title: str, desc: str = "") -> None:
    desc_block = f'<div class="muted">{desc}</div>' if desc else ""
    st.markdown(
        f'<div class="panel-card"><div class="panel-title">{title}</div>{desc_block}</div>',
        unsafe_allow_html=True,
    )


def safe_get(path: str) -> dict:
    try:
        response = HTTP.get(f"{API_BASE}{path}", timeout=6)
        response.raise_for_status()
        return response.json()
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
    return data.get("machines", []) if not data.get("error") else []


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


def maybe_auto_refresh() -> None:
    if not st.session_state.get("fleet_auto_refresh", True):
        return
    last = st.session_state.get("fleet_last_refresh_ts", 0.0)
    now = time.time()
    if now - last >= AUTO_REFRESH_SECONDS:
        st.session_state["fleet_last_refresh_ts"] = now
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


def render_status_page() -> None:
    summary = safe_get("/api/fleet/summary")
    data = safe_get("/api/fleet/machines")
    hero("状态总览", "统一查看主机、测试机、正式机的 OpenClaw 健康状态，突出异常、在线率与最近心跳。")
    if data.get("error"):
        st.error(data["error"])
        return

    fleet = summary.get("fleet", {}) if not summary.get("error") else {}
    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("机器总数", data.get("total", 0))
    col2.metric("在线", data.get("online", 0))
    col3.metric("降级", data.get("degraded", 0))
    col4.metric("离线", data.get("offline", 0))
    col5.metric("告警机器", fleet.get("alerting", 0))

    if not summary.get("error") and summary.get("alerting_machines"):
        st.markdown("### 告警机器")
        for item in summary.get("alerting_machines", []):
            st.warning(
                f"{item.get('machine_name')}（{zh(item.get('role'))}）· 最近可见 {time_ago(item.get('last_seen', ''))} · "
                + "；".join(item.get("issues", []))
            )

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
    if data.get("error"):
        st.error(data["error"])
        return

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
    machines = get_machine_options()
    if not machines:
        st.error("无法加载机器列表")
        return

    machine_map = {m["machine_name"]: m for m in machines}
    selected_machine_name = st.selectbox("选择目标机器", list(machine_map.keys()))
    selected_machine = machine_map[selected_machine_name]
    machine_id = selected_machine["machine_id"]
    agent_name = selected_machine.get("agent_name", "main")

    agents = safe_get(f"/api/fleet/machines/{machine_id}/agents")
    sessions = safe_get(f"/api/fleet/machines/{machine_id}/agents/{agent_name}/sessions")

    left, middle, right = st.columns([1.05, 1.15, 2.5])
    with left:
        panel("目标机器", "这里显示当前所选机器、角色、在线状态与模型信息。")
        flag_html = ''.join([f"<span class='pill warn'>{flag}</span>" for flag in machine_flags(selected_machine)])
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

    session_items = sessions.get("sessions", []) if not sessions.get("error") else []
    session_map = {item["session_key"]: item for item in session_items}
    selected_session = st.session_state.get(f"fleet_selected_session_{machine_id}")
    if selected_session not in session_map:
        selected_session = session_items[0]["session_key"] if session_items else f"fleet:{machine_id}:main"
    st.session_state[f"fleet_selected_session_{machine_id}"] = selected_session

    with middle:
        panel("会话列表", "优先读取真实远端会话；如果远端无会话，会自动落到默认会话。")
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
                st.rerun()


def render_infra_page() -> None:
    hero("基础设施", "查看指定机器的 Colima、Docker、容器状态，并执行启动、停止、重启等控制。")
    machines = get_machine_options()
    if not machines:
        st.error("无法加载机器列表")
        return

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
        if controls[idx].button(action_labels[action], use_container_width=True, key=f"infra_{machine_id}_{action}"):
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
        st.dataframe(pd.DataFrame(containers), use_container_width=True, hide_index=True)

    oc_containers = data.get("openclaw_containers", [])
    if oc_containers:
        st.markdown("### OpenClaw 相关容器")
        st.dataframe(pd.DataFrame(oc_containers), use_container_width=True, hide_index=True)


inject_styles()
maybe_auto_refresh()

with st.sidebar:
    st.title("🛰️ OpenClaw 多机控制台")
    st.caption("纯 OpenClaw 多机控制面")
    page = st.radio("导航", PAGE_OPTIONS, label_visibility="collapsed")
    st.markdown("---")
    st.caption(f"接口地址：{API_BASE}")
    st.caption(f"自动刷新周期：{AUTO_REFRESH_SECONDS} 秒")
    auto_refresh = st.toggle("开启自动刷新", value=st.session_state.get("fleet_auto_refresh", True))
    st.session_state["fleet_auto_refresh"] = auto_refresh
    st.caption(datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    if st.button("立即刷新", use_container_width=True):
        st.session_state["fleet_last_refresh_ts"] = time.time()
        st.rerun()

if page == PAGE_STATUS:
    render_status_page()
elif page == PAGE_CHAT:
    render_chat_page()
elif page == PAGE_MACHINES:
    render_machines_page()
else:
    render_infra_page()
