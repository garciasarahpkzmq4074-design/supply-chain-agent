"""采购询价智能体工具集"""
from langchain.tools import tool
import database as db


@tool
def get_replenishment_needs() -> str:
    """获取需补货物料清单：当前库存 ≤ 再订货点的物料。"""
    summary = db.get_inventory_summary()
    needs = [(s["code"], s["name"], s.get("current_stock") or 0, s["reorder_point"] or 0, s["safety_stock"] or 0)
             for s in summary if (s.get("current_stock") or 0) <= (s["reorder_point"] or 0)]
    if not needs:
        return "✅ 所有物料库存充足，无需补货"
    lines = ["需补货物料:", "编码 | 名称 | 当前库存 | 再订货点 | 建议采购量"]
    for c, n, stock, rp, ss in needs:
        lines.append(f"{c} | {n} | {stock} | {rp} | {max(rp - stock + ss, 0):.0f}")
    return "\n".join(lines)


@tool
def get_all_suppliers() -> str:
    """获取供应商名录。"""
    suppliers = db.get_all_suppliers()
    if not suppliers:
        return "暂无供应商数据"
    lines = ["供应商名录:", "编码 | 名称 | 联系人 | 电话 | 评级 | 账期"]
    for s in suppliers:
        lines.append(f"{s['code']} | {s['name']} | {s.get('contact_person','')} | {s.get('phone','')} | {'⭐'*s.get('rating',3)} | {s.get('payment_terms','')}")
    return "\n".join(lines)


@tool
def get_supplier_quotes(material_code: str) -> str:
    """获取某物料的所有采购/报价记录。material_code 物料编码。"""
    mat = db.get_material(material_code)
    if not mat:
        return f"物料 {material_code} 不存在"
    orders = [o for o in db.get_all_orders() if o["material_id"] == mat["id"]]
    if not orders:
        return f"物料 {material_code} 暂无采购记录"
    lines = [f"{material_code} {mat['name']} 采购记录:", "单号 | 供应商 | 数量 | 单价 | 金额 | 状态 | 日期"]
    for o in orders[:20]:
        lines.append(f"{o['order_no']} | {o.get('supplier_name','?')} | {o['order_qty']} | ¥{o.get('unit_price',0):.2f} | ¥{o.get('total_amount',0):.0f} | {o['status']} | {o.get('order_date','')}")
    return "\n".join(lines)


@tool
def compare_quotes(material_code: str) -> str:
    """比价分析：横向对比某物料各供应商报价。material_code 物料编码。"""
    mat = db.get_material(material_code)
    if not mat:
        return f"物料 {material_code} 不存在"
    quotes = [o for o in db.get_all_orders() if o["material_id"] == mat["id"] and o["status"] in ("询价", "已下单")]
    if not quotes:
        return f"物料 {material_code} 无报价数据"
    lines = ["比价:", "供应商 | 报价 | 数量 | 交期"]
    prices = []
    for q in quotes:
        lines.append(f"{q.get('supplier_name','?')} | ¥{q.get('unit_price',0):.2f} | {q['order_qty']} | {q.get('expected_date','?')}")
        if q.get("unit_price"):
            prices.append(q["unit_price"])
    if len(prices) >= 2 and min(prices) > 0:
        pct = (max(prices) - min(prices)) / min(prices) * 100
        if pct > 20:
            lines.append(f"\n⚠️ 价差 {pct:.1f}% (>20%)，建议核实")
    return "\n".join(lines)
