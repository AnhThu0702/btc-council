# Tạo Custom GPT "BTC Council" (làm 1 lần, trên máy tính, ~10 phút)

Làm sau khi website đã có địa chỉ Vercel, ví dụ `https://btc-council.vercel.app` (gọi là SITE).
Cần tài khoản ChatGPT Plus. Tạo ở tài khoản của anh ấy, hoặc tài khoản Plus của bạn rồi chia sẻ link.

1. Mở https://chatgpt.com/gpts/editor → tab **Configure**.
2. **Name:** `BTC Council` · **Description:** `Trợ lý nghiên cứu Bitcoin: giá, Fear & Greed, đợt sợ hãi, báo cáo ngày.`
3. **Instructions:** dán toàn bộ nội dung file `1_GPT_INSTRUCTIONS.txt`.
4. **Conversation starters** (gợi ý bấm nhanh trên điện thoại):
   - `Báo cáo BTC hôm nay`
   - `Đợt sợ hãi hiện tại so với lịch sử thế nào?`
   - `Nếu mua bây giờ, lịch sử cho thấy nên chốt lời sau bao lâu?`
   - `So sánh DCA và chờ Fear & Greed thấp từ 2021`
5. **Knowledge:** tải lên file `2_KIEN_THUC_NGHIEN_CUU.md`.
6. **Capabilities:** bật *Web Search* và *Code Interpreter & Data Analysis*.
7. **Actions** → *Create new action*:
   - **Authentication:** None (dữ liệu công khai, chỉ đọc).
   - **Schema:** bấm *Import from URL* → nhập `SITE/openapi.json` (server URL tự điền đúng).
   - **Privacy policy:** `SITE/privacy`.
   - Bấm *Test* ở `getSummary` → phải thấy dữ liệu giá. Lần đầu ChatGPT hỏi "Allow" thì chọn *Always allow*.
8. **Create** → chia sẻ: **Anyone with the link** → sao chép link gửi anh ấy.

## Báo cáo tự động mỗi sáng trong ChatGPT (tùy chọn)
Trong ChatGPT của anh ấy (chat thường, không phải trong GPT), gõ:

> Mỗi ngày lúc 8:00 sáng, mở trang SITE/summary, đọc toàn bộ nội dung rồi viết báo cáo ngắn bằng tiếng Việt cho người dùng điện thoại: kết luận 1 câu, số liệu chính, đợt sợ hãi so với lịch sử, 3 tin đáng chú ý, điều cần theo dõi. Không đưa lời khuyên mua bán.

ChatGPT sẽ tạo "Tác vụ" (Task) và gửi thông báo mỗi sáng. Nếu tác vụ không mở được trang, vẫn còn email báo cáo ngày từ website (đáng tin cậy hơn).

## Cập nhật kiến thức sau này
Khi có nghiên cứu mới: chạy `py -3 gpt/make_knowledge.py`, rồi tải lại file `2_KIEN_THUC_NGHIEN_CUU.md` vào mục Knowledge của GPT. Số liệu hằng ngày không cần cập nhật tay — GPT tự đọc qua Action.
