"""
批量导入界面 - 支持文本/CSV/Excel/拖拽
"""
import streamlit as st
import pandas as pd
import io
from typing import List

def render_batch_import_page():
    """批量导入页面"""

    st.title("📥 批量导入合约地址")

    # 初始化 session state
    if 'batch_addresses' not in st.session_state:
        st.session_state['batch_addresses'] = []
    
    # 方式 1: 文本框输入
    with st.expander("✍️ 文本输入", expanded=True):
        st.markdown("""
        <div style="background: rgba(0, 255, 65, 0.1); padding: 1rem; border-radius: 8px; border-left: 4px solid #00ff41;">
            <p style="margin: 0; color: #00ff41;">💡 每行输入一个地址，支持批量粘贴</p>
        </div>
        """, unsafe_allow_html=True)
        
        addresses_text = st.text_area(
            "输入地址（每行一个）",
            height=200,
            placeholder="0x1234567890123456789012345678901234567890\n0x5678901234567890123456789012345678901234\n0xabcdef1234567890123456789012345678901234",
            key="text_input"
        )
        
        col1, col2 = st.columns([3, 1])
        
        with col1:
            if st.button("📝 导入文本地址", type="primary", use_container_width=True):
                addresses = [a.strip() for a in addresses_text.split('\n') if a.strip()]
                st.session_state['batch_addresses'] = addresses
                st.success(f"✅ 已导入 {len(addresses)} 个地址")
                st.rerun()

        with col2:
            if st.button("🗑️ 清空", use_container_width=True):
                st.session_state['batch_addresses'] = []
                st.rerun()
    
    # 方式 2: CSV/Excel 上传
    with st.expander("📄 文件上传"):
        st.markdown("""
        <div style="background: rgba(0, 217, 255, 0.1); padding: 1rem; border-radius: 8px; border-left: 4px solid #00d9ff;">
            <p style="margin: 0; color: #00d9ff;">📋 支持 CSV 和 Excel 文件，需包含 'address' 列</p>
        </div>
        """, unsafe_allow_html=True)
        
        uploaded_file = st.file_uploader(
            "选择文件",
            type=['csv', 'xlsx', 'xls', 'txt'],
            help="文件应包含 'address' 列，或每行一个地址（TXT）",
            key="file_upload"
        )
        
        if uploaded_file:
            try:
                # 读取文件
                if uploaded_file.name.endswith('.csv'):
                    df = pd.read_csv(uploaded_file)
                elif uploaded_file.name.endswith(('.xlsx', '.xls')):
                    df = pd.read_excel(uploaded_file)
                elif uploaded_file.name.endswith('.txt'):
                    content = uploaded_file.read().decode('utf-8')
                    addresses = [a.strip() for a in content.split('\n') if a.strip()]
                    df = pd.DataFrame({'address': addresses})
                else:
                    st.error("❌ 不支持的文件类型")
                    return
                
                # 提取地址
                if 'address' in df.columns:
                    addresses = df['address'].dropna().astype(str).tolist()
                elif len(df.columns) == 1:
                    addresses = df.iloc[:, 0].dropna().astype(str).tolist()
                else:
                    st.error("❌ 文件必须包含 'address' 列")
                    return
                
                st.session_state['batch_addresses'] = addresses
                
                # 显示预览
                st.success(f"✅ 已导入 {len(addresses)} 个地址")
                
                with st.expander("📊 数据预览"):
                    st.dataframe(df.head(10), use_container_width=True)
                
                st.rerun()
                
            except Exception as e:
                st.error(f"❌ 文件解析失败: {e}")
    
    # 方式 3: 示例模板
    with st.expander("📝 下载模板"):
        st.markdown("下载示例模板，填写后上传")
        
        # 生成示例数据
        example_df = pd.DataFrame({
            'address': [
                '0x1234567890123456789012345678901234567890',
                '0x5678901234567890123456789012345678901234',
                '0xabcdef1234567890123456789012345678901234'
            ],
            'name': ['Contract 1', 'Contract 2', 'Contract 3'],
            'note': ['Example 1', 'Example 2', 'Example 3']
        })
        
        col1, col2 = st.columns(2)
        
        with col1:
            csv_data = example_df.to_csv(index=False).encode('utf-8')
            st.download_button(
                "📄 下载 CSV 模板",
                csv_data,
                "batch_import_template.csv",
                "text/csv",
                use_container_width=True
            )
        
        with col2:
            excel_buffer = io.BytesIO()
            with pd.ExcelWriter(excel_buffer, engine='openpyxl') as writer:
                example_df.to_excel(writer, sheet_name='Addresses', index=False)
            excel_data = excel_buffer.getvalue()
            
            st.download_button(
                "📊 下载 Excel 模板",
                excel_data,
                "batch_import_template.xlsx",
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True
            )
    
    # 显示已导入地址
    if st.session_state['batch_addresses']:
        addresses = st.session_state['batch_addresses']
        
        st.markdown("---")
        st.subheader(f"📋 已导入地址 ({len(addresses)} 个)")
        
        # 统计信息
        col1, col2, col3, col4 = st.columns(4)
        
        valid_addresses = [a for a in addresses if len(a) == 42 and a.startswith('0x')]
        invalid_addresses = [a for a in addresses if a not in valid_addresses]
        
        with col1:
            st.metric("总数", len(addresses))
        with col2:
            st.metric("有效", len(valid_addresses), delta=f"{len(valid_addresses)/len(addresses)*100:.1f}%")
        with col3:
            st.metric("无效", len(invalid_addresses), delta=f"-{len(invalid_addresses)}" if invalid_addresses else None)
        with col4:
            st.metric("待扫描", len(valid_addresses))
        
        # 地址列表
        with st.expander("📜 查看地址列表", expanded=False):
            # 分页显示
            page_size = 50
            total_pages = (len(addresses) + page_size - 1) // page_size
            
            if total_pages > 1:
                page = st.selectbox("页码", range(1, total_pages + 1))
                start_idx = (page - 1) * page_size
                end_idx = min(start_idx + page_size, len(addresses))
            else:
                start_idx = 0
                end_idx = len(addresses)
            
            # 显示地址
            for i, addr in enumerate(addresses[start_idx:end_idx], start_idx + 1):
                is_valid = len(addr) == 42 and addr.startswith('0x')
                icon = "✅" if is_valid else "❌"
                st.text(f"{i}. {icon} {addr}")
        
        # 无效地址警告
        if invalid_addresses:
            with st.expander(f"⚠️ 无效地址 ({len(invalid_addresses)} 个)", expanded=False):
                for addr in invalid_addresses[:20]:
                    st.text(f"❌ {addr}")
                if len(invalid_addresses) > 20:
                    st.info(f"... 还有 {len(invalid_addresses) - 20} 个无效地址")
        
        # 开始扫描按钮
        st.markdown("---")
        
        col1, col2, col3 = st.columns([2, 2, 1])
        
        with col1:
            if st.button("🚀 开始批量扫描", type="primary", use_container_width=True, disabled=len(valid_addresses) == 0):
                st.session_state['start_batch_scan'] = True
                st.session_state['scan_addresses'] = valid_addresses
                st.switch_page("pages/batch_scan.py")

        with col2:
            if st.button("🔍 验证地址", use_container_width=True):
                st.session_state['validate_addresses'] = True
                st.rerun()

        with col3:
            if st.button("🗑️ 清空", use_container_width=True):
                st.session_state['batch_addresses'] = []
                st.rerun()


if __name__ == "__main__":
    render_batch_import_page()
