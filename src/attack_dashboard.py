"""
攻击目标 Dashboard - 实时展示待攻击目标列表
"""

import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
import json

from src.db import Database
from src.dashboard_common import configure_page, get_mock_targets, get_mock_stats

# 页面配置
configure_page("🎯 Attack Targets Dashboard", "🎯")

# 暗黑模式样式
st.markdown("""
<style>
    .stApp {
        background-color: #0e1117;
    }
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 20px;
        border-radius: 10px;
        color: white;
    }
    .critical-target {
        background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
        padding: 15px;
        border-radius: 8px;
        margin: 10px 0;
    }
    .high-target {
        background: linear-gradient(135deg, #fa709a 0%, #fee140 100%);
        padding: 15px;
        border-radius: 8px;
        margin: 10px 0;
    }
</style>
""", unsafe_allow_html=True)


class AttackDashboard:
    def __init__(self):
        self.db = Database()
        self.reports_dir = Path("reports/attacks")
    
    def run(self):
        """运行 Dashboard"""
        st.title("🎯 Attack Targets Dashboard")
        st.markdown("**实时攻击目标监控与分析**")
        
        # 侧边栏过滤
        with st.sidebar:
            st.header("🔍 过滤条件")
            
            min_value = st.number_input(
                "最小资金池价值 ($)",
                min_value=0,
                value=1000,
                step=1000
            )
            
            priority_filter = st.multiselect(
                "优先级",
                ["CRITICAL", "HIGH", "MEDIUM", "LOW"],
                default=["CRITICAL", "HIGH"]
            )
            
            time_range = st.selectbox(
                "时间范围",
                ["最近 1 小时", "最近 24 小时", "最近 7 天", "全部"]
            )
            
            st.markdown("---")
            st.markdown("### 📊 实时统计")
            
            # 实时统计
            stats = self._get_stats()
            st.metric("总目标数", stats["total_targets"])
            st.metric("关键目标", stats["critical_targets"])
            st.metric("总价值", f"${stats['total_value']:,.0f}")
        
        # 主面板
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.markdown("""
            <div class="metric-card">
                <h3>🎯 待攻击目标</h3>
                <h1>{}</h1>
            </div>
            """.format(stats["total_targets"]), unsafe_allow_html=True)
        
        with col2:
            st.markdown("""
            <div class="metric-card">
                <h3>💰 总资金池</h3>
                <h1>${:,.0f}</h1>
            </div>
            """.format(stats["total_value"]), unsafe_allow_html=True)
        
        with col3:
            st.markdown("""
            <div class="metric-card">
                <h3>✅ 已验证 PoC</h3>
                <h1>{}</h1>
            </div>
            """.format(stats["verified_pocs"]), unsafe_allow_html=True)
        
        with col4:
            st.markdown("""
            <div class="metric-card">
                <h3>💸 预期收益</h3>
                <h1>{:.2f} BNB</h1>
            </div>
            """.format(stats["expected_profit"]), unsafe_allow_html=True)
        
        st.markdown("---")
        
        # 标签页
        tab1, tab2, tab3, tab4 = st.tabs([
            "🎯 目标列表",
            "📊 统计分析",
            "📄 攻击报告",
            "🔥 实时监控"
        ])
        
        with tab1:
            self._render_targets_list(min_value, priority_filter, time_range)
        
        with tab2:
            self._render_statistics()
        
        with tab3:
            self._render_reports()
        
        with tab4:
            self._render_live_monitor()
    
    def _get_stats(self) -> dict:
        """获取统计数据"""
        stats = get_mock_stats()
        return {
            "total_targets": stats["total_targets"],
            "critical_targets": stats["critical_targets"],
            "total_value": stats["total_value"],
            "verified_pocs": stats["verified_pocs"],
            "expected_profit": stats["expected_profit"],
        }

    def _render_targets_list(self, min_value: float, priority_filter: list, time_range: str):
        """渲染目标列表"""
        st.subheader("🎯 攻击目标列表")
        
        targets = get_mock_targets()

        # 过滤
        filtered = [
            t for t in targets
            if t["value"] >= min_value and t["priority"] in priority_filter
        ]
        
        # 按优先级和价值排序
        priority_order = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}
        filtered.sort(key=lambda x: (priority_order[x["priority"]], -x["value"]))
        
        # 渲染目标卡片
        for target in filtered:
            priority_class = "critical-target" if target["priority"] == "CRITICAL" else "high-target"
            
            with st.container():
                col1, col2, col3 = st.columns([2, 2, 1])
                
                with col1:
                    st.markdown(f"### {target['name']}")
                    st.code(target['address'])
                    st.markdown(f"**漏洞**: {', '.join(target['vulnerabilities'])}")
                
                with col2:
                    st.metric("资金池价值", f"${target['value']:,}")
                    st.metric("预期收益", f"{target['profit']} BNB")
                    st.markdown(f"**优先级**: {target['priority']}")
                
                with col3:
                    st.markdown(f"**PoC 状态**")
                    st.markdown(target['poc_status'])
                    
                    if st.button("查看报告", key=target['address']):
                        st.info(f"报告路径: reports/attacks/{target['name']}_attack.md")
                    
                    if target['poc_status'] == "✅ 已验证":
                        if st.button("🚀 执行攻击", key=f"attack_{target['address']}"):
                            st.warning("⚠️ 请在授权环境下执行攻击")
                
                st.markdown(f"<small>发现时间: {target['discovered']}</small>", unsafe_allow_html=True)
                st.markdown("---")
    
    def _render_statistics(self):
        """渲染统计分析"""
        st.subheader("📊 统计分析")
        
        col1, col2 = st.columns(2)
        
        with col1:
            # 漏洞类型分布
            vuln_data = pd.DataFrame({
                "漏洞类型": ["重入攻击", "权限绕过", "整数溢出", "逻辑错误", "未检查返回值"],
                "数量": [5, 3, 2, 4, 1]
            })
            
            fig = px.pie(
                vuln_data,
                values="数量",
                names="漏洞类型",
                title="漏洞类型分布",
                color_discrete_sequence=px.colors.sequential.RdBu
            )
            st.plotly_chart(fig, width="stretch")
        
        with col2:
            # 优先级分布
            priority_data = pd.DataFrame({
                "优先级": ["CRITICAL", "HIGH", "MEDIUM", "LOW"],
                "数量": [3, 5, 3, 1]
            })
            
            fig = px.bar(
                priority_data,
                x="优先级",
                y="数量",
                title="优先级分布",
                color="优先级",
                color_discrete_map={
                    "CRITICAL": "#f5576c",
                    "HIGH": "#fa709a",
                    "MEDIUM": "#fee140",
                    "LOW": "#30cfd0"
                }
            )
            st.plotly_chart(fig, width="stretch")
        
        # 时间序列
        st.markdown("### 📈 发现趋势")
        
        time_data = pd.DataFrame({
            "时间": pd.date_range(start="2026-03-05", periods=24, freq="H"),
            "发现数量": [0, 1, 0, 2, 1, 0, 3, 1, 2, 0, 1, 4, 2, 1, 0, 3, 2, 1, 0, 2, 1, 3, 0, 1]
        })
        
        fig = px.line(
            time_data,
            x="时间",
            y="发现数量",
            title="24 小时发现趋势",
            markers=True
        )
        st.plotly_chart(fig, width="stretch")
    
    def _render_reports(self):
        """渲染攻击报告"""
        st.subheader("📄 攻击报告")
        
        # 列出所有报告
        if self.reports_dir.exists():
            reports = sorted(self.reports_dir.glob("*.md"), reverse=True)
            
            if reports:
                selected_report = st.selectbox(
                    "选择报告",
                    reports,
                    format_func=lambda x: x.name
                )
                
                if selected_report:
                    with open(selected_report, "r") as f:
                        report_content = f.read()
                    
                    st.markdown(report_content)
                    
                    # 下载按钮
                    st.download_button(
                        label="📥 下载报告",
                        data=report_content,
                        file_name=selected_report.name,
                        mime="text/markdown"
                    )
            else:
                st.info("暂无攻击报告")
        else:
            st.info("报告目录不存在")
    
    def _render_live_monitor(self):
        """渲染实时监控"""
        st.subheader("🔥 实时监控")
        
        st.info("实时监控功能开发中...")
        
        # 模拟实时日志
        st.markdown("### 📝 最新日志")
        
        logs = [
            "[03:15:23] 🆕 发现新合约: 0x1234...5678",
            "[03:15:25] 💰 高价值目标: $250,000 (CRITICAL)",
            "[03:15:30] 🔍 开始深度扫描...",
            "[03:15:45] 🐛 发现 2 个高危漏洞",
            "[03:15:50] ⚔️ 生成攻击脚本: reentrancy",
            "[03:16:00] 🧪 执行 PoC 测试...",
            "[03:16:15] ✅ PoC 测试成功! 预期收益: 3.5 BNB",
            "[03:16:20] 📄 攻击报告已生成",
            "[03:16:25] 📱 已推送 Telegram 告警"
        ]
        
        for log in logs:
            st.text(log)
        
        # 自动刷新
        if st.button("🔄 刷新"):
            st.rerun()


def main():
    dashboard = AttackDashboard()
    dashboard.run()


if __name__ == "__main__":
    main()
