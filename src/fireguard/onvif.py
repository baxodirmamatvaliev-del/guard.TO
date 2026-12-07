"""ONVIF WS-Discovery, Media1(S) va Media2(T); qurilma sozlamalari o'zgarmaydi."""

import base64
import hashlib
import os
import socket
import time
import uuid
from datetime import datetime, timezone
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import (HTTPDigestAuthHandler, HTTPPasswordMgrWithDefaultRealm,
                            Request, build_opener, ProxyHandler, HTTPRedirectHandler)
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape

from .cameras import authenticated_uri

DEVICE = 'http://www.onvif.org/ver10/device/wsdl'
MEDIA1 = 'http://www.onvif.org/ver10/media/wsdl'
MEDIA2 = 'http://www.onvif.org/ver20/media/wsdl'


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None  # Maxfiy SOAP tokeni boshqa manzilga yuborilmaydi.


def parse_xml(raw):
    if len(raw) > 1024*1024 or b'<!DOCTYPE' in raw.upper() or b'<!ENTITY' in raw.upper():
        raise ValueError('Invalid ONVIF response')
    return ET.fromstring(raw)


# Mahalliy tarmoqdagi ONVIF qurilmalarini multicast bilan izlaydi.
def discover(timeout=2):
    probe = f'''<e:Envelope xmlns:e="http://www.w3.org/2003/05/soap-envelope"
      xmlns:a="http://schemas.xmlsoap.org/ws/2004/08/addressing"
      xmlns:d="http://schemas.xmlsoap.org/ws/2005/04/discovery"
      xmlns:n="http://www.onvif.org/ver10/network/wsdl"><e:Header>
      <a:MessageID>uuid:{uuid.uuid4()}</a:MessageID>
      <a:To>urn:schemas-xmlsoap-org:ws:2005:04:discovery</a:To>
      <a:Action>http://schemas.xmlsoap.org/ws/2005/04/discovery/Probe</a:Action>
      </e:Header><e:Body><d:Probe><d:Types>n:NetworkVideoTransmitter</d:Types>
      </d:Probe></e:Body></e:Envelope>'''.encode()
    found = {}
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP) as sock:
        sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 2)
        sock.settimeout(.25)
        sock.sendto(probe, ('239.255.255.250', 3702))
        end = time.monotonic()+timeout
        while time.monotonic() < end:
            try:
                raw, address = sock.recvfrom(65535)
                root = parse_xml(raw)
            except (socket.timeout, ET.ParseError, ValueError):
                continue
            for node in root.findall('.//{*}XAddrs'):
                for uri in (node.text or '').split():
                    parsed = urlsplit(uri)
                    if parsed.scheme in ('http', 'https') and parsed.hostname == address[0] and not parsed.username:
                        # Query ichidagi tokenlar ham brauzerga qaytmaydi.
                        if parsed.query or parsed.fragment:
                            continue
                        found[uri] = dict(kind='onvif', name=f'ONVIF {address[0]}', endpoint=uri)
    return list(found.values())


# ONVIF xizmatlari orqali profil va oqim manzilini oladi.
class OnvifClient:
    def __init__(self, endpoint, username='', password='', timeout=4):
        parsed = urlsplit(endpoint)
        if parsed.scheme not in ('http', 'https') or not parsed.hostname or parsed.username or parsed.password:
            raise ValueError('Use an HTTP(S) ONVIF endpoint; enter credentials separately')
        self.endpoint, self.username, self.password, self.timeout = endpoint, username, password, timeout
        self.host = parsed.hostname
        manager = HTTPPasswordMgrWithDefaultRealm()
        manager.add_password(None, f'{parsed.scheme}://{parsed.netloc}', username, password)
        self.opener = build_opener(ProxyHandler({}), NoRedirect(), HTTPDigestAuthHandler(manager))

    def call(self, endpoint, namespace, action, content=''):
        parsed = urlsplit(endpoint)
        if parsed.hostname != self.host or parsed.scheme not in ('http', 'https') or parsed.username:
            raise ValueError('ONVIF service must remain on the registered host')
        nonce = os.urandom(20)
        created = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        digest = base64.b64encode(hashlib.sha1(nonce+created.encode()+self.password.encode()).digest()).decode()
        security = ''
        if self.username:
            security = f'''<wsse:Security xmlns:wsse="http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-wssecurity-secext-1.0.xsd"
              xmlns:wsu="http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-wssecurity-utility-1.0.xsd">
              <wsse:UsernameToken><wsse:Username>{escape(self.username)}</wsse:Username>
              <wsse:Password Type="http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-username-token-profile-1.0#PasswordDigest">{digest}</wsse:Password>
              <wsse:Nonce EncodingType="http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-soap-message-security-1.0#Base64Binary">{base64.b64encode(nonce).decode()}</wsse:Nonce>
              <wsu:Created>{created}</wsu:Created></wsse:UsernameToken></wsse:Security>'''
        body = f'''<s:Envelope xmlns:s="http://www.w3.org/2003/05/soap-envelope"
          xmlns:m="{namespace}" xmlns:tt="http://www.onvif.org/ver10/schema">
          <s:Header>{security}</s:Header><s:Body><m:{action}>{content}</m:{action}></s:Body></s:Envelope>'''.encode()
        request = Request(endpoint, body, {'Content-Type': f'application/soap+xml; charset=utf-8; action="{namespace}/{action}"'})
        try:
            with self.opener.open(request, timeout=self.timeout) as response:
                root = parse_xml(response.read(1024*1024+1))
            if root.find('.//{*}Fault') is not None:
                raise ValueError('ONVIF operation failed')
            return root
        except (URLError, ET.ParseError, OSError):
            raise ValueError('ONVIF request failed; check endpoint, credentials and device clock') from None

    def profiles(self):
        services = []
        try:
            root = self.call(self.endpoint, DEVICE, 'GetServices', '<m:IncludeCapability>false</m:IncludeCapability>')
            for service in root.findall('.//{*}Service'):
                namespace = service.findtext('{*}Namespace')
                address = service.findtext('{*}XAddr')
                if namespace in (MEDIA1, MEDIA2) and address:
                    services.append((namespace, address))
        except ValueError:
            pass
        if not services:
            root = self.call(self.endpoint, DEVICE, 'GetCapabilities', '<m:Category>Media</m:Category>')
            address = root.findtext('.//{*}Media/{*}XAddr')
            if address:
                services.append((MEDIA1, address))
        results = []
        for namespace, address in sorted(services, key=lambda item: item[0] != MEDIA2):
            try:
                profiles = self.call(address, namespace, 'GetProfiles')
            except ValueError:
                continue
            for profile in profiles.findall('.//{*}Profiles'):
                token = profile.get('token')
                if token:
                    results.append(dict(token=token, name=profile.findtext('{*}Name') or token,
                        service=address, namespace=namespace, media='T / Media2' if namespace == MEDIA2 else 'S / Media1'))
        if not results:
            raise ValueError('No Media1/Media2 profiles returned by camera')
        return results

    def stream_uri(self, profile):
        token = escape(profile['token'])
        if profile['namespace'] == MEDIA2:
            content = f'<m:Protocol>RTSP</m:Protocol><m:ProfileToken>{token}</m:ProfileToken>'
        else:
            content = f'''<m:StreamSetup><tt:Stream>RTP-Unicast</tt:Stream>
              <tt:Transport><tt:Protocol>RTSP</tt:Protocol></tt:Transport></m:StreamSetup>
              <m:ProfileToken>{token}</m:ProfileToken>'''
        root = self.call(profile['service'], profile['namespace'], 'GetStreamUri', content)
        uri = root.findtext('.//{*}Uri')
        if not uri or urlsplit(uri).scheme not in ('rtsp', 'rtsps', 'http', 'https'):
            raise ValueError('Camera did not return a supported stream URI')
        return authenticated_uri(uri, self.username, self.password)
