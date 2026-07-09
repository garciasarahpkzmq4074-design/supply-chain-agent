"""库存智能体页面"""
import streamlit as st
import os
import pandas as pd
from agents.inventory_agent import create_inventory_agent
from ui.components import render_ai_response
from agents.base_agent import invoke_agent
from excel_parser import import_inventory_transactions, import_suppliers_excel, generate_inventory_template
import database as db


def render_inventory_page():
    st.title("📦 库存智能体")

    tab1, tab2, tab3 = st.tabs(["💬 AI 对话分析", "📥 数据导入", "📋 数据浏览"])

    with tab1:
        if "inventory_agent" not in st.session_state:
            try:
                st.session_state.inventory_agent = create_inventory_agent()
            except Exception as e:
                st.error(f"Agent 初始化失败: {e}。请确保 Ollama 正在运行。")

        if st.session_state.get("inventory_agent"):
            st.caption("快捷分析")
            c1, c2, c3 = st.columns(3)
            if c1.button("📊 库存健康度", use_container_width=True):
                with st.spinner("Agent 分析中..."):
                    r = invoke_agent(st.session_state.inventory_agent, "调用get_inventory_health和query_inventory_summary，评估库存健康，指出最严重3个问题")
                    st.session_state.inv_result = r
            if c2.button("⚠️ 呆滞料分析", use_container_width=True):
                with st.spinner("Agent 分析中..."):
                    r = invoke_agent(st.session_state.inventory_agent, "调用find_slow_moving识别呆滞物料，然后调用query_inventory_summary，给出处置建议")
                    st.session_state.inv_result = r
            if c3.button("🔍 安全库存重算", use_container_width=True):
                with st.spinner("Agent 分析中..."):
                    summary = db.get_inventory_summary()
                    codes = [s["code"] for s in summary[:5] if (s.get("current_stock") or 0) > 0]
                    st.session_state.inv_result = "可用物料:\n" + "\n".join(f"- {c}" for c in codes)

            st.divider()
            user_q = st.chat_input("库存相关问题...")
            if user_q:
                with st.spinner("Agent 思考+调工具..."):
                    try:
                        r = invoke_agent(st.session_state.inventory_agent, user_q)
                        st.session_state.inv_result = r
                    except Exception as e:
                        st.session_state.inv_result = f"❌ Agent 出错: {e}"

            if "inv_result" in st.session_state:
                render_ai_response(st.session_state.inv_result)

    with tab2:
        ca, cb = st.columns(2)
        with ca:
            st.subheader("📋 库存台账")
            inv = st.file_uploader("上传 Excel", type=["xlsx", "xls", "csv"], key="inv_up")
            if inv:
                fp = os.path.join("data", "uploads", inv.name)
                os.makedirs(os.path.dirname(fp), exist_ok=True)
                with open(fp, "wb") as f:
                    f.write(inv.getbuffer())
                if st.button("导入库存", key="btn_inv"):
                    with st.spinner("导入中..."):
                        r = import_inventory_transactions(fp)
                        if r["success"]:
                            st.success(f"✅ {r['records_inserted']} 条记录")
                            st.session_state.pop("inventory_agent", None)
                        else:
                            st.error(r["errors"])
            with st.expander("📥 下载模板"):
                if st.button("生成库存模板"):
                    st.success(f"模板: {generate_inventory_template()}")

        with cb:
            st.subheader("🏭 供应商")
            sup = st.file_uploader("上传供应商 Excel", type=["xlsx", "xls", "csv"], key="sup_up")
            if sup:
                fp = os.path.join("data", "uploads", sup.name)
                os.makedirs(os.path.dirname(fp), exist_ok=True)
                with open(fp, "wb") as f:
                    f.write(sup.getbuffer())
                if st.button("导入供应商", key="btn_sup"):
                    r = import_suppliers_excel(fp)
                    if r["success"]:
                        st.success(f"✅ {r['suppliers_imported']} 个供应商")

    with tab3:
        st.subheader("库存总览")
        summary = db.get_inventory_summary()
        if summary:
            st.dataframe(pd.DataFrame(summary), use_container_width=True, hide_index=True)
        st.subheader("供应商")
        sups = db.get_all_suppliers()
        if sups:
            st.dataframe(pd.DataFrame(sups), use_container_width=True, hide_index=True)
