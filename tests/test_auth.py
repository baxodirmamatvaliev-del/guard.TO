"""Administrator sessiyasi va yopiq HTTP yo‘llarini tekshiradi."""

import json
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from src.fireguard.auth import AdminAuth
from src.fireguard.config import AppConfig, ModelConfig, AlertConfig
from src.fireguard.server import DashboardServer


class AdminAuthTests(unittest.TestCase):
    # Parol xeshi, sessiya va chiqishni tekshiradi.
    def test_account_and_session(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'admin.json'
            auth = AdminAuth(path)
            session = auth.setup('leo', 'Leo', 'strong-password-123')
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            self.assertNotIn('strong-password-123', path.read_text())
            self.assertEqual(auth.current(session)['name'], 'Leo')
            with self.assertRaises(ValueError):
                auth.setup('other', 'Other', 'strong-password-456')
            with self.assertRaises(PermissionError):
                auth.login('leo', 'wrong-password')
            new_session = auth.login('leo', 'strong-password-123')
            self.assertIsNotNone(auth.current(new_session))
            auth.logout(new_session)
            self.assertIsNone(auth.current(new_session))
            expired = auth.login('leo', 'strong-password-123')
            auth.sessions[expired] = 0
            self.assertIsNone(auth.current(expired))
            self.assertIsNone(AdminAuth(path).current(session))

    def test_lockout(self):
        with tempfile.TemporaryDirectory() as folder:
            auth = AdminAuth(Path(folder) / 'admin.json')
            auth.setup('leo', 'Leo', 'strong-password-123')
            for _ in range(5):
                with self.assertRaises(PermissionError):
                    auth.login('leo', 'bad')
            with self.assertRaisesRegex(PermissionError, 'Too many'):
                auth.login('leo', 'strong-password-123')

    def test_global_attempt_limit_and_session_bound(self):
        with tempfile.TemporaryDirectory() as folder:
            auth = AdminAuth(Path(folder) / 'admin.json')
            auth.setup('leo', 'Leo', 'strong-password-123')
            for index in range(20):
                with self.assertRaises(PermissionError):
                    auth.login(f'wrong-{index}', 'bad')
            with self.assertRaisesRegex(PermissionError, 'Too many'):
                auth.login('leo', 'strong-password-123')
            auth.recent_failures.clear()
            for _ in range(40):
                auth.login('leo', 'strong-password-123')
            self.assertLessEqual(len(auth.sessions), 32)


class HttpAuthTests(unittest.TestCase):
    # Barcha sahifa, kadr, surat va API yo‘llari sessiyani talab qiladi.
    def test_protected_routes_and_logout(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            alerts = AlertConfig(event_log=root / 'events/alerts.jsonl', snapshot_directory=root / 'events')
            server = DashboardServer(AppConfig(root=root, model=ModelConfig(weights=root / 'unused.pt'), alert=alerts), 0)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            base = f'http://127.0.0.1:{server.server_address[1]}'
            def fetch(path, cookie='', data=None, headers=None):
                values = dict(headers or {})
                if cookie:
                    values['Cookie'] = cookie
                if data is not None:
                    values.setdefault('Content-Type', 'application/json')
                request = Request(base + path, data=json.dumps(data).encode() if data is not None else None, headers=values)
                try:
                    with urlopen(request, timeout=5) as response:
                        return response.status, response.headers, response.read()
                except HTTPError as error:
                    with error:
                        return error.code, error.headers, error.read()
            try:
                self.assertIn(b'login', fetch('/login')[2])
                for path in ('/app.js', '/api/state', '/api/frame/nope', '/api/snapshot/nope.jpg'):
                    self.assertEqual(fetch(path)[0], 401, path)
                self.assertEqual(fetch('/api/auth/status')[0], 200)
                self.assertEqual(fetch('/api/auth/setup', data={}, headers={'Content-Type': 'text/plain'})[0], 415)
                status, headers, _ = fetch('/api/auth/setup', data={'username':'leo','name':'Leo','password':'strong-password-123'})
                self.assertEqual(status, 200)
                cookie = headers['Set-Cookie'].split(';', 1)[0]
                self.assertIn('HttpOnly', headers['Set-Cookie'])
                self.assertIn('SameSite=Strict', headers['Set-Cookie'])
                self.assertEqual(fetch('/api/auth/setup', data={'username':'other','name':'Other','password':'strong-password-456'})[0], 400)
                state = json.loads(fetch('/api/state', cookie)[2])
                self.assertEqual(state['admin']['name'], 'Leo')
                self.assertEqual(fetch('/app.js', cookie)[0], 200)
                self.assertEqual(fetch('/api/cameras', cookie, {})[0], 403)
                self.assertEqual(fetch('/api/auth/logout', cookie, {})[0], 200)
                self.assertEqual(fetch('/api/state', cookie)[0], 401)
                self.assertEqual(fetch('/api/auth/login', data={'username':'leo','password':'wrong'})[0], 401)
                self.assertEqual(fetch('/api/auth/login', data={'username':'leo','password':'strong-password-123'})[0], 200)
            finally:
                server.shutdown()
                server.server_close()
                thread.join(timeout=5)

if __name__ == '__main__':
    unittest.main()
