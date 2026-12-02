"""Lớp dữ liệu: SQLite cho sản phẩm, tồn kho, đơn hàng, ticket và log hội thoại."""

import csv
import json
import random
import sqlite3
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).parent
DB_PATH = BASE_DIR / "data" / "shop.db"
CSV_PATH = BASE_DIR / "data" / "products.csv"

SCHEMA = """
CREATE TABLE IF NOT EXISTS products (
    ma_sp TEXT PRIMARY KEY, ten TEXT, danh_muc TEXT, gia INTEGER,
    chat_lieu TEXT, mo_ta TEXT
);
CREATE TABLE IF NOT EXISTS variants (
    sku TEXT PRIMARY KEY, ma_sp TEXT, mau TEXT, size TEXT, ton_kho INTEGER
);
CREATE TABLE IF NOT EXISTS conversations (
    id TEXT PRIMARY KEY, started_at TEXT
);
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT, conv_id TEXT, role TEXT, content TEXT, ts TEXT
);
CREATE TABLE IF NOT EXISTS tool_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT, conv_id TEXT, tool TEXT, args TEXT, result TEXT, ts TEXT
);
CREATE TABLE IF NOT EXISTS orders (
    id TEXT PRIMARY KEY, conv_id TEXT, ten_khach TEXT, so_dien_thoai TEXT,
    dia_chi TEXT, tinh_thanh TEXT, tam_tinh INTEGER, phi_ship INTEGER,
    tong_tien INTEGER, ghi_chu TEXT, trang_thai TEXT, created_at TEXT
);
CREATE TABLE IF NOT EXISTS order_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT, order_id TEXT, sku TEXT, ten TEXT,
    mau TEXT, size TEXT, so_luong INTEGER, don_gia INTEGER
);
CREATE TABLE IF NOT EXISTS tickets (
    id TEXT PRIMARY KEY, conv_id TEXT, ly_do TEXT, muc_do TEXT, tom_tat TEXT,
    so_dien_thoai TEXT, trang_thai TEXT, created_at TEXT
);
"""


def now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def get_conn() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(reset: bool = False) -> None:
    """Tạo bảng và nạp dữ liệu mẫu nếu DB còn trống (hoặc khi reset)."""
    if reset and DB_PATH.exists():
        DB_PATH.unlink()
    with get_conn() as conn:
        conn.executescript(SCHEMA)
        if conn.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 0:
            _seed(conn)


def _seed(conn: sqlite3.Connection) -> None:
    rng = random.Random(42)  # cố định để demo lần nào cũng giống nhau
    with open(CSV_PATH, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            conn.execute(
                "INSERT INTO products VALUES (?,?,?,?,?,?)",
                (row["ma_sp"], row["ten"], row["danh_muc"], int(row["gia"]),
                 row["chat_lieu"], row["mo_ta"]),
            )
            for mau in row["mau"].split("|"):
                for size in row["sizes"].split("|"):
                    # ~15% biến thể hết hàng để demo tình huống "hết size"
                    ton = 0 if rng.random() < 0.15 else rng.randint(1, 25)
                    sku = f"{row['ma_sp']}-{_slug(mau)}-{size}"
                    conn.execute("INSERT INTO variants VALUES (?,?,?,?,?)",
                                 (sku, row["ma_sp"], mau, size, ton))


def _slug(text: str) -> str:
    import unicodedata
    t = text.replace("đ", "d").replace("Đ", "D")
    t = unicodedata.normalize("NFD", t).encode("ascii", "ignore").decode()
    return "".join(w[:3].upper() for w in t.split())


# ---------- Ghi log hội thoại ----------

def ensure_conversation(conv_id: str) -> None:
    with get_conn() as conn:
        conn.execute("INSERT OR IGNORE INTO conversations VALUES (?,?)", (conv_id, now()))


def log_message(conv_id: str, role: str, content: str) -> None:
    with get_conn() as conn:
        conn.execute("INSERT INTO messages (conv_id, role, content, ts) VALUES (?,?,?,?)",
                     (conv_id, role, content, now()))


def log_tool(conv_id: str, tool: str, args: dict, result) -> None:
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO tool_logs (conv_id, tool, args, result, ts) VALUES (?,?,?,?,?)",
            (conv_id, tool, json.dumps(args, ensure_ascii=False),
             json.dumps(result, ensure_ascii=False), now()),
        )


def query(sql: str, params: tuple = ()) -> list[dict]:
    with get_conn() as conn:
        return [dict(r) for r in conn.execute(sql, params).fetchall()]
