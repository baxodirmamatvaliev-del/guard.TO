"""Kamera ro'yxati: maxfiy manbalar faqat muhitda yoki tezkor xotirada."""

import json
import os
import re
import threading
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path
from urllib.parse import quote, urlsplit, urlunsplit


def validate_source(value):
    if isinstance(value, int) or str(value).isdigit():
        index = int(value)
        if not 0 <= index <= 63:
            raise ValueError('Camera index must be 0–63')
        return index
    value = str(value).strip()
    if not value or len(value) > 4096:
        raise ValueError('A camera index, video path or stream URL is required')
    parsed = urlsplit(value)
    if parsed.scheme and parsed.scheme.lower() not in ('rtsp', 'rtsps', 'http', 'https'):
        raise ValueError('Unsupported stream protocol')
    if parsed.scheme and not parsed.hostname:
        raise ValueError('Stream host is required')
    return value


def authenticated_uri(uri, username='', password=''):
    parsed = urlsplit(uri)
    if not username and not password:
        return uri
    host = parsed.hostname or ''
    host = f'[{host}]' if ':' in host else host
    authority = host + (f':{parsed.port}' if parsed.port else '')
    auth = quote(username, safe='') + ':' + quote(password, safe='')
    return urlunsplit((parsed.scheme, auth+'@'+authority, parsed.path, parsed.query, ''))


@dataclass
# Kamera manbasi va oshkor qilinadigan maydonlarni ajratadi.
class Camera:
    id: str
    name: str
    kind: str = 'stream'
    source: int | str = field(default=0, repr=False)
    source_env: str = ''
    enabled: bool = False
    detector: str = 'hybrid'
    reference_path: str = field(default='', repr=False)

    def resolved_source(self):
        return validate_source(os.environ[self.source_env] if self.source_env else self.source)

    def public(self):
        # URL, parol va mahalliy fayl yo'li API javobiga kirmaydi.
        return dict(id=self.id, name=self.name, kind=self.kind, enabled=self.enabled,
                    detector=self.detector, persistent=bool(self.source_env) or isinstance(self.source, int))


# Ro‘yxatdan o‘tgan kameralarni va xavfsiz saqlashni boshqaradi.
class CameraRegistry:
    def __init__(self, path):
        self.path, self.lock = Path(path), threading.RLock()
        self.items = {}
        if self.path.exists():
            for item in json.loads(self.path.read_text()):
                camera = Camera(**item)
                self.items[camera.id] = camera

    def save(self):
        # Tarmoq URLlari diskka yozilmaydi: token query ichida ham bo'lishi mumkin.
        rows = [asdict(c) for c in self.items.values() if c.source_env or isinstance(c.source, int)]
        for row in rows:
            if row['source_env']:
                row['source'] = ''
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix('.tmp')
        fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, 'w') as handle:
            json.dump(rows, handle, indent=2)
        temporary.replace(self.path)

    def add(self, data):
        name = str(data.get('name', '')).strip()
        if not name or len(name) > 80 or '://' in name or '@' in name:
            raise ValueError('Use a short camera name without a URL or credentials')
        kind = data.get('kind', 'stream')
        if kind not in ('local', 'stream', 'onvif', 'file'):
            raise ValueError('Unsupported camera type')
        detector = data.get('detector', 'hybrid')
        if detector not in ('hybrid', 'opencv', 'yolo'):
            raise ValueError('Unsupported detector')
        env = str(data.get('source_env', '')).strip()
        if env and not re.fullmatch(r'FIREGUARD_[A-Z0-9_]+', env):
            raise ValueError('Use a FIREGUARD_ environment variable name')
        source = '' if env else validate_source(data.get('source', ''))
        if env:
            validate_source(os.environ.get(env, ''))
        reference = str(data.get('reference_path', '')).strip()
        if reference:
            path = Path(reference).expanduser()
            if '://' in reference or not path.is_file() or path.suffix.lower() not in ('.jpg', '.jpeg', '.png'):
                raise ValueError('Use a local verified clear reference image')
            reference = str(path.resolve())
        camera = Camera(uuid.uuid4().hex[:12], name, kind, source, env, False, detector, reference)
        with self.lock:
            if len(self.items) >= 16:
                raise ValueError('Maximum of 16 registered cameras')
            self.items[camera.id] = camera
            self.save()
        return camera

    def get(self, camera_id):
        with self.lock:
            if camera_id not in self.items:
                raise ValueError('Camera not found')
            return self.items[camera_id]

    def remove(self, camera_id):
        with self.lock:
            self.items.pop(camera_id)
            self.save()
