"""Mahalliy sanoat paneli; maxfiy kamera manbalari brauzerga qaytarilmaydi."""

import argparse
import hmac
import json
import secrets
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from .cameras import CameraRegistry, authenticated_uri
from .capture import test_connection
from .config import load_config
from .monitor import Monitor
from .onvif import OnvifClient, discover

WEB = Path(__file__).parent / 'web'


# Mahalliy server kamera holatini va xavfsiz API tokenini saqlaydi.
class DashboardServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, config, port):
        self.registry = CameraRegistry(config.root / 'data/cameras.json')
        self.monitor = Monitor(config, self.registry)
        self.token, self.pending, self.api_lock = secrets.token_urlsafe(32), {}, threading.Lock()
        self.config = config
        super().__init__(('127.0.0.1', port), Handler)

    def server_close(self):
        self.monitor.close()
        super().server_close()


# HTTP so‘rovlarini tekshiradi va panelga kerakli javoblarni beradi.
class Handler(BaseHTTPRequestHandler):
    server: DashboardServer

    def setup(self):
        super().setup()
        self.connection.settimeout(15)

    def log_message(self, *args):
        pass  # HTTP so'rovlaridagi maxfiy ma'lumotlar jurnalga tushmaydi.

    def trusted_host(self):
        port = self.server.server_address[1]
        return self.headers.get('Host') in (f'127.0.0.1:{port}', f'localhost:{port}')

    def send(self, status, body, content_type='application/json'):
        if content_type == 'application/json':
            body = json.dumps(body).encode()
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' blob:; frame-ancestors 'none'")
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_GET(self):
        if not self.trusted_host():
            return self.send(403, {'error': 'Local access only'})
        path = urlsplit(self.path).path
        if path == '/favicon.ico':
            return self.send(204, b'', 'image/x-icon')
        if path == '/api/state':
            return self.send(200, dict(**self.server.monitor.snapshot(), token=self.server.token))
        if path.startswith('/api/frame/'):
            camera_id = path.rsplit('/', 1)[-1]
            with self.server.monitor.lock:
                session = self.server.monitor.sessions.get(camera_id)
                jpeg = session.jpeg if session else None
            return self.send(200, jpeg, 'image/jpeg') if jpeg else self.send(404, {'error': 'No frame'})
        if path.startswith('/api/snapshot/'):
            name = path.rsplit('/', 1)[-1]
            directory = self.server.config.alert.snapshot_directory.resolve()
            target = (directory/name).resolve()
            if target.parent == directory and target.suffix == '.jpg' and target.is_file():
                return self.send(200, target.read_bytes(), 'image/jpeg')
        assets = {'/': ('index.html', 'text/html; charset=utf-8'),
                  '/app.js': ('app.js', 'text/javascript'), '/style.css': ('style.css', 'text/css'),
                  '/manrope.ttf': ('manrope.ttf', 'font/ttf')}
        if path in assets:
            name, content_type = assets[path]
            return self.send(200, (WEB/name).read_bytes(), content_type)
        self.send(404, {'error': 'Not found'})

    # O‘zgartiruvchi so‘rovlar token va manba tekshiruvidan o‘tadi.
    def do_POST(self):
        origin = self.headers.get('Origin')
        expected = f'http://{self.headers.get("Host", "")}'
        token = self.headers.get('X-FireGuard-Token', '')
        if (not self.trusted_host() or (origin and origin != expected)
                or not hmac.compare_digest(token, self.server.token)):
            return self.send(403, {'error': 'Refresh the local dashboard before making changes'})
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if not 0 < length <= 16384:
                return self.send(413, {'error': 'Invalid request size'})
            data = json.loads(self.rfile.read(length))
            if not isinstance(data, dict):
                raise ValueError('Expected a JSON object')
            with self.server.api_lock:
                result = self.action(urlsplit(self.path).path, data)
            self.send(200, result)
        except (ValueError, KeyError, TypeError, OSError):
            # Istisno matni credential, URL yoki SOAP javobini o'z ichiga olishi mumkin.
            self.send(400, {'error': 'Request failed. Check fields, camera access, credentials and device clock.'})
        except Exception:
            self.send(500, {'error': 'Operation failed. Check the local configuration and model files.'})

    # Kamera amallarini mavjud ro‘yxat va monitor orqali bajaradi.
    def action(self, path, data):
        registry, monitor = self.server.registry, self.server.monitor
        if path == '/api/discover':
            with ThreadPoolExecutor(max_workers=5) as pool:
                network = pool.submit(discover)
                probes = [(index, pool.submit(test_connection, index, 5)) for index in range(4)]
                local = [dict(kind='local', name=f'Local camera {i}', source=i)
                         for i, probe in probes if probe.result()['ok']]
                try:
                    return dict(cameras=local+network.result(), note='Discovery is limited to local indices 0–3 and the current multicast subnet.')
                except OSError:
                    return dict(cameras=local, note='ONVIF multicast unavailable; register the camera manually.')
        if path == '/api/onvif/profiles':
            client = OnvifClient(str(data['endpoint']), str(data.get('username', '')), str(data.get('password', '')))
            profiles = client.profiles()
            now = time.monotonic()
            self.server.pending = {key: item for key, item in self.server.pending.items() if now-item[0] < 300}
            if len(self.server.pending) >= 16:
                raise ValueError('Too many pending ONVIF sessions')
            key = secrets.token_urlsafe(16)
            self.server.pending[key] = (now, client, profiles)
            return dict(session=key, profiles=[dict(index=i, name=p['name'], media=p['media'])
                                               for i, p in enumerate(profiles)])
        if path == '/api/cameras':
            values = dict(data)
            if values.get('kind') == 'onvif':
                started, client, profiles = self.server.pending.pop(values['session'])
                if time.monotonic()-started > 300:
                    raise ValueError('ONVIF session expired')
                index = int(values['profile'])
                if not 0 <= index < len(profiles):
                    raise ValueError('Invalid profile')
                values['source'] = client.stream_uri(profiles[index])
            elif values.get('kind') == 'stream' and not values.get('source_env'):
                values['source'] = authenticated_uri(str(values.get('source', '')),
                    str(values.get('username', '')), str(values.get('password', '')))
            camera = registry.add(values)
            return camera.public()
        if path.startswith('/api/cameras/'):
            parts = path.split('/')
            if len(parts) != 5:
                raise ValueError('Invalid camera action')
            camera, action = registry.get(parts[3]), parts[4]
            if action == 'test':
                if camera.id in monitor.sessions:
                    session = monitor.sessions[camera.id]
                    return dict(ok=session.status == 'connected' and time.monotonic()-session.last_frame < 8,
                        message='Test uses the active monitoring connection; stop monitoring for a new connection test.')
                return test_connection(camera.resolved_source())
            if action == 'start':
                monitor.start(camera)
            elif action == 'stop':
                monitor.stop_camera(camera.id)
            elif action == 'remove':
                monitor.stop_camera(camera.id)
                registry.remove(camera.id)
            elif action == 'reference':
                with monitor.lock:
                    session = monitor.sessions.get(camera.id)
                    if not session or session.status != 'connected' or time.monotonic()-session.last_frame > 8:
                        raise ValueError('Camera must have a fresh connected frame')
                    session.request_reference = True
            else:
                raise ValueError('Unknown camera action')
            return dict(ok=True)
        raise ValueError('Unknown API route')


def main():
    parser = argparse.ArgumentParser(description='FireGuard-AI local multi-camera dashboard')
    parser.add_argument('--config', type=Path, default=Path('config.yaml'))
    parser.add_argument('--port', type=int, default=8765)
    args = parser.parse_args()
    server = DashboardServer(load_config(args.config), args.port)
    print(f'FireGuard-AI: http://127.0.0.1:{server.server_address[1]}', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == '__main__':
    main()
