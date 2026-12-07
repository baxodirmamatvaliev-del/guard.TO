import base64
import hashlib
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

from src.fireguard.onvif import OnvifClient, MEDIA1, MEDIA2, discover, parse_xml


class OnvifTests(unittest.TestCase):
    def test_discovery_deduplicates_and_never_returns_url_credentials(self):
        raw = b'<r><XAddrs>http://192.168.1.10/onvif http://u:p@192.168.1.10/private http://192.168.1.10/token?secret=x</XAddrs></r>'
        class Datagram:
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def setsockopt(self, *args): pass
            def settimeout(self, *args): pass
            def sendto(self, *args): pass
            def recvfrom(self, *args): return raw, ('192.168.1.10', 3702)
        with patch('src.fireguard.onvif.socket.socket', return_value=Datagram()), patch('src.fireguard.onvif.time.monotonic', side_effect=[0, 0, .1, 3]):
            rows = discover(2)
        self.assertEqual(rows, [dict(kind='onvif', name='ONVIF 192.168.1.10', endpoint='http://192.168.1.10/onvif')])

    def test_media1_and_media2_profiles_and_stream_setup(self):
        for namespace in [MEDIA1, MEDIA2]:
            client = OnvifClient('http://camera/onvif/device_service', 'operator', 'private')
            services = ET.fromstring(f'<r><Service><Namespace>{namespace}</Namespace><XAddr>http://camera/media</XAddr></Service></r>')
            profiles = ET.fromstring('<r><Profiles token="channel1"><Name>Channel 1</Name></Profiles></r>')
            uri = ET.fromstring('<r><Uri>rtsp://camera/live</Uri></r>')
            with patch.object(client, 'call', side_effect=[services, profiles, uri]) as call:
                profile = client.profiles()[0]
                self.assertEqual(client.stream_uri(profile), 'rtsp://operator:private@camera/live')
                content = call.call_args.args[-1]
                self.assertIn('channel1', content)
                self.assertIn('StreamSetup' if namespace == MEDIA1 else '<m:Protocol>RTSP', content)

    def test_external_service_and_xml_entities_are_rejected(self):
        client = OnvifClient('http://camera/onvif')
        with self.assertRaises(ValueError):
            client.call('http://other/media', MEDIA1, 'GetProfiles')
        with self.assertRaises(ValueError):
            parse_xml(b'<!DOCTYPE r [<!ENTITY x "secret">]><r>&x;</r>')

    def test_ws_security_password_digest_not_plain_password(self):
        client = OnvifClient('http://camera/onvif', 'operator', 'private')
        class Response:
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def read(self, _): return b'<response/>'
        with patch.object(client.opener, 'open', return_value=Response()) as opened:
            client.call(client.endpoint, MEDIA1, 'GetProfiles')
        body = opened.call_args.args[0].data
        self.assertNotIn(b'private', body)
        root = ET.fromstring(body)
        nonce = base64.b64decode(root.findtext('.//{*}Nonce'))
        created = root.findtext('.//{*}Created')
        expected = base64.b64encode(hashlib.sha1(nonce+created.encode()+b'private').digest()).decode()
        self.assertEqual(root.findtext('.//{*}Password'), expected)
