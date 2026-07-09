"""数据库操作封装 — CRUD 与业务查询"""
import sqlite3
from models.schemas import get_connection


# ===== 物料 =====

def get_all_materials():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM materials ORDER BY code").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_material(code):
    conn = get_connection()
    row = conn.execute("SELECT * FROM materials WHERE code=?", (code,)).fetchone()
    conn.close()
    return dict(row) if row else None


def upsert_material(data: dict):
    conn = get_connection()
    existing = conn.execute("SELECT id FROM materials WHERE code=?", (data["code"],)).fetchone()
    if existing:
        conn.execute("""UPDATE materials SET name=?,category=?,unit=?,safety_stock=?,
                        reorder_point=?,lead_time_days=?,unit_price=?,supplier_id=?
                        WHERE code=?""",
                     (data["name"], data.get("category"), data.get("unit"),
                      data.get("safety_stock", 0), data.get("reorder_point", 0),
                      data.get("lead_time_days", 7), data.get("unit_price", 0),
                      data.get("supplier_id"), data["code"]))
    else:
        conn.execute("""INSERT INTO materials (code,name,category,unit,safety_stock,
                        reorder_point,lead_time_days,unit_price,supplier_id)
                        VALUES (?,?,?,?,?,?,?,?,?)""",
                     (data["code"], data["name"], data.get("category"), data.get("unit", "个"),
                      data.get("safety_stock", 0), data.get("reorder_point", 0),
                      data.get("lead_time_days", 7), data.get("unit_price", 0),
                      data.get("supplier_id")))
    conn.commit()
    conn.close()


# ===== 库存台账 =====

def insert_inventory_records(records: list):
    conn = get_connection()
    for r in records:
        conn.execute("""INSERT INTO inventory_records (material_id,record_date,beginning_qty,
                        in_qty,out_qty,ending_qty,source_file)
                        VALUES (?,?,?,?,?,?,?)""",
                     (r["material_id"], r["record_date"], r.get("beginning_qty", 0),
                      r.get("in_qty", 0), r.get("out_qty", 0), r.get("ending_qty", 0),
                      r.get("source_file", "")))
    conn.commit()
    conn.close()


def get_inventory_summary():
    conn = get_connection()
    rows = conn.execute("""
        SELECT m.code, m.name, m.category, m.unit, m.safety_stock, m.reorder_point,
               (SELECT ending_qty FROM inventory_records WHERE material_id=m.id
                ORDER BY record_date DESC LIMIT 1) as current_stock,
               (SELECT SUM(out_qty) FROM inventory_records WHERE material_id=m.id
                AND record_date >= date('now','-30 days')) as month_consumption
        FROM materials m ORDER BY m.code
    """).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_consumption_history(material_code: str, days: int = 90):
    conn = get_connection()
    rows = conn.execute("""
        SELECT r.record_date, r.beginning_qty, r.in_qty, r.out_qty, r.ending_qty
        FROM inventory_records r
        JOIN materials m ON r.material_id = m.id
        WHERE m.code = ? AND r.record_date >= date('now', '-' || ? || ' days')
        ORDER BY r.record_date DESC
    """, (material_code, days)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ===== 供应商 =====

def get_all_suppliers():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM suppliers ORDER BY name").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def upsert_supplier(data: dict):
    conn = get_connection()
    existing = conn.execute("SELECT id FROM suppliers WHERE code=?", (data["code"],)).fetchone()
    if existing:
        conn.execute("""UPDATE suppliers SET name=?,contact_person=?,phone=?,email=?,
                        payment_terms=?,rating=? WHERE code=?""",
                     (data["name"], data.get("contact_person"), data.get("phone"),
                      data.get("email"), data.get("payment_terms"),
                      data.get("rating", 3), data["code"]))
    else:
        conn.execute("""INSERT INTO suppliers (code,name,contact_person,phone,email,
                        payment_terms,rating) VALUES (?,?,?,?,?,?,?)""",
                     (data["code"], data["name"], data.get("contact_person"),
                      data.get("phone"), data.get("email"),
                      data.get("payment_terms"), data.get("rating", 3)))
    conn.commit()
    conn.close()


# ===== 采购订单 =====

def get_all_orders():
    conn = get_connection()
    rows = conn.execute("""SELECT po.*, m.name as material_name, s.name as supplier_name
                           FROM purchase_orders po
                           LEFT JOIN materials m ON po.material_id = m.id
                           LEFT JOIN suppliers s ON po.supplier_id = s.id
                           ORDER BY po.order_date DESC""").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def insert_order(data: dict):
    conn = get_connection()
    conn.execute("""INSERT INTO purchase_orders (order_no,material_id,supplier_id,order_qty,
                    unit_price,total_amount,order_date,expected_date,status)
                    VALUES (?,?,?,?,?,?,?,?,?)""",
                 (data["order_no"], data["material_id"], data.get("supplier_id"),
                  data["order_qty"], data.get("unit_price", 0), data.get("total_amount", 0),
                  data.get("order_date"), data.get("expected_date"), data.get("status", "询价")))
    conn.commit()
    conn.close()


# ===== 对账 =====

def insert_reconciliation(records: list):
    conn = get_connection()
    for r in records:
        qty_ok = 1 if abs(r.get("invoice_qty", 0) - r.get("receipt_qty", 0)) < 0.001 else 0
        price_ok = 1 if abs(r.get("invoice_price", 0) - r.get("receipt_qty", 0) * r.get("unit_price", 0)) < 0.01 else 0
        amt_ok = 1 if abs(r.get("invoice_amount", 0) - r.get("receipt_qty", 0) * r.get("invoice_price", 0)) < 0.01 else 0

        conn.execute("""INSERT INTO reconciliation (material_id,order_no,invoice_no,
                        invoice_qty,invoice_price,invoice_amount,delivery_qty,receipt_qty,
                        qty_match,price_match,amount_match,discrepancy_note,status)
                        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                     (r["material_id"], r.get("order_no"), r.get("invoice_no"),
                      r.get("invoice_qty"), r.get("invoice_price"), r.get("invoice_amount"),
                      r.get("delivery_qty"), r.get("receipt_qty"),
                      qty_ok, price_ok, amt_ok,
                      r.get("discrepancy_note", ""),
                      "一致" if (qty_ok and price_ok and amt_ok) else "有差异"))
    conn.commit()
    conn.close()


def get_reconciliation_summary():
    conn = get_connection()
    rows = conn.execute("""SELECT r.*, m.name as material_name
                           FROM reconciliation r
                           LEFT JOIN materials m ON r.material_id = m.id
                           ORDER BY r.created_at DESC""").fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ===== 仪表盘 =====

def get_dashboard_metrics():
    conn = get_connection()
    total_materials = conn.execute("SELECT COUNT(*) as n FROM materials").fetchone()["n"]
    total_value = conn.execute("""
        SELECT SUM(m.unit_price * COALESCE(
            (SELECT ending_qty FROM inventory_records WHERE material_id=m.id
             ORDER BY record_date DESC LIMIT 1), 0)) as v
        FROM materials m
    """).fetchone()["v"] or 0
    low_stock = conn.execute("""
        SELECT COUNT(*) as n FROM materials m
        WHERE COALESCE((SELECT ending_qty FROM inventory_records WHERE material_id=m.id
                        ORDER BY record_date DESC LIMIT 1), 0) <= m.reorder_point
    """).fetchone()["n"]
    pending_rec = conn.execute(
        "SELECT COUNT(*) as n FROM reconciliation WHERE status='有差异'"
    ).fetchone()["n"]
    conn.close()
    return {
        "total_materials": total_materials,
        "total_value": total_value,
        "low_stock_count": low_stock,
        "pending_reconciliation": pending_rec
    }
