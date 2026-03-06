"""
Dashboard 共享模块 - 统一数据加载、样式、渲染逻辑
"""
import streamlit as st
import plotly.graph_objects as go
from datetime import datetime
from typing import Dict, List, Optional, Any
from pathlib import Path


# ============================================================
# 页面配置
# ============================================================

def configure_page(title: str = "BSC Security Scanner", icon: str = "⚡", layout: str = "wide"):
    """统一的页面配置"""
    st.set_page_config(
        page_title=title,
        page_icon=icon,
        layout=layout,
        initial_sidebar_state="expanded"
    )


# ============================================================
# CSS 样式
# ============================================================

CYBERPUNK_CSS = """
<style>
    @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;700&family=Space+Grotesk:wght@400;600;700&display=swap');

    * {
        font-family: 'Space Grotesk', 'JetBrains Mono', monospace;
    }

    /* 主背景 - 矩阵风格 */
    .stApp {
        background: linear-gradient(135deg, #0a0e27 0%, #16213e 50%, #0f3460 100%);
        background-attachment: fixed;
    }

    /* 矩阵雨效果 */
    .stApp::before {
        content: '';
        position: fixed;
        top: 0;
        left: 0;
        width: 100%;
        height: 100%;
        background-image:
            repeating-linear-gradient(0deg, transparent, transparent 2px, rgba(0, 255, 65, 0.03) 2px, rgba(0, 255, 65, 0.03) 4px),
            repeating-linear-gradient(90deg, transparent, transparent 2px, rgba(0, 255, 65, 0.03) 2px, rgba(0, 255, 65, 0.03) 4px);
        pointer-events: none;
        z-index: 0;
    }

    /* 霓虹标题 */
    h1, h2, h3 {
        color: #00ff41;
        text-shadow: 0 0 10px #00ff41, 0 0 20px #00ff41;
        font-weight: 700;
        letter-spacing: 2px;
    }

    /* 指标卡片 - 赛博朋克风格 */
    .metric-card {
        background: linear-gradient(135deg, rgba(15, 52, 96, 0.8) 0%, rgba(22, 33, 62, 0.9) 100%);
        border: 2px solid #00ff41;
        border-radius: 12px;
        padding: 1.5rem;
        box-shadow:
            0 0 20px rgba(0, 255, 65, 0.3),
            inset 0 0 20px rgba(0, 255, 65, 0.1);
        backdrop-filter: blur(10px);
        transition: all 0.3s ease;
        position: relative;
        overflow: hidden;
    }

    .metric-card:hover {
        border-color: #ff0080;
        box-shadow:
            0 0 30px rgba(255, 0, 128, 0.5),
            inset 0 0 30px rgba(255, 0, 128, 0.2);
        transform: translateY(-5px);
    }

    /* 关键目标卡片 */
    .critical-card {
        background: linear-gradient(135deg, #ff0844 0%, #ff6b6b 100%);
        padding: 20px;
        border-radius: 12px;
        color: white;
        margin: 10px 0;
        border: 2px solid #ff0844;
        box-shadow: 0 0 30px rgba(255, 8, 68, 0.3);
    }

    /* 高价值目标卡片 */
    .high-card {
        background: linear-gradient(135deg, #ff6b35 0%, #f7931e 100%);
        padding: 20px;
        border-radius: 12px;
        color: white;
        margin: 10px 0;
        border: 2px solid #ff6b35;
        box-shadow: 0 0 20px rgba(255, 107, 53, 0.3);
    }

    /* 中等目标卡片 */
    .medium-card {
        background: linear-gradient(135deg, #4ecdc4 0%, #44a08d 100%);
        padding: 20px;
        border-radius: 12px;
        color: white;
        margin: 10px 0;
        border: 2px solid #4ecdc4;
    }

    /* 按钮 - 霓虹效果 */
    .stButton>button {
        background: linear-gradient(135deg, #00ff41 0%, #00d9ff 100%);
        color: #0a0e27;
        border: none;
        border-radius: 8px;
        padding: 0.75rem 2rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.1em;
        box-shadow: 0 0 20px rgba(0, 255, 65, 0.5);
        transition: all 0.3s ease;
    }

    .stButton>button:hover {
        background: linear-gradient(135deg, #ff0080 0%, #ff6b35 100%);
        box-shadow: 0 0 30px rgba(255, 0, 128, 0.8);
        transform: scale(1.05);
    }

    /* 警告框 */
    .alert-danger {
        background: rgba(239, 68, 68, 0.2);
        border-left: 4px solid #ef4444;
        padding: 1rem;
        border-radius: 8px;
        color: #fca5a5;
        box-shadow: 0 0 20px rgba(239, 68, 68, 0.3);
    }

    .alert-warning {
        background: rgba(251, 191, 36, 0.2);
        border-left: 4px solid #fbbf24;
        padding: 1rem;
        border-radius: 8px;
        color: #fde68a;
        box-shadow: 0 0 20px rgba(251, 191, 36, 0.3);
    }

    .alert-success {
        background: rgba(16, 185, 129, 0.2);
        border-left: 4px solid #10b981;
        padding: 1rem;
        border-radius: 8px;
        color: #6ee7b7;
        box-shadow: 0 0 20px rgba(16, 185, 129, 0.3);
    }

    /* 滚动条 */
    ::-webkit-scrollbar {
        width: 10px;
        height: 10px;
    }

    ::-webkit-scrollbar-track {
        background: rgba(10, 14, 39, 0.5);
    }

    ::-webkit-scrollbar-thumb {
        background: linear-gradient(135deg, #00ff41 0%, #00d9ff 100%);
        border-radius: 5px;
    }

    ::-webkit-scrollbar-thumb:hover {
        background: linear-gradient(135deg, #ff0080 0%, #ff6b35 100%);
    }

    /* 脉冲动画 */
    @keyframes pulse {
        0%, 100% { opacity: 1; }
        50% { opacity: 0.5; }
    }

    .pulse {
        animation: pulse 2s ease-in-out infinite;
    }
</style>
"""


def apply_cyberpunk_theme():
    """应用赛博朋克主题"""
    st.markdown(CYBERPUNK_CSS, unsafe_allow_html=True)


# ============================================================
# 风险等级判断
# ============================================================

def get_risk_level(risk_score: float) -> str:
    """根据风险分数返回风险等级"""
    if risk_score >= 80:
        return "CRITICAL"
    elif risk_score >= 60:
        return "HIGH"
    elif risk_score >= 40:
        return "MEDIUM"
    elif risk_score >= 20:
        return "LOW"
    else:
        return "SAFE"


def get_risk_color(risk_score: float) -> str:
    """根据风险分数返回颜色"""
    if risk_score >= 80:
        return "#ef4444"  # 红色
    elif risk_score >= 60:
        return "#ff6b35"  # 橙色
    elif risk_score >= 40:
        return "#fbbf24"  # 黄色
    elif risk_score >= 20:
        return "#10b981"  # 绿色
    else:
        return "#00d9ff"  # 蓝色


def get_risk_emoji(risk_score: float) -> str:
    """根据风险分数返回表情符号"""
    if risk_score >= 80:
        return "🔴"
    elif risk_score >= 60:
        return "🟠"
    elif risk_score >= 40:
        return "🟡"
    elif risk_score >= 20:
        return "🟢"
    else:
        return "🔵"


# ============================================================
# 指标卡片渲染
# ============================================================

def render_metric_card(value: Any, label: str, color: str = "#00ff41") -> str:
    """渲染指标卡片 HTML"""
    return f"""
    <div class='metric-card'>
        <div style='color:{color};font-size:2.5rem;font-weight:700;'>{value}</div>
        <div style='color:#00d9ff;font-size:0.875rem;text-transform:uppercase;'>{label}</div>
    </div>
    """


def render_target_card(target: Dict, card_class: str = "metric-card") -> str:
    """渲染目标卡片 HTML"""
    return f"""
    <div class='{card_class}'>
        <h3>{target.get('name', 'Unknown')}</h3>
        <code>{target.get('address', '')}</code>
        <p><strong>优先级:</strong> {target.get('priority', 'UNKNOWN')}</p>
        <p><strong>资金池:</strong> ${target.get('value', 0):,}</p>
    </div>
    """


# ============================================================
# Plotly 图表主题
# ============================================================

def get_plotly_dark_theme() -> Dict:
    """返回 Plotly 暗黑主题配置"""
    return {
        "template": "plotly_dark",
        "paper_bgcolor": "rgba(15, 52, 96, 0.3)",
        "plot_bgcolor": "rgba(15, 52, 96, 0.3)",
        "font": {
            "color": "#00ff41",
            "family": "Space Grotesk, JetBrains Mono, monospace"
        },
        "xaxis": {"gridcolor": "rgba(0, 255, 65, 0.2)"},
        "yaxis": {"gridcolor": "rgba(0, 255, 65, 0.2)"}
    }


def create_risk_pie_chart(risk_distribution: Dict) -> go.Figure:
    """创建风险分布饼图"""
    labels = ["严重", "高", "中", "低", "安全"]
    values = [
        risk_distribution.get("critical", 0),
        risk_distribution.get("high", 0),
        risk_distribution.get("medium", 0),
        risk_distribution.get("low", 0),
        risk_distribution.get("safe", 0)
    ]
    colors = ["#ef4444", "#ff6b35", "#fbbf24", "#10b981", "#00d9ff"]

    fig = go.Figure(data=[go.Pie(
        labels=labels,
        values=values,
        marker=dict(colors=colors, line=dict(color='#00ff41', width=2)),
        textfont=dict(color='#ffffff', size=14, family='JetBrains Mono'),
        hole=0.4
    )])

    fig.update_layout(**get_plotly_dark_theme())
    return fig


# ============================================================
# 数据库统计辅助
# ============================================================

def get_safe_stats(db) -> Dict:
    """安全获取数据库统计，带默认值"""
    try:
        stats = db.get_stats()
        return {
            "total_scans": stats.get("total", 0),
            "high_risk": stats.get("high_risk", 0),
            "avg_risk": stats.get("avg_risk", 0.0),
            "today_scans": stats.get("today_scans", 0),
            "risk_distribution": stats.get("risk_distribution", {
                "critical": 0,
                "high": 0,
                "medium": 0,
                "low": 0,
                "safe": 0
            })
        }
    except Exception as e:
        st.warning(f"获取统计数据失败: {e}")
        return {
            "total_scans": 0,
            "high_risk": 0,
            "avg_risk": 0.0,
            "today_scans": 0,
            "risk_distribution": {
                "critical": 0,
                "high": 0,
                "medium": 0,
                "low": 0,
                "safe": 0
            }
        }


# ============================================================
# 模拟数据生成（用于演示）
# ============================================================

def get_mock_targets() -> List[Dict]:
    """生成模拟攻击目标数据"""
    return [
        {
            "address": "0x1234567890123456789012345678901234567890",
            "name": "SuspiciousVault",
            "type": "Vault",
            "value": 250000,
            "priority": "CRITICAL",
            "vulnerabilities": ["重入攻击", "权限绕过"],
            "poc_status": "✅ 已验证",
            "profit": 3.5,
            "roi": 7000,
            "risk_score": 95,
            "discovered": datetime.now().strftime("%Y-%m-%d %H:%M")
        },
        {
            "address": "0xabcdef0123456789abcdef0123456789abcdef01",
            "name": "WeakStaking",
            "type": "Staking",
            "value": 85000,
            "priority": "HIGH",
            "vulnerabilities": ["整数溢出"],
            "poc_status": "⏳ 测试中",
            "profit": 1.2,
            "roi": 4000,
            "risk_score": 78,
            "discovered": datetime.now().strftime("%Y-%m-%d %H:%M")
        },
        {
            "address": "0x9876543210987654321098765432109876543210",
            "name": "BuggyRouter",
            "type": "DEX",
            "value": 150000,
            "priority": "CRITICAL",
            "vulnerabilities": ["逻辑错误", "未检查返回值"],
            "poc_status": "✅ 已验证",
            "profit": 2.8,
            "roi": 5600,
            "risk_score": 88,
            "discovered": datetime.now().strftime("%Y-%m-%d %H:%M")
        }
    ]


def get_mock_stats() -> Dict:
    """生成模拟统计数据"""
    return {
        "total_targets": 12,
        "critical_targets": 3,
        "total_value": 1250000,
        "verified_pocs": 8,
        "expected_profit": 15.6,
        "scanned": 63,
        "scanned_delta": 8,
        "vulnerabilities": 24,
        "vuln_delta": 5,
        "high_risk": 8,
        "high_risk_delta": 2
    }


# ============================================================
# 通用渲染函数
# ============================================================

def render_sidebar_stats(db):
    """渲染侧边栏统计信息"""
    st.markdown("### 📊 系统状态")
    stats = get_safe_stats(db)

    st.markdown(f"""
    <div class='metric-card'>
        <div style='color:#00ff41;font-size:2rem;font-weight:700;'>{stats['total_scans']:,}</div>
        <div style='color:#00d9ff;font-size:0.875rem;'>累计扫描</div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    st.metric("高危合约", stats["high_risk"])
    st.metric("平均风险", f"{stats['avg_risk']:.1f}")


def render_status_indicators():
    """渲染系统状态指示器"""
    st.markdown("#### 系统状态")

    status_data = {
        "数据库": ("🟢", "正常"),
        "实时监控": ("🟢", "活跃"),
        "漏洞库": ("🟢", "最新"),
    }

    for name, (icon, status) in status_data.items():
        st.markdown(f"{icon} **{name}**: {status}")

