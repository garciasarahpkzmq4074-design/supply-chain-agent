"""生成示例数据 Excel — 5个Sheet，15种物料，30天历史"""
import openpyxl
from openpyxl.styles import Font, PatternFill, Border, Side
from datetime import datetime, timedelta
import random

wb = openpyxl.Workbook()
hf = Font(bold=True, color="FFFFFF")
hfill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
bdr = Border(left=Side(style="thin"), right=Side(style="thin"),
             top=Side(style="thin"), bottom=Side(style="thin"))

def wh(ws, headers):
    for c, h in enumerate(headers, 1):
        cell = ws.cell(row=1, column=c, value=h)
        cell.font = hf; cell.fill = hfill; cell.border = bdr

def wr(ws, rows):
    for i, row in enumerate(rows, 2):
        for j, val in enumerate(row, 1):
            ws.cell(row=i, column=j, value=val).border = bdr

# ===== Sheet 1: 物料主数据 =====
ws1 = wb.active
ws1.title = "物料主数据"
wh(ws1, ["物料编码","物料名称","分类","单位","安全库存","再订货点","单价","提前期(天)"])
mats = [
    ["MAT001","304不锈钢板 2mm","原材料","kg",500,300,28.5,14],
    ["MAT002","45#圆钢 20","原材料","kg",300,200,12.8,10],
    ["MAT003","M8x30六角螺栓","标准件","个",2000,1000,0.35,7],
    ["MAT004","M12x50内六角螺钉","标准件","个",1500,800,0.52,7],
    ["MAT005","SKF 6205轴承","外购件","套",100,60,45.0,21],
    ["MAT006","铜芯电缆 RVV 3x2.5","原材料","米",500,300,8.2,14],
    ["MAT007","Q235钢板 5mm","原材料","kg",800,500,6.5,10],
    ["MAT008","铝合金型材 6063","原材料","kg",400,250,22.0,14],
    ["MAT009","M6弹簧垫圈","标准件","个",3000,1500,0.08,5],
    ["MAT010","CNC刀片 WNMG","工具","片",200,100,35.0,14],
    ["MAT011","示教器电池","备件","个",20,10,580.0,30],
    ["MAT012","液压油 46# 200L","辅料","桶",10,5,2850.0,14],
    ["MAT013","防锈漆 灰色","辅料","桶",15,8,320.0,10],
    ["MAT014","工业酒精 25L","辅料","桶",8,4,185.0,7],
    ["MAT015","包装木箱","包材","个",200,100,68.0,7],
]
wr(ws1, mats)

# ===== Sheet 2: 库存流水 =====
ws2 = wb.create_sheet("库存流水")
wh(ws2, ["物料编码","日期","期初数量","入库数量","出库数量","结存数量"])

du = {"MAT001":(15,25),"MAT002":(8,15),"MAT003":(40,60),"MAT004":(20,35),
      "MAT005":(2,5),"MAT006":(10,20),"MAT007":(20,35),"MAT008":(8,12),
      "MAT009":(50,80),"MAT010":(3,7),"MAT011":(0.1,0.3),"MAT012":(0.1,0.2),
      "MAT013":(0.2,0.5),"MAT014":(0.3,0.6),"MAT015":(5,10)}
es = {"MAT001":280,"MAT002":450,"MAT003":350,"MAT004":2200,"MAT005":25,
      "MAT006":600,"MAT007":1200,"MAT008":180,"MAT009":5000,"MAT010":55,
      "MAT011":3,"MAT012":4,"MAT013":6,"MAT014":2,"MAT015":80}

rn = 2
for code in [m[0] for m in mats]:
    s = es[code]; lo, hi = du[code]
    for do in range(30, 0, -1):
        d = (datetime.now() - timedelta(days=do)).strftime("%Y-%m-%d")
        u = round(random.uniform(lo, hi), 1)
        p = round(s + u, 1)
        for ci, v in enumerate([code, d, round(p,1), 0, u, round(s,1)], 1):
            ws2.cell(row=rn, column=ci, value=v).border = bdr
        s = p; rn += 1

# ===== Sheet 3: 供应商 =====
ws3 = wb.create_sheet("供应商名录")
wh(ws3, ["供应商编码","供应商名称","联系人","电话","邮箱","账期","评级"])
sups = [
    ["SUP001","鑫达钢铁有限公司","张建国","13801001234","zhangjg@xinda.com","月结30天",5],
    ["SUP002","华远标准件制造厂","李雪梅","13901002345","lixm@huayuan.com","月结60天",4],
    ["SUP003","华东轴承商贸","王伟","13701003456","wangwei@bearing.com","月结30天",4],
    ["SUP004","恒通电缆集团","赵明辉","13601004567","zhaomh@hengtong.com","月结45天",3],
    ["SUP005","国宏精密工具","陈晓东","13501005678","chenxd@guohong.com","月结30天",5],
    ["SUP006","万和包装材料","刘洋","13401006789","liuyang@wanhe.com","款到发货",4],
]
wr(ws3, sups)

# ===== Sheet 4: 采购记录 =====
ws4 = wb.create_sheet("采购记录")
wh(ws4, ["采购单号","物料编码","供应商编码","采购数量","单价","总金额","下单日期","预计到货","状态"])
ords = [
    ["PO-2026-0501","MAT001","SUP001",300,28.0,8400,"2026-06-15","2026-06-29","已到货"],
    ["PO-2026-0502","MAT003","SUP002",2000,0.33,660,"2026-06-18","2026-06-25","已到货"],
    ["PO-2026-0601","MAT005","SUP003",50,43.5,2175,"2026-07-01","2026-07-22","已下单"],
    ["PO-2026-0602","MAT011","SUP005",8,560.0,4480,"2026-07-02","2026-08-01","询价"],
    ["PO-2026-0603","MAT012","SUP001",3,2780.0,8340,"2026-07-03","2026-07-17","询价"],
    ["PO-2026-0604","MAT010","SUP005",30,34.0,1020,"2026-07-05","2026-07-19","已下单"],
    ["PO-2026-0605","MAT007","SUP001",500,6.3,3150,"2026-07-06","2026-07-16","询价"],
]
wr(ws4, ords)

# ===== Sheet 5: 三单对账（含故意差异） =====
ws5 = wb.create_sheet("三单对账")
wh(ws5, ["物料编码","采购单号","发票号","发票数量","发票单价","发票金额","送货数量","入库单数量"])
recs = [
    ["MAT001","PO-2026-0501","INV-0501",300,28.0,8400,300,300],
    ["MAT003","PO-2026-0502","INV-0502",2000,0.33,660,1995,1995],
    ["MAT001","PO-2026-0501","INV-0504",150,28.5,4275,148,148],
    ["MAT005","PO-2026-0601","INV-0601",50,43.5,2175,50,50],
]
wr(ws5, recs)

for ws in [ws1,ws2,ws3,ws4,ws5]:
    for col in ws.columns:
        ws.column_dimensions[col[0].column_letter].width = 18

path = "templates/sample_data.xlsx"
wb.save(path)
print(f"OK: {path}")
