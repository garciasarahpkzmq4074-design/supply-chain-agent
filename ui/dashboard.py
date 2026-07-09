"""领导驾驶舱"""
import streamlit as st
from ui.components import render_kpi_cards, render_low_stock_table
from agents.base_agent import query_llm
import database as db


def render_dashboard():
    st.title("📊 供应链管理驾驶舱")
    metrics = render_kpi_cards()
    st.divider()

    left, right = st.columns([3, 2])

    with left:
        render_low_stock_table()
        summary = db.get_inventory_summary()
        slow = sum(1 for s in summary if (s.get("month_consumption") or 0) == 0 and (s.get("current_stock") or 0) > 0)
        if slow > 0:
            st.warning(f"🟠 呆滞物料: {slow} 项（>90天无消耗）")

    with right:
        st.subheader("🤖 AI 总结")
        if st.button("生成总结", key="dash_summary"):
            with st.spinner("分析中..."):
                prompt = (f"基于以下数据，用3句话概括供应链健康：\n"
                          f"物料: {metrics['total_materials']} | 库存值: ¥{metrics['total_value']:,.0f}\n"
                          f"预警: {metrics['low_stock_count']}项 | 呆滞: {slow}项 | 对账差异: {metrics['pending_reconciliation']}条")
                st.success(query_llm(prompt))
