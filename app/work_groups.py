"""Create and announce PASADHI PQC groups over the local LAN (mDNS + UDP broadcast).

Announcements are inventory only (never auto-trust remote code or public IPs).
Peers on the same private LAN subnet discover announced groups via mDNS
(_pasadhi-group._tcp.local.) and/or UDP broadcast probe (port 45871).
"""
from __future__ import annotations

from hashlib import sha256
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import ipaddress
import json
import os
from pathlib import Path
import re
import socket
import tempfile
import threading
import time
from urllib.parse import parse_qs, urlsplit
from urllib.request import Request, urlopen

from . import discovery, mdns

GROUP_SERVICE_TYPE = '_pasadhi-group._tcp.local.'
UDP_DISCOVERY_PORT = 45871
UDP_PROBE_MAGIC = b'PASADHI_GROUP_DISCOVER_V1'
GROUP_SCHEMA = 'pasadhi.group.v1'
SLUG_RE = re.compile(r'^[a-z0-9][a-z0-9_-]{0,39}$')
RESERVED_SLUGS = {'default', 'none'}


def normalize_slug(raw: str) -> str:
    """Validate or normalize a group name into a safe filesystem & DNS-SD slug."""
    if not isinstance(raw, str):
        raise ValueError('ระบุชื่อกลุ่มที่ถูกต้อง')
    text = raw.strip()
    if not text:
        raise ValueError('กรุณากรอกชื่อกลุ่มก่อนสร้าง')
    candidate = re.sub(r'[^a-z0-9_-]+', '-', text.lower()).strip('-_')
    if not candidate:
        # Non-ASCII names (e.g. Thai-only) derive a deterministic safe ASCII slug.
        candidate = 'grp-' + sha256(text.encode('utf-8')).hexdigest()[:8]
    candidate = candidate[:40].rstrip('-_')
    if not SLUG_RE.fullmatch(candidate) or candidate in RESERVED_SLUGS:
        raise ValueError('ชื่อกลุ่มต้องขึ้นต้นด้วยตัวอักษรหรือตัวเลข (a-z, 0-9, -, _) และต้องไม่เป็น default หรือ none')
    return candidate


def validate_port(port) -> int:
    if isinstance(port, bool) or not isinstance(port, int) or not 1024 <= port <= 65535:
        raise ValueError('พอร์ต Coordinator ต้องอยู่ระหว่าง 1024 ถึง 65535')
    return port


def validate_lan_ip(raw_ip: str, networks=None) -> str:
    """Verify the announced IP is a private RFC1918 IPv4 address (no loopback/link-local/public)."""
    try:
        addr = ipaddress.ip_address(str(raw_ip).strip())
    except ValueError as error:
        raise ValueError('ที่อยู่ IP ของกลุ่มไม่ถูกต้อง') from error
    if addr.version != 4 or not addr.is_private or addr.is_loopback or addr.is_link_local or addr.is_multicast:
        raise ValueError('อนุญาตเฉพาะ IP เครือข่ายภายใน (LAN) เท่านั้น')
    if networks:
        if not any(addr in net and addr not in (net.network_address, net.broadcast_address) for net in networks):
            raise ValueError('IP ของกลุ่มอยู่นอกซับเน็ต LAN ปัจจุบัน')
    return str(addr)


def primary_lan_ip() -> str:
    """Return the first active private IPv4 address on this machine, or 127.0.0.1 if offline."""
    try:
        addrs = mdns.lan_addresses()
        if addrs:
            return addrs[0]
    except Exception:
        pass
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(('10.255.255.255', 1))
            candidate = sock.getsockname()[0]
            addr = ipaddress.ip_address(candidate)
            if addr.version == 4 and addr.is_private and not addr.is_loopback:
                return str(addr)
    except OSError:
        pass
    return '127.0.0.1'


def host_coordinator_id() -> str:
    raw = socket.gethostname() or 'host'
    slug = re.sub(r'[^a-z0-9_-]+', '-', raw.lower()).strip('-_')[:40] or 'host'
    return f'coordinator:{slug}'


def group_fingerprint(slug: str, coordinator_id: str) -> str:
    digest = sha256(f'{slug}:{coordinator_id}'.encode('utf-8')).hexdigest()[:16]
    return f'grp_{digest}'


def save_group_profile(config_dir: Path, slug: str, profile: dict) -> Path:
    """Atomically write a group JSON profile under <config_dir>/pqc-groups/<slug>.json."""
    if not SLUG_RE.fullmatch(slug) or slug in RESERVED_SLUGS:
        raise ValueError('ชื่อกลุ่มไม่ถูกต้อง')
    folder = config_dir / 'pqc-groups'
    if folder.is_symlink():
        raise ValueError('โฟลเดอร์ pqc-groups ต้องเป็นโฟลเดอร์จริงบนเครื่อง')
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    target = folder / f'{slug}.json'
    if target.is_symlink():
        raise ValueError('ไฟล์โปรไฟล์กลุ่มต้องไม่เป็นลิงก์')
    with tempfile.NamedTemporaryFile(dir=folder, delete=False, mode='w', encoding='utf-8') as handle:
        temp_path = Path(handle.name)
        json.dump(profile, handle, ensure_ascii=False, indent=2)
    try:
        try:
            os.chmod(temp_path, 0o600)
        except OSError:
            pass
        os.replace(temp_path, target)
    finally:
        temp_path.unlink(missing_ok=True)
    return target


def load_group_profile(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def parse_announcement(raw: dict, sender_ip: str | None = None, networks=None) -> dict | None:
    """Validate an incoming LAN group announcement (returns normalized dict or None)."""
    if not isinstance(raw, dict):
        return None
    if raw.get('schema') != GROUP_SCHEMA:
        return None
    group = raw.get('group')
    if not isinstance(group, str) or not SLUG_RE.fullmatch(group) or group in RESERVED_SLUGS:
        return None
    try:
        port = validate_port(int(raw.get('port', 0)))
    except (ValueError, TypeError):
        return None
    raw_host = raw.get('host') or sender_ip or ''
    try:
        host = validate_lan_ip(raw_host, networks=networks)
    except ValueError:
        return None
    if sender_ip:
        try:
            sender_checked = validate_lan_ip(sender_ip, networks=networks)
            if sender_checked != host:
                host = sender_checked
        except ValueError:
            return None
    label = str(raw.get('label') or group).strip()[:60] or group
    coordinator = str(raw.get('coordinator') or f'coordinator:{group}').strip()[:80]
    pqc = str(raw.get('pqc') or 'TLS1.3-X25519MLKEM768').strip()[:40]
    fingerprint = str(raw.get('fingerprint') or group_fingerprint(group, coordinator)).strip()[:32]
    return {
        'id': group,
        'label': label,
        'coordinator': coordinator,
        'host': host,
        'port': port,
        'url': f'https://{host}:{port}',
        'pqc': pqc,
        'fingerprint': fingerprint,
    }


def _broadcast_targets() -> list[str]:
    targets = {'255.255.255.255'}
    try:
        for net in discovery.local_networks():
            targets.add(str(net.broadcast_address))
    except Exception:
        pass
    return sorted(targets)


class GroupBroadcaster:
    """Broadcasts locally created PASADHI groups to the LAN via mDNS + UDP responder."""

    def __init__(self, udp_port: int = UDP_DISCOVERY_PORT, enable_mdns: bool = True, enable_udp: bool = True):
        self.udp_port = udp_port
        self.enable_mdns = enable_mdns
        self.enable_udp = enable_udp
        self._lock = threading.Lock()
        self._groups: dict[str, dict] = {}
        self._mdns_entries: dict[str, tuple] = {}
        self._udp_sock: socket.socket | None = None
        self._udp_thread: threading.Thread | None = None
        self._stop = threading.Event()
        self.last_error: str | None = None

    def active_groups(self) -> list[dict]:
        with self._lock:
            return [dict(item) for item in self._groups.values()]

    def announce(self, record: dict) -> dict:
        """Start broadcasting a validated group record on the LAN."""
        slug = record['id']
        payload = {
            'schema': GROUP_SCHEMA,
            'group': slug,
            'label': record.get('label', slug),
            'coordinator': record['coordinator'],
            'host': record['host'],
            'port': int(record['port']),
            'pqc': record.get('pqc', 'TLS1.3-X25519MLKEM768'),
            'fingerprint': record['fingerprint'],
        }
        with self._lock:
            self._groups[slug] = dict(record)
        methods = []
        if self.enable_mdns and self._register_mdns(slug, payload):
            methods.append('mdns')
        if self.enable_udp:
            self._ensure_udp_responder()
            if self._send_udp_beacon(payload):
                methods.append('udp')
        result = dict(record)
        result['broadcast_methods'] = methods
        return result

    def unannounce(self, slug: str) -> bool:
        with self._lock:
            existed = self._groups.pop(slug, None) is not None
            mdns_entry = self._mdns_entries.pop(slug, None)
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

    def close(self) -> None:
        self._stop.set()
        with self._lock:
            slugs = list(self._groups.keys())
        for slug in slugs:
            self.unannounce(slug)
        sock = self._udp_sock
        self._udp_sock = None
        if sock is not None:
            try:
                sock.close()
            except OSError:
                pass
        if self._udp_thread is not None and self._udp_thread.is_alive():
            self._udp_thread.join(timeout=1.5)

    def _register_mdns(self, slug: str, payload: dict) -> bool:
        try:
            from zeroconf import IPVersion, ServiceInfo, Zeroconf
            addrs = list(mdns.lan_addresses())
            if not addrs:
                return False
            self.unannounce_mdns_only(slug)
            zc = Zeroconf(interfaces=addrs, ip_version=IPVersion.V4Only)
            props = {
                'schema': GROUP_SCHEMA,
                'group': slug,
                'label': payload['label'],
                'coordinator': payload['coordinator'],
                'host': addrs[0],
                'port': str(payload['port']),
                'pqc': payload['pqc'],
                'fingerprint': payload['fingerprint'],
            }
            info = ServiceInfo(
                GROUP_SERVICE_TYPE,
                f'{slug}.{GROUP_SERVICE_TYPE}',
                parsed_addresses=addrs,
                port=int(payload['port']),
                server=f'pasadhi-grp-{slug}.local.',
                host_ttl=60,
                other_ttl=60,
                properties=props,
            )
            zc.register_service(info, allow_name_change=True)
            with self._lock:
                self._mdns_entries[slug] = (zc, info)
            return True
        except Exception as error:
            self.last_error = f'{type(error).__name__}: {error}'
            return False

    def unannounce_mdns_only(self, slug: str) -> None:
        with self._lock:
            mdns_entry = self._mdns_entries.pop(slug, None)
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

    def _ensure_udp_responder(self) -> None:
        with self._lock:
            if self._udp_thread is not None and self._udp_thread.is_alive():
                return
            self._stop.clear()
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            try:
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                if hasattr(socket, 'SO_REUSEPORT'):
                    try:
                        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
                    except OSError:
                        pass
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
                sock.bind(('', self.udp_port))
                sock.settimeout(0.5)
                self._udp_sock = sock
            except OSError as error:
                sock.close()
                self.last_error = str(error)
                return
            self._udp_thread = threading.Thread(target=self._udp_loop, name='pasadhi-group-udp', daemon=True)
            self._udp_thread.start()

    def _udp_loop(self) -> None:
        while not self._stop.is_set():
            sock = self._udp_sock
            if sock is None:
                break
            try:
                packet, addr = sock.recvfrom(1024)
            except socket.timeout:
                continue
            except OSError:
                break
            if packet.strip() != UDP_PROBE_MAGIC:
                continue
            with self._lock:
                items = list(self._groups.values())
            for item in items:
                reply = json.dumps({
                    'schema': GROUP_SCHEMA,
                    'group': item['id'],
                    'label': item.get('label', item['id']),
                    'coordinator': item['coordinator'],
                    'host': item['host'],
                    'port': int(item['port']),
                    'pqc': item.get('pqc', 'TLS1.3-X25519MLKEM768'),
                    'fingerprint': item['fingerprint'],
                }, ensure_ascii=False).encode('utf-8')
                try:
                    sock.sendto(reply, addr)
                except OSError:
                    pass

    def _send_udp_beacon(self, payload: dict) -> bool:
        encoded = json.dumps(payload, ensure_ascii=False).encode('utf-8')
        sent = False
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
                for target in _broadcast_targets():
                    try:
                        sock.sendto(encoded, (target, self.udp_port))
                        sent = True
                    except OSError:
                        continue
        except OSError:
            return False
        return sent


def discover_lan_groups(timeout: float = 1.2, udp_port: int = UDP_DISCOVERY_PORT,
                        use_mdns: bool = True, use_udp: bool = True,
                        networks=None) -> list[dict]:
    """Actively scan the local LAN for announced PASADHI groups via mDNS + UDP."""
    found: dict[str, dict] = {}
    lock = threading.Lock()
    nets = discovery.local_networks() if networks is None else networks

    def record_entry(entry: dict | None, via: str) -> None:
        if entry is None:
            return
        key = (entry['id'], entry['host'], int(entry['port']))
        with lock:
            merged = dict(entry)
            existing_via = set(found.get(key, {}).get('via', []))
            existing_via.add(via)
            merged['via'] = sorted(existing_via)
            found[key] = merged

    threads = []
    if use_mdns:
        def scan_mdns():
            zc = None
            try:
                from zeroconf import IPVersion, ServiceBrowser, Zeroconf
                addrs = list(mdns.lan_addresses())
                if not addrs:
                    return
                zc = Zeroconf(interfaces=addrs, ip_version=IPVersion.V4Only)

                class Listener:
                    def add_service(self, zc_obj, service_type, name):
                        self.update_service(zc_obj, service_type, name)

                    def update_service(self, zc_obj, service_type, name):
                        info = zc_obj.get_service_info(service_type, name, timeout=500)
                        if info is None:
                            return
                        props = {}
                        for k, v in (info.properties or {}).items():
                            try:
                                key = k.decode('utf-8') if isinstance(k, bytes) else str(k)
                                val = v.decode('utf-8') if isinstance(v, bytes) else str(v)
                                props[key] = val
                            except UnicodeError:
                                continue
                        parsed_addrs = info.parsed_addresses()
                        if parsed_addrs and 'host' not in props:
                            props['host'] = parsed_addrs[0]
                        if info.port and 'port' not in props:
                            props['port'] = info.port
                        record_entry(parse_announcement(props, networks=nets), 'mdns')

                    def remove_service(self, zc_obj, service_type, name):
                        pass

                ServiceBrowser(zc, GROUP_SERVICE_TYPE, listener=Listener())
                time.sleep(timeout)
            except Exception:
                pass
            finally:
                if zc is not None:
                    try:
                        zc.close()
                    except Exception:
                        pass

        t_mdns = threading.Thread(target=scan_mdns, daemon=True)
        t_mdns.start()
        threads.append(t_mdns)

    if use_udp:
        def scan_udp():
            deadline = time.monotonic() + timeout
            try:
                with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
                    sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
                    sock.bind(('', 0))
                    sock.settimeout(0.2)
                    for target in _broadcast_targets():
                        try:
                            sock.sendto(UDP_PROBE_MAGIC, (target, udp_port))
                        except OSError:
                            continue
                    while time.monotonic() < deadline:
                        try:
                            data, sender = sock.recvfrom(1024)
                        except socket.timeout:
                            continue
                        except OSError:
                            break
                        try:
                            decoded = json.loads(data.decode('utf-8'))
                        except (UnicodeError, ValueError):
                            continue
                        record_entry(parse_announcement(decoded, sender_ip=sender[0], networks=nets), 'udp')
            except OSError:
                pass

        t_udp = threading.Thread(target=scan_udp, daemon=True)
        t_udp.start()
        threads.append(t_udp)

    for thread in threads:
        thread.join(timeout=timeout + 1.0)

    return [found[key] for key in sorted(found)]


LAN_FLEET_SCHEMA = 'pasadhi.lan.fleet.v1'
PEER_ONLINE_TTL = 35.0
PEER_PRUNE_TTL = 180.0
MAX_LAN_WORKERS = None  # Unlimited machines per group


def _is_lan_or_loopback(raw_ip: str) -> bool:
    try:
        addr = ipaddress.ip_address(str(raw_ip).strip())
    except ValueError:
        return False
    return addr.version == 4 and (addr.is_private or addr.is_loopback) and not addr.is_link_local and not addr.is_multicast


def _sanitize_offered(raw: dict) -> dict:
    if not isinstance(raw, dict):
        raw = {}

    def num(key, hi):
        try:
            v = float(raw.get(key, 0) or 0)
            return round(max(0.0, min(hi, v)), 2)
        except (ValueError, TypeError):
            return 0.0

    return {
        'cpu_cores': num('cpu_cores', 1024.0),
        'ram_gib': num('ram_gib', 16384.0),
        'gpu_vram_gib': num('gpu_vram_gib', 4096.0),
        'disk_gib': num('disk_gib', 1048576.0),
    }


class _LanHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True

    def __init__(self, bind_host: str, port: int, controller: 'LanGroupServer'):
        self.controller = controller
        super().__init__((bind_host, port), _LanGroupHandler)

    def get_request(self):
        conn, addr = super().get_request()
        conn.settimeout(8)
        return conn, addr


class _LanGroupHandler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _send_json(self, code: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def _guard_lan(self) -> bool:
        client_ip = self.client_address[0] if self.client_address else ''
        if not _is_lan_or_loopback(client_ip):
            self._send_json(403, {'error': 'LAN peers only'})
            return False
        return True

    def do_GET(self):
        if not self._guard_lan():
            return
        parsed = urlsplit(self.path)
        ctrl = self.server.controller
        if parsed.path == '/v1/lan/health':
            self._send_json(200, {'ok': True, 'schema': LAN_FLEET_SCHEMA, 'groups': ctrl.hosted_group_ids()})
            return
        if parsed.path == '/v1/lan/fleet':
            qs = parse_qs(parsed.query)
            group = (qs.get('group') or [''])[0].strip()
            data = ctrl.fleet_snapshot(group)
            if data is None:
                self._send_json(404, {'error': 'Group not hosted on this coordinator'})
                return
            self._send_json(200, data)
            return
        if parsed.path == '/v1/lan/disk-requests':
            qs = parse_qs(parsed.query)
            group = (qs.get('group') or [''])[0].strip()
            self._send_json(200, {'requests': ctrl.list_disk_requests(group)})
            return
        self._send_json(404, {'error': 'Not found'})

    def do_POST(self):
        if not self._guard_lan():
            return
        parsed = urlsplit(self.path)
        if parsed.path not in {'/v1/lan/heartbeat', '/v1/lan/disk-expand-request', '/v1/lan/disk-expand-approve'}:
            self._send_json(404, {'error': 'Not found'})
            return
        try:
            length = int(self.headers.get('Content-Length') or '0')
            if not 0 < length <= 16384:
                raise ValueError('Invalid body length')
            payload = json.loads(self.rfile.read(length).decode('utf-8'))
            if not isinstance(payload, dict):
                raise ValueError('Expected JSON object')
            peer_ip = self.client_address[0]
            if parsed.path == '/v1/lan/heartbeat':
                result = self.server.controller.record_heartbeat(payload, peer_ip)
            elif parsed.path == '/v1/lan/disk-expand-request':
                result = self.server.controller.record_disk_expand_request(payload, peer_ip)
            else:
                result = self.server.controller.approve_disk_expand_request(payload, peer_ip)
            self._send_json(200, result)
        except (ValueError, UnicodeError, OSError) as error:
            self._send_json(400, {'error': str(error)})


class LanGroupServer:
    """Real TCP/HTTP LAN Coordinator listener so peers can connect (telnet/HTTP) and exchange heartbeats."""

    def __init__(self, local_worker_provider=None, bind_host: str = '0.0.0.0'):
        self._local_worker_provider = local_worker_provider
        self._bind_host = bind_host
        self._lock = threading.Lock()
        self._groups: dict[str, dict] = {}
        self._peers: dict[str, dict[str, dict]] = {}
        self._disk_requests: dict[str, list[dict]] = {}
        self._servers: dict[int, tuple[_LanHTTPServer, threading.Thread]] = {}
        self.last_error: str | None = None

    def hosted_group_ids(self) -> list[str]:
        with self._lock:
            return sorted(self._groups.keys())

    def listening_port(self, slug: str) -> int | None:
        with self._lock:
            meta = self._groups.get(slug)
            if not meta:
                return None
            port = int(meta['port'])
            entry = self._servers.get(port)
            return entry[0].server_port if entry else None

    def register_group(self, record: dict) -> dict:
        slug = record['id']
        port = validate_port(int(record['port']))
        with self._lock:
            self._groups[slug] = dict(record)
            self._peers.setdefault(slug, {})
            existing = self._servers.get(port)
        listening = existing is not None
        actual_port = existing[0].server_port if existing else port
        if not listening:
            try:
                srv = _LanHTTPServer(self._bind_host, port, self)
                actual_port = srv.server_port
                thread = threading.Thread(target=srv.serve_forever, name=f'pasadhi-lan-{actual_port}', daemon=True)
                thread.start()
                with self._lock:
                    self._servers[port] = (srv, thread)
                listening = True
                self.last_error = None
            except OSError as error:
                self.last_error = f'ไม่สามารถเปิดพอร์ต TCP {port} ได้ ({error})'
                listening = False
        return {'listening': listening, 'port': actual_port, 'error': self.last_error}

    def unregister_group(self, slug: str) -> None:
        to_close = None
        with self._lock:
            meta = self._groups.pop(slug, None)
            self._peers.pop(slug, None)
            if meta is not None:
                port = int(meta['port'])
                still_used = any(int(item['port']) == port for item in self._groups.values())
                if not still_used:
                    to_close = self._servers.pop(port, None)
        if to_close is not None:
            srv, thread = to_close
            try:
                srv.shutdown()
                srv.server_close()
            except OSError:
                pass
            thread.join(timeout=1.5)

    def record_heartbeat(self, payload: dict, peer_ip: str) -> dict:
        group = str(payload.get('group') or '').strip()
        if not SLUG_RE.fullmatch(group):
            raise ValueError('Invalid group slug')
        raw_worker = str(payload.get('worker_id') or '').strip()
        if not raw_worker or len(raw_worker) > 80:
            raise ValueError('Invalid worker_id')
        worker_id = re.sub(r'[^A-Za-z0-9:._ -]+', '', raw_worker)[:80] or f'worker:{peer_ip}'
        offered = _sanitize_offered(payload.get('offered') or {})
        now = time.monotonic()
        with self._lock:
            if group not in self._groups:
                raise ValueError('Unknown group on this coordinator')
            bucket = self._peers.setdefault(group, {})
            stale = [k for k, v in bucket.items() if now - v['seen_at'] > PEER_PRUNE_TTL]
            for k in stale:
                bucket.pop(k, None)
            peer_key = f'{worker_id}@{peer_ip}'
            bucket[peer_key] = {
                'id': worker_id,
                'host': peer_ip,
                'offered': offered,
                'seen_at': now,
            }
            online_count = sum(1 for item in bucket.values() if now - item['seen_at'] <= PEER_ONLINE_TTL)
        return {'ok': True, 'group': group, 'workers_online': online_count + 1}

    def record_disk_expand_request(self, payload: dict, peer_ip: str) -> dict:
        group = str(payload.get('group') or '').strip()
        if not SLUG_RE.fullmatch(group):
            raise ValueError('Invalid group slug')
        needed_gib = round(max(0.06, min(1048576.0, float(payload.get('needed_gib', 0) or 0))), 2)
        req_id = 'dreq_' + sha256(f'{group}:{peer_ip}:{needed_gib}:{time.time()}'.encode()).hexdigest()[:10]
        record = {
            'id': req_id,
            'group': group,
            'requester': str(payload.get('requester') or f'worker:{peer_ip}')[:80],
            'host': peer_ip,
            'needed_gib': needed_gib,
            'operation': str(payload.get('operation') or 'shrink')[:20],
            'status': 'pending',
            'approved_by': [],
            'created_at': int(time.time()),
        }
        with self._lock:
            items = self._disk_requests.setdefault(group, [])
            items.append(record)
            self._disk_requests[group] = items[-40:]
        return record

    def list_disk_requests(self, group: str = '') -> list[dict]:
        with self._lock:
            if group:
                return [dict(item) for item in self._disk_requests.get(group, [])]
            out = []
            for items in self._disk_requests.values():
                out.extend(dict(item) for item in items)
            return out[-40:]

    def approve_disk_expand_request(self, payload: dict, peer_ip: str) -> dict:
        req_id = str(payload.get('id') or '').strip()
        approver = str(payload.get('approver') or f'worker:{peer_ip}')[:80]
        added_gib = round(max(0.0, min(1048576.0, float(payload.get('added_gib', 0) or 0))), 2)
        with self._lock:
            for items in self._disk_requests.values():
                for item in items:
                    if item['id'] == req_id:
                        item['status'] = 'approved'
                        item['approved_by'].append({'approver': approver, 'host': peer_ip, 'added_gib': added_gib, 'at': int(time.time())})
                        return dict(item)
        raise ValueError('ไม่พบคำขออนุมัติขยาย Disk ที่ระบุ')

    def fleet_snapshot(self, group: str) -> dict | None:
        now = time.monotonic()
        with self._lock:
            meta = self._groups.get(group)
            if meta is None:
                return None
            meta_copy = dict(meta)
            bucket = self._peers.setdefault(group, {})
            stale = [k for k, v in bucket.items() if now - v['seen_at'] > PEER_PRUNE_TTL]
            for k in stale:
                bucket.pop(k, None)
            peers_copy = [dict(v) for v in bucket.values()]

        workers = []
        local_id = host_coordinator_id().replace('coordinator:', 'worker:', 1)
        if self._local_worker_provider is not None:
            try:
                local_res = self._local_worker_provider()
            except Exception:
                local_res = {'offered': {'cpu_cores': 0, 'ram_gib': 0, 'gpu_vram_gib': 0, 'disk_gib': 0}}
            workers.append({
                'id': f'{local_id} ({meta_copy.get("host", "local")})',
                'host': meta_copy.get('host', ''),
                'online': True,
                'resource': local_res,
            })

        for peer in sorted(peers_copy, key=lambda item: (item['id'], item['host'])):
            if peer['id'] == local_id and peer['host'] in (meta_copy.get('host', ''), '127.0.0.1'):
                continue
            online = (now - peer['seen_at']) <= PEER_ONLINE_TTL
            workers.append({
                'id': f'{peer["id"]} ({peer["host"]})',
                'host': peer['host'],
                'online': online,
                'resource': {'offered': peer['offered']},
            })

        return {
            'schema': LAN_FLEET_SCHEMA,
            'configured': True,
            'mode': 'lan-group',
            'group': group,
            'label': meta_copy.get('label', group),
            'coordinator': meta_copy.get('coordinator', f'coordinator:{group}'),
            'coordinator_url': f'http://{meta_copy.get("host", "")}:{meta_copy.get("port", 9443)}',
            'fingerprint': meta_copy.get('fingerprint', ''),
            'pqc': meta_copy.get('pqc', 'TLS1.3-X25519MLKEM768'),
            'workers': workers,
            'compute': False,
        }

    def close(self) -> None:
        with self._lock:
            servers = list(self._servers.values())
            self._servers.clear()
            self._groups.clear()
            self._peers.clear()
        for srv, thread in servers:
            try:
                srv.shutdown()
                srv.server_close()
            except OSError:
                pass
            thread.join(timeout=1.5)


def send_lan_heartbeat(host: str, port: int, *, group: str, worker_id: str, offered: dict,
                       timeout: float = 2.5, allow_loopback: bool = False) -> dict:
    if allow_loopback:
        if not _is_lan_or_loopback(host):
            raise ValueError('อนุญาตเฉพาะ IP เครือข่าย LAN เท่านั้น')
    else:
        host = validate_lan_ip(host)
    port = validate_port(int(port))
    body = json.dumps({
        'group': group,
        'worker_id': worker_id,
        'offered': _sanitize_offered(offered),
    }, ensure_ascii=False).encode('utf-8')
    req = Request(
        f'http://{host}:{port}/v1/lan/heartbeat',
        data=body,
        headers={'Content-Type': 'application/json', 'User-Agent': 'PASADHI-LAN-Worker'},
        method='POST',
    )
    with urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read(65536).decode('utf-8'))


def fetch_lan_fleet(host: str, port: int, group: str, *, timeout: float = 2.5, allow_loopback: bool = False) -> dict:
    if allow_loopback:
        if not _is_lan_or_loopback(host):
            raise ValueError('อนุญาตเฉพาะ IP เครือข่าย LAN เท่านั้น')
    else:
        host = validate_lan_ip(host)
    port = validate_port(int(port))
    if not SLUG_RE.fullmatch(group):
        raise ValueError('ชื่อกลุ่มไม่ถูกต้อง')
    req = Request(
        f'http://{host}:{port}/v1/lan/fleet?group={group}',
        headers={'User-Agent': 'PASADHI-LAN-Client'},
        method='GET',
    )
    with urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read(16 * 1024 * 1024).decode('utf-8'))
    if not isinstance(data, dict) or data.get('schema') != LAN_FLEET_SCHEMA:
        raise ValueError('รูปแบบข้อมูล LAN Coordinator ไม่ถูกต้อง')
    return data


class LanHeartbeatRunner:
    """Background worker heartbeat sender for a joined remote LAN group."""

    def __init__(self, resource_provider):
        self._resource_provider = resource_provider
        self._lock = threading.Lock()
        self._target: tuple[str, int, str] | None = None
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self.last_error: str | None = None

    def set_target(self, host: str, port: int, group: str) -> None:
        with self._lock:
            self._target = (host, int(port), group)
            if self._thread is None or not self._thread.is_alive():
                self._stop.clear()
                self._thread = threading.Thread(target=self._loop, name='pasadhi-lan-hb', daemon=True)
                self._thread.start()
        # Send one immediate heartbeat right away so both machines see each other in < 1s.
        self.beat_once()

    def clear_target(self) -> None:
        with self._lock:
            self._target = None

    def beat_once(self) -> bool:
        with self._lock:
            target = self._target
        if target is None:
            return False
        host, port, group = target
        try:
            res = self._resource_provider()
            offered = res.get('offered', {}) if isinstance(res, dict) else {}
            worker_id = host_coordinator_id().replace('coordinator:', 'worker:', 1)
            send_lan_heartbeat(host, port, group=group, worker_id=worker_id, offered=offered, timeout=2.5)
            self.last_error = None
            return True
        except Exception as error:
            self.last_error = str(error)
            return False

    def _loop(self) -> None:
        while not self._stop.is_set():
            self._stop.wait(5.0)
            if self._stop.is_set():
                break
            with self._lock:
                active = self._target is not None
            if active:
                self.beat_once()

    def close(self) -> None:
        self._stop.set()
        self.clear_target()
        thread = self._thread
        if thread is not None and thread.is_alive():
            thread.join(timeout=1.5)
