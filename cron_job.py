"""One update cycle, run by GitHub Actions every 30 minutes (no PC needed):
refresh market data into the database (Neon via DATABASE_URL), store alerts / daily digest (+ email),
then publish the JSON snapshot to the `data` branch read by the Vercel site.
Local test: py -3 cron_job.py  (uses SQLite and does not push unless PUBLISH_REMOTE is set)"""
import sys, time
import app, publish

def main():
    t = time.time(); app.init()
    with app.db() as c: empty = app.rows(c, 'SELECT COUNT(*) AS n FROM btc_prices')[0]['n'] == 0
    state = app.refresh(full=empty)  # first run on an empty database loads full history
    try: app.daily_digest_if_due()
    except Exception as e: app.STATE['errors'].append({'source': 'Báo cáo ngày', 'error': type(e).__name__})
    out = publish.publish(app)
    errors = app.STATE['errors']
    print(f"done in {time.time() - t:.0f}s · full={empty} · published {out['files']} files · pushed={out['pushed']} · errors={errors}", flush=True)
    # Partial source failures are normal (rate limits); fail the run only if nothing could be published.
    return 0 if out['files'] else 1

if __name__ == '__main__':
    sys.exit(main())
