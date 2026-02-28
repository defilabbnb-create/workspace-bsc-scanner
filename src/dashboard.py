"""BSC 智能合约扫描仪表盘 - 暗黑赛博朋克风格"""
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import json
import csv
import io
import re
from datetime import datetime
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.db import Database
from src.scanner import Scanner
from src.report import ReportGenerator

# ============ 页面配置 ============
st.set_page_config(
    page_title="BSC Scanner",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ============ 赛博朋克主题 CSS ============
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;700&family=Inter:wght@400;600;700&display=swap');

/* 全局暗黑背景 */
.stApp {
    background: linear-gradient(180deg, #0a0e17 0%, #0d1321 50%, #0a0e17 100%);
    color: #e0e6ed;
}

/* 隐藏默认 header */
header[data-testid="stHeader"] {
    background: transparent;
}

/* 主标题 */
.cyber-title {
    font-family: 'JetBrains Mono', monospace;
    font-size: 2.2rem;
    font-weight: 700;
    background: linear-gradient(90deg, #00ff88, #00d4ff);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    text-align: center;
    padding: 1rem 0 0.5rem;
    letter-spacing: 2px;
}

.cyber-subtitle {
    font-family: 'Inter', sans-serif;
    color: #5a6a7a;
    text-align: center;
    font-size: 0.9rem;
    margin-bottom: 1.5rem;
}

/* 指标卡片 */
.metric-card {
    background: linear-gradient(135deg, #111827 0%, #1a2332 100%);
    border: 1px solid #1e3a5f;
    border-radius: 12px;
    padding: 1.2rem;
    text-align: center;
    transition: all 0.3s ease;
    box-shadow: 0 4px 15px rgba(0, 0, 0, 0.3);
}
.metric-card:hover {
    border-color: #00ff88;
    box-shadow: 0 4px 20px rgba(0, 255, 136, 0.15);
}
.metric-value {
    font-family: 'JetBrains Mono', monospace;
    font-size: 2.5rem;
    font-weight: 700;
    color: #00ff88;
    line-height: 1.2;
}
.metric-value.danger { color: #ff4757; }
.metric-value.warning { color: #ffa502; }
.metric-value.info { color: #00d4ff; }
.metric-label {
    font-family: 'Inter', sans-serif;
    color: #5a6a7a;
    font-size: 0.85rem;
    margin-top: 0.3rem;
    text-transform: uppercase;
    letter-spacing: 1px;
}

/* 扫描结果行 */
.scan-row {
    background: #111827;
    border: 1px solid #1e2d3d;
    border-radius: 8px;
    padding: 0.8rem 1rem;
    margin: 0.4rem 0;
    display: flex;
    align-items: center;
    justify-content: space-between;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.85rem;
}
.scan-row:hover { border-color: #00d4ff; }
.scan-row .addr { color: #00d4ff; }
.scan-row .score-safe { color: #00ff88; }
.scan-row .score-warn { color: #ffa502; }
.scan-row .score-danger { color: #ff4757; }

/* 状态指示灯 */
.status-dot {
    display: inline-block;
    width: 8px;
    height: 8px;
    border-radius: 50%;
    margin-right: 6px;
    animation: pulse 2s infinite;
}
.status-dot.green { background: #00ff88; box-shadow: 0 0 8px #00ff88; }
.status-dot.red { background: #ff4757; box-shadow: 0 0 8px #ff4757; }
.status-dot.yellow { background: #ffa502; box-shadow: 0 0 8px #ffa502; }

@keyframes pulse {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.5; }
}

/* Tab 样式 */
.stTabs [data-baseweb="tab-list"] {
    gap: 8px;
    background: transparent;
}
.stTabs [data-baseweb="tab"] {
    background: #111827;
    border: 1px solid #1e3a5f;
    border-radius: 8px;
    color: #5a6a7a;
    font-family: 'JetBrains Mono', monospace;
}
.stTabs [aria-selected="true"] {
    background: linear-gradient(135deg, #0d2137 0%, #1a3a5c 100%);
    border-color: #00d4ff;
    color: #00d4ff;
}

/* 按钮 */
.stButton > button {
    background: linear-gradient(135deg, #00ff88 0%, #00d4ff 100%);
    color: #0a0e17;
    font-weight: 700;
    border: none;
    border-radius: 8px;
    font-family: 'JetBrains Mono', monospace;
    letter-spacing: 1px;
}
.stButton > button:hover {
    background: linear-gradient(135deg, #00d4ff 0%, #00ff88 100%);
    box-shadow: 0 0 20px rgba(0, 255, 136, 0.3);
}

/* 输入框 */
.stTextArea textarea, .stTextInput input {
    background: #111827 !important;
    border: 1px solid #1e3a5f !important;
    color: #e0e6ed !important;
    font-family: 'JetBrains Mono', monospace !important;
    border-radius: 8px !important;
}
.stTextArea textarea:focus, .stTextInput input:focus {
    border-color: #00d4ff !important;
    box-shadow: 0 0 10px rgba(0, 212, 255, 0.2) !important;
}

/* 表格 */
.stDataFrame { border-radius: 8px; overflow: hidden; }

/* Expander */
.streamlit-expanderHeader {
    background: #111827;
    border: 1px solid #1e3a5f;
    border-radius: 8px;
    font-family: 'JetBrains Mono', monospace;
}

/* 滚动条 */
::-webkit-scrollbar { width: 6px; }
::-webkit-scrollbar-track { background: #0a0e17; }
::-webkit-scrollbar-thumb { background: #1e3a5f; border-radius: 3px; }
::-webkit-scrollbar-thumb:hover { background: #00d4ff; }

/* Plotly 图表背景透明 */
.js-plotly-plot .plotly .main-svg { background: transparent !important; }
</style>
""", unsafe_allow_html=True)

# ============ 颜色常量 ============
COLORS = {
    "neon_green": "#00ff88",
    "neon_blue": "#00d4ff",
    "neon_red": "#ff4757",
    "neon_yellow": "#ffa502",
    "neon_purple": "#a855f7",
    "bg_dark": "#0a0e17",
    "bg_card": "#111827",
    "border": "#1e3a5f",
    "text_dim": "#5a6a7a",
}

SEV_COLORS = {
    "critical": "#ff4757",
    "high": "#ff6b35",
    "medium": "#ffa502",
    "low": "#00d4ff",
    "informational": "#5a6a7a",
    "safe": "#00ff88",
}

SEV_ICON = {"critical": "🔴", "high": "🟠", "medium": "🟡", "low": "🔵", "informational": "⚪"}

ATTACK_VECTORS = {
    "reentrancy": {
        "desc": "重入攻击：在外部调用返回前重复进入函数，反复提取资金",
        "exploit": "contract Attack { receive() { target.withdraw(); } }",
    },
    "tx_origin": {
        "desc": "tx.origin 钓鱼：诱导 owner 调用恶意合约冒充身份",
        "exploit": "function bait() { target.transferOwnership(this); }",
    },
    "bytecode_selfdestruct": {
        "desc": "合约可被销毁：SELFDESTRUCT 清空代码和余额",
        "exploit": "检查 selfdestruct 是否有 onlyOwner 保护",
    },
    "bytecode_delegatecall": {
        "desc": "代理合约风险：DELEGATECALL 可被恶意实现劫持",
        "exploit": "替换 implementation 为恶意合约窃取资金",
    },
    "unchecked_call": {
        "desc": "未检查外部调用返回值：call 失败时不 revert",
        "exploit": "让 receive() revert 导致转账静默失败",
    },
    "access_control": {
        "desc": "权限控制缺失：关键函数无 onlyOwner 检查",
        "exploit": "直接调用 setFee(9999) 或 mint(attacker, 1e18)",
    },
    "integer_overflow": {
        "desc": "整数溢出：Solidity <0.8.0 无自动溢出检查",
        "exploit": "传入极大值使余额溢出为极大值",
    },
}


# ============ 工具函数 ============
def get_db():
    if "db" not in st.session_state:
        st.session_state.db = Database()
    return st.session_state.db

def get_scanner():
    if "scanner" not in st.session_state:
        st.session_state.scanner = Scanner()
    return st.session_state.scanner

def parse_addresses(text: str) -> list[str]:
    return list(set(re.findall(r'0x[a-fA-F0-9]{40}', text)))

def metric_card(label: str, value, color: str = "neon_green"):
    color_class = {"neon_green": "", "neon_red": "danger", "neon_yellow": "warning", "neon_blue": "info"}
    cls = color_class.get(color, "")
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-value {cls}">{value}</div>
        <div class="metric-label">{label}</div>
    </div>
    """, unsafe_allow_html=True)


def build_vuln_export(reports: list[dict]) -> list[dict]:
    rows = []
    for r in reports:
        if r.get("risk_score", 0) < 50:
            continue
        for f in r.get("findings", []):
            if f.get("severity") not in ("critical", "high"):
                continue
            rule = f.get("rule_id", "")
            attack = ATTACK_VECTORS.get(rule, {})
            rows.append({
                "address": r.get("address", ""),
                "risk_score": r.get("risk_score", 0),
                "vuln_type": rule,
                "severity": f.get("severity", ""),
                "description": f.get("description", ""),
                "line": f.get("line", ""),
                "attack_vector": attack.get("desc", ""),
                "exploit_template": attack.get("exploit", ""),
            })
    return rows


# ============ Plotly 图表 ============
def make_risk_gauge(score: float, title: str = "风险评分"):
    color = COLORS["neon_green"] if score < 30 else COLORS["neon_yellow"] if score < 60 else COLORS["neon_red"]
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=score,
        number={"font": {"size": 48, "color": color, "family": "JetBrains Mono"}},
        title={"text": title, "font": {"size": 14, "color": COLORS["text_dim"]}},
        gauge={
            "axis": {"range": [0, 100], "tickcolor": COLORS["text_dim"],
                     "tickfont": {"color": COLORS["text_dim"]}},
            "bar": {"color": color, "thickness": 0.3},
            "bgcolor": COLORS["bg_card"],
            "bordercolor": COLORS["border"],
            "steps": [
                {"range": [0, 30], "color": "rgba(0,255,136,0.1)"},
                {"range": [30, 60], "color": "rgba(255,165,2,0.1)"},
                {"range": [60, 100], "color": "rgba(255,71,87,0.1)"},
            ],
            "threshold": {"line": {"color": color, "width": 3}, "thickness": 0.8, "value": score},
        },
    ))
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        height=220, margin=dict(l=20, r=20, t=40, b=10),
    )
    return fig


def make_risk_distribution(stats: dict):
    d = stats.get("risk_dist", {})
    labels = ["Critical", "High", "Medium", "Low", "Safe"]
    values = [d.get("critical", 0), d.get("high", 0), d.get("medium", 0), d.get("low", 0), d.get("safe", 0)]
    colors = [SEV_COLORS["critical"], SEV_COLORS["high"], SEV_COLORS["medium"],
              SEV_COLORS["low"], SEV_COLORS["safe"]]

    fig = go.Figure(go.Bar(
        x=labels, y=values,
        marker=dict(color=colors, line=dict(width=0)),
        text=values, textposition="outside",
        textfont=dict(color="#e0e6ed", family="JetBrains Mono", size=14),
    ))
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(color=COLORS["text_dim"], gridcolor="rgba(30,58,95,0.3)"),
        yaxis=dict(color=COLORS["text_dim"], gridcolor="rgba(30,58,95,0.3)"),
        height=300, margin=dict(l=40, r=20, t=20, b=40),
        font=dict(family="JetBrains Mono"),
    )
    return fig


def make_severity_donut(findings: list[dict]):
    sev_count = {"critical": 0, "high": 0, "medium": 0, "low": 0, "informational": 0}
    for f in findings:
        s = f.get("severity", "informational")
        sev_count[s] = sev_count.get(s, 0) + 1

    labels = [k.upper() for k, v in sev_count.items() if v > 0]
    values = [v for v in sev_count.values() if v > 0]
    colors = [SEV_COLORS.get(k, "#5a6a7a") for k, v in sev_count.items() if v > 0]

    if not values:
        return None

    fig = go.Figure(go.Pie(
        labels=labels, values=values,
        hole=0.6,
        marker=dict(colors=colors, line=dict(color=COLORS["bg_dark"], width=2)),
        textfont=dict(color="#e0e6ed", family="JetBrains Mono", size=12),
        textinfo="label+value",
    ))
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        height=280, margin=dict(l=10, r=10, t=10, b=10),
        showlegend=False,
        font=dict(family="JetBrains Mono"),
    )
    return fig


def make_timeline_chart(results: list[dict]):
    if not results:
        return None
    scores = [r.get("risk_score", 0) for r in results]
    addrs = [r.get("address", "?")[:10] + "..." for r in results]
    colors = [COLORS["neon_green"] if s < 30 else COLORS["neon_yellow"] if s < 60 else COLORS["neon_red"] for s in scores]

    fig = go.Figure(go.Scatter(
        x=list(range(len(scores))), y=scores,
        mode="lines+markers",
        line=dict(color=COLORS["neon_blue"], width=2),
        marker=dict(color=colors, size=10, line=dict(color=COLORS["bg_dark"], width=1)),
        text=addrs, hovertemplate="%{text}<br>Risk: %{y}<extra></extra>",
    ))
    fig.add_hline(y=50, line_dash="dash", line_color=COLORS["neon_red"], opacity=0.5,
                  annotation_text="HIGH RISK", annotation_font_color=COLORS["neon_red"])
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(title="Scan #", color=COLORS["text_dim"], gridcolor="rgba(30,58,95,0.2)"),
        yaxis=dict(title="Risk Score", color=COLORS["text_dim"], gridcolor="rgba(30,58,95,0.2)", range=[0, 105]),
        height=300, margin=dict(l=50, r=20, t=20, b=40),
        font=dict(family="JetBrains Mono"),
    )
    return fig


# ============ 页面渲染 ============
def render_overview():
    """总览仪表盘"""
    stats = get_db().get_stats()

    # 指标卡片
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        metric_card("总扫描", stats["total"], "neon_blue")
    with c2:
        metric_card("高危合约", stats["high_risk"], "neon_red")
    with c3:
        metric_card("平均风险分", f"{stats['avg_risk']:.1f}", "neon_yellow")
    with c4:
        safe = stats["total"] - stats["high_risk"]
        metric_card("安全合约", safe, "neon_green")

    st.markdown("<br>", unsafe_allow_html=True)

    if stats["total"] == 0:
        st.markdown("""
        <div style="text-align:center; padding:3rem; color:#5a6a7a;">
            <div style="font-size:3rem;">🛡️</div>
            <div style="font-family:'JetBrains Mono'; font-size:1.1rem; margin-top:1rem;">
                NO SCAN DATA YET
            </div>
            <div style="font-size:0.85rem; margin-top:0.5rem;">
                前往「批量扫描」开始分析合约
            </div>
        </div>
        """, unsafe_allow_html=True)
        return

    # 图表区
    col1, col2 = st.columns([1.2, 1])
    with col1:
        st.markdown("##### 📊 风险分布")
        st.plotly_chart(make_risk_distribution(stats), use_container_width=True, config={"displayModeBar": False})
    with col2:
        st.markdown("##### 🎯 平均风险")
        st.plotly_chart(make_risk_gauge(stats["avg_risk"]), use_container_width=True, config={"displayModeBar": False})

    # 排行榜
    st.markdown("##### 🏆 风险排行榜")
    leaderboard = get_db().get_leaderboard(10)
    if leaderboard:
        for i, item in enumerate(leaderboard):
            score = item.get("risk_score", 0)
            addr = item.get("address", "?")
            level = item.get("risk_level", "?")
            score_cls = "score-safe" if score < 30 else "score-warn" if score < 60 else "score-danger"
            rank_icon = ["🥇", "🥈", "🥉"][i] if i < 3 else f"#{i+1}"
            st.markdown(f"""
            <div class="scan-row">
                <span>{rank_icon}</span>
                <span class="addr">{addr[:20]}...{addr[-8:]}</span>
                <span class="{score_cls}">{score}/100 ({level})</span>
            </div>
            """, unsafe_allow_html=True)


def render_batch_scan():
    """批量扫描"""
    col1, col2 = st.columns([3, 1])
    with col1:
        addr_text = st.text_area(
            "粘贴合约地址（每行一个，或逗号分隔）",
            height=150,
            placeholder="0x55d398326f99059ff775485246999027b3197955\n0xe9e7cea3dedca5984780bafc599bd69add087d56",
        )
    with col2:
        uploaded = st.file_uploader("上传地址文件", type=["txt", "csv"])
        use_ai = st.checkbox("🤖 AI 深度审计", value=True, help="启用本地 Qwen 分析（~30s/个）")

    addresses = []
    if addr_text.strip():
        addresses = parse_addresses(addr_text)
    if uploaded:
        content = uploaded.read().decode("utf-8")
        addresses += parse_addresses(content)
    addresses = list(set(addresses))

    if addresses:
        st.markdown(f"""
        <div style="background:#111827; border:1px solid #1e3a5f; border-radius:8px; padding:0.6rem 1rem;
                    font-family:'JetBrains Mono'; color:#00d4ff; font-size:0.85rem;">
            <span class="status-dot green"></span> 识别到 <b>{len(addresses)}</b> 个合约地址
        </div>
        """, unsafe_allow_html=True)

    col1, col2 = st.columns(2)
    scan_btn = col1.button("⚡ 开始扫描", type="primary", disabled=not addresses)
    stop_btn = col2.button("⏹️ 停止")

    if scan_btn and addresses:
        scanner = get_scanner()
        results = []
        progress = st.progress(0, text="初始化扫描引擎...")

        for i, addr in enumerate(addresses):
            if stop_btn:
                st.warning("扫描已停止")
                break
            progress.progress((i + 1) / len(addresses), text=f"⚡ {i+1}/{len(addresses)}: {addr[:16]}...")
            try:
                report = scanner.scan(addr, use_ai=use_ai, save=True)
                results.append(report)
            except Exception as e:
                results.append({"address": addr, "error": str(e), "risk_score": 0, "findings": []})

        progress.progress(1.0, text="✅ 扫描完成!")
        st.session_state["batch_results"] = results
        st.rerun()

    if "batch_results" in st.session_state:
        render_batch_results(st.session_state["batch_results"])


def render_batch_results(results: list[dict]):
    """批量扫描结果"""
    st.markdown("<br>", unsafe_allow_html=True)

    high_risk = [r for r in results if r.get("risk_score", 0) >= 50]
    errors = [r for r in results if "error" in r]

    # 指标
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        metric_card("已扫描", len(results), "neon_blue")
    with c2:
        metric_card("高危", len(high_risk), "neon_red")
    with c3:
        metric_card("安全", len(results) - len(high_risk) - len(errors), "neon_green")
    with c4:
        metric_card("失败", len(errors), "neon_yellow")

    st.markdown("<br>", unsafe_allow_html=True)

    # 图表
    col1, col2 = st.columns(2)
    with col1:
        timeline = make_timeline_chart(results)
        if timeline:
            st.markdown("##### 📈 风险趋势")
            st.plotly_chart(timeline, use_container_width=True, config={"displayModeBar": False})
    with col2:
        all_findings = []
        for r in results:
            all_findings.extend(r.get("findings", []))
        donut = make_severity_donut(all_findings)
        if donut:
            st.markdown("##### 🎯 漏洞严重度分布")
            st.plotly_chart(donut, use_container_width=True, config={"displayModeBar": False})

    # 结果表
    st.markdown("##### 📋 扫描结果")
    rows = []
    for r in results:
        score = r.get("risk_score", 0)
        rows.append({
            "地址": r.get("address", "?"),
            "评分": score,
            "等级": r.get("risk_level", r.get("error", "ERROR")),
            "发现数": len(r.get("findings", [])),
            "高危": len([f for f in r.get("findings", []) if f.get("severity") in ("critical", "high")]),
        })
    df = pd.DataFrame(rows).sort_values("评分", ascending=False)
    st.dataframe(df, use_container_width=True, hide_index=True)

    # 高危详情
    if high_risk:
        st.markdown("##### ⚠️ 高危合约详情")
        for r in sorted(high_risk, key=lambda x: x.get("risk_score", 0), reverse=True):
            addr = r.get("address", "?")
            score = r.get("risk_score", 0)
            with st.expander(f"🔴 {addr[:16]}...{addr[-8:]} — {score}/100"):
                # 风险仪表
                st.plotly_chart(make_risk_gauge(score, addr[:16] + "..."),
                                use_container_width=True, config={"displayModeBar": False})
                for f in r.get("findings", []):
                    if f.get("severity") not in ("critical", "high"):
                        continue
                    icon = SEV_ICON.get(f.get("severity", ""), "⚪")
                    st.markdown(f"**{icon} [{f['severity'].upper()}] {f.get('rule_id', '')}**")
                    st.write(f.get("description", ""))
                    if f.get("line"):
                        st.write(f"📍 行号: {f['line']}")
                    if f.get("code"):
                        st.code(f["code"], language="solidity")
                    rule = f.get("rule_id", "")
                    attack = ATTACK_VECTORS.get(rule)
                    if attack:
                        st.warning(f"🗡️ {attack['desc']}")
                    if f.get("recommendation"):
                        st.info(f"💡 {f['recommendation']}")
                    st.divider()

    # 导出
    render_export(results)


def render_export(results: list[dict]):
    """导出"""
    st.markdown("##### 📥 导出数据")
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    col1, col2, col3 = st.columns(3)

    with col1:
        all_json = json.dumps(results, indent=2, ensure_ascii=False)
        st.download_button("📥 全部 JSON", all_json, f"scan_{ts}.json", "application/json")

    with col2:
        vuln_rows = build_vuln_export(results)
        if vuln_rows:
            buf = io.StringIO()
            writer = csv.DictWriter(buf, fieldnames=vuln_rows[0].keys())
            writer.writeheader()
            writer.writerows(vuln_rows)
            st.download_button(f"📥 高危漏洞 CSV ({len(vuln_rows)})", buf.getvalue(), f"vulns_{ts}.csv", "text/csv")
        else:
            st.button("无高危漏洞", disabled=True)

    with col3:
        high_addrs = [r["address"] for r in results if r.get("risk_score", 0) >= 50]
        if high_addrs:
            st.download_button(f"📥 高危地址 TXT ({len(high_addrs)})", "\n".join(high_addrs),
                               f"addrs_{ts}.txt", "text/plain")
        else:
            st.button("无高危地址", disabled=True)


# ============ 主入口 ============
def main():
    st.markdown('<div class="cyber-title">🛡️ BSC SCANNER</div>', unsafe_allow_html=True)
    st.markdown('<div class="cyber-subtitle">Smart Contract Security Analysis Engine</div>', unsafe_allow_html=True)

    tab1, tab2 = st.tabs(["📊 OVERVIEW", "⚡ BATCH SCAN"])
    with tab1:
        render_overview()
    with tab2:
        render_batch_scan()


if __name__ == "__main__":
    main()
