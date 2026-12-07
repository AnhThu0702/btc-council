"""Build the static Vercel site in site/ from static/. Data is NOT deployed: /data/* is proxied to the
GitHub `data` branch that publish.py updates from this PC. Usage: py -3 build_site.py <github-owner>/<repo>"""
import sys, json, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SITE = ROOT / 'site'

def build(repo):
    SITE.mkdir(exist_ok=True)
    for f in ['style.css', 'ui.js']: shutil.copy2(ROOT / 'static' / f, SITE / f)
    html = (ROOT / 'static' / 'index.html').read_text(encoding='utf-8')
    tag = '<script src="/ui.js"></script>'
    assert html.count(tag) == 1
    (SITE / 'index.html').write_text(html.replace(tag, '<script>window.BTC_STATIC=true</script>' + tag), encoding='utf-8')
    # AI chat function: master instructions + council rules from the GPT kit, embedded as a string literal.
    gpt = (ROOT / 'gpt' / '1_GPT_INSTRUCTIONS.txt').read_text(encoding='utf-8')
    rules = gpt[gpt.index('HỘI ĐỒNG 8 VAI TRÒ'):]
    text = ((ROOT / 'instructions.md').read_text(encoding='utf-8') + '\n\n' + rules
            + '\n\nNGỮ CẢNH WEBSITE: dữ liệu mới nhất được đưa kèm trong phần DỮ LIỆU WEBSITE của mỗi câu hỏi (getSummary, getFearStudy đã được gọi sẵn). '
              'Bạn không có công cụ web; câu hỏi cần dữ liệu ngoài phần đó thì nói rõ là thiếu. Người hỏi là hai người dùng riêng của website, trả lời ngắn gọn, dễ đọc trên điện thoại.')
    (SITE / 'api').mkdir(exist_ok=True)
    src = (ROOT / 'vercel_api' / 'chat.py').read_text(encoding='utf-8')
    assert src.count('"__INSTRUCTIONS__"') == 1
    (SITE / 'api' / 'chat.py').write_text(src.replace('"__INSTRUCTIONS__"', json.dumps(text)), encoding='utf-8')
    raw = f'https://raw.githubusercontent.com/{repo}/data'
    cfg = {
        'cleanUrls': True,
        'functions': {'api/chat.py': {'maxDuration': 60}},
        # Pushes to the data branch must not trigger Vercel deployments (only main deploys the site).
        'git': {'deploymentEnabled': {'data': False}},
        'rewrites': [
            {'source': '/data/:path*', 'destination': raw + '/:path*'},
            {'source': '/summary', 'destination': raw + '/summary.txt'},
            {'source': '/openapi.json', 'destination': raw + '/openapi.json'},
        ],
        'headers': [
            {'source': '/data/(.*)\\.json', 'headers': [{'key': 'Content-Type', 'value': 'application/json; charset=utf-8'}, {'key': 'Cache-Control', 'value': 'public, max-age=60'}, {'key': 'Access-Control-Allow-Origin', 'value': '*'}]},
            {'source': '/openapi.json', 'headers': [{'key': 'Content-Type', 'value': 'application/json; charset=utf-8'}]},
            {'source': '/summary', 'headers': [{'key': 'Content-Type', 'value': 'text/plain; charset=utf-8'}]},
        ],
    }
    (SITE / 'vercel.json').write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding='utf-8')
    (SITE / 'privacy.html').write_text('<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Privacy</title><body style="font-family:sans-serif;max-width:640px;margin:40px auto;padding:0 16px;line-height:1.6"><h1>Chính sách dữ liệu — BTC Intelligence Council</h1><p>Website chỉ hiển thị dữ liệu thị trường công khai (giá BTC, Fear &amp; Greed, phái sinh, vĩ mô, tin tức) và kết quả nghiên cứu. Không thu thập, lưu trữ hay chia sẻ dữ liệu cá nhân của người dùng hoặc người dùng ChatGPT. Nội dung chỉ để nghiên cứu, không phải khuyến nghị đầu tư.</p></body>', encoding='utf-8')
    print('built', SITE, 'data from', raw)

if __name__ == '__main__':
    build(sys.argv[1] if len(sys.argv) > 1 else 'OWNER/REPO')
