import unittest, json, threading, importlib.util
from pathlib import Path
from http.server import ThreadingHTTPServer
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('chat', Path(__file__).resolve().parent.parent / 'vercel_api' / 'chat.py')
chat = importlib.util.module_from_spec(spec); spec.loader.exec_module(chat)

class TestChat(unittest.TestCase):
    def setUp(self):
        chat._hits.clear()
        self.server = ThreadingHTTPServer(('127.0.0.1', 0), chat.handler); self.t = threading.Thread(target=self.server.serve_forever, daemon=True); self.t.start()
        self.url = f'http://127.0.0.1:{self.server.server_port}/api/chat'
    def tearDown(self): self.server.shutdown(); self.server.server_close(); self.t.join()
    def post(self, obj):
        return urlopen(Request(self.url, data=json.dumps(obj).encode(), headers={'Content-Type': 'application/json'}))

    def test_flow(self):
        calls = []
        def mock(url, payload=None, headers=None, timeout=20):
            calls.append(url)
            if url.endswith('summary.json'): return {'as_of': '2026-11-30T00:00:00+00:00', 'price': {}}
            if 'fear-' in url: return {'summary': {}, 'episodes': [1] * 20, 'timing': [], 'targets': []}
            if 'openai.com' in url:
                self.assertEqual(headers['Authorization'], 'Bearer k'); self.assertIn('CÂU HỎI:\nBTC?', payload['input'])
                return {'output': [{'type': 'message', 'content': [{'type': 'output_text', 'text': 'Trả lời'}]}]}
            raise AssertionError(url)
        with patch.dict(chat.os.environ, {}, clear=True):
            with self.assertRaises(HTTPError) as e: self.post({'question': 'BTC?', 'code': 'x'})
            self.assertEqual(e.exception.code, 503)  # not configured
        with patch.dict(chat.os.environ, {'OPENAI_API_KEY': 'k', 'CHAT_CODE': 'bimat'}), patch.object(chat, 'fetch', side_effect=mock), patch.object(chat.time, 'sleep'):
            with self.assertRaises(HTTPError) as e: self.post({'question': 'BTC?', 'code': 'sai'})
            self.assertEqual(e.exception.code, 403)
            with self.assertRaises(HTTPError) as e: self.post({'question': '', 'code': 'bimat'})
            self.assertEqual(e.exception.code, 400)
            with self.post({'question': 'BTC?', 'code': 'bimat', 'history': [{'question': 'a', 'answer': 'b'}]}) as r:
                out = json.load(r)
            self.assertEqual(out['answer'], 'Trả lời'); self.assertEqual(out['as_of'], '2026-11-30T00:00:00+00:00')
            self.assertTrue(any(c.endswith('/data/summary.json') for c in calls))

if __name__ == '__main__': unittest.main()
