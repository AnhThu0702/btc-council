"""Publish a static JSON snapshot of the local server to GitHub (branch `data`), read by the Vercel site.
The PC stays the only server: nothing listens on the Internet. Run once by hand: py -3 publish.py"""
import os, json, subprocess, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'site' / 'data'          # local copy (also used for preview)
REPO_DIR = ROOT / '.publish'          # git working copy of the data branch
FEAR_T = [10, 15, 20, 25]
STRATEGY_STARTS = ['2018-02-01', '2021-01-01', '2024-01-01']
BACKTEST_T = [5, 10, 15, 20, 25]; BACKTEST_H = [30, 90, 180, 365]
_last = {'t': 0.0, 'error': None, 'published_at': None}

def build(app):
    """All files the static site / Custom GPT need, keyed by file name."""
    f = {}
    d = app.dashboard(); d['public_mode'] = True; d['static_site'] = True
    f['dashboard.json'] = d
    with app.db() as c:
        chart = app.rows(c, 'SELECT p.day,p.close,s.value AS fear,s.classification FROM btc_prices p LEFT JOIN btc_sentiment s ON p.day=s.day ORDER BY p.day')
        f['reports.json'] = app.rows(c, 'SELECT id,kind,created_at,title,body FROM btc_reports ORDER BY created_at DESC LIMIT 30')
    f['chart.json'] = chart
    f['chart-365.json'] = chart[-365:]
    s = app.summary(); f['summary.json'] = s; f['summary.txt'] = app.digest_text(s)
    for t in FEAR_T: f[f'fear-{t}.json'] = app.fear_study(t)
    for start in STRATEGY_STARTS:
        r = app.strategy(start, 100.0, 20); y = start[:4]
        f[f'strategy-{y}.json'] = r
        f[f'strategy-{y}-compact.json'] = {k: v for k, v in r.items() if k not in ('daily', 'news')}
    for t in BACKTEST_T:
        for h in BACKTEST_H: f[f'backtest-{t}-{h}.json'] = app.backtest(t, h)
    site = os.getenv('PUBLIC_SITE_URL', '').rstrip('/')
    spec = json.loads((ROOT / 'gpt' / 'openapi-static.json').read_text(encoding='utf-8'))
    if site: spec['servers'] = [{'url': site}]
    f['openapi.json'] = spec
    f['meta.json'] = {'published_at': app.now(), 'as_of': d['as_of'], 'source': 'BTC Intelligence local server'}
    return f

def write(files, dest):
    dest.mkdir(parents=True, exist_ok=True)
    for name, obj in files.items():
        data = obj if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False, separators=(',', ':'))
        (dest / name).write_text(data, encoding='utf-8')

def git(*args, check=True):
    return subprocess.run(['git', *args], cwd=REPO_DIR, capture_output=True, text=True, check=check, timeout=180)

def push(files, remote):
    """Keep a single commit on branch `data` (amend + force push) so the repo never grows."""
    REPO_DIR.mkdir(exist_ok=True)
    if not (REPO_DIR / '.git').exists():
        git('init', '-b', 'data'); git('config', 'user.name', 'BTC Council Bot'); git('config', 'user.email', 'bot@users.noreply.github.com')
        git('remote', 'add', 'origin', remote)
    else:
        git('remote', 'set-url', 'origin', remote)
    write(files, REPO_DIR)
    git('add', '-A')
    has_head = git('rev-parse', '--verify', 'HEAD', check=False).returncode == 0
    msg = 'snapshot ' + files['meta.json']['published_at']
    git('commit', '--amend', '-m', msg) if has_head else git('commit', '-m', msg)
    git('push', '--force', 'origin', 'data')

def publish(app):
    files = build(app); write(files, OUT)
    remote = os.getenv('PUBLISH_REMOTE', '').strip()
    if remote: push(files, remote)
    _last.update(published_at=files['meta.json']['published_at'], error=None)
    return {'files': len(files), 'pushed': bool(remote), 'published_at': _last['published_at']}

def publish_if_due(app, state=None):
    """Called from the refresh loop; interval PUBLISH_MINUTES (default 30)."""
    every = int(os.getenv('PUBLISH_MINUTES', '30')) * 60
    if not os.getenv('PUBLISH_REMOTE', '').strip() or time.time() - _last['t'] < every: return None
    _last['t'] = time.time()
    try: return publish(app)
    except Exception as e:
        err = e.stderr.strip()[-300:] if isinstance(e, subprocess.CalledProcessError) and e.stderr else type(e).__name__
        _last['error'] = err
        if state is not None: state['errors'].append({'source': 'Publish GitHub', 'error': err[:120]})
        return None

if __name__ == '__main__':
    import app
    app.init(); print(publish(app))
