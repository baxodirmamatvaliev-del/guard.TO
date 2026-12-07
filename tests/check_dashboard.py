"""Mahalliy API integratsiyasi; faqat QA kameralariga tegadi."""

import argparse
import json
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, default=8766)
    args = parser.parse_args()
    base = f'http://127.0.0.1:{args.port}'
    root = Path('output/validation').resolve()

    def get(path):
        with urlopen(base+path, timeout=5) as response:
            return json.load(response)

    token = get('/api/state')['token']

    def post(path, data, auth=True):
        headers = {'Content-Type': 'application/json'}
        if auth:
            headers['X-FireGuard-Token'] = token
        request = Request(base+path, json.dumps(data).encode(), headers)
        with urlopen(request, timeout=15) as response:
            return json.load(response)

    checks, camera_ids = {}, []
    try:
        try:
            post('/api/cameras', dict(name='Must be rejected', source=0), False)
            raise AssertionError('Mutation without token accepted')
        except HTTPError as error:
            assert error.code == 403
            checks['mutation_token'] = True
        try:
            with urlopen(Request(base+'/api/state', headers={'Host': 'external.invalid'}), timeout=5):
                raise AssertionError('Untrusted Host accepted')
        except HTTPError as error:
            assert error.code == 403
            checks['host_validation'] = True
        secret = 'qa-secret-never-return'
        masked = post('/api/cameras', dict(name='QA secret test', kind='stream',
                      source=f'rtsp://qa:{secret}@127.0.0.1:1/live?token={secret}'))
        camera_ids.append(masked['id'])
        assert secret not in json.dumps(get('/api/state'))
        checks['credentials_absent_from_api'] = True
        post(f'/api/cameras/{masked["id"]}/remove', {})
        camera_ids.remove(masked['id'])
        for letter in ('a', 'b'):
            values = dict(name=f'QA recorded still {letter.upper()}', kind='file', detector='hybrid',
                          source=str(root/f'repeated-still-{letter}.avi'))
            if letter == 'b':
                values['reference_path'] = str(Path('../Smoke/opencv_smoke_prototype/inputs/dec03_B_01.jpg').resolve())
            camera = post('/api/cameras', values)
            camera_ids.append(camera['id'])
            assert post(f'/api/cameras/{camera["id"]}/test', {})['ok']
            post(f'/api/cameras/{camera["id"]}/start', {})
        deadline = time.monotonic()+80
        ready, final = False, None
        while time.monotonic() < deadline:
            state = get('/api/state')
            selected = [camera for camera in state['cameras'] if camera['id'] in camera_ids]
            if not ready and all(camera.get('frames_processed', 0) >= 3 for camera in selected):
                ready = True
                checks['two_independent_feeds'] = selected
                checks['devices'] = state['devices']
                checks['labels_observed'] = sorted({box['label'] for camera in selected for box in camera['detections']})
                (root/'dashboard-ready.json').write_text(json.dumps(checks, indent=2)+'\n')
                print('Two independent feeds ready', flush=True)
            if ready and all(camera['status'] == 'ended' for camera in selected):
                final = selected
                assert all(camera['state'] == 'unknown' for camera in selected)
                break
            time.sleep(.2)
        assert ready, 'No processed frames on both sources'
        assert final, 'EOF did not complete responsively'
        checks['eof_without_stall'] = True
        checks['final_cameras'] = final
        checks['events'] = [event for event in get('/api/state')['events'] if event['camera_id'] in camera_ids]
        assert checks['events'], 'Expected a persistent real detector event in the repeated-still fixture'
        snapshot = checks['events'][0]['snapshot']
        with urlopen(base+'/api/snapshot/'+snapshot, timeout=5) as response:
            assert response.headers.get_content_type() == 'image/jpeg'
            assert len(response.read()) > 1000
        checks['snapshot_download'] = True
        print('API checks, two-camera EOF and snapshot passed', flush=True)
    finally:
        (root/'dashboard-api.json').write_text(json.dumps(checks, indent=2)+'\n')
        for camera_id in camera_ids:
            post(f'/api/cameras/{camera_id}/remove', {})


if __name__ == '__main__':
    main()
