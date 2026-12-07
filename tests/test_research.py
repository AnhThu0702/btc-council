import unittest, tempfile
from pathlib import Path
from datetime import datetime, timedelta, timezone
from unittest.mock import patch
import app, research

class TestResearch(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.p=patch.object(app,'DB_PATH',Path(self.tmp.name)/'t.sqlite3'); self.p.start(); self.q=patch.object(app,'DB_URL',''); self.q.start(); app.init()
    def tearDown(self): self.q.stop(); self.p.stop(); self.tmp.cleanup()

    def test_strategy_comparison(self):
        d0=datetime(2021,1,1).date(); prices=[]; sent=[]
        for i in range(90):  # price doubles linearly 100 -> ~200, F&G low on day 40
            d=(d0+timedelta(days=i)).isoformat(); px=100+i*100/89; prices.append({'day':d,'open':px,'close':px}); sent.append({'day':d,'value':5 if i==40 else 50})
        r=research.compare_strategies(prices,sent,'2021-01-01',100,10,fee_bps=0)
        self.assertEqual(r['months'],3); self.assertEqual(r['total_invested'],300)
        self.assertAlmostEqual(r['results']['B']['btc'],3.0)  # lump sum at open 100
        self.assertAlmostEqual(r['results']['A']['btc'],1+100/prices[31]['open']+100/prices[59]['open'])
        # Fear DCA: cash of Jan+Feb deployed at open of day 41, March cash stays as cash
        self.assertAlmostEqual(r['results']['C']['btc'],200/prices[41]['open']); self.assertEqual(r['results']['C']['cash'],100); self.assertEqual(r['results']['C']['buy_events'],1)

    def test_alert_dedupe_and_email(self):
        a=[('fear_greed','2026-01-01','F&G 8')]
        with patch.dict(app.os.environ,{'SMTP_HOST':'h','SMTP_USER':'u','SMTP_PASSWORD':'p','ALERT_EMAIL_TO':'t'}),patch.object(research,'send_email') as se:
            self.assertEqual(research.record_alerts(app.db,app.execute,app.rows,a),1)
            self.assertEqual(research.record_alerts(app.db,app.execute,app.rows,a),0)
            se.assert_called_once()
        with app.db() as c: self.assertTrue(app.rows(c,'SELECT emailed FROM btc_alerts')[0]['emailed'].startswith('sent'))

    def test_due_reports(self):
        monday=datetime(2026,11,30,9,0)  # Monday
        self.assertEqual(research.due_reports(app.db,app.rows,monday),['week'])
        self.assertEqual(research.due_reports(app.db,app.rows,monday.replace(hour=7)),[])
        with app.db() as c: app.execute(c,'INSERT INTO btc_reports VALUES (?,?,?,?,?,?)',('x','week','2026-11-30T02:00:00+00:00','t','b','{}'))
        self.assertEqual(research.due_reports(app.db,app.rows,monday),[])
        self.assertEqual(research.due_reports(app.db,app.rows,datetime(2026,12,1,10,0)),['month'])

    def test_derivatives_and_macro(self):
        ts=int((datetime.now(timezone.utc)-timedelta(days=2)).timestamp()*1000)
        def mock(url,*a,**k):
            if 'okx.com/api/v5/public/funding' in url: return {'data':[{'fundingRate':'0.0001'}]}
            if 'okx.com/api/v5/public/open-interest' in url: return {'data':[{'oiUsd':'1000'}]}
            if 'premiumIndex' in url: return {'markPrice':'50000','lastFundingRate':'0.0003'}
            if 'openInterest' in url: return {'openInterest':'2'}
            if 'bybit' in url: return {'result':{'list':[{'fundingRate':'-0.0001','openInterestValue':'500','markPrice':'50000'}]}}
            if 'fundingRate' in url: return [{'fundingTime':ts,'fundingRate':'0.0001'},{'fundingTime':ts+1,'fundingRate':'0.0003'}]
            if 'rubik' in url: return {'data':[[str(ts),'5000','1']]}
            raise AssertionError(url)
        self.assertEqual(research.sync_derivatives(app.db,app.execute,mock),[])
        with app.db() as c: s=research.derivatives_summary(c,app.rows)
        self.assertAlmostEqual(s['avg_funding_rate'],0.0001); self.assertEqual(s['total_oi_usd_3_exchanges'],1000+100000+500)
        self.assertAlmostEqual(s['funding_history'][0]['value'],0.0002)
        csvtext='observation_date,X\n2025-01-01,100\n2025-06-01,.\n2026-01-01,110\n'
        with patch.object(research,'fetch_text',return_value=csvtext): self.assertEqual(research.sync_macro(app.db,app.execute,True),[])
        with app.db() as c: m=research.macro_summary(c,app.rows)
        self.assertEqual(m['M2SL']['latest']['value'],110); self.assertAlmostEqual(m['M2SL']['yoy'],10)
        self.assertAlmostEqual(m['DFF']['yoy'],10)  # '%' unit: point change

    def test_loss_periods(self):
        days=[{'day':f'2022-05-{i+1:02d}','close':100-i,'fear':(8 if i<10 else 40),'pnl_A':(-5 if 2<=i<12 else 3)} for i in range(20)]
        lp=research.loss_periods(days,'pnl_A')
        self.assertEqual(len(lp),1); self.assertEqual((lp[0]['start'],lp[0]['days'],lp[0]['extreme_fear_days']),('2022-05-03',10,8))
        self.assertIn('2022-05-09',[e['day'] for e in lp[0]['events']]); self.assertFalse(lp[0]['ongoing'])
        st=research.loss_stats(days); self.assertEqual(st['days_loss'],10); self.assertAlmostEqual(st['avg_fear_loss_days'],(8*8+40*2)/10)

    def test_fear_study(self):
        from datetime import date as D
        d0=D(2021,1,1); prices=[]; sent=[]
        for i in range(400):
            d=(d0+timedelta(days=i)).isoformat(); px=100-i*.1 if i<20 else 98+(i-20)*.5  # dip to day 20 (98.0) then rally
            prices.append({'day':d,'open':px,'close':px}); sent.append({'day':d,'value':10 if 10<=i<=15 else 50})
        r=research.fear_study(prices,sent,20,fee_bps=0)
        self.assertEqual(r['summary']['episodes'],1); e=r['episodes'][0]
        self.assertEqual((e['start'],e['days'],e['days_to_bottom']),('2021-01-11',6,10))
        self.assertEqual(e['entry_day'],'2021-01-12')
        t={x['rule']:x for x in r['timing']}; self.assertEqual(t['first']['n'],1); self.assertGreater(t['bottom']['median'],t['first']['median'])
        self.assertEqual({x['target_pct']:x['hit_pct'] for x in r['targets']}[10],100)

if __name__=='__main__': unittest.main()
