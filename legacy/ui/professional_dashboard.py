"""
专业攻击 Dashboard - 暗黑主题 + 实时数据
"""

import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.db import Database
from src.dashboard_common import configure_page, get_mock_targets, get_mock_stats

# 页面配置
configure_page("🎯 BSC Attack Scanner", "🎯")

# 暗黑主题 CSS
st.markdown("""
<style>
    /* 全局暗黑主题 */
    .stApp {
        background: linear-gradient(135deg, #0a0e27 0%, #1a1f3a 100%);
    }
    
    /* 卡片样式 */
    .metric-card {
        background: linear-gradient(135deg, #1e2139 0%, #2a2f4a 100%);
        padding: 25px;
        border-radius: 15px;
        border: 1px solid #3a3f5a;
        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
        margin: 10px 0;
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
    
    /* 标题样式 */
    h1 {
        color: #00ff88;
        text-shadow: 0 0 20px rgba(0, 255, 136, 0.5);
        font-family: 'Courier New', monospace;
    }
    
    h2, h3 {
        color: #00d4ff;
        font-family: 'Courier New', monospace;
    }
    
    /* 按钮样式 */
    .stButton>button {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        border: none;
        border-radius: 8px;
        padding: 10px 20px;
        font-weight: bold;
        transition: all 0.3s;
    }
    
    .stButton>button:hover {
        transform: translateY(-2px);
        box-shadow: 0 5px 20px rgba(102, 126, 234, 0.4);
    }
    
    /* 攻击按钮 */
    .attack-button {
        background: linear-gradient(135deg, #ff0844 0%, #ff6b6b 100%) !important;
        animation: pulse 2s infinite;
    }
    
    @keyframes pulse {
        0%, 100% { box-shadow: 0 0 20px rgba(255, 8, 68, 0.5); }
        50% { box-shadow: 0 0 40px rgba(255, 8, 68, 0.8); }
    }
    
    /* 数据表格 */
    .dataframe {
        background: #1e2139 !important;
        color: #ffffff !important;
        border: 1px solid #3a3f5a !important;
    }
    
    /* 滚动条 */
    ::-webkit-scrollbar {
        width: 10px;
        height: 10px;
    }
    
    ::-webkit-scrollbar-track {
        background: #1e2139;
    }
    
    ::-webkit-scrollbar-thumb {
        background: #667eea;
        border-radius: 5px;
    }
    
    /* 状态指示器 */
    .status-online {
        display: inline-block;
        width: 10px;
        height: 10px;
        background: #00ff88;
        border-radius: 50%;
        animation: blink 1.5s infinite;
    }
    
    @keyframes blink {
        0%, 100% { opacity: 1; }
        50% { opacity: 0.3; }
    }
    
    /* 代码块 */
    code {
        background: #1e2139;
        color: #00ff88;
        padding: 2px 6px;
        border-radius: 4px;
        font-family: 'Courier New', monospace;
    }
</style>
""", unsafe_allow_html=True)


class ProfessionalDashboard:
    def __init__(self):
        self.db = Database()
    
    def run(self):
        """运行 Dashboard"""
        # 顶部标题栏
        col1, col2, col3 = st.columns([2, 1, 1])
        
        with col1:
            st.markdown("""
                <h1>🎯 BSC ATTACK SCANNER</h1>
                <p style='color: #888; font-family: monospace;'>
                    <span class='status-online'></span> SYSTEM ONLINE | 
                    REAL-TIME MONITORING | 
                    AUTO EXPLOIT GENERATION
                </p>
            """, unsafe_allow_html=True)
        
        with col2:
            if st.button("🔄 刷新数据", width="stretch"):
                st.rerun()
        
        with col3:
            if st.button("⚙️ 系统设置", width="stretch"):
                st.info("设置面板开发中...")
        
        st.markdown("---")
        
        # 侧边栏
        with st.sidebar:
            self._render_sidebar()
        
        # 主面板
        tab1, tab2, tab3, tab4, tab5 = st.tabs([
            "🎯 攻击目标",
            "📊 实时监控",
            "💰 资金池分析",
            "🐛 漏洞库",
            "📈 统计分析"
        ])
        
        with tab1:
            self._render_attack_targets()
        
        with tab2:
            self._render_real_time_monitor()
        
        with tab3:
            self._render_fund_analysis()
        
        with tab4:
            self._render_vulnerability_db()
        
        with tab5:
            self._render_statistics()
    
    def _render_sidebar(self):
        """渲染侧边栏"""
        st.markdown("### 🎛️ 控制面板")
        
        # 系统状态
        st.markdown("#### 系统状态")
        
        status_data = {
            "122B 模型": ("🟢", "运行中"),
            "9B 模型": ("🟢", "运行中"),
            "实时监控": ("🟢", "活跃"),
            "漏洞库": ("🟢", "最新"),
            "数据库": ("🟢", "正常")
        }
        
        for name, (icon, status) in status_data.items():
            st.markdown(f"{icon} **{name}**: {status}")
        
        st.markdown("---")
        
        # 快速操作
        st.markdown("#### ⚡ 快速操作")
        
        if st.button("🔍 扫描新合约", width="stretch"):
            st.info("请在主面板输入合约地址")
        
        if st.button("📥 更新漏洞库", width="stretch"):
            with st.spinner("更新中..."):
                st.success("漏洞库已更新")
        
        if st.button("🗄️ 索引历史合约", width="stretch"):
            st.info("历史索引功能开发中...")
        
        st.markdown("---")
        
        # 过滤器
        st.markdown("#### 🔧 过滤器")
        
        min_value = st.number_input(
            "最小资金池 ($)",
            min_value=0,
            value=1000,
            step=1000
        )
        
        priority = st.multiselect(
            "优先级",
            ["CRITICAL", "HIGH", "MEDIUM", "LOW"],
            default=["CRITICAL", "HIGH"]
        )
        
        risk_level = st.multiselect(
            "风险等级",
            ["CRITICAL", "HIGH", "MEDIUM", "LOW", "SAFE"],
            default=["CRITICAL", "HIGH"]
        )
        
        st.markdown("---")
        
        # 统计信息
        st.markdown("#### 📊 今日统计")
        
        stats = get_mock_stats()
        
        st.metric("扫描合约", stats["scanned"], f"+{stats['scanned_delta']}")
        st.metric("发现漏洞", stats["vulnerabilities"], f"+{stats['vuln_delta']}")
        st.metric("高危目标", stats["high_risk"], f"+{stats['high_risk_delta']}")
    
    def _render_attack_targets(self):
        """渲染攻击目标"""
        st.markdown("## 🎯 待攻击目标列表")
        
        # 搜索栏
        col1, col2, col3 = st.columns([3, 1, 1])
        
        with col1:
            search = st.text_input("🔍 搜索合约地址", placeholder="0x...")
        
        with col2:
            sort_by = st.selectbox("排序", ["资金池", "ROI", "风险分数", "时间"])
        
        with col3:
            view_mode = st.selectbox("视图", ["卡片", "表格"])
        
        # 模拟数据
        targets = get_mock_targets()
        
        if view_mode == "卡片":
            # 卡片视图
            for target in targets:
                self._render_target_card(target)
        else:
            # 表格视图
            df = pd.DataFrame(targets)
            st.dataframe(df, width="stretch")
    
    def _render_target_card(self, target: dict):
        """渲染目标卡片"""
        priority = target["priority"]
        
        if priority == "CRITICAL":
            card_class = "critical-card"
            icon = "🔴"
        elif priority == "HIGH":
            card_class = "high-card"
            icon = "🟠"
        else:
            card_class = "medium-card"
            icon = "🟡"
        
        with st.container():
            col1, col2, col3, col4 = st.columns([2, 2, 2, 1])
            
            with col1:
                st.markdown(f"### {icon} {target['name']}")
                st.code(target['address'])
                st.markdown(f"**类型**: {target['type']}")
                st.markdown(f"**漏洞**: {', '.join(target['vulnerabilities'])}")
            
            with col2:
                st.metric("💰 资金池", f"${target['value']:,}")
                st.metric("📈 预期收益", f"{target['profit']} BNB")
                st.metric("💹 ROI", f"{target['roi']}%")
            
            with col3:
                st.metric("⚠️ 风险分数", target['risk_score'])
                st.metric("🎯 优先级", target['priority'])
                st.markdown(f"**PoC 状态**: {target['poc_status']}")
                st.markdown(f"**发现时间**: {target['discovered']}")
            
            with col4:
                st.markdown("**操作**")
                
                if st.button("📄 查看报告", key=f"report_{target['address']}"):
                    st.info(f"报告: reports/attacks/{target['name']}_attack.md")
                
                if st.button("🧪 测试 PoC", key=f"test_{target['address']}"):
                    st.warning("PoC 测试功能开发中...")
                
                if target['poc_status'] == "✅ 已验证":
                    if st.button("🚀 执行攻击", key=f"attack_{target['address']}", type="primary"):
                        st.error("⚠️ 请在授权环境下执行攻击")
            
            st.markdown("---")
    
    def _render_real_time_monitor(self):
        """渲染实时监控"""
        st.markdown("## 📊 实时监控")
        
        # 实时指标
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("🔍 监控区块", "42,156,789", "+1,234")
        
        with col2:
            st.metric("🆕 新合约", "156", "+12")
        
        with col3:
            st.metric("💰 高价值", "23", "+3")
        
        with col4:
            st.metric("🐛 高危漏洞", "8", "+2")
        
        st.markdown("---")
        
        # 实时日志
        st.markdown("### 📝 实时日志")
        
        logs = [
            {"time": "03:55:23", "type": "🆕", "message": "发现新合约: 0x1234...5678"},
            {"time": "03:55:25", "type": "💰", "message": "高价值目标: $250,000 (CRITICAL)"},
            {"time": "03:55:30", "type": "🔍", "message": "开始深度扫描..."},
            {"time": "03:55:45", "type": "🐛", "message": "发现 2 个高危漏洞"},
            {"time": "03:55:50", "type": "⚔️", "message": "生成攻击脚本: reentrancy"},
            {"time": "03:56:00", "type": "🧪", "message": "执行 PoC 测试..."},
            {"time": "03:56:15", "type": "✅", "message": "PoC 测试成功! 预期收益: 3.5 BNB"},
            {"time": "03:56:20", "type": "📄", "message": "攻击报告已生成"},
            {"time": "03:56:25", "type": "📱", "message": "已推送 Telegram 告警"}
        ]
        
        for log in logs:
            st.markdown(f"`{log['time']}` {log['type']} {log['message']}")
        
        # 自动刷新
        if st.button("🔄 刷新日志"):
            st.rerun()
    
    def _render_fund_analysis(self):
        """渲染资金池分析"""
        st.markdown("## 💰 资金池分析")
        
        # 资金池分布
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("### 💎 资金池分布")
            
            fund_data = pd.DataFrame({
                "范围": ["$100K+", "$10K-100K", "$1K-10K", "<$1K"],
                "数量": [3, 15, 45, 120],
                "总价值": [850000, 450000, 180000, 50000]
            })
            
            fig = px.pie(
                fund_data,
                values="数量",
                names="范围",
                title="按价值范围分布",
                color_discrete_sequence=px.colors.sequential.Plasma
            )
            fig.update_layout(
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                font_color='white'
            )
            st.plotly_chart(fig, width="stretch")
        
        with col2:
            st.markdown("### 📊 合约类型分布")
            
            type_data = pd.DataFrame({
                "类型": ["LP 池", "Vault", "Staking", "DEX", "其他"],
                "数量": [45, 32, 28, 15, 63]
            })
            
            fig = px.bar(
                type_data,
                x="类型",
                y="数量",
                title="合约类型统计",
                color="数量",
                color_continuous_scale="Viridis"
            )
            fig.update_layout(
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                font_color='white'
            )
            st.plotly_chart(fig, width="stretch")
        
        # Top 10 高价值目标
        st.markdown("### 🏆 Top 10 高价值目标")
        
        top_targets = pd.DataFrame({
            "排名": range(1, 11),
            "合约地址": [f"0x{''.join(['1234']*10)[:40]}" for _ in range(10)],
            "资金池 ($)": [250000, 180000, 150000, 120000, 95000, 85000, 75000, 68000, 55000, 48000],
            "类型": ["Vault", "LP", "Staking", "LP", "Vault", "DEX", "LP", "Vault", "LP", "Staking"],
            "风险": ["CRITICAL", "HIGH", "CRITICAL", "HIGH", "MEDIUM", "HIGH", "MEDIUM", "HIGH", "MEDIUM", "LOW"]
        })
        
        st.dataframe(top_targets, width="stretch")
    
    def _render_vulnerability_db(self):
        """渲染漏洞库"""
        st.markdown("## 🐛 漏洞库")
        
        # 漏洞统计
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("总漏洞数", "41")
        
        with col2:
            st.metric("CRITICAL", "4", delta_color="inverse")
        
        with col3:
            st.metric("HIGH", "10", delta_color="inverse")
        
        with col4:
            st.metric("MEDIUM", "27")
        
        st.markdown("---")
        
        # 漏洞列表
        st.markdown("### 📋 漏洞列表")
        
        # 模拟漏洞数据
        vulns = [
            {"ID": "SWC-107", "名称": "Reentrancy", "严重性": "CRITICAL", "来源": "SWC Registry"},
            {"ID": "SWC-115", "名称": "Authorization", "严重性": "HIGH", "来源": "SWC Registry"},
            {"ID": "SWC-120", "名称": "Weak Randomness", "严重性": "MEDIUM", "来源": "SWC Registry"},
        ]
        
        df = pd.DataFrame(vulns)
        st.dataframe(df, width="stretch")
        
        # 更新按钮
        if st.button("🔄 更新漏洞库", width="stretch"):
            with st.spinner("更新中..."):
                st.success("✅ 漏洞库已更新")
    
    def _render_statistics(self):
        """渲染统计分析"""
        st.markdown("## 📈 统计分析")
        
        # 时间序列
        st.markdown("### 📊 扫描趋势 (最近 7 天)")
        
        dates = pd.date_range(end=datetime.now(), periods=7, freq='D')
        trend_data = pd.DataFrame({
            "日期": dates,
            "扫描数量": [45, 52, 48, 61, 55, 58, 63],
            "高危发现": [3, 5, 2, 7, 4, 6, 8]
        })
        
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=trend_data["日期"],
            y=trend_data["扫描数量"],
            name="扫描数量",
            line=dict(color='#00ff88', width=3)
        ))
        fig.add_trace(go.Scatter(
            x=trend_data["日期"],
            y=trend_data["高危发现"],
            name="高危发现",
            line=dict(color='#ff0844', width=3)
        ))
        fig.update_layout(
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font_color='white',
            xaxis=dict(gridcolor='#3a3f5a'),
            yaxis=dict(gridcolor='#3a3f5a')
        )
        st.plotly_chart(fig, width="stretch")
        
        # 漏洞类型分布
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("### 🐛 漏洞类型分布")
            
            vuln_types = pd.DataFrame({
                "类型": ["重入攻击", "权限绕过", "整数溢出", "逻辑错误", "未检查返回值"],
                "数量": [15, 12, 8, 10, 5]
            })
            
            fig = px.bar(
                vuln_types,
                x="类型",
                y="数量",
                color="数量",
                color_continuous_scale="Reds"
            )
            fig.update_layout(
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                font_color='white'
            )
            st.plotly_chart(fig, width="stretch")
        
        with col2:
            st.markdown("### 💰 收益统计")
            
            profit_data = pd.DataFrame({
                "日期": dates,
                "预期收益 (BNB)": [2.5, 3.8, 1.9, 5.2, 4.1, 3.6, 6.3]
            })
            
            fig = px.area(
                profit_data,
                x="日期",
                y="预期收益 (BNB)",
                color_discrete_sequence=['#00ff88']
            )
            fig.update_layout(
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                font_color='white'
            )
            st.plotly_chart(fig, width="stretch")
    

def main():
    dashboard = ProfessionalDashboard()
    dashboard.run()


if __name__ == "__main__":
    main()
