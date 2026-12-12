"""Permission-gated Internal Browser for PASADHI Work.

Offline-first by default: only local PASADHI VPS domains/loopback/LAN URLs are reachable
unless the user explicitly grants Internet access (browser_permissions.internet_enabled).
Protects against SSRF to cloud metadata endpoints and never executes remote JS in the Work origin.
"""
from __future__ import annotations

from html.parser import HTMLParser
import ipaddress
import re
import socket
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

from . import DESKTOP_VERSION

MAX_PAGE_BYTES = 2 * 1024 * 1024
MAX_REDIRECTS = 5
FETCH_TIMEOUT = 15
ALLOWED_SCHEMES = {'http', 'https'}
LOCAL_DOMAIN_SUFFIX = '.pasadhi.local'


def _is_blocked_metadata_ip(addr) -> bool:
    if addr.is_link_local or addr.is_multicast or addr.is_unspecified:
        return True
    if addr.version == 4 and str(addr) == '169.254.169.254':
        return True
    return False


def _is_local_host(hostname: str) -> bool:
    host = (hostname or '').strip().lower().rstrip('.')
    if not host:
        return False
    if host in {'localhost', '127.0.0.1', '::1'} or host.endswith(LOCAL_DOMAIN_SUFFIX) or host.endswith('.local'):
        return True
    try:
        addr = ipaddress.ip_address(host)
        return addr.is_loopback or (addr.is_private and not _is_blocked_metadata_ip(addr))
    except ValueError:
        return False


def validate_browse_url(raw_url: str, *, internet_enabled: bool = False, allowed_domains=None) -> tuple[str, bool]:
    """Validate URL scheme, host, SSRF boundaries, and Internet permission.

    Returns (normalized_url, is_local).
    """
    if not isinstance(raw_url, str) or not raw_url.strip():
        raise ValueError('กรุณาระบุ URL ที่ต้องการเปิด')
    text = raw_url.strip()
    if len(text) > 2048 or any(ord(ch) < 32 for ch in text):
        raise ValueError('URL ไม่ถูกต้อง')
    if '://' not in text:
        # Default to http:// for local hosts/IPs, https:// for public domains.
        first_part = text.split('/', 1)[0].split(':', 1)[0]
        scheme = 'http://' if _is_local_host(first_part) else 'https://'
        text = scheme + text

    parsed = urlsplit(text)
    if parsed.scheme.lower() not in ALLOWED_SCHEMES:
        raise ValueError('รองรับเฉพาะโปรโตคอล http:// และ https:// เท่านั้น')
    if parsed.username or parsed.password:
        raise ValueError('ไม่อนุญาตให้ฝัง username/password ใน URL')
    host = (parsed.hostname or '').strip().lower()
    if not host:
        raise ValueError('URL ไม่มีชื่อโฮสต์')

    local = _is_local_host(host)
    if not local:
        if not internet_enabled:
            raise PermissionError(
                'Internal Browser ปิดการออกอินเทอร์เน็ตอยู่ — เปิดสวิตช์ "อนุญาตออกอินเทอร์เน็ต" ก่อนเข้าถึงเว็บไซต์ภายนอก '
                '(โดเมนภายใน *.pasadhi.local และ LAN IP เปิดได้ทันที)'
            )
        if allowed_domains:
            clean_allow = [str(d).strip().lower().lstrip('.') for d in allowed_domains if str(d).strip()]
            if clean_allow and not any(host == d or host.endswith('.' + d) for d in clean_allow):
                raise PermissionError(f'โดเมน {host} ไม่อยู่ในรายการที่อนุญาต')

    # Resolve IP addresses to guard against DNS rebinding / metadata SSRF.
    if not host.endswith(LOCAL_DOMAIN_SUFFIX):
        try:
            infos = socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == 'https' else 80), type=socket.SOCK_STREAM)
        except socket.gaierror as exc:
            raise ValueError(f'ไม่พบชื่อโฮสต์ {host} ({exc})') from None
        for info in infos:
            ip_str = info[4][0]
            try:
                addr = ipaddress.ip_address(ip_str)
            except ValueError:
                continue
            if _is_blocked_metadata_ip(addr):
                raise PermissionError(f'บล็อกการเชื่อมต่อไปยังที่อยู่ภายในระบบ {ip_str} เพื่อความปลอดภัย')
            if not local and (addr.is_private or addr.is_loopback):
                raise PermissionError(f'ไม่อนุญาตให้โดเมนภายนอกชี้กลับมายัง IP ภายใน ({ip_str})')
    return text, local


class _SafeHTMLReader(HTMLParser):
    """Extract readable title, clean text/markdown, and links without executing any remote scripts."""

    SKIP_TAGS = {'script', 'style', 'noscript', 'svg', 'iframe', 'object', 'embed', 'template'}
    BLOCK_TAGS = {'p', 'div', 'section', 'article', 'main', 'li', 'tr', 'br', 'hr', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'pre', 'blockquote'}

    def __init__(self, base_url: str):
        super().__init__(convert_charrefs=True)
        self.base_url = base_url
        self.title_parts = []
        self.in_title = False
        self.skip_depth = 0
        self.chunks = []
        self.links = []
        self._current_href = None
        self._current_link_text = []

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag in self.SKIP_TAGS:
            self.skip_depth += 1
            return
        if self.skip_depth > 0:
            return
        if tag == 'title':
            self.in_title = True
        elif tag in {'h1', 'h2', 'h3'}:
            prefix = '#' * int(tag[1])
            self.chunks.append(f'\n\n{prefix} ')
        elif tag == 'li':
            self.chunks.append('\n- ')
        elif tag in self.BLOCK_TAGS:
            self.chunks.append('\n')
        elif tag == 'a':
            attr_map = dict(attrs)
            href = (attr_map.get('href') or '').strip()
            if href and not href.lower().startswith(('javascript:', 'mailto:', 'tel:', '#')):
                self._current_href = urljoin(self.base_url, href)
                self._current_link_text = []

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in self.SKIP_TAGS:
            self.skip_depth = max(0, self.skip_depth - 1)
            return
        if self.skip_depth > 0:
            return
        if tag == 'title':
            self.in_title = False
        elif tag in {'h1', 'h2', 'h3', 'p', 'div', 'section', 'article', 'pre', 'blockquote'}:
            self.chunks.append('\n')
        elif tag == 'a' and self._current_href:
            label = re.sub(r'\s+', ' ', ''.join(self._current_link_text)).strip()
            if label and len(self.links) < 40:
                self.links.append({'text': label[:120], 'url': self._current_href})
            self._current_href = None
            self._current_link_text = []

    def handle_data(self, data):
        if self.skip_depth > 0:
            return
        if self.in_title:
            self.title_parts.append(data)
            return
        if self._current_href is not None:
            self._current_link_text.append(data)
        self.chunks.append(data)

    def result(self):
        title = re.sub(r'\s+', ' ', ''.join(self.title_parts)).strip()
        raw = ''.join(self.chunks)
        lines = [re.sub(r'[ \t]+', ' ', line).strip() for line in raw.splitlines()]
        out = []
        blank = 0
        for line in lines:
            if not line:
                blank += 1
                if blank <= 1:
                    out.append('')
            else:
                blank = 0
                out.append(line)
        return title, '\n'.join(out).strip(), self.links


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def fetch_page(raw_url: str, *, internet_enabled: bool = False, allowed_domains=None, local_resolver=None) -> dict:
    """Fetch a local or (permission-granted) internet web page safely and parse to readable Markdown."""
    current_url = raw_url
    opener = build_opener(ProxyHandler({}), _NoRedirect())
    for _ in range(MAX_REDIRECTS + 1):
        validated_url, is_local = validate_browse_url(
            current_url,
            internet_enabled=internet_enabled,
            allowed_domains=allowed_domains,
        )
        request_url = validated_url
        host_header = None
        parsed = urlsplit(validated_url)
        if local_resolver and (parsed.hostname or '').lower().endswith(LOCAL_DOMAIN_SUFFIX):
            resolved = local_resolver(parsed.hostname.lower())
            if resolved:
                target_host, target_port = resolved
                path_q = parsed.path or '/'
                if parsed.query:
                    path_q += '?' + parsed.query
                request_url = f'http://{target_host}:{target_port}{path_q}'
                host_header = parsed.netloc

        headers = {
            'User-Agent': f'PASADHI-Internal-Browser/{DESKTOP_VERSION}',
            'Accept': 'text/html,application/xhtml+xml,text/plain,application/json;q=0.9,*/*;q=0.5',
        }
        if host_header:
            headers['Host'] = host_header
        req = Request(request_url, headers=headers, method='GET')
        try:
            with opener.open(req, timeout=FETCH_TIMEOUT) as resp:
                status_code = getattr(resp, 'status', 200)
                content_type = resp.headers.get('Content-Type', 'text/html')
                body = resp.read(MAX_PAGE_BYTES + 1)
                if len(body) > MAX_PAGE_BYTES:
                    body = body[:MAX_PAGE_BYTES]
                return _format_response(validated_url, status_code, content_type, body, is_local=is_local)
        except HTTPError as err:
            if err.code in (301, 302, 303, 307, 308):
                location = err.headers.get('Location')
                if not location:
                    raise RuntimeError(f'HTTP {err.code} ไม่มีปลายทาง Redirect') from None
                current_url = urljoin(validated_url, location)
                continue
            detail = err.read(2048).decode('utf-8', 'replace')
            return {
                'url': validated_url,
                'status': err.code,
                'content_type': err.headers.get('Content-Type', 'text/plain'),
                'title': f'HTTP {err.code}',
                'content': detail[:4000] or f'HTTP Error {err.code}',
                'links': [],
                'is_local': is_local,
            }
        except URLError as err:
            raise RuntimeError(f'ไม่สามารถเชื่อมต่อ {validated_url} ({err.reason})') from None
    raise RuntimeError('มีการ Redirect มากเกินกำหนด')


def _format_response(url: str, status_code: int, content_type: str, body: bytes, *, is_local: bool) -> dict:
    ct_lower = (content_type or '').lower()
    text = body.decode('utf-8', 'replace')
    if 'html' in ct_lower or '<html' in text[:512].lower():
        parser = _SafeHTMLReader(url)
        parser.feed(text)
        title, content, links = parser.result()
        return {
            'url': url,
            'status': status_code,
            'content_type': content_type,
            'title': title or urlsplit(url).hostname or url,
            'content': content[:48000],
            'links': links,
            'is_local': is_local,
        }
    return {
        'url': url,
        'status': status_code,
        'content_type': content_type,
        'title': urlsplit(url).path.rsplit('/', 1)[-1] or urlsplit(url).hostname or url,
        'content': text[:48000],
        'links': [],
        'is_local': is_local,
    }
