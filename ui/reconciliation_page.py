"""来料对账智能体页面"""
import streamlit as st
import os
import pandas as pd
import database as db
from agents.reconciliation_agent import create_reconciliation_agent
from ui.components import render_ai_response
from agents.base_agent import invoke_agent


def render_reconciliation_page():
    st.title("🧾 来料对账智能体")

    tab1, tab2 = st.tabs(["💬 AI 对账分析", "📥 导入三单"])

    with tab1:
        if "reconciliation_agent" not in st.session_state:
            try:
                st.session_state.reconciliation_agent = create_reconciliation_agent()
            except Exception as e:
                st.error(f"Agent 初始化失败: {e}")

        if st.session_state.get("reconciliation_agent"):
            c1, c2 = st.columns(2)
            if c1.button("📊 对账总览", use_container_width=True):
                with st.spinner("Agent 分析中..."):
                    r = invoke_agent(st.session_state.reconciliation_agent, "调用get_reconciliation_summary和detect_discrepancies，给对账结论")
                    st.session_state.rec_result = r
            if c2.button("⚠️ 差异检测", use_container_width=True):
                with st.spinner("Agent 分析中..."):
                    r = invoke_agent(st.session_state.reconciliation_agent, "调用detect_discrepancies(tolerance_percent=1.0)，按金额排序给处理优先级")
                    st.session_state.rec_result = r

            st.divider()
            user_q = st.chat_input("对账相关问题...")
            if user_q:
                with st.spinner("Agent 分析中..."):
                    try:
                        r = invoke_agent(st.session_state.reconciliation_agent, user_q)
                        st.session_state.rec_result = r
                    except Exception as e:
                        st.session_state.rec_result = f"❌ Agent 出错: {e}"

            if "rec_result" in st.session_state:
                render_ai_response(st.session_state.rec_result)

    with tab2:
        st.subheader("📤 上传三单数据")
        rec = st.file_uploader("上传对账 Excel", type=["xlsx", "xls", "csv"], key="rec_up")
        if rec:
            fp = os.path.join("data", "uploads", rec.name)
            os.makedirs(os.path.dirname(fp), exist_ok=True)
            with open(fp, "wb") as f:
                f.write(rec.getbuffer())
            if st.button("导入对账数据"):
                try:
                    dfs = pd.read_excel(fp, sheet_name=None)
                    total = 0
                    for sn, df in dfs.items():
                        if df.empty or len(df.columns) < 8:
                            continue
                        records = []
                        for _, row in df.iterrows():
                            code = str(row.iloc[0]).strip()
                            mat = db.get_material(code)
                            records.append({
                                "material_id": mat["id"] if mat else 1,
                                "order_no": str(row.iloc[1]) if pd.notna(row.iloc[1]) else "",
                                "invoice_no": str(row.iloc[2]) if pd.notna(row.iloc[2]) else "",
                                "invoice_qty": float(row.iloc[3]) if pd.notna(row.iloc[3]) else 0,
                                "invoice_price": float(row.iloc[4]) if pd.notna(row.iloc[4]) else 0,
                                "invoice_amount": float(row.iloc[5]) if pd.notna(row.iloc[5]) else 0,
                                "delivery_qty": float(row.iloc[6]) if pd.notna(row.iloc[6]) else 0,
                                "receipt_qty": float(row.iloc[7]) if pd.notna(row.iloc[7]) else 0,
                            })
                        if records:
                            db.insert_reconciliation(records)
                            total += len(records)
                    st.success(f"✅ 导入 {total} 条对账记录")
                    st.session_state.pop("reconciliation_agent", None)
                except Exception as e:
                    st.error(f"导入失败: {e}")

        st.divider()
        st.subheader("对账记录")
        records = db.get_reconciliation_summary()
        if records:
            st.dataframe(pd.DataFrame(records), use_container_width=True, hide_index=True)
