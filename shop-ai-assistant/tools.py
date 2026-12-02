"""Các hàm nghiệp vụ mà AI được phép gọi.

Nguyên tắc: mọi con số (giá, tồn kho, phí ship, tổng tiền) đều do code tính từ dữ liệu
thật, AI chỉ hiểu ý khách và quyết định gọi hàm nào -> AI không thể "bịa" giá hay tồn kho.
"""

import random
import re
import unicodedata
from datetime import datetime

import db

FREESHIP_TU = 499_000

DANH_MUC = {
    "ao_thun": "Áo thun / polo", "ao_so_mi": "Áo sơ mi", "ao_khoac": "Áo khoác / hoodie / blazer",
    "quan": "Quần", "vay": "Váy / đầm", "giay": "Giày dép", "phu_kien": "Phụ kiện",
}

# Phí ship theo vùng: (phí, thời gian giao)
VUNG_SHIP = {
    "noi_thanh_hcm": (20_000, "1-2 ngày"),
    "mien_nam": (30_000, "2-3 ngày"),
    "mien_trung": (35_000, "3-4 ngày"),
    "mien_bac": (40_000, "3-5 ngày"),
}

# Gồm cả 34 tỉnh/thành sau sáp nhập 2025 và tên cũ mà khách hay dùng
TINH_THEO_VUNG = {
    "mien_bac": [
        "ha noi", "hai phong", "quang ninh", "bac ninh", "hung yen", "ninh binh", "phu tho",
        "thai nguyen", "tuyen quang", "lao cai", "cao bang", "lang son", "lai chau", "dien bien",
        "son la", "ha nam", "nam dinh", "thai binh", "hai duong", "bac giang", "vinh phuc",
        "hoa binh", "yen bai", "ha giang", "bac kan",
    ],
    "mien_trung": [
        "thanh hoa", "nghe an", "ha tinh", "quang tri", "quang binh", "hue", "thua thien hue",
        "da nang", "quang nam", "quang ngai", "binh dinh", "phu yen", "khanh hoa", "ninh thuan",
        "gia lai", "kon tum", "dak lak", "dak nong", "lam dong",
    ],
    "mien_nam": [
        "dong nai", "binh duong", "binh phuoc", "ba ria", "vung tau", "tay ninh", "long an",
        "binh thuan", "can tho", "vinh long", "dong thap", "an giang", "ca mau", "tien giang",
        "ben tre", "tra vinh", "soc trang", "hau giang", "bac lieu", "kien giang",
    ],
}
TU_KHOA_HCM = ["ho chi minh", "hcm", "sai gon", "saigon", "tphcm"]


def chuan_hoa(text: str) -> str:
    """Bỏ dấu, viết thường, bỏ ký tự đặc biệt: 'Đà Nẵng' -> 'da nang'."""
    t = (text or "").lower().replace("đ", "d")
    t = unicodedata.normalize("NFD", t).encode("ascii", "ignore").decode()
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", t).split())


def _xac_dinh_vung(tinh_thanh: str) -> str | None:
    t = chuan_hoa(tinh_thanh)
    if any(k in t for k in TU_KHOA_HCM) or t in ("tp hcm", "sg"):
        return "noi_thanh_hcm"
    for vung, ds in TINH_THEO_VUNG.items():
        if any(f" {tinh} " in f" {t} " for tinh in ds):
            return vung
    return None


# ======================= CÁC HÀM AI ĐƯỢC GỌI =======================

def tim_san_pham(tu_khoa: str = "", danh_muc: str = "", gia_toi_da: int = 0,
                 gia_toi_thieu: int = 0) -> dict:
    sql = "SELECT * FROM products WHERE 1=1"
    params: list = []
    if danh_muc:
        sql += " AND danh_muc = ?"
        params.append(danh_muc)
    if gia_toi_da:
        sql += " AND gia <= ?"
        params.append(int(gia_toi_da))
    if gia_toi_thieu:
        sql += " AND gia >= ?"
        params.append(int(gia_toi_thieu))
    products = db.query(sql, tuple(params))

    words = chuan_hoa(tu_khoa).split()
    if words:
        def text_of(p):
            return chuan_hoa(f"{p['ten']} {p['mo_ta']} {p['chat_lieu']} {DANH_MUC.get(p['danh_muc'], '')}")
        khop_het = [p for p in products if all(w in text_of(p) for w in words)]
        if khop_het:  # ưu tiên sản phẩm có từ khóa ngay trong tên/danh mục
            def trong_ten(p):
                return all(w in chuan_hoa(p["ten"] + " " + DANH_MUC.get(p["danh_muc"], "")) for w in words)
            products = sorted(khop_het, key=lambda p: not trong_ten(p))
        else:  # không có sản phẩm khớp tất cả từ -> xếp theo số từ khớp
            scored = [(sum(w in text_of(p) for w in words), p) for p in products]
            products = [p for s, p in sorted(scored, key=lambda x: -x[0]) if s > 0]

    ket_qua = []
    for p in products[:8]:
        con_hang = db.query("SELECT mau, size FROM variants WHERE ma_sp=? AND ton_kho>0", (p["ma_sp"],))
        ket_qua.append({
            "ma_sp": p["ma_sp"], "ten": p["ten"], "gia": p["gia"],
            "chat_lieu": p["chat_lieu"], "mo_ta": p["mo_ta"],
            "mau_con_hang": sorted({v["mau"] for v in con_hang}),
            "size_con_hang": sorted({v["size"] for v in con_hang}),
            "het_hang_toan_bo": len(con_hang) == 0,
        })
    return {"so_luong": len(ket_qua), "san_pham": ket_qua}


def xem_ton_kho(ma_sp: str, mau: str = "", size: str = "") -> dict:
    sp = db.query("SELECT * FROM products WHERE ma_sp=?", (ma_sp.upper(),))
    if not sp:
        return {"loi": f"Không tìm thấy mã sản phẩm {ma_sp}"}
    variants = db.query("SELECT sku, mau, size, ton_kho FROM variants WHERE ma_sp=?", (ma_sp.upper(),))
    if mau:
        variants = [v for v in variants if chuan_hoa(mau) in chuan_hoa(v["mau"])]
    if size:
        variants = [v for v in variants if v["size"].upper() == size.upper()]
    return {
        "ma_sp": sp[0]["ma_sp"], "ten": sp[0]["ten"], "gia": sp[0]["gia"],
        "bien_the": [{**v, "con_hang": v["ton_kho"] > 0} for v in variants],
    }


def goi_y_size(chieu_cao_cm: float, can_nang_kg: float, loai: str = "ao") -> dict:
    h, w = float(chieu_cao_cm), float(can_nang_kg)
    if loai == "quan":
        bang = [(50, "28"), (55, "29"), (60, "30"), (66, "31"), (72, "32"), (999, "34")]
        size = next(s for gioi_han, s in bang if w <= gioi_han)
        return {"loai": "quần", "size_goi_y": size, "ghi_chu": "Size quần tính theo vòng eo, ước lượng từ cân nặng"}
    sizes = ["S", "M", "L", "XL", "XXL"]
    idx_h = sum(h > x for x in (160, 167, 174, 180))
    idx_w = sum(w > x for x in (50, 58, 68, 78))
    idx = max(idx_h, idx_w)  # ưu tiên số đo lớn hơn để không bị chật
    ket_qua = {"loai": "áo", "size_goi_y": sizes[idx]}
    if abs(idx_h - idx_w) >= 2:
        ket_qua["ghi_chu"] = "Chiều cao và cân nặng lệch nhiều size, nên hỏi khách thích mặc ôm hay rộng"
    return ket_qua


def tinh_phi_ship(tinh_thanh: str, tam_tinh: int = 0) -> dict:
    vung = _xac_dinh_vung(tinh_thanh)
    if vung is None:
        return {"loi": f"Chưa nhận diện được tỉnh/thành '{tinh_thanh}', hãy hỏi lại khách"}
    phi, thoi_gian = VUNG_SHIP[vung]
    freeship = int(tam_tinh) >= FREESHIP_TU
    return {
        "tinh_thanh": tinh_thanh, "vung": vung,
        "phi_ship": 0 if freeship else phi, "thoi_gian_giao": thoi_gian,
        "freeship": freeship, "dieu_kien_freeship": f"Đơn từ {FREESHIP_TU:,}đ".replace(",", "."),
    }


def tao_don_hang(ten_khach: str, so_dien_thoai: str, dia_chi: str, tinh_thanh: str,
                 san_pham: list, ghi_chu: str = "", _conv_id: str = "") -> dict:
    sdt = re.sub(r"[\s.\-]", "", so_dien_thoai or "").replace("+84", "0")
    if not re.fullmatch(r"0\d{9}", sdt):
        return {"loi": "Số điện thoại không hợp lệ (cần 10 số, bắt đầu bằng 0)"}
    if not ten_khach or not dia_chi:
        return {"loi": "Thiếu tên hoặc địa chỉ người nhận"}
    if not san_pham:
        return {"loi": "Đơn hàng chưa có sản phẩm"}

    items = []
    for sp in san_pham:
        sku, sl = str(sp.get("sku", "")), int(sp.get("so_luong", 1))
        v = db.query(
            "SELECT v.*, p.ten, p.gia FROM variants v JOIN products p ON p.ma_sp=v.ma_sp WHERE v.sku=?",
            (sku,),
        )
        if not v:
            return {"loi": f"Không tìm thấy SKU {sku}. Hãy gọi xem_ton_kho để lấy SKU đúng"}
        v = v[0]
        if v["ton_kho"] < sl:
            return {"loi": f"{v['ten']} {v['mau']} size {v['size']} chỉ còn {v['ton_kho']} sản phẩm"}
        items.append({**v, "so_luong": sl})

    tam_tinh = sum(i["gia"] * i["so_luong"] for i in items)
    ship = tinh_phi_ship(tinh_thanh, tam_tinh)
    if "loi" in ship:
        return ship
    tong = tam_tinh + ship["phi_ship"]
    order_id = f"DH{datetime.now():%m%d}{random.randint(1000, 9999)}"

    with db.get_conn() as conn:
        conn.execute(
            "INSERT INTO orders VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (order_id, _conv_id, ten_khach, sdt, dia_chi, tinh_thanh, tam_tinh,
             ship["phi_ship"], tong, ghi_chu, "Chờ xác nhận", db.now()),
        )
        for i in items:
            conn.execute(
                "INSERT INTO order_items (order_id, sku, ten, mau, size, so_luong, don_gia) VALUES (?,?,?,?,?,?,?)",
                (order_id, i["sku"], i["ten"], i["mau"], i["size"], i["so_luong"], i["gia"]),
            )
            conn.execute("UPDATE variants SET ton_kho = ton_kho - ? WHERE sku=?", (i["so_luong"], i["sku"]))

    return {
        "thanh_cong": True, "ma_don": order_id, "tam_tinh": tam_tinh,
        "phi_ship": ship["phi_ship"], "tong_tien": tong, "thoi_gian_giao": ship["thoi_gian_giao"],
        "san_pham": [f"{i['ten']} - {i['mau']} - size {i['size']} x{i['so_luong']}" for i in items],
        "thanh_toan": "COD (nhận hàng rồi trả tiền)",
    }


def tra_cuu_don_hang(so_dien_thoai: str) -> dict:
    sdt = re.sub(r"[\s.\-]", "", so_dien_thoai or "").replace("+84", "0")
    orders = db.query(
        "SELECT id, tong_tien, trang_thai, created_at FROM orders WHERE so_dien_thoai=? ORDER BY created_at DESC",
        (sdt,),
    )
    for o in orders:
        o["san_pham"] = db.query("SELECT ten, mau, size, so_luong FROM order_items WHERE order_id=?", (o["id"],))
    return {"so_don": len(orders), "don_hang": orders}


def chuyen_nhan_vien(ly_do: str, muc_do: str, tom_tat: str, so_dien_thoai: str = "",
                     _conv_id: str = "") -> dict:
    ticket_id = f"TK{datetime.now():%m%d}{random.randint(100, 999)}"
    with db.get_conn() as conn:
        conn.execute(
            "INSERT INTO tickets VALUES (?,?,?,?,?,?,?,?)",
            (ticket_id, _conv_id, ly_do, muc_do, tom_tat, so_dien_thoai, "Chờ xử lý", db.now()),
        )
    return {"thanh_cong": True, "ma_ticket": ticket_id,
            "thong_bao": "Đã chuyển cho nhân viên, sẽ liên hệ khách trong vòng 30 phút (giờ hành chính)"}


# ======================= KHAI BÁO CHO LLM =======================

TOOL_DECLARATIONS = [
    {
        "name": "tim_san_pham",
        "description": "Tìm sản phẩm trong kho theo từ khóa, danh mục, khoảng giá. Luôn gọi hàm này trước khi tư vấn sản phẩm.",
        "parameters_json_schema": {
            "type": "object",
            "properties": {
                "tu_khoa": {"type": "string", "description": "Từ khóa, vd: 'áo khoác', 'jean', 'đi biển'"},
                "danh_muc": {"type": "string", "enum": list(DANH_MUC.keys()),
                             "description": "; ".join(f"{k}={v}" for k, v in DANH_MUC.items())},
                "gia_toi_da": {"type": "integer", "description": "Giá tối đa (VNĐ)"},
                "gia_toi_thieu": {"type": "integer", "description": "Giá tối thiểu (VNĐ)"},
            },
        },
    },
    {
        "name": "xem_ton_kho",
        "description": "Xem tồn kho chi tiết theo màu/size của 1 sản phẩm, trả về SKU dùng để tạo đơn.",
        "parameters_json_schema": {
            "type": "object",
            "properties": {
                "ma_sp": {"type": "string", "description": "Mã sản phẩm, vd AK01"},
                "mau": {"type": "string"}, "size": {"type": "string"},
            },
            "required": ["ma_sp"],
        },
    },
    {
        "name": "goi_y_size",
        "description": "Gợi ý size dựa trên chiều cao và cân nặng của khách.",
        "parameters_json_schema": {
            "type": "object",
            "properties": {
                "chieu_cao_cm": {"type": "number"}, "can_nang_kg": {"type": "number"},
                "loai": {"type": "string", "enum": ["ao", "quan"]},
            },
            "required": ["chieu_cao_cm", "can_nang_kg"],
        },
    },
    {
        "name": "tinh_phi_ship",
        "description": "Tính phí ship và thời gian giao theo tỉnh/thành. Đơn từ 499.000đ được freeship.",
        "parameters_json_schema": {
            "type": "object",
            "properties": {
                "tinh_thanh": {"type": "string"},
                "tam_tinh": {"type": "integer", "description": "Tổng tiền hàng (VNĐ) để xét freeship"},
            },
            "required": ["tinh_thanh"],
        },
    },
    {
        "name": "tao_don_hang",
        "description": "Tạo đơn hàng COD. CHỈ gọi sau khi khách đã xác nhận đồng ý chốt đơn và đã có đủ tên, SĐT, địa chỉ.",
        "parameters_json_schema": {
            "type": "object",
            "properties": {
                "ten_khach": {"type": "string"}, "so_dien_thoai": {"type": "string"},
                "dia_chi": {"type": "string", "description": "Số nhà, đường, phường/xã"},
                "tinh_thanh": {"type": "string"},
                "san_pham": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {"sku": {"type": "string"}, "so_luong": {"type": "integer"}},
                        "required": ["sku", "so_luong"],
                    },
                },
                "ghi_chu": {"type": "string"},
            },
            "required": ["ten_khach", "so_dien_thoai", "dia_chi", "tinh_thanh", "san_pham"],
        },
    },
    {
        "name": "tra_cuu_don_hang",
        "description": "Tra cứu các đơn hàng của khách theo số điện thoại.",
        "parameters_json_schema": {
            "type": "object",
            "properties": {"so_dien_thoai": {"type": "string"}},
            "required": ["so_dien_thoai"],
        },
    },
    {
        "name": "chuyen_nhan_vien",
        "description": "Chuyển cuộc trò chuyện cho nhân viên thật: khiếu nại, đổi trả, hoàn tiền, khách bực bội, "
                       "yêu cầu ngoài khả năng (giảm giá đặc biệt, đơn sỉ...), hoặc khi khách muốn gặp người thật.",
        "parameters_json_schema": {
            "type": "object",
            "properties": {
                "ly_do": {"type": "string", "enum": ["khieu_nai", "doi_tra", "hoan_tien", "don_si",
                                                      "yeu_cau_dac_biet", "khach_muon_gap_nguoi", "khac"]},
                "muc_do": {"type": "string", "enum": ["thap", "trung_binh", "cao"]},
                "tom_tat": {"type": "string", "description": "Tóm tắt vấn đề để nhân viên đọc là hiểu ngay"},
                "so_dien_thoai": {"type": "string"},
            },
            "required": ["ly_do", "muc_do", "tom_tat"],
        },
    },
]

_FUNCS = {
    "tim_san_pham": tim_san_pham, "xem_ton_kho": xem_ton_kho, "goi_y_size": goi_y_size,
    "tinh_phi_ship": tinh_phi_ship, "tao_don_hang": tao_don_hang,
    "tra_cuu_don_hang": tra_cuu_don_hang, "chuyen_nhan_vien": chuyen_nhan_vien,
}
_CAN_CONV_ID = {"tao_don_hang", "chuyen_nhan_vien"}


def run_tool(name: str, args: dict, conv_id: str) -> dict:
    """Thực thi hàm theo tên, bắt mọi lỗi để AI nhận được thông báo thay vì làm sập app."""
    func = _FUNCS.get(name)
    if func is None:
        result = {"loi": f"Không có hàm {name}"}
    else:
        try:
            kwargs = dict(args)
            if name in _CAN_CONV_ID:
                kwargs["_conv_id"] = conv_id
            result = func(**kwargs)
        except Exception as e:  # noqa: BLE001
            result = {"loi": f"Lỗi khi chạy {name}: {e}"}
    db.log_tool(conv_id, name, args, result)
    return result
