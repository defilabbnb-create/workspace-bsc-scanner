"""纯 OpenClaw Fleet Console 最小页面骨架。

运行方式：
    streamlit run src/openclaw_fleet_console.py --server.port 8510
"""
from __future__ import annotations

import os
from datetime import datetime

import pandas as pd
import requests
import streamlit as st

API_BASE = os.getenv("OPENCLAW_FLEET_API", "http://127.0.0.1:8765")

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
            --accent: #60a5fa;
            --danger: #f87171;
            --success: #34d399;
            --warning: #fbbf24;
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
        response = requests.get(f"{API_BASE}{path}", timeout=6)
        response.raise_for_status()
        return response.json()
    except Exception as exc:
        return {"error": str(exc)}


def safe_post(path: str, payload: dict) -> dict:
    try:
        response = requests.post(f"{API_BASE}{path}", json=payload, timeout=10)
        response.raise_for_status()
        return response.json()
    except Exception as exc:
        return {"error": str(exc)}


def render_status_page() -> None:
    data = safe_get("/api/fleet/machines")
    hero("Fleet Status", "统一查看主机 / 测试机 / 正式机的 OpenClaw 健康状态。")
    if data.get("error"):
        st.error(data["error"])
        return

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Machines", data.get("total", 0))
    col2.metric("Online", data.get("online", 0))
    col3.metric("Degraded", data.get("degraded", 0))
    col4.metric("Offline", data.get("offline", 0))

    machines = data.get("machines", [])
    rows = []
    for item in machines:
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
                "security_warn": item.get("security", {}).get("warn"),
                "security_critical": item.get("security", {}).get("critical"),
                "last_error": item.get("error", {}).get("last_error"),
                "last_seen": item.get("last_seen"),
            }
        )
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    for machine in machines:
        with st.expander(f"{machine.get('machine_name')} · {machine.get('role')} · {machine.get('online_status')}"):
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
            f"<div class='muted'>role={machine.get('role')} · online={machine.get('online_status')} · dashboard={machine.get('gateway', {}).get('dashboard_url')}</div>"
            f"<div class='muted'>model={machine.get('provider', {}).get('model')} · sandbox={machine.get('sandbox', {}).get('status')} · warn={machine.get('security', {}).get('warn')}</div></div>",
            unsafe_allow_html=True,
        )


def render_chat_page() -> None:
    hero("Chat", "从一个页面进入本地 Fleet session，验证多机聊天控制面的最小闭环。")
    agents = safe_get("/api/fleet/machines/local-main/agents")
    sessions = safe_get("/api/fleet/machines/local-main/agents/main/sessions")

    left, middle, right = st.columns([1.1, 1.1, 2.3])
    with left:
        panel("Machines / Agents", "第一版先接本机 local-main。")
        if agents.get("error"):
            st.error(agents["error"])
        else:
            for agent in agents.get("agents", []):
                st.markdown(
                    f"<span class='pill'>local-main</span><span class='pill'>{agent.get('agent_name')}</span><span class='pill'>{agent.get('model')}</span>",
                    unsafe_allow_html=True,
                )

    session_items = sessions.get("sessions", []) if not sessions.get("error") else []
    selected_session = session_items[0]["session_key"] if session_items else "fleet:local:main"

    with middle:
        panel("Sessions", "展示最近 session，后续可扩展成多机切换。")
        if sessions.get("error"):
            st.error(sessions["error"])
        else:
            for item in session_items:
                st.markdown(
                    f"**{item.get('session_key')}**\n\n"
                    f"status={item.get('status')}  \\npreview={item.get('message_preview')}  \\nlast={item.get('last_message_time')}"
                )

    with right:
        panel("Conversation", "发送消息到本地 Fleet session，并显示最小 echo 回复。")
        messages = safe_get(f"/api/fleet/sessions/{selected_session}/messages")
        if messages.get("error"):
            st.error(messages["error"])
        else:
            for msg in messages.get("messages", []):
                role = msg.get("role", "unknown")
                with st.chat_message(role if role in {"user", "assistant", "system"} else "assistant"):
                    st.markdown(msg.get("content", ""))
                    st.caption(msg.get("time", ""))

        user_input = st.chat_input("给 local fleet session 发送一条消息")
        if user_input:
            result = safe_post(
                f"/api/fleet/sessions/{selected_session}/messages",
                {"message": user_input},
            )
            if result.get("error"):
                st.error(result["error"])
            else:
                st.rerun()


inject_styles()

with st.sidebar:
    st.title("🛰️ OpenClaw Fleet")
    st.caption("纯 OpenClaw 多机控制台骨架")
    page = st.radio("导航", ["Status", "Chat", "Machines"], label_visibility="collapsed")
    st.markdown("---")
    st.caption(f"API: {API_BASE}")
    st.caption(datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

if page == "Status":
    render_status_page()
elif page == "Chat":
    render_chat_page()
else:
    render_machines_page()
