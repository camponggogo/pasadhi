"""Create and announce PASADHI PQC groups over the local LAN (mDNS + UDP broadcast).

Announcements are inventory only (never auto-trust remote code or public IPs).
Peers on the same private LAN subnet discover announced groups via mDNS
(_pasadhi-group._tcp.local.) and/or UDP broadcast probe (port 45871).
"""
from __future__ import annotations

from hashlib import sha256
import ipaddress
import json
import os
from pathlib import Path
import re
import socket
import tempfile
import threading
import time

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
        with lock:
            if entry['id'] in found or len(found) < 64:
                merged = dict(entry)
                existing_via = set(found.get(entry['id'], {}).get('via', []))
                existing_via.add(via)
                merged['via'] = sorted(existing_via)
                found[entry['id']] = merged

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
