# BTC Intelligence Platform V1.1 — local-first

## Chạy trên Windows
1. Giải nén ZIP vào một thư mục, ví dụ D:\BTC-Platform.
2. Nếu chưa có Python 3.11 trở lên: tải từ https://www.python.org/downloads/windows/ và chọn Add Python to PATH khi cài.
3. Nhấp đúp `start.bat`. Giữ cửa sổ terminal mở. Trình duyệt mặc định sẽ tự mở http://127.0.0.1:8765; nếu không, nhập địa chỉ này trong Chrome. Dừng bằng Ctrl+C.
4. Hệ thống thử tự cập nhật giá và Fear & Greed mỗi 15 phút khi server đang chạy. Chọn Dữ liệu & thiết lập → Tải lịch sử đầy đủ để tải lịch sử Coinbase (yêu cầu từ 2015) và Alternative.me. Nếu bị giới hạn API/mạng, giữ dữ liệu cũ và hiển thị lỗi; thử lại sau. Không có dữ liệu trước khi tải thành công. Không cần API key cho hai nguồn này.

## Hỏi AI trên website (không phải phiên ChatGPT Plus hiện tại)
- Tạo API key tại https://platform.openai.com/api-keys và thiết lập billing/hạn mức trên OpenAI Platform. Plus không bao gồm API.
- Trong thư mục giải nén, mở `.env` bằng Notepad (start.bat tạo từ .env.example nếu chưa có). Điền `OPENAI_API_KEY` và `OPENAI_MODEL` (tên model API bạn có quyền sử dụng; mẫu `gpt-5-mini` cần xác nhận trong tài khoản). Không gửi key qua chat. Khởi động lại server.
- Tab Hỏi AI sử dụng Responses API và dữ liệu nội bộ (60 ngày gần nhất, phạm vi lịch sử, event study, báo cáo gần đây). Lưu lịch sử hỏi đáp và báo cáo ở DB; không đồng bộ tự động lịch sử/bộ nhớ ChatGPT. 8 vai trò trong một lần gọi AI, không phải 8 agent độc lập. Không gọi web trực tiếp trong MVP; câu hỏi ngoài dữ liệu phải nêu thiếu.

## Supabase (tùy chọn, khi muốn dùng cloud DB)
- Tạo project trên https://supabase.com/. Chọn Connect → PostgreSQL connection string (Session pooler nếu mạng không hỗ trợ IPv6). Dùng chuỗi kết nối có SSL, `sslmode=require`; giữ bí mật. Không đưa vào frontend.
- Cài driver: `py -3 -m pip install -r requirements-cloud.txt` (hoặc `python -m pip install -r requirements-cloud.txt`). Dán chuỗi vào `DATABASE_URL` trong `.env`, khởi động lại. App tạo bảng `btc_*` trong DB bằng tài khoản kết nối. Bản này chưa có RLS/role phân quyền cho public frontend; không công khai DB qua Data API, kiểm tra grants/RLS trước khi dùng cloud. Chỉ backend truy cập trực tiếp. SQLite cũ không tự di chuyển; tải dữ liệu lại hoặc migrate thủ công.
- Khi chưa cấu hình, toàn bộ dữ liệu nằm trong `data/btc.sqlite3`. Sao lưu sau khi dừng app. Tab dữ liệu xuất CSV dùng Google Sheets (không tự đồng bộ). Không chia sẻ file .env hoặc database chứa chat.

## Những phần thực sự có
- Dashboard, giá spot, nến ngày đã đóng, Fear & Greed, biểu đồ SVG, mốc Halving, radar thử nghiệm, hiển thị lỗi và độ phủ dữ liệu.
- Event study: lần cắt xuống <= ngưỡng, giả định mua open ngày UTC tiếp, bán close cuối kỳ; 30/90/180/365 ngày, phí 10 bps/chiều, drawdown theo giá đóng cửa. Cần xác minh thời gian công bố F&G trước open; cửa sổ có thể trùng nhau. Không phải chiến lược danh mục, chưa có benchmark DCA/B&H hoặc kiểm nghiệm ngoài mẫu. Các kết quả được tính từ dữ liệu thực khi tải thành công.
- Chat AI, lưu báo cáo tuần/tháng tạo theo yêu cầu. Tự refresh khi máy đang chạy, không có cảnh báo email/TradingView hay scheduler tuần/tháng độc lập.
- Nguồn: https://api.exchange.coinbase.com/products/BTC-USD/candles ; https://api.exchange.coinbase.com/products/BTC-USD/ticker ; https://alternative.me/crypto/fear-and-greed-index/ (attribution).

## V1.1 — bổ sung (28/11/2026)
- **Phái sinh** (`research.py`): funding rate + Open Interest từ OKX, Binance, Bybit mỗi lần cập nhật (15 phút); lịch sử funding Binance (TB ngày) và OI OKX theo ngày. API công khai, không cần key. Chưa có dữ liệu thanh lý (nguồn miễn phí không có lịch sử đáng tin).
- **Vĩ mô** (FRED, không cần key): M2SL, DTWEXBGS (USD Index rộng, thay cho DXY), DFF (Fed Funds), DGS10 (lợi suất 10 năm), WALCL (tổng tài sản Fed). Tự làm mới khi dữ liệu cũ hơn 12 giờ.
- **So sánh chiến lược** (Research Lab): DCA hằng tháng vs Buy & Hold vs DCA chỉ mua khi Fear & Greed ≤ ngưỡng, cùng tổng vốn, phí 10 bps. API: `/api/strategy?start=2018-02-01&monthly=100&threshold=20`.
- **Cảnh báo**: Fear & Greed ≤10/≥90, biến động ngày ≥8%, funding TB ≥0,05% hoặc ≤−0,03% mỗi 8h, OI OKX ±20%/7 ngày. Lưu vào bảng `btc_alerts`, mỗi loại 1 lần/ngày. Tất cả là ngưỡng thử nghiệm.
- **Email cảnh báo**: điền `SMTP_USER`, `SMTP_PASSWORD` (mật khẩu ứng dụng Gmail), `ALERT_EMAIL_TO` trong `.env`, khởi động lại, bấm "Gửi email thử" ở tab Dữ liệu & thiết lập.
- **Báo cáo tự động**: khi có `OPENAI_API_KEY`, app tự tạo báo cáo tuần (thứ Hai) và tháng (ngày 1) sau 8h sáng, gửi email nếu đã cấu hình. Tắt bằng `AUTO_REPORTS=0`. Chỉ chạy khi máy bật và app đang chạy.
- **TradingView**: `tradingview/btc_council.pine`. Mở TradingView → Pine Editor → dán nội dung → Add to chart (BTCUSD, khung D/W). Gồm 200W MA, dải Mayer Multiple, drawdown từ đỉnh, mốc Halving, 4 điều kiện Alert (tạo Alert → chọn gửi email). Pine Script không đọc được Fear & Greed/funding từ website.
- **Biểu đồ giá + Fear & Greed** (Tổng quan): F&G cùng ngày UTC dưới biểu đồ giá, chấm đánh dấu F&G cực độ, thang log, mốc Halving, tooltip. API `/api/chart`.
- **Lãi/lỗ theo ngày**: so sánh chiến lược tự chạy khi mở Research Lab và khi có nến ngày mới; nhật ký lãi/lỗ hằng ngày kèm F&G và tin tức; bảng các giai đoạn DCA lỗ ≥7 ngày đối chiếu F&G và sự kiện lớn (`MARKET_EVENTS` trong research.py).
- **Tin tức**: RSS Cointelegraph + Decrypt lưu vào bảng `btc_news` mỗi lần cập nhật (lọc theo từ khóa BTC/vĩ mô). Chỉ có tin từ khi app chạy.
- Dữ liệu phái sinh/vĩ mô/so sánh chiến lược đã được đưa vào ngữ cảnh của "Hỏi AI".
- Kiểm thử: `py -3 -m unittest discover -s tests -v` (9 bài).

## Lộ trình (chưa triển khai)
1. Dữ liệu thanh lý, Google Trends/cộng đồng với quyền truy cập phù hợp. Lưu nguồn, observed_at, fetched_at, available_at, phiên bản; dữ liệu gốc append-only khi cần audit.
2. Tách agent chuyên trách, báo cáo lịch tuần/tháng, dự báo có timestamp bất biến, nhật ký sai lầm, out-of-sample, benchmark DCA/B&H công bằng, chỉ báo tổng hợp được hiệu chỉnh; không đặt điểm số tùy ý.
3. Xác thực, bảo mật và triển khai server 24/7; webhook TradingView; MCP dùng chung dữ liệu với ChatGPT. Không tự giao dịch.

## Kỹ thuật
Python stdlib HTTP server + HTML/CSS/JS + SQLite mặc định; PostgreSQL tùy chọn. Chọn cấu trúc nhẹ để chạy ngay trên Windows, thay cho Next.js trong kiến trúc đích. Không mở port ra Internet. Không dùng chung server cho nhiều người. Kiểm thử `python -m unittest discover -s tests -v`. Live API yêu cầu Internet và API key cho AI; mock test không chứng minh kết nối live.

## V1.3 — Máy bạn là máy chủ, Vercel chỉ hiển thị (29/11/2026)
```
PC (app.py: tải dữ liệu, tính toán, email) ──30 phút/lần──▶ GitHub nhánh `data` (JSON) ◀── Vercel (site/) ◀── điện thoại, Custom GPT
```
- Máy bạn không mở cổng ra Internet. Khi máy tắt, website vẫn hiển thị dữ liệu lần cuối kèm cảnh báo "máy chủ có thể đang tắt".
- `publish.py`: xuất 38 file JSON (dashboard, biểu đồ, đợt sợ hãi 10/15/20/25, chiến lược 2018/2021/2024, event study, báo cáo, summary, openapi) vào `site/data/` và đẩy lên nhánh `data` (luôn 1 commit, repo không phình). Chạy tự động trong vòng cập nhật khi `.env` có `PUBLISH_REMOTE`; chu kỳ `PUBLISH_MINUTES` (mặc định 30).
- `build_site.py <owner>/<repo>`: dựng `site/` (giao diện chỉ đọc + `vercel.json` chuyển `/data/*` sang nhánh `data`). Chạy lại khi sửa giao diện rồi commit lên `main`.
- Vercel: Import repo → Root Directory `site` → Framework "Other". Đẩy lên nhánh `data` không tạo deployment.
- Custom GPT: Action import `https://<site>/openapi.json`, privacy `https://<site>/privacy`. Xem `gpt/3_TAO_GPT.md`.
- `.env` thêm: `PUBLISH_REMOTE=https://github.com/<owner>/<repo>.git`, `PUBLIC_SITE_URL=https://<site>.vercel.app`, `PUBLISH_MINUTES=30`.
