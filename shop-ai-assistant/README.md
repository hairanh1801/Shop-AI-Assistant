# 🛍️ Mộc Wear AI: Trợ lý tư vấn & chốt đơn cho shop online

Demo AI cho bài toán **E-commerce + Vận hành**: một trợ lý chat tiếng Việt tư vấn sản phẩm, gợi ý size,
kiểm tra tồn kho, tính phí ship và **tự tạo đơn hàng**. Chủ shop có một bảng điều khiển để theo dõi mọi việc AI đã làm.

## Vấn đề

Shop thời trang nhỏ ở Việt Nam bán chủ yếu qua inbox (Facebook, Zalo, Shopee chat):
- Chủ shop mất **3–5 giờ/ngày** trả lời những câu lặp lại: còn size không, giá bao nhiêu, ship bao lâu.
- Khách nhắn lúc 11h đêm nhưng sáng hôm sau mới được trả lời, nên nhiều người **bỏ đi mua chỗ khác**.
- Chatbot kịch bản cũ cứng nhắc, còn ChatGPT thuần thì **bịa giá và tồn kho**.

## Giải pháp

| Màn hình | Người dùng | Chức năng |
|---|---|---|
| 💬 Khách hàng chat | Khách mua hàng | Chat tự nhiên, AI tư vấn → kiểm tra kho → báo giá ship → xác nhận → tạo đơn COD |
| 📊 Chủ shop | Người vận hành | Đơn AI đã chốt, ca cần người xử lý (khiếu nại/hoàn tiền), tồn kho sắp hết, khách đang tìm gì, lịch sử chat |

**Điểm khác biệt chính: AI không được tự nói ra số liệu.** Mọi giá, tồn kho, phí ship và mã đơn đều lấy từ
dữ liệu thật qua *function calling*. AI chỉ hiểu ý khách và quyết định gọi hàm nào. Mỗi câu trả lời
đều có mục "⚙️ AI đã gọi hàm..." để xem dữ liệu phía sau.

## Kiến trúc

```
Khách ──chat──▶ Streamlit UI ──▶ agent.py (Gemini + function calling)
                                     │  gọi hàm
                                     ▼
                                tools.py  ── tim_san_pham, xem_ton_kho, goi_y_size,
                                     │       tinh_phi_ship, tao_don_hang,
                                     │       tra_cuu_don_hang, chuyen_nhan_vien
                                     ▼
                                db.py (SQLite) ◀── Dashboard chủ shop đọc
```

- `data/products.csv`: 24 sản phẩm mẫu (sửa file này để đổi catalog). Tồn kho được sinh ngẫu nhiên, khoảng 15% biến thể hết hàng.
- `tools.py`: logic nghiệp vụ (kiểm tra SĐT, trừ tồn kho, freeship từ 499k, phí ship theo vùng cho 34 tỉnh/thành mới và tên cũ).
- `agent.py`: system prompt và vòng lặp gọi hàm, tối đa 6 vòng mỗi tin nhắn.

## Chạy thử

```bash
pip install -r requirements.txt
cp .env.example .env        # dán GEMINI_API_KEY vào .env
streamlit run app.py
```

## Hạn chế & hướng phát triển

- **Hạn chế:** dữ liệu giả; chưa có thanh toán online; gợi ý size dựa trên bảng đơn giản; chưa đo độ chính xác trên tập hội thoại lớn.
- **Tiếp theo:**
  - Kết nối Facebook Messenger / Zalo OA qua webhook.
  - Đồng bộ kho với KiotViet / Sapo / Haravan.
  - Cho khách gửi ảnh để tìm sản phẩm tương tự (Gemini hỗ trợ đa phương thức).
  - Bộ test đánh giá tự động: 50 hội thoại mẫu, đo tỉ lệ chốt đúng và tỉ lệ bịa thông tin.
  - Nhân viên tiếp quản ngay trong dashboard.
