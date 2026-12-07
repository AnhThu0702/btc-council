"""Phase 2 modules: derivatives, macro (FRED), strategy comparison, alert log + email, scheduled reports.
Imported by app.py. No trading. Public data sources only, no API key required except SMTP / OpenAI."""
import os, json, csv, io, smtplib, uuid, math
from datetime import datetime, timedelta, date, timezone
from email.message import EmailMessage
from urllib.request import Request, urlopen

UTC = timezone.utc
FRED_CSV = 'https://fred.stlouisfed.org/graph/fredgraph.csv?id='
# series id -> (label, unit)
MACRO_SERIES = {
    'M2SL': ('M2 Money Supply (Mỹ)', 'tỷ USD'),
    'DTWEXBGS': ('USD Index (Broad, thay DXY)', 'điểm'),
    'DFF': ('Lãi suất Fed Funds', '%'),
    'DGS10': ('Lợi suất TPCP Mỹ 10 năm', '%'),
    'WALCL': ('Tổng tài sản Fed', 'triệu USD'),
}
OKX_FUND = 'https://www.okx.com/api/v5/public/funding-rate?instId=BTC-USDT-SWAP'
OKX_OI = 'https://www.okx.com/api/v5/public/open-interest?instId=BTC-USDT-SWAP'
OKX_OI_HIST = 'https://www.okx.com/api/v5/rubik/stat/contracts/open-interest-volume?ccy=BTC&period=1D'
BINANCE_PREMIUM = 'https://fapi.binance.com/fapi/v1/premiumIndex?symbol=BTCUSDT'
BINANCE_OI = 'https://fapi.binance.com/fapi/v1/openInterest?symbol=BTCUSDT'
BINANCE_FUND_HIST = 'https://fapi.binance.com/fapi/v1/fundingRate?symbol=BTCUSDT&limit=1000'
BYBIT_TICKER = 'https://api.bybit.com/v5/market/tickers?category=linear&symbol=BTCUSDT'

SCHEMA = [
    'CREATE TABLE IF NOT EXISTS btc_derivatives (observed_at TEXT NOT NULL, source TEXT NOT NULL, funding_rate DOUBLE PRECISION, open_interest_usd DOUBLE PRECISION, mark_price DOUBLE PRECISION, fetched_at TEXT NOT NULL, PRIMARY KEY (observed_at, source))',
    'CREATE TABLE IF NOT EXISTS btc_derivatives_daily (day TEXT NOT NULL, metric TEXT NOT NULL, value DOUBLE PRECISION NOT NULL, source TEXT NOT NULL, fetched_at TEXT NOT NULL, PRIMARY KEY (day, metric))',
    'CREATE TABLE IF NOT EXISTS btc_macro (series TEXT NOT NULL, day TEXT NOT NULL, value DOUBLE PRECISION NOT NULL, source TEXT NOT NULL, fetched_at TEXT NOT NULL, PRIMARY KEY (series, day))',
    'CREATE TABLE IF NOT EXISTS btc_alerts (id TEXT PRIMARY KEY, dedupe_key TEXT UNIQUE NOT NULL, created_at TEXT NOT NULL, kind TEXT NOT NULL, message TEXT NOT NULL, emailed TEXT)',
]

def now(): return datetime.now(UTC).isoformat(timespec='seconds')
def fetch_text(url, timeout=25):
    with urlopen(Request(url, headers={'User-Agent': 'BTC-Research-Platform/1.1'}), timeout=timeout) as r:
        return r.read().decode('utf-8')
def finite(x):
    try: x = float(x); return x if math.isfinite(x) else None
    except (TypeError, ValueError): return None

# ---------- Derivatives ----------
def sync_derivatives(db, execute, fetch):
    """Snapshot funding + OI from 3 exchanges; daily history (Binance funding avg, OKX OI). Partial failure tolerated."""
    stamp = now(); snaps = []; errors = []
    def okx():
        f = fetch(OKX_FUND)['data'][0]; o = fetch(OKX_OI)['data'][0]
        snaps.append(('OKX', finite(f['fundingRate']), finite(o['oiUsd']), None))
    def binance():
        p = fetch(BINANCE_PREMIUM); o = fetch(BINANCE_OI); mark = finite(p['markPrice'])
        snaps.append(('Binance', finite(p['lastFundingRate']), (finite(o['openInterest']) or 0) * (mark or 0) or None, mark))
    def bybit():
        t = fetch(BYBIT_TICKER)['result']['list'][0]
        snaps.append(('Bybit', finite(t['fundingRate']), finite(t.get('openInterestValue')), finite(t['markPrice'])))
    for name, fn in [('OKX', okx), ('Binance', binance), ('Bybit', bybit)]:
        try: fn()
        except Exception as e: errors.append({'source': name + ' derivatives', 'error': type(e).__name__})
    with db() as c:
        for src, fr, oi, mark in snaps:
            execute(c, 'INSERT INTO btc_derivatives VALUES (?,?,?,?,?,?) ON CONFLICT(observed_at, source) DO NOTHING', (stamp, src, fr, oi, mark, stamp))
    # History
    try:
        hist = fetch(BINANCE_FUND_HIST); by = {}
        for h in hist:
            d = datetime.fromtimestamp(int(h['fundingTime']) / 1000, UTC).date().isoformat(); v = finite(h['fundingRate'])
            if v is not None: by.setdefault(d, []).append(v)
        today = datetime.now(UTC).date().isoformat()
        with db() as c:
            for d, vs in by.items():
                if d >= today: continue
                execute(c, 'INSERT INTO btc_derivatives_daily VALUES (?,?,?,?,?) ON CONFLICT(day, metric) DO UPDATE SET value=excluded.value, fetched_at=excluded.fetched_at', (d, 'funding_binance_avg', sum(vs) / len(vs), BINANCE_FUND_HIST, stamp))
    except Exception as e: errors.append({'source': 'Binance funding history', 'error': type(e).__name__})
    try:
        hist = fetch(OKX_OI_HIST)['data']  # [ts, oi_usd, volume_usd]
        with db() as c:
            for ts, oi, _vol in hist:
                d = datetime.fromtimestamp(int(ts) / 1000, UTC).date().isoformat(); v = finite(oi)
                if v: execute(c, 'INSERT INTO btc_derivatives_daily VALUES (?,?,?,?,?) ON CONFLICT(day, metric) DO UPDATE SET value=excluded.value, fetched_at=excluded.fetched_at', (d, 'oi_okx_usd', v, OKX_OI_HIST, stamp))
    except Exception as e: errors.append({'source': 'OKX OI history', 'error': type(e).__name__})
    return errors

def derivatives_summary(c, rows):
    latest = rows(c, 'SELECT * FROM btc_derivatives WHERE observed_at=(SELECT MAX(observed_at) FROM btc_derivatives)')
    funding = rows(c, "SELECT day, value FROM btc_derivatives_daily WHERE metric='funding_binance_avg' ORDER BY day DESC LIMIT 365")[::-1]
    oi = rows(c, "SELECT day, value FROM btc_derivatives_daily WHERE metric='oi_okx_usd' ORDER BY day DESC LIMIT 365")[::-1]
    frs = [x['funding_rate'] for x in latest if x['funding_rate'] is not None]
    ois = [x['open_interest_usd'] for x in latest if x['open_interest_usd'] is not None]
    oi_change = None
    if len(oi) >= 8: oi_change = (oi[-1]['value'] / oi[-8]['value'] - 1) * 100
    return {'latest': latest, 'avg_funding_rate': sum(frs) / len(frs) if frs else None,
            'total_oi_usd_3_exchanges': sum(ois) if ois else None, 'okx_oi_change_7d_pct': oi_change,
            'funding_history': funding, 'oi_history': oi,
            'note': 'Funding là mỗi kỳ 8 giờ (tỷ lệ thập phân). OI tổng chỉ gồm OKX+Binance+Bybit, không phải toàn thị trường. Chưa có dữ liệu thanh lý (cần nguồn trả phí).'}

# ---------- Macro (FRED, no key) ----------
def sync_macro(db, execute, full=False, execute_many=None):
    stamp = now(); errors = []
    since = '2000-01-01' if full else (datetime.now(UTC).date() - timedelta(days=400)).isoformat()
    for sid in MACRO_SERIES:
        try:
            text = fetch_text(FRED_CSV + sid + '&cosd=' + since)
            reader = csv.reader(io.StringIO(text)); next(reader)
            sql = 'INSERT INTO btc_macro VALUES (?,?,?,?,?) ON CONFLICT(series, day) DO UPDATE SET value=excluded.value, fetched_at=excluded.fetched_at'
            batch = [(sid, d, finite(v), FRED_CSV + sid, stamp) for d, v in reader if finite(v) is not None]  # FRED uses '.' for missing
            with db() as c:
                if execute_many: execute_many(c, sql, batch)
                else:
                    for b in batch: execute(c, sql, b)
        except Exception as e: errors.append({'source': 'FRED ' + sid, 'error': type(e).__name__})
    return errors

def macro_summary(c, rows):
    out = {}
    for sid, (label, unit) in MACRO_SERIES.items():
        s = rows(c, 'SELECT day, value FROM btc_macro WHERE series=? ORDER BY day DESC LIMIT 800', (sid,))[::-1]
        if not s: out[sid] = {'label': label, 'unit': unit, 'latest': None}; continue
        last = s[-1]; ref = date.fromisoformat(last['day']) - timedelta(days=365)
        yago = next((x for x in reversed(s) if date.fromisoformat(x['day']) <= ref), None)
        yoy = None
        if yago:
            yoy = (last['value'] / yago['value'] - 1) * 100 if unit not in ('%',) else last['value'] - yago['value']
        out[sid] = {'label': label, 'unit': unit, 'latest': last, 'yoy': yoy, 'yoy_kind': 'điểm %' if unit == '%' else '%',
                    'history': s[-260:] if sid in ('DTWEXBGS', 'DFF', 'DGS10') else s[-60:]}
    out['_note'] = 'Nguồn FRED (St. Louis Fed). DTWEXBGS là USD Index rộng của Fed, không trùng hoàn toàn DXY của ICE. Dữ liệu có độ trễ công bố.'
    return out

# ---------- Strategy comparison ----------
def compare_strategies(prices, sentiment, start='2018-02-01', monthly=100.0, threshold=20, fee_bps=10):
    """Cùng tổng vốn. A: DCA, mua tại open ngày giao dịch đầu tiên mỗi tháng.
    B: Buy & Hold — mua toàn bộ tổng vốn tại open ngày đầu (mốc tham chiếu, khác dòng tiền).
    C: Fear DCA — tiền mỗi tháng giữ tiền mặt; khi F&G <= threshold, mua hết tiền mặt tại open ngày UTC kế tiếp;
    tiền mặt chưa dùng cuối kỳ giữ nguyên (lãi 0%)."""
    fee = fee_bps / 10000
    px = [p for p in prices if p['day'] >= start]
    if len(px) < 60: return {'error': 'Chưa đủ dữ liệu giá cho giai đoạn này'}
    fg = {s['day']: s['value'] for s in sentiment}
    months = sorted({p['day'][:7] for p in px}); total = monthly * len(months)
    a_btc = 0.0; c_btc = 0.0; c_cash = 0.0; b_btc = total * (1 - fee) / px[0]['open']
    seen = set(); pending = False; daily = []; c_buys = 0
    peaks = {'A': 0, 'B': 0, 'C': 0}; dd = {'A': 0, 'B': 0, 'C': 0}; invested = 0.0
    for p in px:
        bought_c = False
        m = p['day'][:7]
        if pending and c_cash > 0:
            c_btc += c_cash * (1 - fee) / p['open']; c_cash = 0; c_buys += 1; bought_c = True
        pending = False
        if m not in seen:
            seen.add(m); invested += monthly
            a_btc += monthly * (1 - fee) / p['open']; c_cash += monthly
        v = fg.get(p['day'])
        if v is not None and v <= threshold: pending = True
        vals = {'A': a_btc * p['close'], 'B': b_btc * p['close'], 'C': c_btc * p['close'] + c_cash}
        # drawdown on equity relative to running peak (A/C include contributions so this is indicative only)
        for k, val in vals.items():
            peaks[k] = max(peaks[k], val)
            if peaks[k] > 0: dd[k] = min(dd[k], val / peaks[k] - 1)
        # Daily P/L: A, C vs money contributed so far; B vs its full lump sum.
        daily.append({'day': p['day'], 'close': p['close'], 'fear': v, 'invested': invested,
                      'A': round(vals['A'], 2), 'B': round(vals['B'], 2), 'C': round(vals['C'], 2),
                      'pnl_A': round((vals['A'] / invested - 1) * 100, 2), 'pnl_B': round((vals['B'] / total - 1) * 100, 2),
                      'pnl_C': round((vals['C'] / invested - 1) * 100, 2), 'buy_C': bought_c})
    last = px[-1]['close']
    res = {
        'A': {'name': 'DCA hằng tháng', 'btc': a_btc, 'cash': 0, 'final': a_btc * last},
        'B': {'name': 'Buy & Hold (mua toàn bộ vốn ngày đầu)', 'btc': b_btc, 'cash': 0, 'final': b_btc * last},
        'C': {'name': f'DCA theo Fear & Greed ≤ {threshold}', 'btc': c_btc, 'cash': c_cash, 'final': c_btc * last + c_cash, 'buy_events': c_buys},
    }
    for k, r in res.items(): r['return_pct'] = (r['final'] / total - 1) * 100; r['max_drawdown_pct'] = dd[k] * 100
    return {'start': px[0]['day'], 'end': px[-1]['day'], 'months': len(months), 'monthly': monthly, 'total_invested': total,
            'threshold': threshold, 'fee_bps': fee_bps, 'results': res, 'daily': daily,
            'loss_periods': loss_periods(daily, 'pnl_A'),
            'loss_stats': loss_stats(daily), 'events': [{'day': e, 'text': t} for e, t in MARKET_EVENTS],
            'limitations': 'Mô phỏng lịch sử trong mẫu, không phải dự báo. B nhận toàn bộ vốn từ ngày đầu nên không cùng dòng tiền với A/C — chỉ là mốc tham chiếu. Drawdown của A/C tính trên giá trị danh mục có cộng dồn tiền nạp, chỉ mang tính tham khảo. Ngưỡng F&G chưa được tối ưu/kiểm nghiệm ngoài mẫu; chọn ngưỡng sau khi xem kết quả sẽ gây overfitting.'}

# Major market events for context (UTC dates; reference list, verify before citing).
MARKET_EVENTS = [
    ('2017-12-17', 'Đỉnh chu kỳ 2017 (~19.700 USD); hợp đồng tương lai BTC của CME ra mắt'),
    ('2018-11-14', 'Hard fork Bitcoin Cash (hash war), BTC thủng 6.000 USD'),
    ('2018-12-15', 'Đáy chu kỳ 2018 (~3.200 USD)'),
    ('2020-03-12', 'COVID "Black Thursday": BTC giảm ~40% trong 2 ngày'),
    ('2020-05-11', 'Halving lần 3'),
    ('2021-04-14', 'Coinbase niêm yết Nasdaq; BTC lập đỉnh ~64.000 USD'),
    ('2021-05-19', 'Bán tháo sau động thái siết crypto của Trung Quốc'),
    ('2021-11-10', 'Đỉnh chu kỳ 2021 (~69.000 USD)'),
    ('2022-05-09', 'Terra/LUNA và UST sụp đổ'),
    ('2022-06-13', 'Celsius đóng băng rút tiền; 3AC vỡ nợ sau đó'),
    ('2022-11-08', 'Khủng hoảng FTX (phá sản 11/11/2022)'),
    ('2023-03-10', 'Ngân hàng SVB sụp đổ; USDC mất neo tạm thời'),
    ('2024-01-10', 'SEC chấp thuận ETF Bitcoin giao ngay'),
    ('2024-04-20', 'Halving lần 4'),
    ('2024-11-05', 'Bầu cử Tổng thống Mỹ'),
    ('2025-10-10', 'Đợt thanh lý phái sinh lớn nhất lịch sử sau tin thuế quan Mỹ–Trung'),
]

def loss_periods(daily, key, min_days=7):
    """Consecutive days with P/L < 0 (>= min_days), compared with Fear & Greed and nearby events."""
    out = []; cur = []
    for d in daily + [None]:
        if d is not None and d[key] < 0: cur.append(d); continue
        if len(cur) >= min_days:
            fs = [x['fear'] for x in cur if x['fear'] is not None]; worst = min(cur, key=lambda x: x[key])
            lo = (date.fromisoformat(cur[0]['day']) - timedelta(days=30)).isoformat()
            out.append({'start': cur[0]['day'], 'end': cur[-1]['day'], 'days': len(cur), 'ongoing': d is None,
                        'worst_pnl': worst[key], 'worst_day': worst['day'], 'price_start': cur[0]['close'], 'price_worst': worst['close'],
                        'avg_fear': sum(fs) / len(fs) if fs else None, 'min_fear': min(fs) if fs else None,
                        'extreme_fear_days': sum(1 for f in fs if f < 25),
                        'events': [{'day': e, 'text': t} for e, t in MARKET_EVENTS if lo <= e <= cur[-1]['day']]})
        cur = []
    return out

def loss_stats(daily):
    """Average F&G on losing vs profitable DCA days — the core sentiment/P&L comparison."""
    lose = [d['fear'] for d in daily if d['fear'] is not None and d['pnl_A'] < 0]
    win = [d['fear'] for d in daily if d['fear'] is not None and d['pnl_A'] >= 0]
    def avg(a): return sum(a) / len(a) if a else None
    return {'days_loss': sum(1 for d in daily if d['pnl_A'] < 0), 'days_profit': sum(1 for d in daily if d['pnl_A'] >= 0),
            'avg_fear_loss_days': avg(lose), 'avg_fear_profit_days': avg(win),
            'pct_loss_days_in_fear': 100 * sum(1 for f in lose if f < 45) / len(lose) if lose else None,
            'pct_profit_days_in_fear': 100 * sum(1 for f in win if f < 45) / len(win) if win else None}

# ---------- Fear episodes: timing of entry and short-term exit ----------
def _q(a, p):
    """Linear-interpolated quantile of a non-empty list."""
    a = sorted(a); k = (len(a) - 1) * p; f = int(k); c = min(f + 1, len(a) - 1)
    return a[f] + (a[c] - a[f]) * (k - f)

def _stats(a):
    if not a: return {'n': 0, 'median': None, 'p25': None, 'p75': None, 'win_pct': None, 'mean': None}
    return {'n': len(a), 'median': _q(a, .5), 'p25': _q(a, .25), 'p75': _q(a, .75), 'win_pct': 100 * sum(x > 0 for x in a) / len(a), 'mean': sum(a) / len(a)}

def fear_study(prices, sentiment, threshold=20, merge_gap=7, fee_bps=10):
    """Episodes of F&G < threshold (gaps <= merge_gap days merged). Entries at next UTC day open (no look-ahead).
    Returns episode table, entry-timing comparison and holding-period / target statistics."""
    fee = fee_bps / 10000
    days = [p['day'] for p in prices]; idx = {d: i for i, d in enumerate(days)}
    fg = {s['day']: s['value'] for s in sentiment}
    # 1) episodes
    low = sorted(d for d, v in fg.items() if v < threshold and d in idx)
    eps = []
    for d in low:
        if eps and (date.fromisoformat(d) - date.fromisoformat(eps[-1]['end'])).days <= merge_gap: eps[-1]['end'] = d; eps[-1]['low_days'] += 1
        else: eps.append({'start': d, 'end': d, 'low_days': 1})
    last_day = days[-1]
    def ret(i, j): return 100 * (prices[j]['close'] * (1 - fee) / (prices[i]['open'] * (1 + fee)) - 1)
    for e in eps:
        s, t = idx[e['start']], idx[e['end']]
        e['days'] = t - s + 1; e['ongoing'] = (date.fromisoformat(last_day) - date.fromisoformat(e['end'])).days <= merge_gap
        e['min_fear'] = min(fg[d] for d in days[s:t + 1] if d in fg)
        e['price_start'] = prices[s]['close']
        # bottom: lowest close from signal day to 30 days after the episode ends
        w = range(s, min(t + 31, len(prices)))
        b = min(w, key=lambda i: prices[i]['close'])
        e['bottom_day'] = days[b]; e['bottom_price'] = prices[b]['close']
        e['days_to_bottom'] = b - s; e['drop_to_bottom_pct'] = 100 * (prices[b]['close'] / prices[s]['close'] - 1)
        e['bottom_before_end'] = b <= t
        e['bottom_confirmed'] = t + 30 < len(prices)
        # first-day entry: next open; peak within 90 days
        en = s + 1
        if en < len(prices):
            hz = range(en, min(en + 90, len(prices)))
            pk = max(hz, key=lambda i: prices[i]['close'])
            e['entry_day'] = days[en]; e['peak90_pct'] = ret(en, pk); e['days_to_peak90'] = pk - en
            e['ret30'] = ret(en, en + 29) if en + 29 < len(prices) else None
            e['ret90'] = ret(en, en + 89) if en + 89 < len(prices) else None
    # 2) entry timing — same 90-day holding, varying the entry rule
    H = 90
    def rule_entries(rule):
        out = []
        for e in eps:
            s, t = idx[e['start']], idx[e['end']]
            if rule == 'first': i = s + 1
            elif rule.startswith('wait'): i = s + 1 + int(rule[4:])
            elif rule == 'min_fear':  # lowest F&G of the episode is only known afterwards -> hindsight reference only
                i = min(range(s, t + 1), key=lambda k: fg.get(days[k], 101)) + 1
            elif rule == 'recover':  # first day F&G back >= threshold after the episode
                i = t + 1
                while i < len(prices) and fg.get(days[i - 1], 0) < threshold: i += 1
            elif rule == 'bottom': i = idx[e['bottom_day']] + 1  # perfect hindsight
            if i + H - 1 < len(prices): out.append(ret(i, i + H - 1))
        return out
    rules = [('first', 'Ngày đầu F&G < %d (open hôm sau)' % threshold), ('wait7', 'Chờ 7 ngày'), ('wait14', 'Chờ 14 ngày'), ('wait30', 'Chờ 30 ngày'),
             ('recover', 'Chờ F&G hồi lên ≥ %d' % threshold), ('min_fear', 'Ngày F&G thấp nhất đợt (biết sau — tham chiếu)'), ('bottom', 'Đúng đáy giá (hoàn hảo — không thể làm)')]
    timing = [{'rule': k, 'label': lab, **_stats(rule_entries(k))} for k, lab in rules]
    # Daily-signal version: every day with F&G < threshold as an entry (more samples, heavily overlapping)
    sig = [idx[d] + 1 for d in low if idx[d] + 1 < len(prices)]
    holding = []
    for h in [7, 14, 30, 60, 90, 180, 365]:
        ep = [ret(idx[e['start']] + 1, idx[e['start']] + h) for e in eps if idx[e['start']] + h < len(prices)]
        dl = [ret(i, i + h - 1) for i in sig if i + h - 1 < len(prices)]
        holding.append({'days': h, 'episode': _stats(ep), 'daily': _stats(dl)})
    # Baseline: any day (unconditional), for the same horizons
    base = {h: _stats([ret(i, i + h - 1) for i in range(1, len(prices) - h + 1) if days[i] >= low[0]]) if low else _stats([]) for h in [7, 14, 30, 60, 90, 180, 365]}
    for row in holding: row['baseline'] = base[row['days']]
    # 3) take-profit targets: days to first close >= entry*(1+x) within 180 days, from first-day entries
    targets = []
    for x in [5, 10, 20, 30, 50]:
        hit = []; miss = 0; dd_before = []
        for e in eps:
            en = idx[e['start']] + 1
            if en + 180 > len(prices): continue
            entry = prices[en]['open'] * (1 + fee); worst = 0; got = None
            for k in range(en, en + 180):
                worst = min(worst, prices[k]['close'] / entry - 1)
                if prices[k]['close'] * (1 - fee) >= entry * (1 + x / 100): got = k - en; break
            if got is None: miss += 1
            else: hit.append(got); dd_before.append(100 * worst)
        n = len(hit) + miss
        targets.append({'target_pct': x, 'n': n, 'hit_pct': 100 * len(hit) / n if n else None, 'median_days': _q(hit, .5) if hit else None,
                        'p75_days': _q(hit, .75) if hit else None, 'median_drawdown_before_hit': _q(dd_before, .5) if dd_before else None})
    done = [e for e in eps if e['bottom_confirmed']]
    summary = {'episodes': len(eps), 'median_episode_days': _q([e['days'] for e in eps], .5) if eps else None,
               'median_days_to_bottom': _q([e['days_to_bottom'] for e in done], .5) if done else None,
               'p75_days_to_bottom': _q([e['days_to_bottom'] for e in done], .75) if done else None,
               'median_drop_to_bottom': _q([e['drop_to_bottom_pct'] for e in done], .5) if done else None,
               'bottom_inside_episode_pct': 100 * sum(e['bottom_before_end'] for e in done) / len(done) if done else None,
               'median_days_to_peak90': _q([e['days_to_peak90'] for e in eps if 'days_to_peak90' in e and e['entry_day'] <= days[-90]], .5) if eps else None}
    return {'threshold': threshold, 'merge_gap': merge_gap, 'fee_bps': fee_bps, 'summary': summary, 'episodes': eps, 'timing': timing,
            'holding': holding, 'targets': targets,
            'limitations': 'Dữ liệu F&G từ 02/2018 nên chỉ có vài chục đợt, ít mẫu và các đợt không độc lập (cùng chu kỳ). Kết quả trong mẫu, chưa kiểm nghiệm ngoài mẫu. Các quy tắc "ngày F&G thấp nhất" và "đúng đáy" dùng thông tin tương lai, chỉ để tham chiếu mức tối đa có thể. Không phải khuyến nghị đầu tư.'}

# ---------- News (RSS, stored daily going forward) ----------
NEWS_FEEDS = [('Cointelegraph', 'https://cointelegraph.com/rss'), ('Decrypt', 'https://decrypt.co/feed')]
NEWS_KEYWORDS = ('bitcoin', 'btc', 'crypto market', 'etf', 'fed', 'liquidat', 'sec ', 'stablecoin', 'tariff', 'inflation', 'rate')
NEWS_SCHEMA = 'CREATE TABLE IF NOT EXISTS btc_news (link TEXT PRIMARY KEY, day TEXT NOT NULL, published_at TEXT NOT NULL, source TEXT NOT NULL, title TEXT NOT NULL, fetched_at TEXT NOT NULL)'
SCHEMA.append(NEWS_SCHEMA)

def sync_news(db, execute):
    import xml.etree.ElementTree as ET
    from email.utils import parsedate_to_datetime
    stamp = now(); errors = []
    for name, url in NEWS_FEEDS:
        try:
            root = ET.fromstring(fetch_text(url))
            with db() as c:
                for item in root.iter('item'):
                    title = (item.findtext('title') or '').strip(); link = (item.findtext('link') or '').strip(); pub = item.findtext('pubDate')
                    if not title or not link or not pub or not any(k in title.lower() for k in NEWS_KEYWORDS): continue
                    t = parsedate_to_datetime(pub).astimezone(UTC)
                    execute(c, 'INSERT INTO btc_news VALUES (?,?,?,?,?,?) ON CONFLICT(link) DO NOTHING', (link, t.date().isoformat(), t.isoformat(), name, title[:300], stamp))
        except Exception as e: errors.append({'source': 'News ' + name, 'error': type(e).__name__})
    return errors

def news_by_day(c, rows, since):
    out = {}
    for r in rows(c, 'SELECT day, source, title, link FROM btc_news WHERE day >= ? ORDER BY published_at DESC', (since,)):
        out.setdefault(r['day'], []).append({'source': r['source'], 'title': r['title'], 'link': r['link']})
    return out

# ---------- Alerts ----------
def smtp_configured(): return all(os.getenv(k, '').strip() for k in ['SMTP_HOST', 'SMTP_USER', 'SMTP_PASSWORD', 'ALERT_EMAIL_TO'])

def send_email(subject, body):
    msg = EmailMessage(); msg['Subject'] = subject; msg['From'] = os.getenv('SMTP_USER'); msg['To'] = os.getenv('ALERT_EMAIL_TO')
    msg.set_content(body)
    host = os.getenv('SMTP_HOST'); port = int(os.getenv('SMTP_PORT', '587') or 587)
    if port == 465:
        with smtplib.SMTP_SSL(host, port, timeout=20) as s: s.login(os.getenv('SMTP_USER'), os.getenv('SMTP_PASSWORD')); s.send_message(msg)
    else:
        with smtplib.SMTP(host, port, timeout=20) as s: s.starttls(); s.login(os.getenv('SMTP_USER'), os.getenv('SMTP_PASSWORD')); s.send_message(msg)

def record_alerts(db, execute, rows, alerts):
    """alerts: list of (kind, day, message). Dedupe per kind+day; email new ones when SMTP configured."""
    new = []
    with db() as c:
        for kind, d, message in alerts:
            key = kind + ':' + d
            if rows(c, 'SELECT id FROM btc_alerts WHERE dedupe_key=?', (key,)): continue
            aid = str(uuid.uuid4()); execute(c, 'INSERT INTO btc_alerts VALUES (?,?,?,?,?,?)', (aid, key, now(), kind, message, None)); new.append((aid, message))
    if new and smtp_configured():
        body = '\n\n'.join(m for _, m in new) + '\n\n— BTC Intelligence Council (nghiên cứu, không phải khuyến nghị mua bán)\nhttp://127.0.0.1:8765'
        status = 'sent ' + now()
        try: send_email('[BTC Council] ' + str(len(new)) + ' cảnh báo nghiên cứu mới', body)
        except Exception as e: status = 'failed: ' + type(e).__name__
        with db() as c:
            for aid, _ in new: execute(c, 'UPDATE btc_alerts SET emailed=? WHERE id=?', (status, aid))
    return len(new)

# ---------- Scheduled reports ----------
def due_reports(db, rows, local_now=None):
    """Return report kinds due: weekly on Monday >= 08:00 local, monthly on day 1 >= 08:00 local, if not created yet for that period."""
    t = local_now or datetime.now()
    if t.hour < 8: return []
    due = []
    with db() as c:
        if t.weekday() == 0:
            monday = t.date().isoformat()
            if not rows(c, "SELECT id FROM btc_reports WHERE kind='week' AND created_at >= ?", (monday,)): due.append('week')
        if t.day == 1:
            first = t.date().isoformat()
            if not rows(c, "SELECT id FROM btc_reports WHERE kind='month' AND created_at >= ?", (first,)): due.append('month')
    return due
