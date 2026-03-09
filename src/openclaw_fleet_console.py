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
    page_title="OpenClaw Fleet Console",
    page_icon="🛰️",
    layout="wide",
    initial_sidebar_state="expanded",
)


def inject_styles() -> None:
    st.markdown(
        """
        <style>
        :root {
            --bg-0: #0b1020;
            --bg-1: #0f172a;
            --bg-2: #111827;
            --panel: rgba(15, 23, 42, 0.82);
            --border: rgba(148, 163, 184, 0.14);
            --border-strong: rgba(96, 165, 250, 0.28);
            --text-1: #f8fafc;
            --text-2: #cbd5e1;
            --text-3: #94a3b8;
        }
        .stApp {
            background: linear-gradient(180deg, var(--bg-0) 0%, var(--bg-2) 38%, var(--bg-1) 100%);
            color: var(--text-1);
        }
        [data-testid="stSidebar"] {
            background: #0b1220;
            border-right: 1px solid rgba(148, 163, 184, 0.16);
        }
        .block-container {
            padding-top: 1rem;
            max-width: 1500px;
        }
        .hero-card, .panel-card {
            background: var(--panel);
            border: 1px solid var(--border);
            border-radius: 18px;
            padding: 1rem 1.1rem;
            margin-bottom: 1rem;
            backdrop-filter: blur(10px);
        }
        .hero-card {
            border-color: var(--border-strong);
        }
        .panel-title {
            font-size: 1.02rem;
            font-weight: 700;
            color: var(--text-1);
            margin-bottom: .25rem;
        }
        .muted {
            color: var(--text-3);
            font-size: .9rem;
        }
        .pill {
            display: inline-block;
            padding: .2rem .55rem;
            border-radius: 999px;
            font-size: .78rem;
            margin-right: .4rem;
            margin-bottom: .3rem;
            border: 1px solid rgba(148,163,184,.18);
            background: rgba(30,41,59,.75);
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def hero(title: str, desc: str) -> None:
    st.markdown(
        f'<div class="hero-card"><div class="panel-title">{title}</div><div class="muted">{desc}</div></div>',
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
        return "unknown"
    try:
        ts = datetime.fromisoformat(value)
        now = datetime.now(timezone.utc).astimezone(ts.tzinfo)
        delta = int((now - ts).total_seconds())
        if delta < 60:
            return f"{delta}s ago"
        if delta < 3600:
            return f"{delta // 60}m ago"
        return f"{delta // 3600}h ago"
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


def render_status_page() -> None:
    summary = safe_get("/api/fleet/summary")
    data = safe_get("/api/fleet/machines")
    hero("Fleet Status", "统一查看主机 / 测试机 / 正式机的 OpenClaw 健康状态。")
    if data.get("error"):
        st.error(data["error"])
        return

    col1, col2, col3, col4, col5 = st.columns(5)
    fleet = summary.get("fleet", {}) if not summary.get("error") else {}
    col1.metric("Machines", data.get("total", 0))
    col2.metric("Online", data.get("online", 0))
    col3.metric("Degraded", data.get("degraded", 0))
    col4.metric("Offline", data.get("offline", 0))
    col5.metric("Alerting", fleet.get("alerting", 0))

    rows = []
    for item in data.get("machines", []):
        rows.append(
            {
                "machine": item.get("machine_name"),
                "role": item.get("role"),
                "online": item.get("online_status"),
                "gateway": item.get("gateway", {}).get("status"),
                "node": item.get("node", {}).get("status"),
                "provider": item.get("provider", {}).get("status"),
                "sandbox": item.get("sandbox", {}).get("status"),
                "sessions": item.get("sessions", {}).get("active_count"),
                "warn": item.get("security", {}).get("warn"),
                "critical": item.get("security", {}).get("critical"),
                "last_error": item.get("error", {}).get("last_error"),
                "last_seen": time_ago(item.get("last_seen", "")),
            }
        )
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    if not summary.get("error") and summary.get("alerting_machines"):
        st.markdown("### Alerting Machines")
        for item in summary.get("alerting_machines", []):
            st.warning(
                f"{item.get('machine_name')} ({item.get('role')}) · seen {time_ago(item.get('last_seen', ''))} · "
                + "; ".join(item.get("issues", []))
            )

    for machine in data.get("machines", []):
        with st.expander(
            f"{machine.get('machine_name')} · {machine.get('role')} · {machine.get('online_status')} · seen {time_ago(machine.get('last_seen', ''))}"
        ):
            st.json(machine)


def render_machines_page() -> None:
    data = safe_get("/api/fleet/machines")
    hero("Machines", "机器资产页：记录每台 OpenClaw 机器的角色、版本、地址和当前状态。")
    if data.get("error"):
        st.error(data["error"])
        return

    for machine in data.get("machines", []):
        st.markdown(
            f"<div class='panel-card'><div class='panel-title'>{machine.get('machine_name')}</div>"
            f"<div class='muted'>id={machine.get('machine_id')} · role={machine.get('role')} · online={machine.get('online_status')} · seen={time_ago(machine.get('last_seen', ''))}</div>"
            f"<div class='muted'>dashboard={machine.get('gateway', {}).get('dashboard_url')} · model={machine.get('provider', {}).get('model')}</div>"
            f"<div class='muted'>sandbox={machine.get('sandbox', {}).get('status')} · warn={machine.get('security', {}).get('warn')} · critical={machine.get('security', {}).get('critical')}</div></div>",
            unsafe_allow_html=True,
        )


def render_chat_page() -> None:
    hero("Chat", "多机聊天控制面第五阶段：支持机器切换、远端最佳努力转发与具体 session 选择。")
    machines = get_machine_options()
    if not machines:
        st.error("无法加载机器列表")
        return

    machine_map = {m["machine_name"]: m for m in machines}
    selected_machine_name = st.selectbox("选择机器", list(machine_map.keys()))
    selected_machine = machine_map[selected_machine_name]
    machine_id = selected_machine["machine_id"]
    agent_name = selected_machine.get("agent_name", "main")

    agents = safe_get(f"/api/fleet/machines/{machine_id}/agents")
    sessions = safe_get(f"/api/fleet/machines/{machine_id}/agents/{agent_name}/sessions")

    left, middle, right = st.columns([1.1, 1.1, 2.3])
    with left:
        panel("Machines / Agents", "本机真实闭环，远端最佳努力拉取。")
        st.markdown(
            f"<span class='pill'>{selected_machine.get('machine_name')}</span>"
            f"<span class='pill'>{selected_machine.get('role')}</span>"
            f"<span class='pill'>{selected_machine.get('online_status')}</span>",
            unsafe_allow_html=True,
        )
        if agents.get("error"):
            st.error(agents["error"])
        else:
            for agent in agents.get("agents", []):
                st.markdown(
                    f"<span class='pill'>{agent.get('agent_name')}</span><span class='pill'>{agent.get('model')}</span>",
                    unsafe_allow_html=True,
                )

    session_items = sessions.get("sessions", []) if not sessions.get("error") else []
    session_map = {item["session_key"]: item for item in session_items}
    selected_session = st.session_state.get(f"fleet_selected_session_{machine_id}")
    if selected_session not in session_map:
        selected_session = session_items[0]["session_key"] if session_items else f"fleet:{machine_id}:main"
    st.session_state[f"fleet_selected_session_{machine_id}"] = selected_session

    with middle:
        panel("Sessions", "可选择具体 session，本机真实；远端优先拉真实，失败回退 placeholder。")
        if sessions.get("error"):
            st.error(sessions["error"])
        else:
            choice = st.radio("Session", list(session_map.keys()) or [selected_session], key=f"session_{machine_id}")
            st.session_state[f"fleet_selected_session_{machine_id}"] = choice
            selected_session = choice
            meta = session_map.get(choice, {})
            st.caption(
                f"status={meta.get('status', 'unknown')} · last={time_ago(meta.get('last_message_time', ''))} · preview={meta.get('message_preview', '')}"
            )

    with right:
        panel("Conversation", "本机真实写入；远端优先真实转发，失败自动降级。")
        messages = safe_get(f"/api/fleet/sessions/{selected_session}/messages")
        if messages.get("error"):
            st.error(messages["error"])
        else:
            for msg in messages.get("messages", []):
                role = msg.get("role", "unknown")
                with st.chat_message(role if role in {"user", "assistant", "system"} else "assistant"):
                    st.markdown(msg.get("content", ""))
                    st.caption(time_ago(msg.get("time", "")))

        user_input = st.chat_input(f"给 {selected_machine.get('machine_name')} 发送一条消息")
        if user_input:
            result = safe_post(f"/api/fleet/sessions/{selected_session}/messages", {"message": user_input})
            if result.get("error"):
                st.error(result["error"])
            else:
                st.success(f"已发送，mode={result.get('mode', 'unknown')}")
                st.rerun()


def render_infra_page() -> None:
    hero("Infra / Colima", "支持按机器查看 Infra，并对本机或远端代理执行 Colima 操作。")
    machines = get_machine_options()
    if not machines:
        st.error("无法加载机器列表")
        return

    machine_map = {m["machine_name"]: m for m in machines}
    selected_machine_name = st.selectbox("Infra 机器", list(machine_map.keys()), key="infra_machine")
    selected_machine = machine_map[selected_machine_name]
    machine_id = selected_machine["machine_id"]

    controls = st.columns(4)
    actions = ["status", "start", "stop", "restart"]
    for idx, action in enumerate(actions):
        if controls[idx].button(action.upper(), use_container_width=True, key=f"infra_{machine_id}_{action}"):
            result = safe_post(f"/api/fleet/machines/{machine_id}/infra/colima/{action}")
            if result.get("error"):
                st.error(result["error"])
            else:
                st.success(
                    f"machine={result.get('machine_id', machine_id)} action={action} mode={result.get('mode', 'unknown')} status={result.get('status')}"
                )

    data = safe_get(f"/api/fleet/machines/{machine_id}/infra/colima")
    if data.get("error"):
        st.error(data["error"])
        return

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Machine", machine_id)
    col2.metric("Mode", data.get("mode", "unknown"))
    col3.metric("Colima Running", "Yes" if data.get("colima", {}).get("running") else "No")
    col4.metric("Docker Available", "Yes" if data.get("docker", {}).get("available") else "No")

    st.markdown("### Colima")
    st.json(data.get("colima", {}))

    st.markdown("### Docker")
    st.json(data.get("docker", {}))

    containers = data.get("containers", [])
    if containers:
        st.markdown("### Containers")
        st.dataframe(pd.DataFrame(containers), use_container_width=True, hide_index=True)

    oc_containers = data.get("openclaw_containers", [])
    if oc_containers:
        st.markdown("### OpenClaw Containers")
        st.dataframe(pd.DataFrame(oc_containers), use_container_width=True, hide_index=True)


inject_styles()
maybe_auto_refresh()

with st.sidebar:
    st.title("🛰️ OpenClaw Fleet")
    st.caption("纯 OpenClaw 多机控制台第五阶段")
    page = st.radio("导航", ["Status", "Chat", "Machines", "Infra"], label_visibility="collapsed")
    st.markdown("---")
    st.caption(f"API: {API_BASE}")
    st.caption(f"Auto refresh target: {AUTO_REFRESH_SECONDS}s")
    auto_refresh = st.toggle("自动刷新", value=st.session_state.get("fleet_auto_refresh", True))
    st.session_state["fleet_auto_refresh"] = auto_refresh
    st.caption(datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    if st.button("手动刷新", use_container_width=True):
        st.session_state["fleet_last_refresh_ts"] = time.time()
        st.rerun()

if page == "Status":
    render_status_page()
elif page == "Chat":
    render_chat_page()
elif page == "Machines":
    render_machines_page()
else:
    render_infra_page()
