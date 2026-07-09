"""Excel 导入引擎 — 自动识别列名 + 容错解析"""
import pandas as pd
import os
from datetime import datetime
import database as db

COLUMN_MAPPING = {
    "物料编码": ["物料编码", "物料号", "物料代码", "material_code", "code", "SKU", "sku"],
    "物料名称": ["物料名称", "名称", "品名", "material_name", "name", "品名/规格"],
    "分类": ["分类", "类别", "category", "物料分类", "大类"],
    "单位": ["单位", "unit", "计量单位"],
    "日期": ["日期", "date", "时间", "记录日期", "日期时间", "业务日期"],
    "期初数量": ["期初数量", "期初", "beginning_qty", "上期结存"],
    "入库数量": ["入库数量", "入库", "in_qty", "收货数量", "收入数量"],
    "出库数量": ["出库数量", "出库", "out_qty", "领用数量", "发出数量", "消耗数量"],
    "结存数量": ["结存数量", "结存", "ending_qty", "库存数量", "期末数量"],
    "安全库存": ["安全库存", "safety_stock", "安全库存量"],
    "再订货点": ["再订货点", "reorder_point", "订货点"],
    "单价": ["单价", "unit_price", "参考单价", "价格"],
    "供应商编码": ["供应商编码", "供应商号", "supplier_code"],
    "供应商名称": ["供应商名称", "供应商", "supplier_name", "supplier"],
    "联系人": ["联系人", "contact_person", "联系人姓名"],
    "电话": ["电话", "phone", "联系电话"],
    "邮箱": ["邮箱", "email", "电子邮箱"],
    "账期": ["账期", "payment_terms", "付款条件"],
    "采购单号": ["采购单号", "订单号", "order_no", "PO号", "PO"],
    "采购数量": ["采购数量", "order_qty", "采购量"],
    "下单日期": ["下单日期", "order_date", "采购日期"],
    "预计到货": ["预计到货", "expected_date", "预计交货日期"],
    "实际到货": ["实际到货", "actual_date", "到货日期"],
    "发票号": ["发票号", "invoice_no", "发票号码"],
    "发票数量": ["发票数量", "invoice_qty"],
    "发票单价": ["发票单价", "invoice_price"],
    "发票金额": ["发票金额", "invoice_amount"],
    "送货数量": ["送货数量", "delivery_qty", "送货单数量"],
    "入库单数量": ["入库单数量", "receipt_qty", "实收数量"],
}


def detect_columns(df):
    """{目标字段: 实际列名}"""
    mapping = {}
    df_cols_lower = {c.lower().strip(): c for c in df.columns}
    for target, aliases in COLUMN_MAPPING.items():
        for alias in aliases:
            if alias.lower().strip() in df_cols_lower:
                mapping[target] = df_cols_lower[alias.lower().strip()]
                break
    return mapping


def clean_dataframe(df):
    df = df.dropna(how="all").reset_index(drop=True)
    for col in df.columns:
        mask = df[col].astype(str).str.contains("合计|总计|小计|sum|total", case=False, na=False)
        df = df[~mask]
        break
    for col in df.columns:
        if df[col].dtype == object:
            df[col] = pd.to_numeric(df[col], errors="ignore")
    return df


def import_inventory_transactions(file_path: str) -> dict:
    source_name = os.path.basename(file_path)
    try:
        dfs = pd.read_excel(file_path, sheet_name=None)
    except Exception:
        df = pd.read_excel(file_path)
        dfs = {"Sheet1": df}

    total_records = 0
    errors = []

    for sheet_name, df in dfs.items():
        if df.empty:
            continue
        df = clean_dataframe(df)
        mapping = detect_columns(df)

        if "物料编码" not in mapping:
            errors.append(f"Sheet '{sheet_name}': 未识别物料编码列")
            continue

        records = []
        for i, row in df.iterrows():
            code = str(row[mapping["物料编码"]]).strip()
            if not code or code == "nan":
                continue
            try:
                mat = db.get_material(code)
                if mat:
                    mat_id = mat["id"]
                else:
                    db.upsert_material({
                        "code": code,
                        "name": str(row.get(mapping.get("物料名称", ""), code)).strip() if "物料名称" in mapping else code,
                        "category": str(row.get(mapping.get("分类", ""), "")).strip() if "分类" in mapping else "",
                        "unit": str(row.get(mapping.get("单位",""),"个")).strip() if "单位" in mapping else "个",
                    })
                    mat = db.get_material(code)
                    mat_id = mat["id"]

                date_val = row[mapping["日期"]] if "日期" in mapping else datetime.now()
                if isinstance(date_val, str):
                    date_val = pd.to_datetime(date_val).date()
                elif hasattr(date_val, "date"):
                    date_val = date_val.date()

                records.append({
                    "material_id": mat_id,
                    "record_date": str(date_val),
                    "beginning_qty": float(row.get(mapping.get("期初数量", ""), 0) or 0),
                    "in_qty": float(row.get(mapping.get("入库数量", ""), 0) or 0),
                    "out_qty": float(row.get(mapping.get("出库数量", ""), 0) or 0),
                    "ending_qty": float(row.get(mapping.get("结存数量", ""), 0) or 0),
                    "source_file": source_name
                })
                total_records += 1
            except Exception as e:
                errors.append(f"行{i+2}: 处理失败 - {e}")

        if records:
            db.insert_inventory_records(records)

    return {
        "success": len(errors) == 0,
        "records_inserted": total_records,
        "sheets": len(dfs),
        "errors": errors,
        "columns_found": list(mapping.keys()) if 'mapping' in dir() and mapping else []
    }


def import_suppliers_excel(file_path: str) -> dict:
    try:
        dfs = pd.read_excel(file_path, sheet_name=None)
    except Exception:
        df = pd.read_excel(file_path)
        dfs = {"Sheet1": df}

    total = 0
    errors = []

    for sheet_name, df in dfs.items():
        if df.empty:
            continue
        df = clean_dataframe(df)
        mapping = detect_columns(df)

        has_code = "供应商编码" in mapping
        has_name = "供应商名称" in mapping
        if not has_code and not has_name:
            errors.append(f"Sheet '{sheet_name}': 未识别供应商编码/名称列")
            continue

        for i, row in df.iterrows():
            name_col = mapping.get("供应商名称") or mapping.get("供应商编码")
            code_col = mapping.get("供应商编码") or mapping.get("供应商名称")
            name = str(row[name_col]).strip()
            code = str(row[code_col]).strip()

            if not name or name == "nan":
                continue
            try:
                db.upsert_supplier({
                    "code": code,
                    "name": name,
                    "contact_person": str(row.get(mapping.get("联系人", ""), "")).strip() if "联系人" in mapping else "",
                    "phone": str(row.get(mapping.get("电话", ""), "")).strip() if "电话" in mapping else "",
                    "email": str(row.get(mapping.get("邮箱", ""), "")).strip() if "邮箱" in mapping else "",
                    "payment_terms": str(row.get(mapping.get("账期", ""), "")).strip() if "账期" in mapping else "",
                })
                total += 1
            except Exception as e:
                errors.append(f"行{i+2}: 导入失败 - {e}")

    return {"success": len(errors) == 0, "suppliers_imported": total, "errors": errors}


def generate_inventory_template() -> str:
    """生成库存台账模板"""
    import openpyxl
    from openpyxl.styles import Font, PatternFill
    wb = openpyxl.Workbook()
    ws1 = wb.active
    ws1.title = "物料主数据"
    for h in ["物料编码", "物料名称", "分类", "单位", "安全库存", "再订货点", "单价"]:
        ws1.append([]) if h == "物料编码" else None
    ws1.delete_rows(1, ws1.max_row)
    ws1.append(["物料编码", "物料名称", "分类", "单位", "安全库存", "再订货点", "单价"])
    ws1.append(["MAT001", "不锈钢板304", "原材料", "kg", 500, 300, 25.5])
    ws1.append(["MAT002", "M8螺栓", "标准件", "个", 2000, 1000, 0.15])

    ws2 = wb.create_sheet("库存流水")
    ws2.append(["物料编码", "日期", "期初数量", "入库数量", "出库数量", "结存数量"])
    ws2.append(["MAT001", "2026-07-01", 800, 0, 150, 650])
    ws2.append(["MAT001", "2026-07-02", 650, 200, 100, 750])
    ws2.append(["MAT002", "2026-07-01", 3000, 0, 500, 2500])

    for ws in [ws1, ws2]:
        for c in ws[1]:
            c.font = Font(bold=True, color="FFFFFF")
            c.fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")

    path = os.path.join(os.path.dirname(__file__), "templates", "inventory_template.xlsx")
    wb.save(path)
    return path


def generate_supplier_template() -> str:
    """生成供应商模板"""
    import openpyxl
    from openpyxl.styles import Font, PatternFill
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "供应商"
    ws.append(["供应商编码", "供应商名称", "联系人", "电话", "邮箱", "账期"])
    ws.append(["SUP001", "鑫达钢铁", "张经理", "13800000001", "zhang@xinda.com", "月结30天"])
    ws.append(["SUP002", "华远标准件", "李经理", "13800000002", "li@huayuan.com", "月结60天"])
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    path = os.path.join(os.path.dirname(__file__), "templates", "supplier_template.xlsx")
    wb.save(path)
    return path


def generate_reconciliation_template() -> str:
    """生成对账模板"""
    import openpyxl
    from openpyxl.styles import Font, PatternFill
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "三单对账"
    ws.append(["物料编码", "采购单号", "发票号", "发票数量", "发票单价", "发票金额", "送货数量", "入库单数量"])
    ws.append(["MAT001", "PO-2026-001", "INV-001", 100, 25.5, 2550, 100, 100])
    ws.append(["MAT001", "PO-2026-002", "INV-002", 200, 25.5, 5100, 195, 195])
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    path = os.path.join(os.path.dirname(__file__), "templates", "reconciliation_template.xlsx")
    wb.save(path)
    return path
