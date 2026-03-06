"""增强版仪表盘 - 批量扫描、进度追踪、结果导出"""
import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
from datetime import datetime, timedelta
import sys
import os
import time
import threading
from pathlib import Path

# 修复导入路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.scanner import Scanner
from src.db import Database
from src.batch_scanner import BatchScanner, ScanProgress

# 页面配置
st.set_page_config(
    page_title="BSC Security Scanner | Enhanced Dashboard",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 初始化
@st.cache_resource
def init_components():
    return Scanner(), Database(), BatchScanner(max_workers=3)

scanner, db, batch_scanner = init_components()

# 侧边栏
with st.sidebar:
    st.title("⚡ BSC Scanner")
    st.markdown("---")
    
    page = st.radio(
        "导航",
        ["🏠 仪表盘", "🔍 单个扫描", "📋 批量扫描", "📊 扫描历史", "📈 统计分析"],
        label_visibility="collapsed"
    )
    
    st.markdown("---")
    st.caption(f"🕐 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

# ============================================================
# 页面 1: 仪表盘
# ============================================================
if page == "🏠 仪表盘":
    st.title("🏠 BSC 合约安全扫描仪表盘")
    
    # 获取统计数据
    stats = db.get_stats()
    risk_distribution = stats.get("risk_distribution") or {
        "critical": 0,
        "high": 0,
        "medium": 0,
        "low": 0,
        "safe": 0,
    }
    
    # 顶部指标卡片
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        st.metric("总扫描数", stats["total"])
    
    with col2:
        st.metric("高危合约", stats["high_risk"], 
                 delta=f"{stats['high_risk']/stats['total']*100:.1f}%" if stats['total'] > 0 else "0%")
    
    with col3:
        st.metric("平均风险分", f"{stats['avg_risk']:.1f}")
    
    with col4:
        st.metric("今日扫描", stats.get("today_scans", 0))
    
    with col5:
        st.metric("活跃监控", "✅ 运行中")
    
    st.markdown("---")
    
    # 风险分布
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📊 风险等级分布")
        
        risk_data = {
            "等级": ["严重", "高", "中", "低", "安全"],
            "数量": [
                risk_distribution["critical"],
                risk_distribution["high"],
                risk_distribution["medium"],
                risk_distribution["low"],
                risk_distribution["safe"]
            ],
            "颜色": ["#ff0000", "#ff6600", "#ffcc00", "#00ff00", "#00ccff"]
        }
        
        fig = go.Figure(data=[go.Pie(
            labels=risk_data["等级"],
            values=risk_data["数量"],
            marker=dict(colors=risk_data["颜色"]),
            hole=0.4
        )])
        
        fig.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            height=400
        )
        
        st.plotly_chart(fig, width="stretch")
    
    with col2:
        st.subheader("🔥 高危合约排行榜")
        
        leaderboard = db.get_leaderboard(limit=10)
        
        if leaderboard:
            df = pd.DataFrame(leaderboard)
            df["地址"] = df["address"].apply(lambda x: f"{x[:6]}...{x[-4:]}")
            df["风险"] = df["risk_score"]
            df["漏洞数"] = df["total_findings"]
            
            st.dataframe(
                df[["地址", "风险", "漏洞数", "risk_level"]],
                width="stretch",
                height=350
            )
        else:
            st.info("暂无扫描数据")
    
    st.markdown("---")
    
    # 时间趋势
    st.subheader("📈 扫描趋势（最近 7 天）")
    
    # 这里可以添加时间趋势图
    st.info("时间趋势图开发中...")

# ============================================================
# 页面 2: 单个扫描
# ============================================================
elif page == "🔍 单个扫描":
    st.title("🔍 单个合约扫描")
    
    col1, col2 = st.columns([3, 1])
    
    with col1:
        address = st.text_input(
            "合约地址",
            placeholder="0x...",
            help="输入 BSC 合约地址（42 字符，以 0x 开头）"
        )
    
    with col2:
        use_ai = st.checkbox("启用 AI 审计", value=True)
    
    if st.button("🚀 开始扫描", type="primary", width="stretch"):
        if not address or len(address) != 42 or not address.startswith("0x"):
            st.error("❌ 请输入有效的合约地址")
        else:
            with st.spinner("🔍 扫描中..."):
                try:
                    result = scanner.scan(address, use_ai=use_ai, save=True)
                    
                    st.success("✅ 扫描完成！")
                    
                    # 显示结果
                    capability_coverage = result.get("capability_coverage", {})
                    degraded_flags = result.get("degraded_flags", [])
                    col1, col2, col3 = st.columns(3)
                    
                    with col1:
                        st.metric("风险分", result.get("risk_score", 0))
                    
                    with col2:
                        risk_color = {
                            "CRITICAL": "🔴",
                            "HIGH": "🟠",
                            "MEDIUM": "🟡",
                            "LOW": "🟢",
                            "SAFE": "🔵"
                        }.get(result.get("risk_level", "UNKNOWN"), "⚪")
                        st.metric("风险等级", f"{risk_color} {result.get('risk_level', 'UNKNOWN')}")
                    
                    with col3:
                        st.metric("漏洞数", result.get("total_findings", 0))

                    if capability_coverage or degraded_flags:
                        st.markdown("---")
                        meta_col1, meta_col2 = st.columns(2)
                        with meta_col1:
                            st.caption(f"能力覆盖: {capability_coverage}")
                        with meta_col2:
                            st.caption(f"降级标记: {degraded_flags or ['none']}")
                    
                    # 漏洞详情
                    if result["findings"]:
                        st.subheader("🐛 发现的漏洞")
                        
                        for i, finding in enumerate(result["findings"], 1):
                            severity_color = {
                                "critical": "🔴",
                                "high": "🟠",
                                "medium": "🟡",
                                "low": "🟢"
                            }.get(finding["severity"], "⚪")
                            
                            with st.expander(f"{severity_color} {i}. {finding['description'][:80]}..."):
                                st.markdown(f"**严重性**: {finding['severity'].upper()}")
                                st.markdown(f"**规则**: `{finding['rule_id']}`")
                                st.markdown(f"**描述**: {finding['description']}")
                                
                                if finding.get("code"):
                                    st.code(finding["code"], language="solidity")
                                
                                if finding.get("recommendation"):
                                    st.info(f"💡 建议: {finding['recommendation']}")
                    else:
                        st.success("✅ 未发现明显漏洞")
                    
                    # 导出按钮
                    st.markdown("---")
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.download_button(
                            "📥 下载 JSON 报告",
                            data=str(result),
                            file_name=f"{address}_report.json",
                            mime="application/json"
                        )
                    
                except Exception as e:
                    st.error(f"❌ 扫描失败: {e}")

# ============================================================
# 页面 3: 批量扫描
# ============================================================
elif page == "📋 批量扫描":
    st.title("📋 批量合约扫描")
    
    st.markdown("""
    ### 📝 使用说明
    
    1. **准备地址列表文件**（支持 `.txt` 或 `.csv`）
       - TXT 格式：每行一个地址
       - CSV 格式：第一列为地址
    
    2. **上传文件并配置参数**
    
    3. **开始扫描**，实时查看进度
    
    4. **下载结果**（CSV、JSON、Markdown 报告）
    """)
    
    st.markdown("---")
    
    # 文件上传
    uploaded_file = st.file_uploader(
        "上传地址列表",
        type=["txt", "csv"],
        help="支持 TXT 和 CSV 格式"
    )
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        use_ai = st.checkbox("启用 AI 审计", value=True, key="batch_ai")
    
    with col2:
        resume = st.checkbox("断点续传", value=True, help="跳过已扫描地址")
    
    with col3:
        max_workers = st.slider("并发数", 1, 5, 3)
    
    if uploaded_file:
        # 保存上传的文件
        temp_file = Path("temp") / uploaded_file.name
        temp_file.parent.mkdir(exist_ok=True)
        
        with open(temp_file, "wb") as f:
            f.write(uploaded_file.getbuffer())
        
        # 预览地址
        with open(temp_file, "r") as f:
            lines = f.readlines()[:10]
            st.text_area("文件预览（前 10 行）", "".join(lines), height=150)
        
        if st.button("🚀 开始批量扫描", type="primary", width="stretch"):
            # 进度显示
            progress_bar = st.progress(0)
            status_text = st.empty()
            metrics_cols = st.columns(4)
            
            # 进度回调
            def update_progress(progress: ScanProgress):
                progress_bar.progress(progress.progress_percent / 100)
                status_text.text(
                    f"进度: {progress.completed}/{progress.total} | "
                    f"高危: {progress.critical_risk} | 失败: {progress.failed} | "
                    f"ETA: {progress.eta_seconds:.0f}s"
                )
                
                with metrics_cols[0]:
                    st.metric("已完成", progress.completed)
                with metrics_cols[1]:
                    st.metric("高危", progress.critical_risk)
                with metrics_cols[2]:
                    st.metric("中危", progress.high_risk)
                with metrics_cols[3]:
                    st.metric("失败", progress.failed)
            
            # 启动扫描
            batch_scanner.max_workers = max_workers
            batch_scanner.add_progress_callback(update_progress)
            
            try:
                summary = batch_scanner.scan_from_file(
                    str(temp_file),
                    use_ai=use_ai,
                    resume=resume
                )
                
                st.success("✅ 批量扫描完成！")
                
                # 显示汇总
                col1, col2, col3, col4 = st.columns(4)
                
                with col1:
                    st.metric("总数", summary["total"])
                with col2:
                    st.metric("成功", summary["successful"])
                with col3:
                    st.metric("严重风险", summary["critical_risk"])
                with col4:
                    st.metric("高风险", summary["high_risk"])
                
                # 高危地址列表
                if summary.get("high_risk_addresses"):
                    st.subheader("🚨 高危合约列表")
                    
                    df = pd.DataFrame(summary["high_risk_addresses"])
                    st.dataframe(df, width="stretch")
                
                # 下载结果
                st.markdown("---")
                st.subheader("📥 下载结果")
                
                output_dir = Path(summary["output_dir"])
                
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    csv_file = output_dir / "results.csv"
                    if csv_file.exists():
                        with open(csv_file, "rb") as f:
                            st.download_button(
                                "📊 下载 CSV",
                                data=f.read(),
                                file_name="results.csv",
                                mime="text/csv"
                            )
                
                with col2:
                    summary_file = output_dir / "summary.json"
                    if summary_file.exists():
                        with open(summary_file, "rb") as f:
                            st.download_button(
                                "📋 下载汇总 JSON",
                                data=f.read(),
                                file_name="summary.json",
                                mime="application/json"
                            )
                
                with col3:
                    report_file = output_dir / "REPORT.md"
                    if report_file.exists():
                        with open(report_file, "rb") as f:
                            st.download_button(
                                "📄 下载 Markdown 报告",
                                data=f.read(),
                                file_name="REPORT.md",
                                mime="text/markdown"
                            )
                
            except Exception as e:
                st.error(f"❌ 批量扫描失败: {e}")

# ============================================================
# 页面 4: 扫描历史
# ============================================================
elif page == "📊 扫描历史":
    st.title("📊 扫描历史")
    
    # 搜索
    search_address = st.text_input("搜索地址", placeholder="0x...")
    
    if search_address:
        history = db.get_scan_history(search_address.lower())
        
        if history:
            st.success(f"找到 {len(history)} 条扫描记录")
            
            for record in history:
                with st.expander(f"扫描 #{record['id']} - {record['scan_time']}"):
                    col1, col2, col3 = st.columns(3)
                    
                    with col1:
                        st.metric("风险分", record["risk_score"])
                    with col2:
                        st.metric("风险等级", record["risk_level"])
                    with col3:
                        st.metric("漏洞数", record["total_findings"])
        else:
            st.info("未找到扫描记录")
    else:
        # 显示最近扫描
        st.subheader("最近扫描")
        
        leaderboard = db.get_leaderboard(limit=20)
        
        if leaderboard:
            df = pd.DataFrame(leaderboard)
            st.dataframe(df, width="stretch")

# ============================================================
# 页面 5: 统计分析
# ============================================================
elif page == "📈 统计分析":
    st.title("📈 统计分析")
    
    stats = db.get_stats()
    
    # 漏洞类型分布
    st.subheader("🐛 漏洞类型分布")
    
    # 这里可以添加更详细的统计图表
    st.info("详细统计分析开发中...")

# 自动刷新
time.sleep(0.1)
st.rerun()
