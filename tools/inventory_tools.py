"""库存智能体工具集"""
from langchain.tools import tool
import database as db
import numpy as np


@tool
def query_inventory_summary() -> str:
    """获取所有物料库存总览：编码、名称、当前库存、安全库存、再订货点、近30天消耗。用于全局库存分析。"""
    rows = db.get_inventory_summary()
    if not rows:
        return "暂无库存数据，请先上传库存台账"
    lines = ["物料编码 | 名称 | 当前库存 | 安全库存 | 再订货点 | 30天消耗"]
    for r in rows:
        lines.append(f"{r['code']} | {r['name']} | {r.get('current_stock') or 0} | {r['safety_stock']} | {r['reorder_point']} | {r.get('month_consumption') or 0}")
    return "\n".join(lines)


@tool
def get_material_detail(material_code: str) -> str:
    """查询单个物料详情。参数 material_code 为物料编码。"""
    mat = db.get_material(material_code)
    if not mat:
        return f"未找到物料 {material_code}"
    summary = db.get_inventory_summary()
    info = next((s for s in summary if s["code"] == material_code), {})
    return (f"物料 {mat['code']} {mat['name']} | 分类: {mat['category']} | 单位: {mat['unit']}\n"
            f"当前库存: {info.get('current_stock','?')} | 安全库存: {mat['safety_stock']} | 再订货点: {mat['reorder_point']}\n"
            f"30天消耗: {info.get('month_consumption','?')} | 提前期: {mat['lead_time_days']}天 | 单价: ¥{mat['unit_price']}")


@tool
def get_consumption_history(material_code: str, days: int = 90) -> str:
    """获取物料消耗历史。material_code 物料编码，days 天数(默认90)。"""
    rows = db.get_consumption_history(material_code, days)
    if not rows:
        return f"物料 {material_code} 近{days}天无消耗记录"
    lines = [f"{material_code} 近{days}天消耗:", "日期 | 期初 | 入库 | 出库 | 结存"]
    for r in rows[:30]:
        lines.append(f"{r['record_date']} | {r['beginning_qty']} | {r['in_qty']} | {r['out_qty']} | {r['ending_qty']}")
    return "\n".join(lines)


@tool
def calc_safety_stock(material_code: str, service_level: float = 0.95) -> str:
    """计算安全库存和再订货点。material_code 物料编码，service_level 服务水平(默认0.95)。"""
    rows = db.get_consumption_history(material_code, 90)
    if len(rows) < 5:
        return f"物料 {material_code} 历史数据不足（需≥5天），无法计算"
    daily_out = [r["out_qty"] for r in rows if r["out_qty"] > 0]
    if not daily_out:
        return f"物料 {material_code} 近90天无出库"
    avg_demand = np.mean(daily_out)
    std_demand = np.std(daily_out) if len(daily_out) > 1 else avg_demand * 0.2
    mat = db.get_material(material_code)
    lead_time = mat["lead_time_days"] if mat else 7
    z_map = {0.90: 1.28, 0.95: 1.65, 0.98: 2.05, 0.99: 2.33}
    z = z_map.get(service_level, 1.65)
    ss = z * std_demand * (lead_time ** 0.5)
    rop = avg_demand * lead_time + ss
    return (f"物料 {material_code} | 日均消耗: {avg_demand:.2f} | 标准差: {std_demand:.2f}\n"
            f"提前期: {lead_time}天 | 服务水平: {service_level*100:.0f}% (Z={z})\n"
            f"安全库存: {ss:.0f} | 再订货点: {rop:.0f}")


@tool
def find_slow_moving(days_threshold: int = 90) -> str:
    """识别呆滞物料。days_threshold 天数阈值(默认90天无出库)。"""
    summary = db.get_inventory_summary()
    slow = []
    for s in summary:
        rows = db.get_consumption_history(s["code"], days_threshold)
        total_out = sum(r["out_qty"] for r in rows)
        stock = s.get("current_stock") or 0
        if total_out == 0 and stock > 0:
            mat = db.get_material(s["code"])
            val = stock * (mat["unit_price"] if mat else 0)
            slow.append((s["code"], s["name"], stock, days_threshold, val))
    if not slow:
        return "未发现呆滞物料"
    lines = ["呆滞物料清单 (>{}天无出库):".format(days_threshold), "编码 | 名称 | 库存 | 占用资金"]
    for code, name, qty, d, val in slow:
        lines.append(f"{code} | {name} | {qty} | ¥{val:.0f}")
    lines.append(f"共 {len(slow)} 项，资金占用 ¥{sum(v for _,_,_,_,v in slow):,.0f}")
    return "\n".join(lines)


@tool
def get_inventory_health() -> str:
    """全局库存健康度评估。"""
    m = db.get_dashboard_metrics()
    return (f"库存健康度:\n物料总数: {m['total_materials']} | 库存总值: ¥{m['total_value']:,.0f}\n"
            f"低库存预警: {m['low_stock_count']} 项 | 待处理对账差异: {m['pending_reconciliation']} 条")
