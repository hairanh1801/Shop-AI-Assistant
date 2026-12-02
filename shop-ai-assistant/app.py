"""Mộc Wear AI – demo trợ lý tư vấn & chốt đơn. Chạy: streamlit run app.py"""

import json
import os
import uuid

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

import db
import ui
from agent import DEFAULT_MODEL, SHOP_NAME, AIUnavailableError, ShopAgent

load_dotenv()
st.set_page_config(page_title=f"{SHOP_NAME} AI", page_icon="🛍️", layout="wide")
db.init_db()

AVATAR_BOT = "🌤️"
AVATAR_USER = "🙂"


@st.cache_data
def danh_muc_map() -> dict:
    return {r["ma_sp"]: r["danh_muc"] for r in db.query("SELECT ma_sp, danh_muc FROM products")}

TEN_HAM = {
    "tim_san_pham": "🔎 Tìm sản phẩm", "xem_ton_kho": "📦 Kiểm tra tồn kho",
    "goi_y_size": "📏 Gợi ý size", "tinh_phi_ship": "🚚 Tính phí ship",
    "tao_don_hang": "🧾 Tạo đơn hàng", "tra_cuu_don_hang": "🔁 Tra cứu đơn",
    "chuyen_nhan_vien": "🙋 Chuyển nhân viên",
}

CAU_MAU = [
    "Shop có áo khoác nào dưới 500k không ạ? Mình cao 1m70 nặng 65kg",
    "Lấy cái áo khoác gió màu đen size L, ship về Đà Nẵng hết bao nhiêu?",
    "Quần jean ống rộng còn size 29 màu xanh nhạt không shop?",
    "Hàng giao bị rách mà shop không ai trả lời, tôi muốn hoàn tiền!",
]


def vnd(x) -> str:
    return f"{int(x or 0):,}đ".replace(",", ".")


def get_api_key() -> str:
    try:
        key = st.secrets.get("GEMINI_API_KEY", "")
    except Exception:  # noqa: BLE001  (chưa có file secrets.toml)
        key = ""
    return key or os.getenv("GEMINI_API_KEY", "") or st.session_state.get("api_key_input", "")


def new_conversation():
    st.session_state.conv_id = uuid.uuid4().hex[:8]
    st.session_state.history = []   # ngữ cảnh gửi cho Gemini
    st.session_state.display = []   # tin nhắn hiển thị trên UI


if "conv_id" not in st.session_state:
    new_conversation()


# ============================ MÀN HÌNH KHÁCH HÀNG ============================

def page_chat():
    ui.inject_css(narrow=True)
    ui.hero(SHOP_NAME, "Mây · trợ lý AI đang trực tuyến, trả lời 24/7",
            ["🚚 Freeship từ 499k", "🔄 Đổi size 7 ngày", "💵 Thanh toán COD"])

    with st.sidebar:
        st.markdown('<div class="side-label">Cuộc trò chuyện</div>'
                    f'<span class="conv-pill"># {st.session_state.conv_id}</span>', unsafe_allow_html=True)
        st.write("")
        if st.button("＋  Cuộc trò chuyện mới", width="stretch", type="primary"):
            new_conversation()
            st.rerun()
        st.markdown('<div class="side-label">💡 Thử nhanh kịch bản demo</div>', unsafe_allow_html=True)
        for cau in CAU_MAU:
            if st.button(cau, width="stretch"):
                st.session_state.pending = cau
                st.rerun()

    api_key = get_api_key()
    if not api_key:
        st.warning("Chưa có Gemini API key. Lấy miễn phí tại https://aistudio.google.com/apikey")
        st.text_input("Dán API key vào đây", type="password", key="api_key_input")
        return

    if not st.session_state.display:
        render_message({"role": "assistant", "content":
                        f"Dạ {SHOP_NAME} xin chào ạ! Em là **Mây** 🌤️ Anh/chị đang tìm món đồ nào để em tư vấn nhé?"})

    for msg in st.session_state.display:
        render_message(msg)

    prompt = st.chat_input("Nhắn tin cho shop...") or st.session_state.pop("pending", None)
    if not prompt:
        return

    user_msg = {"role": "user", "content": prompt}
    st.session_state.display.append(user_msg)
    render_message(user_msg)

    # Giữ 1 agent cho cả phiên để nhớ model dự phòng đang chạy ổn
    if st.session_state.get("agent_key") != api_key:
        st.session_state.agent = ShopAgent(api_key, os.getenv("GEMINI_MODEL", DEFAULT_MODEL))
        st.session_state.agent_key = api_key
    agent = st.session_state.agent

    history_len = len(st.session_state.history)
    with st.chat_message("assistant", avatar=AVATAR_BOT):
        st.markdown('<span class="msg-bot"></span>', unsafe_allow_html=True)
        status = st.empty()
        with status:
            try:
                reply, trace = agent.chat(
                    st.session_state.history, prompt, st.session_state.conv_id,
                    on_step=lambda text: status.markdown(ui.thinking_html(text), unsafe_allow_html=True),
                )
                status.empty()
            except Exception as e:  # noqa: BLE001
                status.empty()
                # Khôi phục ngữ cảnh về trước tin nhắn lỗi để khách gửi lại được
                del st.session_state.history[history_len:]
                st.session_state.display.pop()
                if isinstance(e, AIUnavailableError):
                    st.warning("Máy chủ AI đang quá tải, anh/chị gửi lại tin nhắn sau vài giây nhé 🙏")
                else:
                    st.error(f"Lỗi khi gọi Gemini: {e}")
                with st.expander("Chi tiết kỹ thuật"):
                    st.code(str(e))
                return
    st.session_state.display.append(
        {"role": "assistant", "content": reply, "trace": trace, "stats": agent.last_stats})
    st.rerun()


def render_message(msg: dict):
    is_bot = msg["role"] == "assistant"
    with st.chat_message(msg["role"], avatar=AVATAR_BOT if is_bot else AVATAR_USER):
        # thẻ ẩn để CSS nhận biết bong bóng của ai
        st.markdown(f'<span class="{"msg-bot" if is_bot else "msg-user"}"></span>', unsafe_allow_html=True)
        st.markdown(msg["content"])
        if not is_bot:
            return
        cards = ui.rich_cards(msg["content"], msg.get("trace") or [], lambda m: danh_muc_map().get(m, ""))
        if cards:
            st.markdown(cards, unsafe_allow_html=True)
        if msg.get("trace"):
            with st.expander(f"⚙️ AI đã gọi {len(msg['trace'])} hàm (xem dữ liệu thật phía sau)"):
                for t in msg["trace"]:
                    st.markdown(f"**{TEN_HAM.get(t['ham'], t['ham'])}** `{json.dumps(t['tham_so'], ensure_ascii=False)}`")
                    st.json(t["ket_qua"], expanded=False)
        if msg.get("stats"):
            s = msg["stats"]
            st.markdown(f'<div class="stats">⏱ {s["giay"]}s · {s["luot_goi_ai"]} lượt gọi AI · {s["model"]}</div>',
                        unsafe_allow_html=True)


# ============================ MÀN HÌNH CHỦ SHOP ============================

def page_admin():
    ui.inject_css()
    ui.hero(f"{SHOP_NAME} · Quản lý", "Theo dõi mọi việc AI đã làm thay bạn hôm nay",
            ["🧾 Đơn đã chốt", "🙋 Ca cần người xử lý", "📦 Tồn kho", "💡 Khách đang tìm gì"], online=False)

    n_conv = db.query("SELECT COUNT(*) n FROM conversations")[0]["n"]
    orders = db.query("SELECT * FROM orders ORDER BY created_at DESC")
    tickets = db.query("SELECT * FROM tickets ORDER BY created_at DESC")
    mo = [t for t in tickets if t["trang_thai"] == "Chờ xử lý"]
    conv_co_don = len({o["conv_id"] for o in orders})

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Cuộc hội thoại", n_conv)
    c2.metric("Đơn AI đã chốt", len(orders))
    c3.metric("Doanh thu", ui.vnd_short(sum(o["tong_tien"] for o in orders)))
    c4.metric("Tỉ lệ chốt đơn", f"{(conv_co_don / n_conv * 100) if n_conv else 0:.0f}%")
    c5.metric("Cần người xử lý", len(mo), delta=f"{len(mo)} chờ" if mo else None, delta_color="inverse")

    tab_don, tab_ticket, tab_kho, tab_insight, tab_chat = st.tabs(
        ["🧾 Đơn hàng", "🙋 Cần người xử lý", "📦 Tồn kho", "💡 Khách hỏi gì", "💬 Lịch sử chat"])

    with tab_don:
        if not orders:
            st.info("Chưa có đơn nào. Hãy thử chốt một đơn ở màn hình chat.")
        for o in orders:
            items = db.query("SELECT * FROM order_items WHERE order_id=?", (o["id"],))
            with st.expander(f"**{o['id']}** · {o['ten_khach']} · {vnd(o['tong_tien'])} · {o['trang_thai']} · {o['created_at']}"):
                st.write(f"📞 {o['so_dien_thoai']} · 📍 {o['dia_chi']}, {o['tinh_thanh']}")
                st.dataframe(pd.DataFrame(items)[["ten", "mau", "size", "so_luong", "don_gia"]],
                             hide_index=True, width="stretch")
                st.write(f"Tạm tính {vnd(o['tam_tinh'])} + ship {vnd(o['phi_ship'])} = **{vnd(o['tong_tien'])}**")
                if o["trang_thai"] == "Chờ xác nhận" and st.button("✅ Xác nhận đơn", key=f"ok_{o['id']}"):
                    with db.get_conn() as conn:
                        conn.execute("UPDATE orders SET trang_thai='Đã xác nhận' WHERE id=?", (o["id"],))
                    st.rerun()

    with tab_ticket:
        if not tickets:
            st.success("Không có ca nào cần người xử lý 🎉")
        muc_do_icon = {"cao": "🔴", "trung_binh": "🟠", "thap": "🟢"}
        for t in tickets:
            icon = muc_do_icon.get(t["muc_do"], "⚪")
            with st.container(border=True):
                st.markdown(f"{icon} **{t['id']}** · `{t['ly_do']}` · {t['trang_thai']} · {t['created_at']}")
                st.write(t["tom_tat"])
                if t["so_dien_thoai"]:
                    st.caption(f"📞 {t['so_dien_thoai']}")
                col_a, col_b = st.columns([1, 4])
                if t["trang_thai"] == "Chờ xử lý" and col_a.button("Đã xử lý", key=f"tk_{t['id']}"):
                    with db.get_conn() as conn:
                        conn.execute("UPDATE tickets SET trang_thai='Đã xử lý' WHERE id=?", (t["id"],))
                    st.rerun()
                with col_b.popover("Xem đoạn chat"):
                    for m in db.query("SELECT role, content FROM messages WHERE conv_id=? ORDER BY id", (t["conv_id"],)):
                        st.markdown(f"**{'Khách' if m['role'] == 'user' else 'AI'}:** {m['content']}")

    with tab_kho:
        kho = pd.DataFrame(db.query(
            "SELECT v.sku, p.ten, v.mau, v.size, v.ton_kho FROM variants v JOIN products p ON p.ma_sp=v.ma_sp"))
        sap_het = kho[kho.ton_kho <= 3].sort_values("ton_kho")
        st.subheader(f"⚠️ Sắp hết / hết hàng ({len(sap_het)} biến thể)")
        st.dataframe(sap_het, hide_index=True, width="stretch")
        st.subheader("Tồn kho theo sản phẩm")
        st.bar_chart(kho.groupby("ten")["ton_kho"].sum().sort_values(ascending=False), color=ui.ACCENT)

    with tab_insight:
        logs = db.query("SELECT tool, args FROM tool_logs")
        if not logs:
            st.info("Chưa có dữ liệu. Hãy chat vài câu ở màn hình khách hàng.")
        else:
            col1, col2 = st.columns(2)
            with col1:
                st.subheader("AI làm gì nhiều nhất")
                df = pd.DataFrame(logs)
                df["tool"] = df["tool"].map(lambda x: TEN_HAM.get(x, x))
                st.bar_chart(df["tool"].value_counts(), color=ui.ACCENT)
            with col2:
                st.subheader("Khách tìm gì / ở đâu")
                tu_khoa, tinh = [], []
                for lg in logs:
                    a = json.loads(lg["args"])
                    if lg["tool"] == "tim_san_pham" and a.get("tu_khoa"):
                        tu_khoa.append(a["tu_khoa"].lower())
                    if lg["tool"] == "tinh_phi_ship":
                        tinh.append(a.get("tinh_thanh", "").title())
                if tu_khoa:
                    st.write("**Từ khóa tìm kiếm:**")
                    st.dataframe(pd.Series(tu_khoa).value_counts().rename("số lần"), width="stretch")
                if tinh:
                    st.write("**Tỉnh/thành hỏi ship:**")
                    st.dataframe(pd.Series(tinh).value_counts().rename("số lần"), width="stretch")

    with tab_chat:
        convs = db.query("""SELECT c.id, c.started_at, COUNT(m.id) so_tin FROM conversations c
                            LEFT JOIN messages m ON m.conv_id=c.id GROUP BY c.id ORDER BY c.started_at DESC""")
        if not convs:
            st.info("Chưa có hội thoại nào.")
        for c in convs:
            with st.expander(f"💬 {c['id']} · {c['started_at']} · {c['so_tin']} tin nhắn"):
                for m in db.query("SELECT role, content FROM messages WHERE conv_id=? ORDER BY id", (c["id"],)):
                    render_message({"role": m["role"], "content": m["content"]})

    st.divider()
    if st.button("🗑️ Reset dữ liệu demo (xóa đơn, ticket, chat; khôi phục tồn kho)"):
        db.init_db(reset=True)
        new_conversation()
        st.rerun()


pg = st.navigation([
    st.Page(page_chat, title="Khách hàng chat", icon="💬", default=True),
    st.Page(page_admin, title="Chủ shop", icon="📊", url_path="admin"),
])
pg.run()
