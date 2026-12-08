"""Administrator parolini xeshlaydi va mahalliy sessiyalarni boshqaradi."""

import hashlib
import hmac
import json
import os
import secrets
import threading
import time
from pathlib import Path


class AdminAuth:
    """Bitta administrator va qisqa muddatli sessiyalarni xotirada saqlaydi."""

    def __init__(self, path):
        self.path = Path(path)
        self.lock = threading.RLock()
        self.sessions = {}
        self.attempts = {}
        self.recent_failures = []
        self.admin = self._load() if self.path.exists() else None

    def _load(self):
        data = json.loads(self.path.read_text(encoding='utf-8'))
        if not isinstance(data, dict) or data.get('algorithm') != 'scrypt' or not all(
            key in data for key in ('username', 'name', 'salt', 'hash')):
            raise ValueError('Invalid administrator account file')
        return data

    @staticmethod
    def _valid(value, limit):
        return isinstance(value, str) and 1 <= len(value.strip()) <= limit and not any(
            ord(char) < 32 for char in value)

    @staticmethod
    def _derive(password, salt):
        return hashlib.scrypt(password.encode('utf-8'), salt=salt, n=2**14, r=8, p=1, dklen=32)

    # Birinchi ishga tushishda parolni faqat xesh ko‘rinishida saqlaydi.
    def setup(self, username, name, password):
        if not self._valid(username, 40) or not self._valid(name, 80) or not isinstance(password, str) or len(password) < 12 or len(password) > 256:
            raise ValueError('Use an ID, name and password of at least 12 characters')
        with self.lock:
            if self.admin or self.path.exists():
                raise ValueError('Administrator already configured')
            salt = os.urandom(16)
            account = dict(algorithm='scrypt', username=username.strip(), name=name.strip(),
                           salt=salt.hex(), hash=self._derive(password, salt).hex())
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.path.with_suffix('.tmp')
            fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            try:
                with os.fdopen(fd, 'w', encoding='utf-8') as handle:
                    json.dump(account, handle)
                    handle.flush()
                    os.fsync(handle.fileno())
                temporary.replace(self.path)
            finally:
                temporary.unlink(missing_ok=True)
            self.admin = account
            return self._session()

    # Login xatolarini vaqt bo‘yicha cheklab, parolni doimiy vaqtli tekshiradi.
    def login(self, username, password):
        with self.lock:
            now = time.monotonic()
            self.attempts = {key: values for key, values in self.attempts.items() if now - values[0] < 300}
            self.recent_failures = [when for when in self.recent_failures if now - when < 300]
            if not isinstance(username, str) or len(username) > 40 or not isinstance(password, str) or len(password) > 256:
                raise PermissionError('Invalid administrator credentials')
            if len(self.recent_failures) >= 20:
                raise PermissionError('Too many attempts. Try again in five minutes.')
            key = username[:40]
            first, failures = self.attempts.get(key, (now, 0))
            if failures >= 5:
                raise PermissionError('Too many attempts. Try again in five minutes.')
            account = self.admin
            if not account or not isinstance(password, str):
                valid = False
            else:
                salt = bytes.fromhex(account['salt'])
                valid = hmac.compare_digest(self._derive(password, salt).hex(), account['hash'])
                valid &= hmac.compare_digest(str(username), account['username'])
            if not valid:
                self.attempts[key] = (first, failures + 1)
                self.recent_failures.append(now)
                raise PermissionError('Invalid administrator credentials')
            self.attempts.pop(key, None)
            return self._session()

    def _session(self):
        now = time.monotonic()
        self.sessions = {key: expiry for key, expiry in self.sessions.items() if expiry > now}
        if len(self.sessions) >= 32:
            self.sessions.pop(min(self.sessions, key=self.sessions.get))
        token = secrets.token_urlsafe(32)
        self.sessions[token] = now + 8 * 3600
        return token

    def current(self, token):
        with self.lock:
            expiry = self.sessions.get(token)
            if not expiry or expiry < time.monotonic():
                self.sessions.pop(token, None)
                return None
            return dict(username=self.admin['username'], name=self.admin['name'], role='admin')

    def logout(self, token):
        with self.lock:
            self.sessions.pop(token, None)
