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
        ["🏠 仪表盘", "📡 实时采集", "⏱️ 批次分析", "🔍 单个扫描", "🗃️ 历史采集", "📋 批量扫描", "📊 扫描历史", "📦 合约分类"],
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
# 页面 2: 实时采集
# ============================================================
elif page == "📡 实时采集":
    st.title("📡 实时合约采集监控")
    
    # 获取统计
    obs_stats = db.get_observed_contracts_stats()
    lifecycle_stats = db.get_lifecycle_stats()
    pending_source_contracts = db.get_pending_source_contracts(limit=10)
    top_priority_contracts = db.get_top_priority_contracts(limit=10)
    
    # 顶部指标
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("总发现", obs_stats['total'])
    
    with col2:
        st.metric("待分析", obs_stats['pending'], 
                 delta=f"{obs_stats['pending']/max(1, obs_stats['total'])*100:.1f}%")
    
    with col3:
        st.metric("已扫描", obs_stats['scanned'])
    
    with col4:
        st.metric("开源率", f"{obs_stats['opensource']/max(1, obs_stats['total'])*100:.1f}%")

    st.markdown("---")

    life1, life2, life3 = st.columns(3)
    with life1:
        st.metric("Pending-Source", lifecycle_stats.get('pending_source', 0))
    with life2:
        st.metric("Source-Ready", lifecycle_stats.get('source_ready', 0))
    with life3:
        st.metric("TOP_PRIORITY", lifecycle_stats.get('top_priority', 0))
    
    st.markdown("---")
    
    # 分类统计
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📊 合约类别分布")
        
        by_cat = obs_stats.get('by_category', {})
        if by_cat:
            fig = go.Figure(data=[go.Pie(
                labels=list(by_cat.keys()),
                values=list(by_cat.values()),
                marker=dict(colors=["#ff6600", "#00ccff", "#ffcc00"]),
                hole=0.4
            )])
            
            fig.update_layout(
                template="plotly_dark",
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                height=350
            )
            
            st.plotly_chart(fig, width="stretch")
        else:
            st.info("暂无分类数据")
    
    with col2:
        st.subheader("🆕 最近发现的合约")
        
        recent = db.get_recent_observed_contracts(limit=10)
        
        if recent:
            for item in recent:
                addr = item['address']
                meta = item.get('metadata', {})
                cat = meta.get('broad_category', 'unknown')
                subtype = meta.get('subtype', '')
                opensource = "🟢 开源" if item['is_opensource'] else "🔴 未开源"
                status = item['scan_status']
                
                with st.expander(f"{addr[:10]}... | {cat}/{subtype} | {opensource}"):
                    st.caption(f"状态: {status}")
                    st.caption(f"区块: {item['first_seen_block']}")
                    st.caption(f"余额: {int(item['balance_wei']) / 10**18:.6f} BNB")
                    st.caption(f"发现时间: {item['observed_at']}")
        else:
            st.info("暂无新合约")

# ============================================================
# 页面 3: 批次分析
# ============================================================
elif page == "⏱️ 批次分析":
    st.title("⏱️ 小时批次分析")
    
    obs_stats = db.get_observed_contracts_stats()
    
    st.subheader("📋 待分析队列")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("待分析总数", obs_stats['pending'])
    
    with col2:
        token_count = obs_stats.get('by_category', {}).get('token', 0)
        st.metric("Token 类", token_count)
    
    with col3:
        dapp_count = obs_stats.get('by_category', {}).get('dapp', 0)
        st.metric("DApp 类", dapp_count)
    
    st.markdown("---")
    
    if st.button("🚀 立即触发批次分析", type="primary", use_container_width=True):
        with st.spinner("正在分析..."):
            try:
                import subprocess
                result = subprocess.run(
                    ["./venv/bin/python", "scripts/hourly_contract_analyzer.py"],
                    cwd="/Users/v188/workspace-bsc-scanner",
                    capture_output=True,
                    text=True,
                    timeout=300
                )
                
                if result.returncode == 0:
                    st.success("✅ 批次分析完成！")
                    st.text_area("输出日志", result.stdout, height=300)
                else:
                    st.error(f"❌ 分析失败: {result.stderr}")
            except Exception as e:
                st.error(f"❌ 执行失败: {e}")
    
    st.markdown("---")
    st.info("💡 提示：批次分析会按 token / dapp / other 分类，分别采用不同深度的扫描策略")

# ============================================================
# 页面 4: 单个扫描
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
                    db.update_observed_contract_scan_result(address.strip().lower(), "scanned", result)
                    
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
# 页面 5: 历史采集
# ============================================================
elif page == "🗃️ 历史采集":
    st.title("🗃️ 历史采集控制台")

    st.subheader("📚 历史索引参数")
    col1, col2, col3 = st.columns(3)

    with col1:
        start_date = st.date_input("开始日期", value=datetime.now().date() - timedelta(days=7))
    with col2:
        end_date = st.date_input("结束日期", value=datetime.now().date())
    with col3:
        min_value = st.number_input("最小价值过滤(BNB)", min_value=0.0, value=0.0, step=0.1)

    st.caption("当前默认策略：全量轻索引，默认不过滤新建合约；历史回填可按需设置过滤值。")

    col_a, col_b = st.columns(2)
    with col_a:
        if st.button("📥 启动历史索引", type="primary", width="stretch"):
            with st.spinner("正在执行历史索引..."):
                try:
                    import subprocess
                    result = subprocess.run(
                        [
                            "./venv/bin/python", "src/historical_scanner.py",
                            "--index",
                            "--start-date", start_date.strftime("%Y-%m-%d"),
                            "--end-date", end_date.strftime("%Y-%m-%d"),
                            "--min-value", str(min_value),
                        ],
                        cwd="/Users/v188/workspace-bsc-scanner",
                        capture_output=True,
                        text=True,
                        timeout=1800,
                    )
                    if result.returncode == 0:
                        st.success("✅ 历史索引完成")
                        st.text_area("索引输出", result.stdout, height=260)
                    else:
                        st.error("❌ 历史索引失败")
                        st.text_area("错误输出", result.stderr or result.stdout, height=260)
                except Exception as e:
                    st.error(f"❌ 执行失败: {e}")

    with col_b:
        scan_limit = st.number_input("历史扫描数量", min_value=1, value=100, step=50)
        if st.button("🧪 启动历史扫描", width="stretch"):
            with st.spinner("正在执行历史扫描..."):
                try:
                    import subprocess
                    result = subprocess.run(
                        [
                            "./venv/bin/python", "src/historical_scanner.py",
                            "--scan",
                            "--limit", str(scan_limit),
                            "--min-value", str(min_value),
                        ],
                        cwd="/Users/v188/workspace-bsc-scanner",
                        capture_output=True,
                        text=True,
                        timeout=1800,
                    )
                    if result.returncode == 0:
                        st.success("✅ 历史扫描完成")
                        st.text_area("扫描输出", result.stdout, height=260)
                    else:
                        st.error("❌ 历史扫描失败")
                        st.text_area("错误输出", result.stderr or result.stdout, height=260)
                except Exception as e:
                    st.error(f"❌ 执行失败: {e}")

    st.markdown("---")
    st.info("💡 推荐执行顺序：先索引历史区间，再分批执行历史扫描，避免一次性打满 API 与本地分析资源。")

# ============================================================
# 页面 6: 批量扫描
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
        observed = db.get_recent_observed_by_status("scanned", limit=200)
        observed_map = {item["address"]: item for item in observed}
        
        if history:
            st.success(f"找到 {len(history)} 条扫描记录")
            
            for record in history:
                observed_item = observed_map.get(record["address"])
                latest_scan = (observed_item or {}).get("metadata", {}).get("latest_scan", {})
                with st.expander(f"扫描 #{record['id']} - {record['scan_time']}"):
                    col1, col2, col3 = st.columns(3)
                    
                    with col1:
                        st.metric("风险分", record["risk_score"])
                    with col2:
                        st.metric("风险等级", record["risk_level"])
                    with col3:
                        st.metric("漏洞数", record["total_findings"])
                    if latest_scan:
                        st.caption(f"observed_contracts 同步状态: scanned | priority={latest_scan.get('priority_level', 'NORMAL')}")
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
# 页面 7: 合约分类
# ============================================================
elif page == "📦 合约分类":
    st.title("📦 合约分类浏览")
    
    obs_stats = db.get_observed_contracts_stats()
    
    # 筛选器
    col1, col2, col3 = st.columns(3)
    
    with col1:
        category_filter = st.selectbox(
            "类别",
            ["全部", "token", "dapp", "other"]
        )
    
    with col2:
        opensource_filter = st.selectbox(
            "开源状态",
            ["全部", "开源", "未开源"]
        )
    
    with col3:
        status_filter = st.selectbox(
            "扫描状态",
            ["全部", "collected", "scanned"]
        )
    
    st.markdown("---")
    
    # 统计卡片
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Token 类", obs_stats.get('by_category', {}).get('token', 0))
    
    with col2:
        st.metric("DApp 类", obs_stats.get('by_category', {}).get('dapp', 0))
    
    with col3:
        st.metric("Other 类", obs_stats.get('by_category', {}).get('other', 0))
    
    st.markdown("---")
    
    # 获取合约列表
    if category_filter != "全部":
        contracts = db.get_contracts_by_category(category_filter, limit=100)
    else:
        contracts = db.get_recent_observed_contracts(limit=100)
    
    # 应用筛选
    if opensource_filter != "全部":
        is_open = (opensource_filter == "开源")
        contracts = [c for c in contracts if c['is_opensource'] == is_open]
    
    if status_filter != "全部":
        contracts = [c for c in contracts if c['scan_status'] == status_filter]
    
    st.subheader(f"📋 合约列表（共 {len(contracts)} 个）")
    
    if contracts:
        for contract in contracts[:50]:
            addr = contract['address']
            meta = contract.get('metadata', {})
            cat = meta.get('broad_category', 'unknown')
            subtype = meta.get('subtype', '')
            opensource = "🟢 开源" if contract['is_opensource'] else "🔴 未开源"
            status = contract['scan_status']
            balance = int(contract['balance_wei']) / 10**18
            
            with st.expander(f"{addr[:10]}... | {cat}/{subtype} | {opensource} | {status}"):
                col1, col2 = st.columns(2)
                
                with col1:
                    st.caption(f"地址: {addr}")
                    st.caption(f"类别: {cat} / {subtype}")
                    st.caption(f"余额: {balance:.6f} BNB")
                
                with col2:
                    st.caption(f"区块: {contract['first_seen_block']}")
                    st.caption(f"状态: {status}")
                    st.caption(f"发现时间: {contract['observed_at']}")

                latest_scan = meta.get("latest_scan") or {}
                if latest_scan:
                    st.markdown("---")
                    m1, m2, m3 = st.columns(3)
                    with m1:
                        st.metric("最新风险分", latest_scan.get("risk_score", 0))
                    with m2:
                        st.metric("最新等级", latest_scan.get("risk_level", "UNKNOWN"))
                    with m3:
                        st.metric("漏洞数", latest_scan.get("total_findings", 0))
                
                if status == 'collected':
                    if st.button(f"立即扫描", key=f"scan_{addr}"):
                        with st.spinner("扫描中..."):
                            try:
                                result = scanner.scan(addr, use_ai=(cat == 'dapp'), save=True)
                                db.update_observed_contract_scan_result(addr, "scanned", result)
                                st.success(f"✅ 扫描完成！风险分: {result['risk_score']}")
                            except Exception as e:
                                st.error(f"❌ 扫描失败: {e}")
    else:
        st.info("暂无符合条件的合约")

# 自动刷新
time.sleep(0.1)
st.rerun()
