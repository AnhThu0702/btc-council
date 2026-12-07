# BTC Intelligence Council — Kiến thức nghiên cứu nền
Tạo từ dữ liệu website lúc 2026-11-28T14:15:59+00:00 (UTC). Số liệu mới nhất luôn lấy qua API (getSummary); file này là phương pháp và kết quả nền.

## 1. Nguồn dữ liệu
- Giá BTC ngày (Coinbase): 4149 ngày, 2015-07-20 → 2026-11-27. Nến ngày UTC đã đóng; ngày hôm nay chưa có nến.
- Fear & Greed (Alternative.me): 3219 ngày từ 2018-02-01. Thang 0–100: <25 sợ hãi cực độ, 25–44 sợ hãi, 45–55 trung lập, 56–75 tham lam, >75 tham lam cực độ. Chỉ số được tính một phần từ biến động giá và khối lượng.
- Phái sinh: funding + Open Interest từ OKX, Binance, Bybit (cập nhật 15 phút); lịch sử funding Binance, OI OKX theo ngày. Chưa có dữ liệu thanh lý.
- Vĩ mô (FRED): M2SL, DTWEXBGS (USD Index rộng, thay DXY), DFF (lãi suất Fed), DGS10 (lợi suất 10 năm), WALCL (tài sản Fed).
- Tin tức: RSS Cointelegraph, Decrypt, lưu theo ngày từ 28/11/2026. Trước đó dùng danh sách sự kiện lớn (mục 6).
- Chưa có: thanh lý, Google Trends, X/Reddit/Telegram, giá trước 07/2015.

## 2. Phương pháp
- Giá vào lệnh trong mọi kiểm nghiệm = giá mở cửa ngày UTC kế tiếp sau tín hiệu (tránh dùng thông tin tương lai). Phí giả định 10 bps mỗi chiều.
- "Đợt sợ hãi" = chuỗi ngày F&G dưới ngưỡng, gộp các khoảng nghỉ ≤ 7 ngày. "Đáy" = giá đóng cửa thấp nhất từ ngày đầu đợt đến 30 ngày sau khi đợt kết thúc.
- Luôn so với mốc "mua ngày bất kỳ" cùng kỳ hạn: tín hiệu chỉ có giá trị nếu vượt mốc này.
- Hạn chế: mẫu nhỏ, các đợt trong cùng chu kỳ không độc lập, kết quả trong mẫu (chưa kiểm nghiệm ngoài mẫu), chọn ngưỡng sau khi xem kết quả gây overfitting.

## 3. Đợt sợ hãi — so sánh ngưỡng
| Ngưỡng | Số đợt | Đáy sau (trung vị / 75%) | Mua ngày đầu, giữ 90 ngày | Chờ F&G hồi, giữ 90 ngày | Mọi ngày dưới ngưỡng, giữ 30 ngày | +10% đạt (ngày trung vị) |
|---|---|---|---|---|---|---|
| F&G < 10 | 10 | 12 / 20 ngày | +2.6%, thắng 60% | -2.9%, thắng 40% | +6.5%, thắng 74% | 78% (38 ngày) |
| F&G < 15 | 23 | 10 / 26 ngày | +1.7%, thắng 55% | +2.6%, thắng 55% | +4.0%, thắng 64% | 71% (11 ngày) |
| F&G < 20 | 32 | 9 / 26 ngày | -0.9%, thắng 45% | +1.9%, thắng 55% | +3.4%, thắng 63% | 77% (22 ngày) |
| F&G < 25 | 34 | 27 / 33 ngày | -8.8%, thắng 45% | -6.7%, thắng 42% | +1.6%, thắng 58% | 70% (23 ngày) |

### F&G < 20 — thời điểm vào lệnh (giữ 90 ngày)
| Cách vào | Số đợt | Trung vị | Thắng | 25% tệ nhất ≤ |
|---|---|---|---|---|
| Ngày đầu F&G < 20 (open hôm sau) | 31 | -0.9% | 45% | -14.4% |
| Chờ 7 ngày | 31 | -3.1% | 48% | -15.0% |
| Chờ 14 ngày | 31 | +0.3% | 52% | -20.2% |
| Chờ 30 ngày | 31 | -3.5% | 48% | -22.6% |
| Chờ F&G hồi lên ≥ 20 | 31 | +1.9% | 55% | -20.7% |
| Ngày F&G thấp nhất đợt (biết sau — tham chiếu) | 31 | +4.3% | 58% | -12.9% |
| Đúng đáy giá (hoàn hảo — không thể làm) | 31 | +13.0% | 74% | -0.6% |

### F&G < 20 — kỳ hạn nắm giữ (trung vị · tỷ lệ thắng)
| Giữ | Mua ngày đầu đợt | Mua mọi ngày F&G<20 | Mua ngày bất kỳ |
|---|---|---|---|
| 7 ngày | -1.1% · 44% | +1.3% · 57% | +0.1% · 50% |
| 14 ngày | -0.5% · 48% | +2.6% · 61% | +0.4% · 52% |
| 30 ngày | -0.0% · 48% | +3.4% · 63% | +1.2% · 53% |
| 60 ngày | -1.0% · 48% | +3.9% · 60% | +1.8% · 53% |
| 90 ngày | -0.9% · 45% | -1.2% · 47% | +3.2% · 54% |
| 180 ngày | -12.7% · 40% | -4.4% · 47% | +12.7% · 57% |
| 365 ngày | +15.3% · 54% | +38.7% · 62% | +39.7% · 64% |

### F&G < 20 — mục tiêu chốt lời (trong 180 ngày)
| Mục tiêu | Tỷ lệ đạt | Ngày trung vị | 75% đạt trong | Lỗ tạm thời trung vị trước khi đạt |
|---|---|---|---|---|
| +5% | 87% | 15 | 34 | -5.5% |
| +10% | 77% | 22 | 42 | -6.2% |
| +20% | 63% | 34 | 70 | -7.3% |
| +30% | 50% | 60 | 87 | -7.3% |
| +50% | 30% | 101 | 160 | -7.7% |

### Từng đợt F&G < 20
| Đợt | Ngày | F&G min | Giá đầu | Đáy (sau N ngày, %) | Lãi max 90 ngày | Sau 30 ngày | Sau 90 ngày |
|---|---|---|---|---|---|---|---|
| 2018-02-02→2018-02-06 | 5 | 8 | $8,788 | 2018-02-05 (+3, -21.4%) | +30.3% | +30.3% | +10.5% |
| 2018-03-29→2018-04-12 | 15 | 11 | $7,080 | 2018-04-06 (+8, -6.5%) | +38.1% | +31.5% | -13.6% |
| 2018-05-27→2018-05-29 | 3 | 16 | $7,347 | 2018-06-28 (+32, -20.3%) | +13.9% | -17.5% | -8.5% |
| 2018-06-11→2018-06-14 | 4 | 15 | $6,881 | 2018-06-28 (+17, -15.0%) | +21.6% | -7.3% | -9.6% |
| 2018-06-23→2018-06-29 | 7 | 15 | $6,178 | 2018-06-28 (+5, -5.3%) | +35.5% | +24.7% | +9.0% |
| 2018-08-09→2018-09-12 | 35 | 13 | $6,546 | 2018-08-10 (+1, -6.1%) | +12.2% | -5.7% | -0.9% |
| 2018-10-11→2018-10-14 | 4 | 13 | $6,155 | 2018-10-11 (+0, +0.0%) | +5.5% | +2.9% | -35.1% |
| 2018-11-21→2018-12-17 | 27 | 9 | $4,545 | 2018-12-15 (+24, -30.0%) | -5.9% | -15.7% | -14.6% |
| 2019-01-11→2019-01-14 | 4 | 16 | $3,636 | 2019-02-07 (+27, -7.6%) | +46.0% | +0.2% | +38.4% |
| 2019-01-31→2019-02-07 | 8 | 14 | $3,412 | 2019-02-07 (+7, -1.5%) | +61.9% | +11.4% | +55.7% |
| 2019-07-15→2019-07-17 | 3 | 16 | $10,854 | 2019-07-16 (+1, -13.2%) | +10.1% | -7.8% | -23.9% |
| 2019-07-28→2019-07-29 | 2 | 16 | $9,533 | 2019-07-29 (+1, -0.4%) | +25.4% | +6.5% | -3.1% |
| 2019-08-14→2019-08-22 | 9 | 5 | $10,026 | 2019-08-29 (+15, -5.3%) | +8.8% | +3.2% | -12.3% |
| 2019-09-25→2019-09-26 | 2 | 12 | $8,438 | 2019-10-24 (+29, -11.9%) | +12.9% | +2.5% | -14.2% |
| 2019-11-25→2019-11-25 | 1 | 17 | $7,127 | 2019-12-17 (+22, -7.2%) | +45.2% | +0.7% | +39.5% |
| 2019-12-18→2019-12-18 | 1 | 15 | $7,286 | 2020-01-02 (+15, -4.7%) | +42.0% | +21.9% | -27.0% |
| 2020-03-09→2020-04-23 | 46 | 8 | $7,935 | 2020-03-12 (+3, -38.8%) | +28.4% | -7.3% | +22.6% |
| 2021-05-20→2021-06-09 | 21 | 10 | $40,623 | 2021-06-25 (+36, -22.2%) | +17.5% | -12.8% | +9.8% |
| 2021-06-22→2021-06-23 | 2 | 10 | $32,538 | 2021-07-20 (+28, -8.4%) | +61.6% | -1.0% | +31.9% |
| 2021-07-17→2021-07-21 | 5 | 10 | $31,534 | 2021-07-20 (+3, -5.5%) | +95.3% | +45.3% | +95.3% |
| 2021-12-05→2021-12-11 | 7 | 16 | $49,484 | 2022-01-07 (+33, -16.0%) | +2.6% | -7.6% | -20.5% |
| 2022-01-06→2022-01-08 | 3 | 10 | $43,084 | 2022-01-22 (+16, -18.6%) | +9.9% | -4.1% | -0.0% |
| 2022-01-21→2022-01-25 | 5 | 11 | $36,457 | 2022-01-22 (+1, -3.8%) | +29.9% | +5.1% | +10.8% |
| 2022-05-08→2022-07-15 | 69 | 6 | $34,028 | 2022-06-18 (+41, -44.3%) | -6.8% | -8.8% | -32.7% |
| 2024-08-06→2024-08-06 | 1 | 17 | $56,048 | 2024-08-07 (+1, -1.6%) | +29.5% | -0.0% | +20.7% |
| 2025-02-27→2025-03-04 | 6 | 10 | $84,625 | 2025-03-10 (+11, -7.2%) | +31.8% | -2.6% | +27.2% |
| 2025-04-09→2025-04-09 | 1 | 18 | $82,595 | 2025-04-10 (+1, -3.7%) | +35.0% | +24.4% | +31.7% |
| 2025-11-13→2025-11-26 | 14 | 10 | $99,615 | 2025-11-22 (+9, -15.0%) | -2.9% | -9.6% | -32.8% |
| 2025-12-15→2025-12-19 | 5 | 11 | $86,418 | 2025-12-18 (+3, -1.1%) | +12.0% | +12.0% | -15.9% |
| 2026-01-30→2026-04-13 | 74 | 5 | $84,111 | 2026-02-05 (+6, -25.3%) | -6.7% | -22.0% | -9.5% |
| 2026-06-03→2026-07-02 | 30 | 8 | $64,040 | 2026-06-30 (+27, -8.6%) | +25.1% | -2.6% | +20.6% |
| 2026-11-14→nay | 14 | 10 | $64,119 | 2026-11-20 (+6, -8.3%) | +1.7% | — | — |

## 4. So sánh chiến lược ($100/tháng)

**Từ 2018-02-01 đến 2026-11-27** (tổng vốn $10,600):
- DCA hằng tháng: $38,874 (+266.7%), drawdown tệ nhất -74.8%
- Buy & Hold (mua toàn bộ vốn ngày đầu): $62,759 (+492.1%), drawdown tệ nhất -76.7%
- DCA theo Fear & Greed ≤ 20: $32,968 (+211.0%), drawdown tệ nhất -74.2%
- DCA lỗ 431 ngày / lãi 2791 ngày; F&G TB ngày lỗ 32 vs ngày lãi 48; 82% ngày lỗ ở vùng sợ hãi (F&G<45).
  - Giai đoạn lỗ 2018-03-07→2018-04-19 (44 ngày), sâu nhất -33.0%, F&G TB 27: không có sự kiện lớn trong danh sách
  - Giai đoạn lỗ 2018-05-11→2018-07-23 (74 ngày), sâu nhất -31.9%, F&G TB 31: không có sự kiện lớn trong danh sách
  - Giai đoạn lỗ 2018-07-31→2019-05-02 (276 ngày), sâu nhất -54.5%, F&G TB 34: 2018-11-14 Hard fork Bitcoin Cash (hash war), BTC thủng 6.000 USD; 2018-12-15 Đáy chu kỳ 2018 (~3.200 USD)
  - Giai đoạn lỗ 2020-03-12→2020-03-23 (12 ngày), sâu nhất -25.9%, F&G TB 10: 2020-03-12 COVID "Black Thursday": BTC giảm ~40% trong 2 ngày

**Từ 2021-01-01 đến 2026-11-27** (tổng vốn $7,100):
- DCA hằng tháng: $9,873 (+39.1%), drawdown tệ nhất -53.9%
- Buy & Hold (mua toàn bộ vốn ngày đầu): $14,645 (+106.3%), drawdown tệ nhất -76.7%
- DCA theo Fear & Greed ≤ 20: $8,406 (+18.4%), drawdown tệ nhất -51.5%
- DCA lỗ 695 ngày / lãi 1462 ngày; F&G TB ngày lỗ 35 vs ngày lãi 52; 64% ngày lỗ ở vùng sợ hãi (F&G<45).
  - Giai đoạn lỗ 2022-02-17→2022-02-27 (11 ngày), sâu nhất -13.9%, F&G TB 28: không có sự kiện lớn trong danh sách
  - Giai đoạn lỗ 2022-03-03→2022-03-23 (21 ngày), sâu nhất -12.1%, F&G TB 26: không có sự kiện lớn trong danh sách
  - Giai đoạn lỗ 2022-04-08→2023-06-22 (441 ngày), sâu nhất -54.9%, F&G TB 35: 2022-05-09 Terra/LUNA và UST sụp đổ; 2022-06-13 Celsius đóng băng rút tiền; 3AC vỡ nợ sau đó; 2022-11-08 Khủng hoảng FTX (phá sản 11/11/2022); 2023-03-10 Ngân hàng SVB sụp đổ; USDC mất neo tạm thời
  - Giai đoạn lỗ 2023-07-14→2023-10-22 (101 ngày), sâu nhất -17.1%, F&G TB 47: không có sự kiện lớn trong danh sách

**Từ 2024-01-01 đến 2026-11-27** (tổng vốn $3,500):
- DCA hằng tháng: $2,807 (-19.8%), drawdown tệ nhất -42.2%
- Buy & Hold (mua toàn bộ vốn ngày đầu): $4,949 (+41.4%), drawdown tệ nhất -53.1%
- DCA theo Fear & Greed ≤ 20: $2,856 (-18.4%), drawdown tệ nhất -39.8%
- DCA lỗ 199 ngày / lãi 863 ngày; F&G TB ngày lỗ 21 vs ngày lãi 55; 93% ngày lỗ ở vùng sợ hãi (F&G<45).
  - Giai đoạn lỗ 2024-01-18→2024-01-28 (11 ngày), sâu nhất -6.6%, F&G TB 53: 2024-01-10 SEC chấp thuận ETF Bitcoin giao ngay
  - Giai đoạn lỗ 2026-02-03→2026-04-16 (73 ngày), sâu nhất -17.4%, F&G TB 13: không có sự kiện lớn trong danh sách
  - Giai đoạn lỗ 2026-05-27→2026-08-20 (86 ngày), sâu nhất -22.3%, F&G TB 24: không có sự kiện lớn trong danh sách
  - Giai đoạn lỗ 2026-11-10→nay (18 ngày), sâu nhất -21.2%, F&G TB 15: không có sự kiện lớn trong danh sách

## 5. Kết luận nghiên cứu
- F&G thấp một mình không đủ để mua: đợt sợ hãi có thể kéo dài nhiều tháng khi giá tiếp tục giảm (2018, 2022, đầu 2026).
- Lợi thế thống kê rõ nhất ở kỳ hạn ngắn 14–60 ngày và ở ngưỡng cực thấp (F&G < 10).
- Với ngưỡng 15–20, chờ xác nhận (F&G hồi lên lại trên ngưỡng) tốt hơn mua ngay ngày đầu; với ngưỡng < 10 thì mua sớm lại tốt hơn. Xem bảng mục 3.
- Mục tiêu chốt lời +10% thường đạt trong vài tuần nhưng phải chịu lỗ tạm thời khoảng 5–8% trước đó.
- DCA đều đặn ít phụ thuộc thời điểm và dễ thực hiện; DCA chỉ mua lúc sợ hãi đã thua DCA thường từ 2018 do giữ tiền mặt quá lâu.
- Mọi kết luận là thống kê lịch sử trong mẫu, không phải dự báo hay lời khuyên đầu tư.

## 6. Sự kiện lớn tham chiếu (cần kiểm chứng trước khi trích dẫn)
- 2017-12-17: Đỉnh chu kỳ 2017 (~19.700 USD); hợp đồng tương lai BTC của CME ra mắt
- 2018-11-14: Hard fork Bitcoin Cash (hash war), BTC thủng 6.000 USD
- 2018-12-15: Đáy chu kỳ 2018 (~3.200 USD)
- 2020-03-12: COVID "Black Thursday": BTC giảm ~40% trong 2 ngày
- 2020-05-11: Halving lần 3
- 2021-04-14: Coinbase niêm yết Nasdaq; BTC lập đỉnh ~64.000 USD
- 2021-05-19: Bán tháo sau động thái siết crypto của Trung Quốc
- 2021-11-10: Đỉnh chu kỳ 2021 (~69.000 USD)
- 2022-05-09: Terra/LUNA và UST sụp đổ
- 2022-06-13: Celsius đóng băng rút tiền; 3AC vỡ nợ sau đó
- 2022-11-08: Khủng hoảng FTX (phá sản 11/11/2022)
- 2023-03-10: Ngân hàng SVB sụp đổ; USDC mất neo tạm thời
- 2024-01-10: SEC chấp thuận ETF Bitcoin giao ngay
- 2024-04-20: Halving lần 4
- 2024-11-05: Bầu cử Tổng thống Mỹ
- 2025-10-10: Đợt thanh lý phái sinh lớn nhất lịch sử sau tin thuế quan Mỹ–Trung
- Halving: 2012-11-28, 2016-07-09, 2020-05-11, 2024-04-20
