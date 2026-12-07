import unittest, tempfile, threading, json
from pathlib import Path
from datetime import datetime, timedelta, timezone
from urllib.request import urlopen, Request
from unittest.mock import patch
import app

class TestMVP(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.p=patch.object(app,'DB_PATH',Path(self.tmp.name)/'test.sqlite3'); self.p.start(); self.q=patch.object(app,'DB_URL',''); self.q.start(); app.init()
    def tearDown(self): self.q.stop(); self.p.stop(); self.tmp.cleanup()
    def seed(self):
        d=datetime(2021,1,1,tzinfo=timezone.utc); prices=[]
        for i in range(105): prices.append([(d+timedelta(days=i)).timestamp(),90+i,110+i,100+i,105+i,10])
        self.assertEqual(app.save_prices(prices),105)
        with app.db() as c:
            for i,v in enumerate([30,10,9,25,5]):
                t=(d+timedelta(days=i)); app.execute(c,'INSERT INTO btc_sentiment VALUES (?,?,?,?,?,?)',(t.date().isoformat(),v,'test',t.isoformat(),app.now(),app.FNG_URL))
    def test_empty(self):
        d=app.dashboard(); self.assertIsNone(d['ticker']); self.assertEqual(d['coverage']['prices']['n'],0); self.assertEqual(app.backtest()['n'],0)
    def test_event_study(self):
        self.seed(); r=app.backtest(10,90); self.assertEqual(r['n'],2); self.assertEqual(r['events'][0]['entry_day'],'2021-01-03'); self.assertAlmostEqual(r['events'][0]['return_pct'],100*(196*.999/(102*1.001)-1)); self.assertEqual(r['events'][0]['drawdown_pct'],0); self.assertEqual(app.backtest(10,365)['incomplete'],2)
    def test_idempotent_and_exclude_open_candle(self):
        self.seed(); now=datetime.now(timezone.utc); self.assertEqual(app.save_prices([[now.timestamp(),1,2,1,2,1]]),0); self.assertEqual(app.dashboard()['coverage']['prices']['n'],105)
    def test_http(self):
        self.seed(); server=app.ThreadingHTTPServer(('127.0.0.1',0),app.Handler); t=threading.Thread(target=server.serve_forever,daemon=True); t.start(); url=f'http://127.0.0.1:{server.server_port}'
        try:
            with urlopen(url+'/') as r: self.assertIn(b'BTC INTELLIGENCE',r.read())
            with urlopen(url+'/api/dashboard') as r: self.assertEqual(json.load(r)['coverage']['prices']['n'],105)
            with urlopen(url+'/api/export') as r: self.assertIn(b'fear_greed',r.read())
            with patch.dict(app.os.environ,{'OPENAI_API_KEY':'mock','OPENAI_MODEL':'mock-model'}),patch.object(app,'fetch',return_value={'output':[{'type':'message','content':[{'type':'output_text','text':'Mock answer'}]}]}):
                with urlopen(Request(url+'/api/chat',data=b'{"question":"BTC?"}',headers={'Content-Type':'application/json'})) as r: self.assertEqual(json.load(r)['answer'],'Mock answer')
                with urlopen(Request(url+'/api/report',data=b'{"kind":"week"}',headers={'Content-Type':'application/json'})) as r: self.assertEqual(json.load(r)['answer'],'Mock answer')
            with urlopen(url+'/api/reports') as r: self.assertEqual(len(json.load(r)),1)
            with urlopen(url+'/api/history') as r: self.assertEqual(len(json.load(r)),1)
        finally: server.shutdown(); server.server_close(); t.join()
    def test_fetch_mock(self):
        t=datetime(2021,1,1,tzinfo=timezone.utc).timestamp()
        def mock(url,*a,**k):
            if 'ticker' in url:return {'price':'30000','time':'2021-01-01T00:00:00Z'}
            if 'fng' in url:return {'data':[{'timestamp':str(int(t)),'value':'10','value_classification':'Extreme Fear'}]}
            return [[t,100,120,105,110,2]]
        with patch.object(app,'fetch',side_effect=mock): app.sync_ticker(); app.sync_fng(); app.sync_prices(datetime.now(timezone.utc).date()-timedelta(days=1))
        d=app.dashboard(); self.assertEqual(d['ticker']['price'],30000); self.assertEqual(d['fear']['value'],10)
    def test_public_mode_and_digest(self):
        self.seed(); server=app.ThreadingHTTPServer(('127.0.0.1',0),app.Handler); t=threading.Thread(target=server.serve_forever,daemon=True); t.start(); url=f'http://127.0.0.1:{server.server_port}'
        from urllib.error import HTTPError
        try:
            with patch.object(app,'PUBLIC_MODE',True),patch.object(app,'ADMIN_TOKEN','tok'),patch.object(app,'refresh',return_value={}):
                with self.assertRaises(HTTPError) as e: urlopen(Request(url+'/api/refresh',data=b'{}',headers={'Content-Type':'application/json'}))
                self.assertEqual(e.exception.code,403)
                with self.assertRaises(HTTPError) as e: urlopen(url+'/api/cron?token=bad')
                self.assertEqual(e.exception.code,403)
                with urlopen(url+'/api/cron?token=tok') as r: self.assertTrue(json.load(r)['ok'])
                with urlopen(url+'/api/summary') as r: self.assertIn('fear_greed',json.load(r))
                with urlopen(url+'/summary') as r: self.assertIn('BÁO CÁO BTC',r.read().decode())
                with urlopen(url+'/openapi.json') as r: self.assertEqual(json.load(r)['paths']['/api/summary']['get']['operationId'],'getSummary')
            self.assertFalse(app.daily_digest_if_due())  # already created today by cron (or before DIGEST_HOUR)
        finally: server.shutdown(); server.server_close(); t.join()
if __name__=='__main__': unittest.main()
