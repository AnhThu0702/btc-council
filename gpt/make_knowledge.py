"""Regenerate 2_KIEN_THUC_NGHIEN_CUU.md from the current database. Run: py -3 chatgpt_handover/make_knowledge.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import app, research

def pc(v): return '—' if v is None else f'{v:+.1f}%'
def n0(v): return '—' if v is None else f'{v:.0f}'

app.init()
d = app.dashboard(); out = []
w = out.append
w('# BTC Intelligence Council — Kiến thức nghiên cứu nền')
w(f'Tạo từ dữ liệu website lúc {app.now()} (UTC). Số liệu mới nhất luôn lấy qua API (getSummary); file này là phương pháp và kết quả nền.\n')

w('## 1. Nguồn dữ liệu')
cv = d['coverage']
w(f"- Giá BTC ngày (Coinbase): {cv['prices']['n']} ngày, {cv['prices']['first']} → {cv['prices']['last']}. Nến ngày UTC đã đóng; ngày hôm nay chưa có nến.")
w(f"- Fear & Greed (Alternative.me): {cv['sentiment']['n']} ngày từ {cv['sentiment']['first']}. Thang 0–100: <25 sợ hãi cực độ, 25–44 sợ hãi, 45–55 trung lập, 56–75 tham lam, >75 tham lam cực độ. Chỉ số được tính một phần từ biến động giá và khối lượng.")
w('- Phái sinh: funding + Open Interest từ OKX, Binance, Bybit (cập nhật 15 phút); lịch sử funding Binance, OI OKX theo ngày. Chưa có dữ liệu thanh lý.')
w('- Vĩ mô (FRED): M2SL, DTWEXBGS (USD Index rộng, thay DXY), DFF (lãi suất Fed), DGS10 (lợi suất 10 năm), WALCL (tài sản Fed).')
w('- Tin tức: RSS Cointelegraph, Decrypt, lưu theo ngày từ 28/11/2026. Trước đó dùng danh sách sự kiện lớn (mục 6).')
w('- Chưa có: thanh lý, Google Trends, X/Reddit/Telegram, giá trước 07/2015.\n')

w('## 2. Phương pháp')
w('- Giá vào lệnh trong mọi kiểm nghiệm = giá mở cửa ngày UTC kế tiếp sau tín hiệu (tránh dùng thông tin tương lai). Phí giả định 10 bps mỗi chiều.')
w('- "Đợt sợ hãi" = chuỗi ngày F&G dưới ngưỡng, gộp các khoảng nghỉ ≤ 7 ngày. "Đáy" = giá đóng cửa thấp nhất từ ngày đầu đợt đến 30 ngày sau khi đợt kết thúc.')
w('- Luôn so với mốc "mua ngày bất kỳ" cùng kỳ hạn: tín hiệu chỉ có giá trị nếu vượt mốc này.')
w('- Hạn chế: mẫu nhỏ, các đợt trong cùng chu kỳ không độc lập, kết quả trong mẫu (chưa kiểm nghiệm ngoài mẫu), chọn ngưỡng sau khi xem kết quả gây overfitting.\n')

w('## 3. Đợt sợ hãi — so sánh ngưỡng')
w('| Ngưỡng | Số đợt | Đáy sau (trung vị / 75%) | Mua ngày đầu, giữ 90 ngày | Chờ F&G hồi, giữ 90 ngày | Mọi ngày dưới ngưỡng, giữ 30 ngày | +10% đạt (ngày trung vị) |')
w('|---|---|---|---|---|---|---|')
for T in [10, 15, 20, 25]:
    r = app.fear_study(T); s = r['summary']; t = {x['rule']: x for x in r['timing']}; h = {x['days']: x for x in r['holding']}; g = {x['target_pct']: x for x in r['targets']}
    w(f"| F&G < {T} | {s['episodes']} | {n0(s['median_days_to_bottom'])} / {n0(s['p75_days_to_bottom'])} ngày | {pc(t['first']['median'])}, thắng {n0(t['first']['win_pct'])}% | {pc(t['recover']['median'])}, thắng {n0(t['recover']['win_pct'])}% | {pc(h[30]['daily']['median'])}, thắng {n0(h[30]['daily']['win_pct'])}% | {n0(g[10]['hit_pct'])}% ({n0(g[10]['median_days'])} ngày) |")

r = app.fear_study(20)
w('\n### F&G < 20 — thời điểm vào lệnh (giữ 90 ngày)')
w('| Cách vào | Số đợt | Trung vị | Thắng | 25% tệ nhất ≤ |'); w('|---|---|---|---|---|')
for t in r['timing']: w(f"| {t['label']} | {t['n']} | {pc(t['median'])} | {n0(t['win_pct'])}% | {pc(t['p25'])} |")
w('\n### F&G < 20 — kỳ hạn nắm giữ (trung vị · tỷ lệ thắng)')
w('| Giữ | Mua ngày đầu đợt | Mua mọi ngày F&G<20 | Mua ngày bất kỳ |'); w('|---|---|---|---|')
for h in r['holding']: w(f"| {h['days']} ngày | {pc(h['episode']['median'])} · {n0(h['episode']['win_pct'])}% | {pc(h['daily']['median'])} · {n0(h['daily']['win_pct'])}% | {pc(h['baseline']['median'])} · {n0(h['baseline']['win_pct'])}% |")
w('\n### F&G < 20 — mục tiêu chốt lời (trong 180 ngày)')
w('| Mục tiêu | Tỷ lệ đạt | Ngày trung vị | 75% đạt trong | Lỗ tạm thời trung vị trước khi đạt |'); w('|---|---|---|---|---|')
for t in r['targets']: w(f"| +{t['target_pct']}% | {n0(t['hit_pct'])}% | {n0(t['median_days'])} | {n0(t['p75_days'])} | {pc(t['median_drawdown_before_hit'])} |")
w('\n### Từng đợt F&G < 20')
w('| Đợt | Ngày | F&G min | Giá đầu | Đáy (sau N ngày, %) | Lãi max 90 ngày | Sau 30 ngày | Sau 90 ngày |'); w('|---|---|---|---|---|---|---|---|')
for e in r['episodes']:
    w(f"| {e['start']}→{'nay' if e['ongoing'] else e['end']} | {e['days']} | {e['min_fear']} | ${e['price_start']:,.0f} | {e['bottom_day']} (+{e['days_to_bottom']}, {pc(e['drop_to_bottom_pct'])}) | {pc(e.get('peak90_pct'))} | {pc(e.get('ret30'))} | {pc(e.get('ret90'))} |")

w('\n## 4. So sánh chiến lược ($100/tháng)')
for start in ['2018-02-01', '2021-01-01', '2024-01-01']:
    st = app.strategy(start); ls = st['loss_stats']
    w(f"\n**Từ {st['start']} đến {st['end']}** (tổng vốn ${st['total_invested']:,.0f}):")
    for k, x in st['results'].items(): w(f"- {x['name']}: ${x['final']:,.0f} ({pc(x['return_pct'])}), drawdown tệ nhất {x['max_drawdown_pct']:.1f}%")
    w(f"- DCA lỗ {ls['days_loss']} ngày / lãi {ls['days_profit']} ngày; F&G TB ngày lỗ {n0(ls['avg_fear_loss_days'])} vs ngày lãi {n0(ls['avg_fear_profit_days'])}; {n0(ls['pct_loss_days_in_fear'])}% ngày lỗ ở vùng sợ hãi (F&G<45).")
    for lp in st['loss_periods'][-4:]:
        ev = '; '.join(e['day'] + ' ' + e['text'] for e in lp['events']) or 'không có sự kiện lớn trong danh sách'
        w(f"  - Giai đoạn lỗ {lp['start']}→{'nay' if lp['ongoing'] else lp['end']} ({lp['days']} ngày), sâu nhất {pc(lp['worst_pnl'])}, F&G TB {n0(lp['avg_fear'])}: {ev}")

w('\n## 5. Kết luận nghiên cứu')
w('- F&G thấp một mình không đủ để mua: đợt sợ hãi có thể kéo dài nhiều tháng khi giá tiếp tục giảm (2018, 2022, đầu 2026).')
w('- Lợi thế thống kê rõ nhất ở kỳ hạn ngắn 14–60 ngày và ở ngưỡng cực thấp (F&G < 10).')
w('- Với ngưỡng 15–20, chờ xác nhận (F&G hồi lên lại trên ngưỡng) tốt hơn mua ngay ngày đầu; với ngưỡng < 10 thì mua sớm lại tốt hơn. Xem bảng mục 3.')
w('- Mục tiêu chốt lời +10% thường đạt trong vài tuần nhưng phải chịu lỗ tạm thời khoảng 5–8% trước đó.')
w('- DCA đều đặn ít phụ thuộc thời điểm và dễ thực hiện; DCA chỉ mua lúc sợ hãi đã thua DCA thường từ 2018 do giữ tiền mặt quá lâu.')
w('- Mọi kết luận là thống kê lịch sử trong mẫu, không phải dự báo hay lời khuyên đầu tư.\n')

w('## 6. Sự kiện lớn tham chiếu (cần kiểm chứng trước khi trích dẫn)')
for day, text in research.MARKET_EVENTS: w(f'- {day}: {text}')
w('- Halving: ' + ', '.join(d['halvings']))

p = Path(__file__).resolve().parent / '2_KIEN_THUC_NGHIEN_CUU.md'
p.write_text('\n'.join(out) + '\n', encoding='utf-8'); print('wrote', p, len('\n'.join(out)), 'chars')
