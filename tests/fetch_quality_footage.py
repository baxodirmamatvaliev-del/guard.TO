"""FIRESENSE CC-BY-4.0 sinov videolari; faqat tanlangan ZIP yozuvlari olinadi."""

import hashlib
import json
import struct
import zlib
from pathlib import Path

import requests

ROOT = Path('output/detection-quality/footage')
SOURCE = 'https://zenodo.org/records/836749'
SELECTION = {
    'fire_videos.1406.zip': ['negsVideo2.', 'negsVideo3.', 'negsVideo5.', 'negsVideo14.',
                           'posVideo1.', 'posVideo2.', 'posVideo3.', 'posVideo10.',
                           'negsVideo7.', 'negsVideo9.', 'posVideo4.', 'posVideo6.', 'posVideo9.'],
    'smoke_videos.1407.zip': ['testneg01.', 'testneg02.', 'testneg05.', 'testneg06.', 'testneg08.',
                            'testpos01.', 'testpos05.', 'testpos06.', 'testpos07.', 'testpos08.',
                            'testneg03.', 'testneg09.', 'testpos09.', 'testpos13.', 'testneg04.', 'testpos10.'],
}


def main():
    index = json.loads((ROOT/'archive-index.json').read_text())
    session, rows = requests.Session(), []
    for archive, prefixes in SELECTION.items():
        url = SOURCE+'/files/'+archive

        def read_range(start, length):
            response = session.get(url, headers={'Range': f'bytes={start}-{start+length-1}'}, timeout=45)
            response.raise_for_status()
            if response.status_code != 206 or len(response.content) != length:
                raise RuntimeError('Server did not return the requested archive byte range')
            return response.content

        for entry in index[archive]:
            if not any(Path(entry['name']).name.startswith(prefix) for prefix in prefixes):
                continue
            name = archive.split('_')[0]+'-'+Path(entry['name']).name
            path = ROOT/name
            if not path.exists():
                header = read_range(entry['offset'], 30)
                assert header[:4] == b'PK\x03\x04'
                n, e = struct.unpack_from('<HH', header, 26)
                payload = read_range(entry['offset']+30+n+e, entry['compressed'])
                decoded = zlib.decompress(payload, -15) if entry['method'] == 8 else payload
                assert len(decoded) == entry['size'] and zlib.crc32(decoded) == entry['crc']
                path.write_bytes(decoded)
            rows.append(dict(path=str(path.resolve()), source=SOURCE, archive=archive,
                member=entry['name'], sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                license='CC-BY-4.0', dataset_label='negative' if entry['name'].startswith('neg/') else archive.split('_')[0]))
            print(name, round(path.stat().st_size/1e6, 1), 'MB', flush=True)
    (ROOT/'provenance.json').write_text(json.dumps(rows, indent=2)+'\n')


if __name__ == '__main__':
    main()
