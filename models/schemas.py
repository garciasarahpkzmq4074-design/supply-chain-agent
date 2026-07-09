"""数据模型定义与建表SQL"""
import sqlite3
from config import DB_PATH


def get_connection():
    """获取数据库连接"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db():
    """初始化数据库表"""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS suppliers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            contact_person TEXT,
            phone TEXT,
            email TEXT,
            payment_terms TEXT,
            rating INTEGER DEFAULT 3,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS materials (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            category TEXT,
            unit TEXT DEFAULT '个',
            safety_stock REAL DEFAULT 0,
            reorder_point REAL DEFAULT 0,
            lead_time_days INTEGER DEFAULT 7,
            unit_price REAL DEFAULT 0,
            supplier_id INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (supplier_id) REFERENCES suppliers(id)
        );

        CREATE TABLE IF NOT EXISTS inventory_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            material_id INTEGER NOT NULL,
            record_date DATE NOT NULL,
            beginning_qty REAL DEFAULT 0,
            in_qty REAL DEFAULT 0,
            out_qty REAL DEFAULT 0,
            ending_qty REAL DEFAULT 0,
            source_file TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (material_id) REFERENCES materials(id)
        );

        CREATE TABLE IF NOT EXISTS purchase_orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_no TEXT UNIQUE NOT NULL,
            material_id INTEGER NOT NULL,
            supplier_id INTEGER,
            order_qty REAL DEFAULT 0,
            unit_price REAL DEFAULT 0,
            total_amount REAL DEFAULT 0,
            order_date DATE,
            expected_date DATE,
            actual_date DATE,
            status TEXT DEFAULT '询价',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (material_id) REFERENCES materials(id),
            FOREIGN KEY (supplier_id) REFERENCES suppliers(id)
        );

        CREATE TABLE IF NOT EXISTS reconciliation (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            material_id INTEGER NOT NULL,
            order_no TEXT,
            invoice_no TEXT,
            invoice_qty REAL,
            invoice_price REAL,
            invoice_amount REAL,
            delivery_qty REAL,
            receipt_qty REAL,
            qty_match INTEGER DEFAULT 1,
            price_match INTEGER DEFAULT 1,
            amount_match INTEGER DEFAULT 1,
            discrepancy_note TEXT,
            status TEXT DEFAULT '一致',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (material_id) REFERENCES materials(id)
        );

        CREATE INDEX IF NOT EXISTS idx_inventory_material ON inventory_records(material_id);
        CREATE INDEX IF NOT EXISTS idx_inventory_date ON inventory_records(record_date);
        CREATE INDEX IF NOT EXISTS idx_orders_material ON purchase_orders(material_id);
        CREATE INDEX IF NOT EXISTS idx_orders_status ON purchase_orders(status);
        CREATE INDEX IF NOT EXISTS idx_reconciliation_material ON reconciliation(material_id);
        CREATE INDEX IF NOT EXISTS idx_reconciliation_status ON reconciliation(status);
    """)

    conn.commit()
    conn.close()
