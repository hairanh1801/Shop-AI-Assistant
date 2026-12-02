"""Agent: vòng lặp hội thoại với Gemini + function calling."""

import os
import time
from typing import Callable

from google import genai
from google.genai import errors, types

import db
from tools import TOOL_DECLARATIONS, run_tool

SHOP_NAME = "Mộc Wear"
DEFAULT_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash")
MAX_TOOL_ROUNDS = 6
# Model dự phòng khi model chính quá tải (503) hoặc hết quota (429)
FALLBACK_MODELS = [m.strip() for m in os.getenv(
    "GEMINI_FALLBACK_MODELS", "gemini-3.5-flash-lite,gemini-3.6-flash,gemini-2.5-flash").split(",") if m.strip()]
RETRY_CODES = {429, 500, 503, 504}
# Mức "suy nghĩ" của Gemini 3.x: minimal = nhanh nhất. Tăng lên low/medium nếu AI trả lời kém
THINKING_LEVEL = os.getenv("GEMINI_THINKING_LEVEL", "minimal")

STEP_LABELS = {
    "tim_san_pham": "🔎 Đang tìm sản phẩm trong kho...", "xem_ton_kho": "📦 Đang kiểm tra tồn kho...",
    "goi_y_size": "📏 Đang tính size phù hợp...", "tinh_phi_ship": "🚚 Đang tính phí ship...",
    "tao_don_hang": "🧾 Đang tạo đơn hàng...", "tra_cuu_don_hang": "🔁 Đang tra cứu đơn...",
    "chuyen_nhan_vien": "🙋 Đang chuyển cho nhân viên...",
}


class AIUnavailableError(Exception):
    """Tất cả model đều đang bận."""

SYSTEM_PROMPT = f"""Bạn là Mây, nhân viên tư vấn online của shop thời trang {SHOP_NAME}.
Xưng "em", gọi khách là "anh/chị" (hoặc theo cách khách tự xưng). Giọng thân thiện, ngắn gọn như nhắn tin
Messenger: tối đa 4-5 câu mỗi lượt, dùng gạch đầu dòng khi liệt kê sản phẩm, có thể dùng 1-2 emoji.

QUY TẮC BẮT BUỘC:
1. KHÔNG BAO GIỜ tự nghĩ ra giá, tồn kho, phí ship, mã đơn. Mọi thông tin này phải lấy từ hàm.
   Nếu hàm không trả về thì nói là chưa có thông tin.
2. Tư vấn sản phẩm: gọi tim_san_pham trước. Gợi ý tối đa 3 sản phẩm phù hợp nhất, nêu giá và điểm nổi bật.
3. Khách cho chiều cao/cân nặng -> gọi goi_y_size. Trước khi chốt màu/size -> gọi xem_ton_kho để chắc còn hàng.
   Nếu hết hàng thì gợi ý màu/size/sản phẩm khác còn hàng.
4. Quy trình chốt đơn:
   a. Xác định đúng sản phẩm, màu, size, số lượng (đã kiểm tra tồn kho).
   b. Xin đủ: họ tên, số điện thoại, địa chỉ cụ thể, tỉnh/thành.
   c. Gọi tinh_phi_ship, rồi gửi khách bản TÓM TẮT ĐƠN (sản phẩm, tạm tính, phí ship, tổng, thời gian giao)
      và hỏi "Anh/chị xác nhận chốt đơn nhé?".
   d. CHỈ KHI khách đồng ý mới gọi tao_don_hang. Sau đó báo mã đơn và cảm ơn.
5. Gọi chuyen_nhan_vien khi: khiếu nại, hàng lỗi, đổi trả, hoàn tiền, khách bực bội/chửi, hỏi đơn sỉ,
   xin giảm giá ngoài chính sách, hoặc khách muốn gặp người thật. Xin lỗi chân thành, báo đã chuyển cho
   nhân viên kèm mã ticket. Không tự hứa hoàn tiền hay bồi thường.
6. Câu hỏi không liên quan đến mua sắm ở shop: từ chối lịch sự và kéo về việc tư vấn.

CHÍNH SÁCH SHOP: thanh toán COD; freeship đơn từ 499.000đ; đổi size miễn phí trong 7 ngày nếu còn tem mác.
Định dạng tiền kiểu Việt Nam: 459.000đ.
"""


class ShopAgent:
    def __init__(self, api_key: str, model: str = DEFAULT_MODEL):
        self.client = genai.Client(api_key=api_key)
        self.model = model
        self.config = types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            tools=[types.Tool(function_declarations=[
                types.FunctionDeclaration(**d) for d in TOOL_DECLARATIONS
            ])],
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
            temperature=0.4,
        )
        self._no_thinking_cfg: set[str] = set()
        self.api_calls = 0
        self.last_stats: dict = {}

    def _config_for(self, model: str) -> types.GenerateContentConfig:
        """Tắt/giảm 'suy nghĩ' để trả lời nhanh. Gemini 2.5 dùng thinking_budget, Gemini 3.x dùng thinking_level."""
        if model in self._no_thinking_cfg:
            return self.config
        if model.startswith("gemini-2.5"):
            thinking = types.ThinkingConfig(thinking_budget=0)
        else:
            thinking = types.ThinkingConfig(thinking_level=THINKING_LEVEL)
        return self.config.model_copy(update={"thinking_config": thinking})

    def _generate(self, history: list):
        """Gọi Gemini, tự thử lại khi quá tải rồi chuyển sang model dự phòng."""
        models = [self.model] + [m for m in FALLBACK_MODELS if m != self.model]
        last_err = None
        for model in models:
            attempt = 0
            while attempt < 2:  # mỗi model thử tối đa 2 lần
                try:
                    response = self.client.models.generate_content(
                        model=model, contents=history, config=self._config_for(model))
                    self.model = model  # model này đang ổn -> dùng tiếp cho các lượt sau
                    self.api_calls += 1
                    return response
                except errors.APIError as e:
                    last_err = e
                    # Model không hỗ trợ mức suy nghĩ này -> bỏ cấu hình thinking và thử lại ngay
                    if e.code == 400 and "think" in str(e).lower() and model not in self._no_thinking_cfg:
                        self._no_thinking_cfg.add(model)
                        continue
                    if e.code == 404:  # model không tồn tại -> bỏ qua, thử model kế
                        break
                    if e.code not in RETRY_CODES:
                        raise
                    attempt += 1
                    time.sleep(1.0 * attempt)
        raise AIUnavailableError(str(last_err))

    def chat(self, history: list, user_message: str, conv_id: str,
             on_step: Callable[[str], None] | None = None) -> tuple[str, list[dict]]:
        """Gửi 1 tin nhắn của khách, trả về (câu trả lời, danh sách hàm AI đã gọi).

        `history` là list[types.Content], được cập nhật tại chỗ để giữ ngữ cảnh.
        `on_step(text)` được gọi mỗi khi AI chuyển bước, để UI hiển thị tiến trình.
        """
        step = on_step or (lambda _text: None)
        db.ensure_conversation(conv_id)
        db.log_message(conv_id, "user", user_message)
        history.append(types.Content(role="user", parts=[types.Part.from_text(text=user_message)]))
        trace: list[dict] = []
        self.api_calls = 0
        start = time.perf_counter()

        for _ in range(MAX_TOOL_ROUNDS):
            step("Đang đọc tin nhắn..." if not trace else "Đang soạn câu trả lời...")
            response = self._generate(history)
            if not response.candidates or response.candidates[0].content is None:
                reply = "Dạ em xin lỗi, hệ thống đang bận chút ạ. Anh/chị nhắn lại giúp em nhé 🙏"
                break
            # Giữ nguyên content của model (kể cả thought signature) để Gemini nhớ ngữ cảnh
            history.append(response.candidates[0].content)

            calls = response.function_calls or []
            if not calls:
                reply = (response.text or "").strip() or "Dạ anh/chị cần em hỗ trợ thêm gì không ạ?"
                break

            result_parts = []
            for call in calls:
                args = dict(call.args or {})
                step(STEP_LABELS.get(call.name, f"Đang chạy {call.name}..."))
                result = run_tool(call.name, args, conv_id)
                trace.append({"ham": call.name, "tham_so": args, "ket_qua": result})
                result_parts.append(types.Part.from_function_response(name=call.name, response={"result": result}))
            history.append(types.Content(role="user", parts=result_parts))
        else:
            reply = "Dạ yêu cầu này hơi phức tạp, em chuyển anh/chị cho nhân viên hỗ trợ nhé ạ."

        self.last_stats = {"giay": round(time.perf_counter() - start, 1),
                           "luot_goi_ai": self.api_calls, "model": self.model}
        db.log_message(conv_id, "assistant", reply)
        return reply, trace
