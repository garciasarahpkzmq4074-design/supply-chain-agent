"""采购询价智能体页面"""
import streamlit as st
import pandas as pd
from agents.procurement_agent import create_procurement_agent
from ui.components import render_ai_response
from agents.base_agent import invoke_agent
import database as db


def render_procurement_page():
    st.title("📋 采购询价智能体")

    tab1, tab2 = st.tabs(["💬 AI 对话分析", "📊 采购数据"])

    with tab1:
        if "procurement_agent" not in st.session_state:
            try:
                st.session_state.procurement_agent = create_procurement_agent()
            except Exception as e:
                st.error(f"Agent 初始化失败: {e}")

        if st.session_state.get("procurement_agent"):
            c1, c2, c3 = st.columns(3)
            if c1.button("📋 补货需求", use_container_width=True):
                with st.spinner("Agent 分析中..."):
                    r = invoke_agent(st.session_state.procurement_agent, "调用get_replenishment_needs获取补货需求，调用get_all_suppliers查看供应商，给采购优先级建议")
                    st.session_state.proc_result = r
            if c2.button("📊 供应商一览", use_container_width=True):
                with st.spinner("Agent 分析中..."):
                    r = invoke_agent(st.session_state.procurement_agent, "调用get_all_suppliers获取供应商名录，评估各供应商")
                    st.session_state.proc_result = r
            if c3.button("💰 比价分析", use_container_width=True):
                with st.spinner("Agent 分析中..."):
                    needs = [(s["code"], s["name"]) for s in db.get_inventory_summary()
                             if (s.get("current_stock") or 0) <= (s["reorder_point"] or 0)]
                    if needs:
                        codes = ", ".join([n[0] for n in needs[:3]])
                        r = invoke_agent(st.session_state.procurement_agent, f"对比以下物料供应商报价: {codes}")
                        st.session_state.proc_result = r
                    else:
                        st.session_state.proc_result = "✅ 无物料需补货"

            st.divider()
            user_q = st.chat_input("采购相关问题...")
            if user_q:
                with st.spinner("Agent 思考中..."):
                    try:
                        r = invoke_agent(st.session_state.procurement_agent, user_q)
                        st.session_state.proc_result = r
                    except Exception as e:
                        st.session_state.proc_result = f"❌ Agent 出错: {e}"

            if "proc_result" in st.session_state:
                render_ai_response(st.session_state.proc_result)

    with tab2:
        st.subheader("采购订单")
        orders = db.get_all_orders()
        if orders:
            st.dataframe(pd.DataFrame(orders), use_container_width=True, hide_index=True)
        st.subheader("供应商")
        sups = db.get_all_suppliers()
        if sups:
            st.dataframe(pd.DataFrame(sups), use_container_width=True, hide_index=True)
