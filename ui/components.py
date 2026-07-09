"""公共 UI 组件"""
import streamlit as st
import database as db


def render_kpi_cards():
    metrics = db.get_dashboard_metrics()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("物料总数", metrics["total_materials"])
    c2.metric("库存总值", f"¥{metrics['total_value']:,.0f}")
    c3.metric("低库存预警", metrics["low_stock_count"], delta_color="inverse")
    c4.metric("待处理对账", metrics["pending_reconciliation"])
    return metrics


def render_low_stock_table():
    summary = db.get_inventory_summary()
    alerts = [(s["code"], s["name"], s.get("current_stock") or 0,
               s["safety_stock"] or 0, s["reorder_point"] or 0)
              for s in summary if (s.get("current_stock") or 0) <= (s["reorder_point"] or 0)]
    if alerts:
        st.subheader(f"⚠️ 库存预警 ({len(alerts)} 项)")
        data = []
        for code, name, stock, ss, rp in alerts:
            lvl = "🔴 缺料" if stock <= (ss or 1) else "🟡 需补货"
            data.append([code, name, stock, ss, rp, lvl])
        st.dataframe(data, column_config={"0":"编码","1":"名称","2":"当前库存","3":"安全库存","4":"再订货点","5":"状态"},
                     use_container_width=True, hide_index=True)
    else:
        st.success("✅ 所有物料库存充足")


def render_ai_response(result: str):
    if result:
        st.markdown("### 🤖 AI 分析结果")
        st.markdown(result)
    else:
        st.info("输入问题，Agent 将自动分析")


def render_file_upload(label: str, key: str):
    return st.file_uploader(label, type=["xlsx", "xls", "csv"], key=key)
