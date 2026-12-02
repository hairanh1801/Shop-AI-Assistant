"""Giao diện: CSS thương hiệu Mộc Wear + các thẻ HTML (sản phẩm, đơn hàng, ticket)."""

from html import escape

import streamlit as st

from tools import chuan_hoa

ACCENT = "#B5542D"      # đất nung
ACCENT_SOFT = "#F6E7DD"
INK = "#2E2621"
MUTED = "#8A7C70"
LINE = "#EADFD2"

MAU_HEX = {
    "trang": "#FFFFFF", "den": "#232323", "xam": "#9A9A9A", "be": "#D9C7A7", "nau": "#6B4A33",
    "xanh navy": "#1F2D4D", "xanh nhat": "#A9C6E3", "xanh dam": "#2B4A7A", "xanh reu": "#5B6B3A",
    "do caro": "#A8322D", "xanh caro": "#3B5D7A", "hong": "#E8A6B5", "xanh": "#4F8FC0", "do do": "#6E1F2A",
}
ICON_DANH_MUC = {
    "ao_thun": "👕", "ao_so_mi": "👔", "ao_khoac": "🧥", "quan": "👖",
    "vay": "👗", "giay": "👟", "phu_kien": "👜",
}

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;500;600;700&family=Lora:wght@600;700&display=swap');

html, body, [class*="st-"], .stMarkdown, button, input, textarea {{
    font-family: 'Be Vietnam Pro', sans-serif !important;
}}
.material-symbols-rounded, [data-testid="stIconMaterial"] {{ font-family: 'Material Symbols Rounded' !important; }}
header[data-testid="stHeader"] {{ background: transparent; }}
.block-container {{ padding-top: 2.2rem; }}

/* ---------- Sidebar ---------- */
section[data-testid="stSidebar"] {{
    background: linear-gradient(180deg, #F6EEE4 0%, #F1E6D8 100%);
    border-right: 1px solid {LINE};
}}
section[data-testid="stSidebar"] .stButton button {{
    justify-content: flex-start; text-align: left; border-radius: 14px;
    background: #FFFFFFCC; border: 1px solid {LINE}; font-size: .86rem; line-height: 1.35;
    padding: .55rem .8rem; transition: all .15s ease;
}}
section[data-testid="stSidebar"] .stButton button:hover {{
    border-color: {ACCENT}; color: {ACCENT}; background: #fff; transform: translateX(2px);
}}
section[data-testid="stSidebar"] .stButton button[kind="primary"] {{
    background: {ACCENT}; color: #fff; justify-content: center; border: none;
}}
.side-label {{ font-size: .72rem; letter-spacing: .08em; text-transform: uppercase; color: {MUTED};
    font-weight: 600; margin: .6rem 0 .4rem; }}
.conv-pill {{ display: inline-block; font-family: monospace; font-size: .8rem; background: #fff;
    border: 1px solid {LINE}; border-radius: 999px; padding: 2px 10px; color: {MUTED}; }}

/* ---------- Hero ---------- */
.hero {{
    display: flex; align-items: center; gap: 18px; padding: 22px 26px; border-radius: 22px;
    background: radial-gradient(circle at 85% 20%, #E9B48F55 0, transparent 40%),
                linear-gradient(135deg, #3A2A20 0%, #5A3A28 55%, {ACCENT} 120%);
    color: #FBF3EA; margin-bottom: 1.2rem; box-shadow: 0 10px 30px -15px #3A2A2099;
}}
.hero .logo {{ width: 58px; height: 58px; border-radius: 16px; background: #FBF3EA; color: #3A2A20;
    display: flex; align-items: center; justify-content: center; font-family: 'Lora', serif;
    font-size: 30px; font-weight: 700; flex-shrink: 0; }}
.hero h1 {{ font-family: 'Lora', serif !important; font-size: 1.75rem; margin: 0; padding: 0; color: #FBF3EA; }}
.hero p {{ margin: 2px 0 8px; opacity: .85; font-size: .93rem; }}
.badges {{ display: flex; flex-wrap: wrap; gap: 6px; }}
.badge {{ font-size: .75rem; padding: 3px 10px; border-radius: 999px; background: #FFFFFF1F;
    border: 1px solid #FFFFFF33; }}
.online {{ display: inline-block; width: 8px; height: 8px; border-radius: 50%; background: #7BD88F;
    margin-right: 6px; box-shadow: 0 0 0 3px #7BD88F33; }}

/* ---------- Chat bubbles ---------- */
[data-testid="stChatMessage"] {{ background: transparent !important; padding: .3rem 0; gap: .6rem; }}
[data-testid="stChatMessage"]:has(.msg-user) {{ flex-direction: row-reverse; }}
[data-testid="stChatMessage"]:has(.msg-user) [data-testid="stChatMessageContent"] {{
    background: {ACCENT}; color: #fff; border-radius: 20px 20px 6px 20px; padding: .65rem 1.05rem;
    flex: 0 1 auto; max-width: 78%; margin-left: auto; box-shadow: 0 4px 14px -8px {ACCENT};
}}
[data-testid="stChatMessage"]:has(.msg-user) [data-testid="stChatMessageContent"] p {{ color: #fff; }}
[data-testid="stChatMessage"]:has(.msg-bot) [data-testid="stChatMessageContent"] {{
    background: #fff; border: 1px solid {LINE}; border-radius: 20px 20px 20px 6px;
    padding: .75rem 1.1rem; max-width: 88%; flex: 0 1 auto; box-shadow: 0 6px 18px -14px #3A2A20;
}}
.msg-user, .msg-bot {{ display: none; }}
[data-testid="stElementContainer"]:has(.msg-user), [data-testid="stElementContainer"]:has(.msg-bot) {{ display: none; }}
[data-testid="stChatInput"] > div, [data-testid="stChatInput"] textarea {{ background: #fff !important; }}
[data-testid="stChatMessageContent"] [data-testid="stExpander"] details {{
    border-radius: 12px; border-color: {LINE}; background: #FBF7F2;
}}
.stats {{ font-size: .72rem; color: {MUTED}; margin-top: .2rem; }}
.thinking {{ color: {MUTED}; font-size: .88rem; display: flex; align-items: center; gap: 8px; }}
.dots span {{ display: inline-block; width: 6px; height: 6px; margin-right: 3px; border-radius: 50%;
    background: {ACCENT}; animation: blink 1.2s infinite both; }}
.dots span:nth-child(2) {{ animation-delay: .2s; }} .dots span:nth-child(3) {{ animation-delay: .4s; }}
@keyframes blink {{ 0%, 80%, 100% {{ opacity: .2; }} 40% {{ opacity: 1; }} }}

[data-testid="stChatInput"] {{ border-radius: 26px !important; border: 1.5px solid {LINE} !important;
    background: #fff !important; box-shadow: 0 8px 24px -18px #3A2A20; }}
[data-testid="stChatInput"]:focus-within {{ border-color: {ACCENT} !important; }}

/* ---------- Product cards ---------- */
.cards {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(170px, 1fr)); gap: 10px; margin: .6rem 0 .3rem; }}
.pcard {{ border: 1px solid {LINE}; border-radius: 16px; overflow: hidden; background: #fff;
    transition: transform .15s ease, box-shadow .15s ease; }}
.pcard:hover {{ transform: translateY(-2px); box-shadow: 0 10px 22px -16px #3A2A20; }}
.pcard .thumb {{ height: 78px; display: flex; align-items: center; justify-content: center; font-size: 38px;
    background: linear-gradient(135deg, #F6EEE4, #EAD9C6); position: relative; }}
.pcard .code {{ position: absolute; top: 8px; left: 8px; font-size: .65rem; background: #fff;
    border-radius: 6px; padding: 1px 6px; color: {MUTED}; font-weight: 600; }}
.pcard .body {{ padding: 9px 11px 11px; }}
.pcard .name {{ font-weight: 600; font-size: .86rem; color: {INK}; line-height: 1.3; min-height: 2.2em; }}
.pcard .price {{ color: {ACCENT}; font-weight: 700; font-size: .95rem; margin: 3px 0 6px; }}
.swatches {{ display: flex; gap: 4px; margin-bottom: 6px; }}
.sw {{ width: 14px; height: 14px; border-radius: 50%; border: 1px solid #0002; }}
.sizes {{ display: flex; flex-wrap: wrap; gap: 3px; }}
.sz {{ font-size: .66rem; border: 1px solid {LINE}; border-radius: 5px; padding: 0 5px; color: {MUTED}; }}
.soldout {{ font-size: .7rem; color: #B23B3B; font-weight: 600; }}

/* ---------- Order / ticket cards ---------- */
.receipt {{ border: 1.5px dashed {ACCENT}; border-radius: 16px; padding: 14px 16px; background: {ACCENT_SOFT};
    margin: .6rem 0 .3rem; }}
.receipt .head {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; }}
.receipt .oid {{ font-weight: 700; color: {ACCENT}; }}
.receipt .ok {{ font-size: .72rem; background: #2F8F4E; color: #fff; padding: 2px 9px; border-radius: 999px; }}
.receipt .row {{ display: flex; justify-content: space-between; font-size: .86rem; padding: 2px 0; }}
.receipt .total {{ border-top: 1px solid #B5542D44; margin-top: 6px; padding-top: 6px; font-weight: 700; }}
.ticket {{ border-left: 4px solid #C0392B; background: #FDF0EE; border-radius: 10px; padding: 10px 14px;
    margin: .6rem 0 .3rem; font-size: .86rem; }}

/* ---------- Dashboard ---------- */
[data-testid="stMetric"] {{ background: #fff; border: 1px solid {LINE}; border-radius: 16px;
    padding: 14px 18px; box-shadow: 0 6px 18px -16px #3A2A20; min-height: 124px; }}
[data-testid="stMetricLabel"] p {{ color: {MUTED}; font-size: .8rem; }}
[data-testid="stMetricValue"] {{ color: {INK}; font-weight: 700; }}
.stTabs [data-baseweb="tab-list"] {{ gap: 4px; }}
.stTabs [data-baseweb="tab"] {{ border-radius: 10px 10px 0 0; padding: 6px 14px; }}
[data-testid="stExpander"] details {{ border-radius: 14px; border-color: {LINE}; background: #fff; }}
[data-testid="stVerticalBlockBorderWrapper"] {{ border-radius: 14px; }}
</style>
"""

CHAT_WIDTH_CSS = """<style>
.block-container, [data-testid="stBottomBlockContainer"] { max-width: 860px; }
[data-testid="stBottom"] > div { background: transparent; }
</style>"""


def inject_css(narrow: bool = False):
    st.markdown(CSS, unsafe_allow_html=True)
    if narrow:
        st.markdown(CHAT_WIDTH_CSS, unsafe_allow_html=True)


def vnd(x) -> str:
    return f"{int(x or 0):,}đ".replace(",", ".")


def vnd_short(x) -> str:
    """494000 -> 494K, 1250000 -> 1,25 tr (cho ô số liệu hẹp)."""
    x = int(x or 0)
    if x >= 1_000_000:
        return f"{x / 1_000_000:.2f}".rstrip("0").rstrip(".").replace(".", ",") + " tr"
    if x >= 1_000:
        return f"{x // 1000}K"
    return str(x)


def hero(shop_name: str, subtitle: str, badges: list[str], online: bool = True):
    b = "".join(f'<span class="badge">{escape(x)}</span>' for x in badges)
    dot = '<span class="online"></span>' if online else ""
    st.markdown(f"""
<div class="hero">
  <div class="logo">{escape(shop_name[0])}</div>
  <div>
    <h1>{escape(shop_name)}</h1>
    <p>{dot}{escape(subtitle)}</p>
    <div class="badges">{b}</div>
  </div>
</div>""", unsafe_allow_html=True)


def thinking_html(text: str) -> str:
    return f'<div class="thinking"><span class="dots"><span></span><span></span><span></span></span>{escape(text)}</div>'


def _product_card(p: dict, danh_muc: str = "") -> str:
    swatches = "".join(
        f'<span class="sw" title="{escape(m)}" style="background:{MAU_HEX.get(chuan_hoa(m), "#ccc")}"></span>'
        for m in p.get("mau_con_hang", []))
    sizes = "".join(f'<span class="sz">{escape(s)}</span>' for s in p.get("size_con_hang", []))
    soldout = '<div class="soldout">Tạm hết hàng</div>' if p.get("het_hang_toan_bo") else ""
    return f"""<div class="pcard"><div class="thumb"><span class="code">{escape(p['ma_sp'])}</span>
{ICON_DANH_MUC.get(danh_muc, "🛍️")}</div><div class="body"><div class="name">{escape(p['ten'])}</div>
<div class="price">{vnd(p['gia'])}</div><div class="swatches">{swatches}</div>
<div class="sizes">{sizes}</div>{soldout}</div></div>"""


def rich_cards(reply: str, trace: list[dict], danh_muc_of) -> str:
    """Dựng thẻ HTML từ kết quả hàm: sản phẩm AI nhắc tới, hóa đơn, ticket."""
    out = []
    reply_n = chuan_hoa(reply)
    seen, products = set(), []
    for t in trace:
        if t["ham"] == "tim_san_pham":
            for p in t["ket_qua"].get("san_pham", []):
                # chỉ hiện sản phẩm mà AI thực sự nhắc tới trong câu trả lời
                if p["ma_sp"] not in seen and (chuan_hoa(p["ten"]) in reply_n or p["ma_sp"].lower() in reply_n):
                    seen.add(p["ma_sp"])
                    products.append(p)
    if products:
        out.append('<div class="cards">' + "".join(
            _product_card(p, danh_muc_of(p["ma_sp"])) for p in products[:4]) + "</div>")

    for t in trace:
        r = t["ket_qua"]
        if t["ham"] == "tao_don_hang" and r.get("thanh_cong"):
            items = "".join(f'<div class="row"><span>{escape(s)}</span></div>' for s in r["san_pham"])
            out.append(f"""<div class="receipt"><div class="head"><span class="oid">🧾 {escape(r['ma_don'])}</span>
<span class="ok">Đã tạo đơn</span></div>{items}
<div class="row"><span>Tạm tính</span><span>{vnd(r['tam_tinh'])}</span></div>
<div class="row"><span>Phí ship</span><span>{vnd(r['phi_ship']) if r['phi_ship'] else 'Miễn phí'}</span></div>
<div class="row total"><span>Tổng (COD)</span><span>{vnd(r['tong_tien'])}</span></div>
<div class="row" style="color:{MUTED};font-size:.78rem"><span>Giao dự kiến {escape(r['thoi_gian_giao'])}</span></div></div>""")
        if t["ham"] == "chuyen_nhan_vien" and r.get("thanh_cong"):
            out.append(f'<div class="ticket">🙋 <b>Đã chuyển nhân viên</b> · mã {escape(r["ma_ticket"])}<br>'
                       f'<span style="color:{MUTED}">{escape(t["tham_so"].get("tom_tat", ""))}</span></div>')
    return "".join(out)
