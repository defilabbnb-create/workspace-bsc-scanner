"""
批量扫描进度页面 - 实时进度追踪
"""
import streamlit as st
import asyncio
from datetime import datetime, timedelta
import time
from typing import List, Dict

class ProgressTracker:
    """进度追踪器"""
    
    def __init__(self, total: int):
        self.total = total
        self.completed = 0
        self.failed = 0
        self.skipped = 0
        self.start_time = datetime.now()
        self.results = []
        self.current_address = None
    
    def update(self, success: bool, result: Dict):
        """更新进度"""
        if success:
            self.completed += 1
        else:
            self.failed += 1
        
        self.results.append(result)
        self.current_address = None
    
    def skip(self, address: str, reason: str):
        """跳过地址"""
        self.skipped += 1
        self.results.append({
            'address': address,
            'status': 'skipped',
            'reason': reason,
            'timestamp': datetime.now()
        })
    
    def set_current(self, address: str):
        """设置当前扫描地址"""
        self.current_address = address
    
    def get_progress(self) -> Dict:
        """获取进度信息"""
        elapsed = (datetime.now() - self.start_time).total_seconds()
        processed = self.completed + self.failed + self.skipped
        
        if processed > 0:
            avg_time = elapsed / processed
            remaining = self.total - processed
            eta_seconds = remaining * avg_time
            eta = datetime.now() + timedelta(seconds=eta_seconds)
        else:
            eta = None
            avg_time = 0
        
        return {
            'total': self.total,
            'completed': self.completed,
            'failed': self.failed,
            'skipped': self.skipped,
            'remaining': self.total - processed,
            'progress': processed / self.total if self.total > 0 else 0,
            'elapsed': elapsed,
            'eta': eta,
            'speed': processed / elapsed if elapsed > 0 else 0,
            'avg_time': avg_time,
            'current': self.current_address
        }


def render_batch_scan_page():
    """批量扫描页面"""

    st.title("🚀 批量扫描")

    # 检查是否有待扫描地址
    if 'scan_addresses' not in st.session_state or not st.session_state['scan_addresses']:
        st.warning("⚠️ 没有待扫描的地址")
        if st.button("返回导入页面"):
            st.switch_page("pages/batch_import.py")
        return

    addresses = st.session_state.get('scan_addresses', [])
    if not addresses:
        st.warning("⚠️ 地址列表为空")
        if st.button("返回导入页面"):
            st.switch_page("pages/batch_import.py")
        return
    
    # 初始化进度追踪器
    if 'batch_tracker' not in st.session_state:
        st.session_state['batch_tracker'] = ProgressTracker(len(addresses))
        st.session_state['scan_paused'] = False
        st.session_state['scan_cancelled'] = False
        st.session_state['scan_started'] = False
    
    tracker = st.session_state['batch_tracker']
    
    # 扫描配置
    with st.expander("⚙️ 扫描配置", expanded=False):
        col1, col2, col3 = st.columns(3)
        
        with col1:
            use_ai = st.checkbox("使用 AI 分析", value=True, help="使用 122B 模型进行深度分析")
        
        with col2:
            save_results = st.checkbox("保存结果", value=True, help="保存到数据库")
        
        with col3:
            concurrent = st.slider("并发数", min_value=1, max_value=10, value=3, help="同时扫描的合约数")
    
    # 进度显示
    st.markdown("---")
    st.subheader("📊 扫描进度")
    
    progress = tracker.get_progress()
    
    # 进度条
    progress_bar = st.progress(progress['progress'])
    
    # 统计信息
    col1, col2, col3, col4, col5, col6 = st.columns(6)
    
    with col1:
        st.metric("总数", progress['total'])
    with col2:
        st.metric("已完成", progress['completed'], 
                 delta=f"+{progress['completed']}")
    with col3:
        st.metric("失败", progress['failed'],
                 delta=f"+{progress['failed']}" if progress['failed'] > 0 else None,
                 delta_color="inverse")
    with col4:
        st.metric("跳过", progress['skipped'])
    with col5:
        st.metric("剩余", progress['remaining'])
    with col6:
        if progress['eta']:
            eta_str = progress['eta'].strftime("%H:%M:%S")
            st.metric("预计完成", eta_str)
        else:
            st.metric("预计完成", "计算中...")
    
    # 速度信息
    st.caption(f"⚡ 扫描速度: {progress['speed']:.2f} 个/秒 | "
              f"⏱️ 已用时: {progress['elapsed']:.1f} 秒 | "
              f"📈 平均耗时: {progress['avg_time']:.2f} 秒/个")
    
    # 当前扫描
    if progress['current']:
        st.info(f"🔍 正在扫描: {progress['current']}")
    
    # 控制按钮
    st.markdown("---")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        if not st.session_state['scan_started']:
            if st.button("▶️ 开始扫描", type="primary", use_container_width=True):
                st.session_state['scan_started'] = True
                st.rerun()
        else:
            if st.session_state['scan_paused']:
                if st.button("▶️ 继续", type="primary", use_container_width=True):
                    st.session_state['scan_paused'] = False
                    st.rerun()
            else:
                if st.button("⏸️ 暂停", use_container_width=True):
                    st.session_state['scan_paused'] = True
                    st.rerun()

    with col2:
        if st.button("❌ 取消", use_container_width=True):
            st.session_state['scan_cancelled'] = True
            st.warning("⚠️ 扫描已取消")

    with col3:
        if st.button("🔄 重新开始", use_container_width=True):
            st.session_state['batch_tracker'] = ProgressTracker(len(addresses))
            st.session_state['scan_started'] = False
            st.session_state['scan_paused'] = False
            st.session_state['scan_cancelled'] = False
            st.rerun()

    with col4:
        if st.button("📊 查看结果", use_container_width=True):
            st.session_state['view_results'] = True
    
    # 实时结果流
    st.markdown("---")
    st.subheader("📋 实时结果")
    
    # 结果过滤
    col1, col2, col3 = st.columns(3)
    
    with col1:
        show_completed = st.checkbox("已完成", value=True)
    with col2:
        show_failed = st.checkbox("失败", value=True)
    with col3:
        show_high_risk = st.checkbox("仅高危", value=False)
    
    # 显示结果
    results_container = st.container()
    
    with results_container:
        filtered_results = tracker.results
        
        if not show_completed:
            filtered_results = [r for r in filtered_results if r.get('status') != 'completed']
        if not show_failed:
            filtered_results = [r for r in filtered_results if r.get('status') != 'failed']
        if show_high_risk:
            filtered_results = [r for r in filtered_results if r.get('risk_score', 0) >= 70]
        
        # 显示最近 20 个结果
        for result in reversed(filtered_results[-20:]):
            render_result_card(result)
    
    # 执行扫描
    if st.session_state['scan_started'] and not st.session_state['scan_cancelled']:
        if not st.session_state['scan_paused']:
            # 异步扫描
            scan_next_batch(addresses, tracker, use_ai, save_results, concurrent)


def render_result_card(result: Dict):
    """渲染结果卡片"""
    
    status = result.get('status', 'unknown')
    address = result.get('address', 'Unknown')
    
    # 状态图标
    status_icons = {
        'completed': '✅',
        'failed': '❌',
        'skipped': '⏭️',
        'scanning': '🔍'
    }
    
    icon = status_icons.get(status, '❓')
    
    # 风险等级颜色
    risk_score = result.get('risk_score', 0)
    
    if risk_score >= 80:
        risk_color = "#ff0080"  # 严重
        risk_label = "CRITICAL"
    elif risk_score >= 60:
        risk_color = "#ff6b00"  # 高危
        risk_label = "HIGH"
    elif risk_score >= 40:
        risk_color = "#ffaa00"  # 中危
        risk_label = "MEDIUM"
    else:
        risk_color = "#00ff41"  # 低危
        risk_label = "LOW"
    
    # 卡片
    with st.expander(f"{icon} {address[:10]}...{address[-8:]} - {risk_label} ({risk_score})"):
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.markdown(f"**地址**: `{address}`")
            st.markdown(f"**风险评分**: {risk_score}")
            st.markdown(f"**风险等级**: {result.get('risk_level', 'unknown')}")
            
            if result.get('total_findings'):
                st.markdown(f"**发现数**: {result['total_findings']}")
        
        with col2:
            if result.get('scan_time'):
                st.caption(f"扫描时间: {result['scan_time']}")
            
            if result.get('error'):
                st.error(f"错误: {result['error']}")
        
        # 漏洞列表
        if result.get('findings'):
            st.markdown("**漏洞列表**:")
            for finding in result['findings'][:5]:
                severity = finding.get('severity', 'unknown')
                description = finding.get('description', 'No description')
                st.markdown(f"- [{severity.upper()}] {description}")
            
            if len(result['findings']) > 5:
                st.caption(f"... 还有 {len(result['findings']) - 5} 个漏洞")


def scan_next_batch(addresses: List[str], tracker: ProgressTracker, use_ai: bool, save: bool, concurrent: int):
    """扫描下一批地址"""
    
    from src.scanner import Scanner
    
    scanner = Scanner()
    
    # 获取未扫描的地址
    processed = tracker.completed + tracker.failed + tracker.skipped
    remaining_addresses = addresses[processed:processed + concurrent]
    
    if not remaining_addresses:
        st.success("✅ 扫描完成！")
        return
    
    # 扫描
    for address in remaining_addresses:
        if st.session_state['scan_cancelled']:
            break
        
        if st.session_state['scan_paused']:
            break
        
        tracker.set_current(address)
        
        try:
            # 执行扫描
            result = scanner.scan(address, use_ai=use_ai, save=save)
            tracker.update(True, result)
        except Exception as e:
            tracker.update(False, {
                'address': address,
                'status': 'failed',
                'error': str(e),
                'timestamp': datetime.now()
            })
    


if __name__ == "__main__":
    render_batch_scan_page()
