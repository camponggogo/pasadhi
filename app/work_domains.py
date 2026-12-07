"""PASADHI Local Domain Registry, mDNS Announcer & LAN Reverse-Proxy Gateway.

Lets every Worker on the LAN open local PASADHI VPS applications in any web browser via:
  1. Local mDNS domain : http://<slug>.pasadhi.local:<gateway_port>/
  2. Zero-DNS LAN path : http://<LAN_IP>:<gateway_port>/app/<slug>/
  3. Direct TCP IP:Port: http://<LAN_IP>:<target_port> (when app listens on LAN)
  4. VPS Portal Index  : http://<LAN_IP>:<gateway_port>/ (lists all active local apps)
"""
from __future__ import annotations

from html import escape
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import ipaddress
import json
import re
import threading
import time
from urllib.parse import urlsplit

from . import mdns, work_groups

DOMAIN_SUFFIX = '.pasadhi.local'
DEFAULT_GATEWAY_PORT = 8088
SLUG_RE = re.compile(r'^[a-z0-9][a-z0-9-]{0,31}$')
MAX_LOCAL_APPS = 32
MAX_PROXY_BODY = 16 * 1024 * 1024
HOP_BY_HOP = {
    'connection', 'keep-alive', 'proxy-authenticate', 'proxy-authorization',
    'te', 'trailers', 'transfer-encoding', 'upgrade', 'host',
}


def normalize_app_slug(raw: str) -> str:
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError('กรุณาระบุชื่อ Local Domain (เช่น crm, api, ollama, web)')
    slug = re.sub(r'[^a-z0-9-]+', '-', raw.strip().lower()).strip('-')[:32]
    if not SLUG_RE.fullmatch(slug) or slug in {'www', 'app', 'api', 'health'}:
        raise ValueError('ชื่อ Local Domain ต้องเป็นตัวอักษร a-z, 0-9 หรือ - (ห้ามใช้ app, api, health)')
    return slug


def validate_local_target(host: str, port) -> tuple[str, int]:
    clean_host = (host or '127.0.0.1').strip()
    if clean_host.lower() == 'localhost':
        clean_host = '127.0.0.1'
    try:
        addr = ipaddress.ip_address(clean_host)
    except ValueError:
        raise ValueError('Target Host ต้องเป็น 127.0.0.1 หรือ Private LAN IP') from None
    if addr.version != 4 or not (addr.is_loopback or addr.is_private) or addr.is_link_local or addr.is_multicast:
        raise ValueError('Target Host ต้องเป็น IP ภายในเครื่องหรือวง LAN เท่านั้น')
    clean_port = work_groups.validate_port(int(port) if isinstance(port, str) and port.isdigit() else port)
    return str(addr), clean_port


def _is_lan_client(ip_str: str) -> bool:
    try:
        addr = ipaddress.ip_address(str(ip_str).strip())
    except ValueError:
        return False
    return addr.version == 4 and (addr.is_private or addr.is_loopback) and not addr.is_link_local and not addr.is_multicast


class _DomainHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True

    def __init__(self, bind_host: str, port: int, gateway: 'LocalDomainGateway'):
        self.gateway = gateway
        super().__init__((bind_host, port), _DomainProxyHandler)

    def get_request(self):
        conn, addr = super().get_request()
        conn.settimeout(15)
        return conn, addr


class _DomainProxyHandler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _guard(self) -> bool:
        client = self.client_address[0] if self.client_address else ''
        if not _is_lan_client(client):
            self._send_text(403, 'PASADHI Local Domain Gateway: LAN peers only')
            return False
        return True

    def _send_text(self, code: int, text: str, content_type: str = 'text/plain; charset=utf-8'):
        body = text.encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def _render_portal(self):
        gw = self.server.gateway
        apps = gw.list_apps()
        lan_ip = work_groups.primary_lan_ip()
        port = gw.port
        rows = []
        for item in apps:
            slug = escape(item['slug'])
            name = escape(item['name'])
            domain = escape(item['domain'])
            target = escape(f"{item['target_host']}:{item['target_port']}")
            path_url = escape(item['lan_url'])
            domain_url = escape(item['domain_url'])
            rows.append(
                f'<li><strong>{name}</strong> · <code>{domain}</code> → <code>{target}</code><br>'
                f'<a href="{path_url}">{path_url}</a> · <a href="{domain_url}">{domain_url}</a></li>'
            )
        list_html = '<ul>' + ''.join(rows) + '</ul>' if rows else '<p>ยังไม่มีแอปที่ลงทะเบียนใน PASADHI VPS</p>'
        html = (
            '<!doctype html><html lang="th"><head><meta charset="utf-8">'
            '<title>PASADHI Local VPS Domains</title>'
            '<style>body{font-family:system-ui,sans-serif;max-width:780px;margin:32px auto;padding:0 16px;color:#1b182e;background:#f6f3fb}'
            'h1{color:#492d7c}li{background:#fff;border:1px solid #dfd8ee;border-radius:12px;padding:12px 14px;margin:10px 0;list-style:none}'
            'ul{padding:0}code{background:#efe8fa;padding:2px 6px;border-radius:6px}a{color:#492d7c;font-weight:600}</style>'
            f'</head><body><h1>PASADHI Local VPS Portal</h1>'
            f'<p>Gateway: <code>http://{escape(lan_ip)}:{port}/</code> · เปิดได้จากทุกเครื่อง Worker ในเครือข่าย LAN</p>'
            f'{list_html}</body></html>'
        )
        self._send_text(200, html, 'text/html; charset=utf-8')

    def _resolve_route(self):
        gw = self.server.gateway
        parsed = urlsplit(self.path)
        req_path = parsed.path or '/'
        query = ('?' + parsed.query) if parsed.query else ''

        # 1. Host-header routing: <slug>.pasadhi.local
        host_hdr = (self.headers.get('Host') or '').split(':', 1)[0].strip().lower()
        if host_hdr.endswith(DOMAIN_SUFFIX):
            slug = host_hdr[:-len(DOMAIN_SUFFIX)]
            app = gw.get_app(slug)
            if app is not None:
                return app, req_path + query

        # 2. Zero-DNS LAN path routing: /app/<slug>/...
        if req_path.startswith('/app/'):
            rest = req_path[5:]
            slug, _, tail = rest.partition('/')
            app = gw.get_app(slug)
            if app is not None:
                return app, '/' + tail + query

        return None, req_path + query

    def _proxy(self, method: str):
        if not self._guard():
            return
        parsed = urlsplit(self.path)
        if parsed.path in ('/', '/index.html') and not (self.headers.get('Host') or '').lower().split(':', 1)[0].endswith(DOMAIN_SUFFIX):
            self._render_portal()
            return
        if parsed.path == '/api/domains':
            payload = json.dumps({'gateway_port': self.server.gateway.port, 'apps': self.server.gateway.list_apps()}, ensure_ascii=False)
            self._send_text(200, payload, 'application/json; charset=utf-8')
            return

        app, forward_path = self._resolve_route()
        if app is None:
            self._send_text(404, 'ไม่พบ Local Domain หรือ App ที่ระบุใน PASADHI VPS (เปิด / เพื่อดูรายการทั้งหมด)')
            return

        body = None
        content_len = self.headers.get('Content-Length')
        if content_len:
            try:
                size = int(content_len)
                if size < 0 or size > MAX_PROXY_BODY:
                    self._send_text(413, 'Request body too large')
                    return
                body = self.rfile.read(size) if size > 0 else b''
            except ValueError:
                self._send_text(400, 'Invalid Content-Length')
                return

        fwd_headers = {
            k: v for k, v in self.headers.items()
            if k.lower() not in HOP_BY_HOP
        }
        fwd_headers['Host'] = f"{app['target_host']}:{app['target_port']}"
        fwd_headers['X-Forwarded-For'] = self.client_address[0]
        fwd_headers['X-Pasadhi-Domain'] = app['domain']

        conn = HTTPConnection(app['target_host'], int(app['target_port']), timeout=15)
        try:
            conn.request(method, forward_path, body=body, headers=fwd_headers)
            resp = conn.getresponse()
            data = resp.read(MAX_PROXY_BODY + 1)
            if len(data) > MAX_PROXY_BODY:
                self._send_text(502, 'Upstream response exceeded 16 MiB limit')
                return
            self.send_response(resp.status)
            for hdr, val in resp.getheaders():
                if hdr.lower() in HOP_BY_HOP or hdr.lower() == 'content-length':
                    continue
                self.send_header(hdr, val)
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            if method != 'HEAD':
                self.wfile.write(data)
        except OSError as exc:
            self._send_text(
                502,
                f'ไม่สามารถเชื่อมต่อแอป {app["name"]} ({app["target_host"]}:{app["target_port"]}) ได้: {exc}',
            )
        finally:
            conn.close()

    def do_GET(self):
        self._proxy('GET')

    def do_HEAD(self):
        self._proxy('HEAD')

    def do_POST(self):
        self._proxy('POST')

    def do_PUT(self):
        self._proxy('PUT')

    def do_DELETE(self):
        self._proxy('DELETE')

    def do_PATCH(self):
        self._proxy('PATCH')


class LocalDomainGateway:
    """Manages local *.pasadhi.local domains, mDNS records, and the LAN reverse-proxy server."""

    def __init__(self, port: int = DEFAULT_GATEWAY_PORT, bind_host: str = '0.0.0.0', enable_mdns: bool = True):
        self._bind_host = bind_host
        self._preferred_port = port
        self._enable_mdns = enable_mdns
        self._lock = threading.Lock()
        self._apps: dict[str, dict] = {}
        self._mdns_entries: dict[str, tuple] = {}
        self._server: _DomainHTTPServer | None = None
        self._thread: threading.Thread | None = None
        self.last_error: str | None = None

    @property
    def port(self) -> int:
        with self._lock:
            return self._server.server_port if self._server else self._preferred_port

    @property
    def listening(self) -> bool:
        with self._lock:
            return self._server is not None

    def ensure_started(self) -> bool:
        with self._lock:
            if self._server is not None:
                return True
            for candidate_port in (self._preferred_port, 0):
                try:
                    srv = _DomainHTTPServer(self._bind_host, candidate_port, self)
                    thread = threading.Thread(target=srv.serve_forever, name='pasadhi-domain-gw', daemon=True)
                    thread.start()
                    self._server = srv
                    self._thread = thread
                    self.last_error = None
                    return True
                except OSError as exc:
                    self.last_error = str(exc)
            return False

    def register_app(self, slug: str, *, name: str = '', target_host: str = '127.0.0.1', target_port: int = 8000, protocol: str = 'http') -> dict:
        clean_slug = normalize_app_slug(slug)
        host, port = validate_local_target(target_host, target_port)
        clean_proto = 'tcp' if str(protocol).lower() == 'tcp' else 'http'
        record = {
            'slug': clean_slug,
            'name': (name or clean_slug).strip()[:60] or clean_slug,
            'domain': f'{clean_slug}{DOMAIN_SUFFIX}',
            'target_host': host,
            'target_port': port,
            'protocol': clean_proto,
            'created_at': int(time.time()),
        }
        with self._lock:
            if clean_slug not in self._apps and len(self._apps) >= MAX_LOCAL_APPS:
                raise ValueError(f'ลงทะเบียน Local Domain ได้สูงสุด {MAX_LOCAL_APPS} แอปต่อเครื่อง')
            self._apps[clean_slug] = record
        self.ensure_started()
        if self._enable_mdns:
            self._announce_mdns(record)
        return self._decorate(record)

    def unregister_app(self, slug: str) -> bool:
        clean_slug = normalize_app_slug(slug)
        with self._lock:
            existed = self._apps.pop(clean_slug, None) is not None
            mdns_entry = self._mdns_entries.pop(clean_slug, None)
        if mdns_entry is not None:
            zc, info = mdns_entry
            try:
                zc.unregister_service(info)
            except Exception:
                pass
            try:
                zc.close()
            except Exception:
                pass
        return existed

    def get_app(self, slug: str) -> dict | None:
        with self._lock:
            item = self._apps.get(slug)
            return dict(item) if item else None

    def resolve_domain(self, hostname: str) -> tuple[str, int] | None:
        host = (hostname or '').strip().lower().rstrip('.')
        if not host.endswith(DOMAIN_SUFFIX):
            return None
        slug = host[:-len(DOMAIN_SUFFIX)]
        app = self.get_app(slug)
        if app is None:
            return None
        return app['target_host'], int(app['target_port'])

    def _decorate(self, record: dict) -> dict:
        lan_ip = work_groups.primary_lan_ip()
        gw_port = self.port
        return {
            **record,
            'gateway_port': gw_port,
            'lan_ip': lan_ip,
            'domain_url': f"http://{record['domain']}:{gw_port}/",
            'lan_url': f"http://{lan_ip}:{gw_port}/app/{record['slug']}/",
            'tcp_endpoint': f"{lan_ip if record['target_host'] == '127.0.0.1' else record['target_host']}:{record['target_port']}",
            'direct_url': f"http://{lan_ip if record['target_host'] == '127.0.0.1' else record['target_host']}:{record['target_port']}/",
        }

    def list_apps(self) -> list[dict]:
        with self._lock:
            items = [dict(v) for v in self._apps.values()]
        items.sort(key=lambda item: item['slug'])
        return [self._decorate(item) for item in items]

    def status(self) -> dict:
        lan_ip = work_groups.primary_lan_ip()
        gw_port = self.port
        return {
            'listening': self.listening,
            'gateway_port': gw_port,
            'lan_ip': lan_ip,
            'portal_url': f'http://{lan_ip}:{gw_port}/',
            'suffix': DOMAIN_SUFFIX,
            'error': self.last_error,
            'apps': self.list_apps(),
        }

    def _announce_mdns(self, record: dict) -> None:
        try:
            from zeroconf import IPVersion, ServiceInfo, Zeroconf

            addrs = list(mdns.lan_addresses())
            if not addrs:
                return
            slug = record['slug']
            with self._lock:
                old = self._mdns_entries.pop(slug, None)
            if old is not None:
                try:
                    old[0].unregister_service(old[1])
                    old[0].close()
                except Exception:
                    pass
            zc = Zeroconf(interfaces=addrs, ip_version=IPVersion.V4Only)
            info = ServiceInfo(
                '_http._tcp.local.',
                f'{slug}._http._tcp.local.',
                parsed_addresses=addrs,
                port=self.port,
                server=f'{slug}{DOMAIN_SUFFIX}.',
                host_ttl=60,
                other_ttl=60,
                properties={'pasadhi_app': slug, 'target_port': str(record['target_port'])},
            )
            zc.register_service(info, allow_name_change=True)
            with self._lock:
                self._mdns_entries[slug] = (zc, info)
        except Exception:
            pass

    def close(self) -> None:
        with self._lock:
            srv = self._server
            thread = self._thread
            self._server = None
            self._thread = None
            mdns_items = list(self._mdns_entries.values())
            self._mdns_entries.clear()
        for zc, info in mdns_items:
            try:
                zc.unregister_service(info)
                zc.close()
            except Exception:
                pass
        if srv is not None:
            try:
                srv.shutdown()
                srv.server_close()
            except OSError:
                pass
        if thread is not None and thread.is_alive():
            thread.join(timeout=1.5)
