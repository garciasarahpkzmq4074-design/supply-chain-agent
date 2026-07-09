"""采购仓储供应链智能体 — 主入口"""
import streamlit as st

st.set_page_config(page_title="供应链智能体", page_icon="🏭", layout="wide", initial_sidebar_state="expanded")

from models.schemas import init_db
init_db()

from ui.dashboard import render_dashboard
from ui.inventory_page import render_inventory_page
from ui.procurement_page import render_procurement_page
from ui.reconciliation_page import render_reconciliation_page


def main():
    with st.sidebar:
        st.title("🏭 供应链智能体")
        page = st.radio("", ["📊 领导驾驶舱", "📦 库存智能体", "📋 采购询价智能体", "🧾 来料对账智能体", "⚙️ 系统设置"], label_visibility="collapsed")
        st.divider()
        try:
            import requests
            r = requests.get("http://localhost:11434/api/tags", timeout=3)
            st.success("🟢 Ollama 在线" if r.status_code == 200 else "🟡 Ollama 异常")
        except Exception:
            st.warning("🟡 Ollama 未连接")
        st.caption("数据不出内网 | 本地 AI 优先")

    if "领导驾驶舱" in page:
        render_dashboard()
    elif "库存" in page:
        render_inventory_page()
    elif "采购" in page:
        render_procurement_page()
    elif "对账" in page:
        render_reconciliation_page()
    elif "设置" in page:
        st.title("⚙️ 系统设置")
        st.code("启动: streamlit run app.py\n模型: qwen2.5:7b\n云端: DEEPSEEK_API_KEY=sk-xxx")
        if st.button("🗑️ 清除缓存"):
            st.session_state.clear()
            st.rerun()


if __name__ == "__main__":
    main()
