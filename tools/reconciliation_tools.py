"""来料对账智能体工具集"""
from langchain.tools import tool
import database as db


@tool
def get_reconciliation_summary() -> str:
    """获取对账总览：一致/有差异条数统计。"""
    records = db.get_reconciliation_summary()
    if not records:
        return "暂无对账数据，请上传三单文件"
    ok = sum(1 for r in records if r["status"] == "一致")
    diff = sum(1 for r in records if r["status"] == "有差异")
    return f"对账总览: 共 {len(records)} 条 | ✅ 一致: {ok} 条 | ⚠️ 有差异: {diff} 条"


@tool
def detect_discrepancies(tolerance_percent: float = 1.0) -> str:
    """检测超容差差异。tolerance_percent 容差百分比(默认1.0即1%)。"""
    records = db.get_reconciliation_summary()
    if not records:
        return "暂无对账数据"
    anomalies = []
    for r in records:
        if r["status"] != "有差异":
            continue
        iq = r.get("invoice_qty") or 0
        rq = r.get("receipt_qty") or 1
        if rq == 0:
            rq = 1
        qty_pct = abs(iq - rq) / rq * 100
        ip = r.get("invoice_price") or 0
        amt_expected = rq * ip
        amt_actual = r.get("invoice_amount") or 0
        if amt_expected > 0:
            amt_pct = abs(amt_actual - amt_expected) / amt_expected * 100
        else:
            amt_pct = 0
        if qty_pct > tolerance_percent or amt_pct > tolerance_percent:
            anomalies.append((r.get("material_name", "?"), r.get("order_no", ""), r.get("invoice_no", ""),
                              iq, rq, qty_pct, amt_pct))
    if not anomalies:
        return f"✅ 所有差异在容差范围（{tolerance_percent}%）内"
    lines = [f"超容差异 ({tolerance_percent}%):", "物料 | 单号 | 发票号 | 发票量 | 入库量 | 量差% | 金额差%"]
    for a in anomalies:
        lines.append(f"{a[0]} | {a[1]} | {a[2]} | {a[3]} | {a[4]} | {a[5]:.1f}% | {a[6]:.1f}%")
    lines.append(f"\n共 {len(anomalies)} 条需人工复核")
    return "\n".join(lines)


@tool
def get_material_reconciliation(material_code: str) -> str:
    """查询某物料的对账记录。material_code 物料编码。"""
    mat = db.get_material(material_code)
    if not mat:
        return f"物料 {material_code} 不存在"
    records = [r for r in db.get_reconciliation_summary() if r.get("material_id") == mat["id"]]
    if not records:
        return f"物料 {material_code} 无对账记录"
    lines = [f"{material_code} {mat['name']} 对账:", "发票号 | 发票量 | 发票金额 | 送货量 | 入库量 | 状态"]
    for r in records:
        lines.append(f"{r.get('invoice_no','')} | {r.get('invoice_qty',0)} | ¥{r.get('invoice_amount',0):.0f} | {r.get('delivery_qty',0)} | {r.get('receipt_qty',0)} | {r['status']}")
    return "\n".join(lines)
