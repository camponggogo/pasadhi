"""Cross-OS explicit disk & NAS reservation (Windows, Linux, macOS, Android)."""
import ctypes as c
import errno
import os
from pathlib import Path
import re
import shutil
import sys
from tempfile import TemporaryDirectory

try:
    import psutil
except ImportError:  # pragma: no cover - optional fallback when psutil is absent
    psutil = None

if sys.platform == 'win32':
    from ctypes import wintypes as w
else:  # pragma: no cover - non-Windows stubs for ctypes struct definitions
    w = None

MIB = 1024**2
MIN_RESERVE_BYTES = 64 * MIB
CHUNK_SIZE = 4 * MIB
MAX_STORAGE_PATHS = 16
STORAGE_SUBDIR = 'pasadhi-storage'

NETWORK_FSTYPES = {
    'cifs', 'smb', 'smb2', 'smb3', 'smbfs', 'nfs', 'nfs4', 'sshfs',
    'fuse.sshfs', 'fuse.rclone', 'afpfs', 'webdav', 'davfs', '9p',
    'virtiofs', 'ncpfs', 'glusterfs', 'ceph', 'lustre', 'gvfsd-fuse',
}
SKIP_FSTYPES = {
    'proc', 'sysfs', 'tmpfs', 'devtmpfs', 'devpts', 'squashfs', 'overlay',
    'cgroup', 'cgroup2', 'autofs', 'tracefs', 'debugfs', 'efivarfs',
    'securityfs', 'pstore', 'mqueue', 'hugetlbfs', 'fusectl', 'fuse.portal',
    'nsfs', 'ramfs', 'binfmt_misc', 'rpc_pipefs', 'configfs', 'bpf',
    'selinuxfs', 'iso9660', 'udf', 'cdfs',
}
SKIP_POSIX_PREFIXES = (
    '/proc', '/sys', '/dev', '/boot', '/snap', '/run/credentials',
    '/run/docker', '/var/lib/docker', '/System/Volumes/VM',
    '/System/Volumes/Preboot', '/System/Volumes/Update',
    '/System/Volumes/xarts', '/System/Volumes/iSCPreboot',
    '/System/Volumes/Hardware', '/private/var/vm',
)
BLOCKED_CUSTOM_POSIX = {
    '/etc', '/proc', '/sys', '/dev', '/bin', '/sbin', '/usr',
    '/lib', '/lib64', '/boot', '/System', '/Library',
    '/private/etc', '/private/var/db',
}
BLOCKED_CUSTOM_WINDOWS = (
    'windows', 'program files', 'program files (x86)', 'programdata',
)
UNC_RE = re.compile(r'^\\\\[A-Za-z0-9._:-]+\\[A-Za-z0-9._$ -]+(?:\\[^<>:"/|?*\r\n]+)*\\?$')
WIN_DRIVE_RE = re.compile(r'^[A-Za-z]:(?:[\\/][^<>:"|?*\r\n]*)?$')
POSIX_MOUNT_RE = re.compile(r'^/(?:[^\x00\r\n]*)$')


if sys.platform == 'win32':
    class Guid(c.Structure):
        _fields_ = [('data', c.c_ubyte * 16)]

    class StorageType(c.Structure):
        _fields_ = [('device', w.DWORD), ('vendor', Guid)]

    class CreateV2(c.Structure):
        _fields_ = [('identifier', Guid), ('size', c.c_uint64), ('block', w.DWORD),
                    ('sector', w.DWORD), ('physical_sector', w.DWORD), ('parent', w.LPCWSTR),
                    ('source', w.LPCWSTR), ('open_flags', w.DWORD), ('parent_type', StorageType),
                    ('source_type', StorageType), ('resiliency', Guid)]

    class CreateDisk(c.Structure):
        _fields_ = [('version', w.DWORD), ('data', CreateV2)]


def _is_unc_path(value):
    return isinstance(value, str) and value.startswith('\\\\')


def _path_key(value):
    text = str(value).strip()
    if sys.platform == 'win32' or WIN_DRIVE_RE.match(text) or _is_unc_path(text):
        text = text.replace('/', '\\')
        if re.fullmatch(r'[A-Za-z]:\\?', text):
            return text[0].lower() + ':\\'
        return text.rstrip('\\').lower()
    if text == '/':
        return '/'
    return text.rstrip('/')


def validate_storage_target(raw_path):
    """Validate and normalize a local drive root, mountpoint, or NAS/UNC share path."""
    if isinstance(raw_path, Path):
        raw_path = str(raw_path)
    if not isinstance(raw_path, str):
        raise ValueError('พาธไดรฟ์หรือ NAS ต้องเป็นข้อความ')
    text = raw_path.strip()
    if not text or len(text) > 512:
        raise ValueError('พาธไดรฟ์หรือ NAS ว่างหรือยาวเกินกำหนด')
    if any(ord(ch) < 32 for ch in text):
        raise ValueError('พาธไดรฟ์หรือ NAS มีอักขระควบคุมที่ไม่อนุญาต')

    # Allow //server/share shorthand on Windows or SMB paths.
    if text.startswith('//') and not text.startswith('///'):
        if sys.platform == 'win32':
            text = '\\\\' + text[2:].replace('/', '\\')
        else:
            raise ValueError('บน Linux/macOS กรุณา Mount NAS (เช่น /mnt/nas หรือ /Volumes/NAS) แล้วระบุพาธนั้น')

    # Windows UNC share path: \\server\share or \\192.168.1.10\share\folder
    if text.startswith('\\\\'):
        normalized = text.replace('/', '\\')
        if not UNC_RE.fullmatch(normalized):
            raise ValueError('รูปแบบพาธ NAS/UNC ไม่ถูกต้อง (ตัวอย่าง: \\\\192.168.1.10\\pasadhi)')
        parts = [part for part in normalized.lstrip('\\').split('\\') if part]
        if len(parts) < 2 or any(part in ('.', '..') for part in parts):
            raise ValueError('พาธ NAS/UNC ต้องระบุชื่อเครื่องและชื่อแชร์ และห้ามมี ..')
        return '\\\\' + '\\'.join(parts)

    # Windows drive path: D:, D:\, D:\PasadhiPool
    if WIN_DRIVE_RE.fullmatch(text):
        normalized = text.replace('/', '\\')
        drive = normalized[0].upper() + ':\\'
        rest = normalized[2:].lstrip('\\')
        if not rest:
            return drive
        parts = [part for part in rest.split('\\') if part]
        if any(part in ('.', '..') for part in parts):
            raise ValueError('พาธไดรฟ์ห้ามมีการอ้างอิงย้อนกลับ (..)')
        if parts and parts[0].lower() in BLOCKED_CUSTOM_WINDOWS:
            raise ValueError('ไม่อนุญาตให้ใช้โฟลเดอร์ระบบของ Windows เป็นพื้นที่แชร์')
        return drive + '\\'.join(parts)

    # POSIX absolute path (Linux, macOS, Android/Termux)
    if text.startswith('/'):
        if not POSIX_MOUNT_RE.fullmatch(text):
            raise ValueError('รูปแบบพาธไม่ถูกต้อง')
        parts = [part for part in text.split('/') if part]
        if any(part in ('.', '..') for part in parts):
            raise ValueError('พาธห้ามมีการอ้างอิงย้อนกลับ (..)')
        normalized = '/' if not parts else '/' + '/'.join(parts)
        for blocked in BLOCKED_CUSTOM_POSIX:
            if normalized == blocked or normalized.startswith(blocked + '/'):
                raise ValueError(f'ไม่อนุญาตให้ใช้โฟลเดอร์ระบบ {blocked} เป็นพื้นที่แชร์')
        return normalized

    raise ValueError('ระบุพาธแบบเต็มของไดรฟ์หรือ NAS เช่น D:\\, \\\\192.168.1.10\\pasadhi, /mnt/nas หรือ /Volumes/NAS')


def _default_target(directory):
    directory = Path(directory)
    if sys.platform == 'win32':
        anchor = directory.anchor or 'C:\\'
        try:
            return validate_storage_target(anchor)
        except ValueError:
            return 'C:\\'
    if os.environ.get('ANDROID_ROOT') or os.environ.get('TERMUX_VERSION'):
        for candidate in (str(directory), '/storage/emulated/0', str(Path.home())):
            try:
                norm = validate_storage_target(candidate)
                if Path(norm).exists():
                    return norm
            except ValueError:
                continue
    return '/'


def _is_default_target(directory, target_path):
    return _path_key(target_path) == _path_key(_default_target(directory))


def backing_path(directory):
    extension = '.vhdx' if sys.platform == 'win32' else '.img'
    return Path(directory) / 'storage' / ('pasadhi-share' + extension)


def _supports_windows_vhdx(kind, fstype, target_path):
    if sys.platform != 'win32':
        return False
    if kind != 'local' or _is_unc_path(target_path):
        return False
    fs = (fstype or '').upper()
    return fs in ('', 'NTFS', 'REFS')


def backing_path_for(directory, target_path, *, kind='local', fstype=''):
    """Return the dedicated PASADHI backing file path for a specific drive or NAS target."""
    normalized = validate_storage_target(target_path)
    if _is_default_target(directory, normalized):
        base = Path(directory) / 'storage'
    else:
        base = Path(normalized) / STORAGE_SUBDIR
    preferred_ext = '.vhdx' if _supports_windows_vhdx(kind, fstype, normalized) else '.img'
    preferred = base / ('pasadhi-share' + preferred_ext)
    alternate = base / ('pasadhi-share' + ('.img' if preferred_ext == '.vhdx' else '.vhdx'))
    try:
        if alternate.is_file() and not alternate.is_symlink() and not preferred.exists():
            return alternate
    except OSError:
        pass
    return preferred


def _windows_drive_kind(root):
    if sys.platform != 'win32':
        return 'local'
    try:
        kernel = c.WinDLL('kernel32', use_last_error=True)
        get_type = kernel.GetDriveTypeW
        get_type.argtypes = [w.LPCWSTR]
        get_type.restype = w.UINT
        drive_type = int(get_type(root))
        if drive_type == 4:
            return 'network'
        if drive_type == 2:
            return 'removable'
        if drive_type in (0, 1, 5):
            return 'skip'
    except Exception:
        pass
    return 'local'


def _windows_logical_drives():
    if sys.platform != 'win32':
        return []
    try:
        kernel = c.WinDLL('kernel32', use_last_error=True)
        mask = int(kernel.GetLogicalDrives())
        drives = []
        for idx in range(26):
            if mask & (1 << idx):
                drives.append(f'{chr(65 + idx)}:\\')
        return drives
    except Exception:
        return []


def _classify_posix_mount(device, mountpoint, fstype):
    fs = (fstype or '').lower()
    dev = (device or '').strip()
    if fs in NETWORK_FSTYPES or dev.startswith('//') or re.match(r'^[^/\s]+:/', dev):
        return 'network'
    if mountpoint.startswith(('/media/', '/run/media/', '/storage/')):
        return 'removable'
    if sys.platform == 'darwin' and mountpoint.startswith('/Volumes/'):
        return 'network' if fs in NETWORK_FSTYPES else 'removable'
    return 'local'


def _infer_custom_kind(target_path):
    if _is_unc_path(target_path):
        return 'network'
    if sys.platform == 'win32' and re.fullmatch(r'[A-Za-z]:\\', target_path):
        kind = _windows_drive_kind(target_path)
        return 'local' if kind == 'skip' else kind
    lowered = target_path.lower()
    if any(token in lowered for token in ('/mnt/', '/Volumes/', '/media/', '/run/media/', 'nas', 'smb', 'nfs')):
        return 'network' if any(token in lowered for token in ('nas', 'smb', 'nfs')) else 'removable'
    return 'local'


def _friendly_label(target_path, kind, is_default, fstype=''):
    suffix = []
    if is_default:
        suffix.append('ไดรฟ์หลัก')
    elif kind == 'network':
        suffix.append('NAS / Network')
    elif kind == 'removable':
        suffix.append('USB / External')
    else:
        suffix.append('Local Drive')
    if fstype:
        suffix.append(fstype)
    return f'{target_path} ({", ".join(suffix)})'


def _probe_target(directory, share, target_path, *, kind='local', fstype='', custom=False, selected=False):
    is_default = _is_default_target(directory, target_path)
    path = backing_path_for(directory, target_path, kind=kind, fstype=fstype)
    use_vhdx = path.suffix.lower() == '.vhdx' and _supports_windows_vhdx(kind, fstype, target_path)
    mode = 'fixed-vhdx' if use_vhdx else 'preallocated-image'

    online = True
    error = ''
    total_bytes = 0
    free_bytes = 0
    reserved_bytes = 0
    try:
        probe_root = Path(target_path)
        if not probe_root.exists():
            # For default target, fall back to directory parent if needed.
            if is_default:
                probe_root = next((p for p in Path(directory).parents if p.is_dir()), Path.home())
            else:
                raise FileNotFoundError('ไม่พบไดรฟ์หรือโฟลเดอร์แชร์นี้ (ออฟไลน์หรือยังไม่ได้ Mount)')
        usage = shutil.disk_usage(probe_root)
        total_bytes = (usage.total // MIB) * MIB
        free_bytes = (usage.free // MIB) * MIB
        if path.is_file() and not path.is_symlink():
            reserved_bytes = path.stat().st_size
    except OSError as exc:
        online = False
        error = str(exc) or 'ไม่สามารถเข้าถึงไดรฟ์หรือ NAS นี้ได้'

    requested_bytes = (((free_bytes + reserved_bytes) * share.disk_pct // 100) // MIB) * MIB if online else 0
    return {
        'id': target_path,
        'root': target_path,
        'label': _friendly_label(target_path, kind, is_default, fstype),
        'kind': kind,
        'fstype': fstype or ('SMB/UNC' if _is_unc_path(target_path) else ''),
        'is_default': is_default,
        'custom': custom,
        'selected': bool(selected),
        'online': online,
        'error': error,
        'supported': online,
        'mode': mode,
        'total_bytes': total_bytes,
        'free_bytes': free_bytes,
        'reserved_bytes': reserved_bytes,
        'requested_bytes': requested_bytes,
        'path': str(path),
    }


def discover_drives(directory, share, selected_paths=None, custom_paths=None):
    """Discover all local, removable, mapped network, and custom NAS storage targets across OSes."""
    default_root = _default_target(directory)
    seen = {}

    def register(raw_root, kind, fstype='', custom=False):
        try:
            norm = validate_storage_target(raw_root)
        except ValueError:
            return
        key = _path_key(norm)
        if key in seen:
            if not seen[key]['fstype'] and fstype:
                seen[key]['fstype'] = fstype
            if seen[key]['kind'] == 'local' and kind in ('network', 'removable'):
                seen[key]['kind'] = kind
            return
        seen[key] = {'root': norm, 'kind': kind, 'fstype': fstype, 'custom': custom}

    # Always include the machine's default storage drive first.
    register(default_root, 'local', '')

    # 1. Cross-OS partition discovery via psutil (captures local + CIFS/SMB/NFS/USB mounts).
    if psutil is not None:
        try:
            for part in psutil.disk_partitions(all=True):
                mount = part.mountpoint
                fstype = (part.fstype or '').strip()
                if not mount:
                    continue
                if sys.platform == 'win32':
                    if 'cdrom' in (part.opts or '').lower():
                        continue
                    win_kind = _windows_drive_kind(mount)
                    if win_kind == 'skip':
                        continue
                    register(mount, win_kind, fstype)
                else:
                    if fstype.lower() in SKIP_FSTYPES:
                        continue
                    if any(mount == p or mount.startswith(p + '/') for p in SKIP_POSIX_PREFIXES):
                        continue
                    if sys.platform == 'darwin' and mount.startswith('/System/Volumes/'):
                        continue
                    posix_kind = _classify_posix_mount(part.device, mount, fstype)
                    register(mount, posix_kind, fstype)
        except Exception:
            pass

    # 2. Windows: scan A:-Z: directly so mapped network drives (Z:\) & USB drives are always visible.
    if sys.platform == 'win32':
        for drive_root in _windows_logical_drives():
            win_kind = _windows_drive_kind(drive_root)
            if win_kind != 'skip':
                register(drive_root, win_kind, 'SMB/Network' if win_kind == 'network' else '')

    # 3. macOS: scan /Volumes/* for external disks and mounted NAS shares.
    if sys.platform == 'darwin':
        volumes_dir = Path('/Volumes')
        if volumes_dir.is_dir():
            try:
                for child in sorted(volumes_dir.iterdir()):
                    if child.is_dir() and not child.is_symlink():
                        register(str(child), 'removable', '')
            except OSError:
                pass

    # 4. Android / Termux: include internal shared storage and external SD/USB under /storage/*.
    if sys.platform.startswith('linux') and (os.environ.get('ANDROID_ROOT') or os.environ.get('TERMUX_VERSION') or Path('/storage/emulated/0').exists()):
        if Path('/storage/emulated/0').is_dir():
            register('/storage/emulated/0', 'local', 'sdcardfs')
        storage_root = Path('/storage')
        if storage_root.is_dir():
            try:
                for child in sorted(storage_root.iterdir()):
                    if child.name in ('emulated', 'self'):
                        continue
                    if child.is_dir():
                        register(str(child), 'removable', 'sdcard')
            except OSError:
                pass

    # 5. Merge user-saved custom NAS / folder paths.
    clean_custom = []
    for raw in (custom_paths or []):
        try:
            norm = validate_storage_target(raw)
        except ValueError:
            continue
        clean_custom.append(norm)
        key = _path_key(norm)
        if key not in seen:
            register(norm, _infer_custom_kind(norm), 'SMB/UNC' if _is_unc_path(norm) else '', custom=True)
        else:
            seen[key]['custom'] = True

    # Determine selected keys; default to the primary drive if user hasn't customized selection yet.
    if selected_paths is None:
        selected_keys = {_path_key(default_root)}
    else:
        selected_keys = set()
        for raw in selected_paths:
            try:
                norm = validate_storage_target(raw)
            except ValueError:
                continue
            key = _path_key(norm)
            selected_keys.add(key)
            if key not in seen:
                register(norm, _infer_custom_kind(norm), 'SMB/UNC' if _is_unc_path(norm) else '', custom=True)

    # Sort: default first, then local, removable, network, custom.
    order = {'local': 1, 'removable': 2, 'network': 3}
    entries = []
    for key, meta in seen.items():
        entry = _probe_target(
            directory,
            share,
            meta['root'],
            kind=meta['kind'],
            fstype=meta['fstype'],
            custom=meta['custom'],
            selected=key in selected_keys,
        )
        entries.append(entry)
    entries.sort(key=lambda item: (0 if item['is_default'] else 1, order.get(item['kind'], 4), item['root'].lower()))
    return entries, list(dict.fromkeys(clean_custom))


def storage_status(directory, share, selected_paths=None, custom_paths=None):
    drives, clean_custom = discover_drives(directory, share, selected_paths=selected_paths, custom_paths=custom_paths)
    selected = [d for d in drives if d['selected']]
    selected_online = [d for d in selected if d['online']]

    total_bytes = sum(d['total_bytes'] for d in selected_online)
    free_bytes = sum(d['free_bytes'] for d in selected_online)
    reserved_bytes = sum(d['reserved_bytes'] for d in selected_online)
    requested_bytes = sum(d['requested_bytes'] for d in selected_online)
    reservable_count = sum(
        1 for d in selected_online
        if d['reserved_bytes'] == 0 and d['requested_bytes'] >= MIN_RESERVE_BYTES
    )

    if len(selected_online) == 1:
        primary = selected_online[0]
        mode = primary['mode']
        path_display = primary['path']
        volume_display = primary['root']
    elif len(selected_online) > 1:
        mode = 'multi-drive'
        path_display = f'{len(selected_online)} ไดรฟ์/NAS ที่เลือก'
        volume_display = ' + '.join(d['root'] for d in selected_online[:4])
        if len(selected_online) > 4:
            volume_display += f' (+{len(selected_online) - 4})'
    else:
        primary = next((d for d in drives if d['is_default']), drives[0] if drives else None)
        mode = primary['mode'] if primary else 'preallocated-image'
        path_display = primary['path'] if primary else str(backing_path(directory))
        volume_display = 'ยังไม่ได้เลือกไดรฟ์'

    return {
        'mode': mode,
        'supported': True,
        'platform': sys.platform,
        'total_bytes': total_bytes,
        'free_bytes': free_bytes,
        'reserved_bytes': reserved_bytes,
        'requested_bytes': requested_bytes,
        'reservable_count': reservable_count,
        'selected_count': len(selected),
        'online_selected_count': len(selected_online),
        'path': path_display,
        'volume': volume_display,
        'selected_paths': [d['root'] for d in selected],
        'custom_paths': clean_custom,
        'drives': drives,
    }


def _windows_vhdx(path, size):
    from uuid import UUID

    provider = c.WinDLL('virtdisk', winmode=0x800, use_last_error=True)
    kernel = c.WinDLL('kernel32', use_last_error=True)
    create = provider.CreateVirtualDisk
    create.argtypes = [c.POINTER(StorageType), w.LPCWSTR, w.DWORD, c.c_void_p, w.DWORD,
                       w.DWORD, c.POINTER(CreateDisk), c.c_void_p, c.POINTER(w.HANDLE)]
    create.restype = w.DWORD
    kernel.CloseHandle.argtypes = [w.HANDLE]
    kernel.CloseHandle.restype = w.BOOL
    vendor = Guid((c.c_ubyte * 16).from_buffer_copy(UUID('ec984aec-a0f9-47e9-901f-71415a66345b').bytes_le))
    storage = StorageType(3, vendor)  # VHDX, Microsoft vendor
    parameters = CreateDisk(version=2, data=CreateV2(size=size, sector=512, physical_sector=4096))
    handle = w.HANDLE()
    code = create(c.byref(storage), str(path), 0, None, 1, 0, c.byref(parameters), None, c.byref(handle))
    if code:
        raise c.WinError(code)
    kernel.CloseHandle(handle)
    attributes = kernel.GetFileAttributesW
    attributes.argtypes = [w.LPCWSTR]
    attributes.restype = w.DWORD
    flags = attributes(str(path))
    if flags == 0xffffffff or flags & (0x200 | 0x800) or path.stat().st_size < size:
        raise OSError('Windows ไม่ยืนยันว่า VHDX จองพื้นที่จริงครบ')


def _chunked_zero_fill(candidate, size):
    """Universal preallocator for NAS (SMB/NFS), ExFAT, macOS APFS, and Android."""
    zero_block = b'\x00' * CHUNK_SIZE
    remaining = size
    with candidate.open('xb') as stream:
        while remaining > 0:
            chunk = zero_block if remaining >= CHUNK_SIZE else b'\x00' * remaining
            stream.write(chunk)
            remaining -= len(chunk)
        stream.flush()
        os.fsync(stream.fileno())
    if candidate.stat().st_size < size:
        raise OSError('ระบบไฟล์ไม่ยืนยันว่าจองพื้นที่ดิสก์ครบตามขนาดที่ระบุ')


def _publish_file(candidate, target):
    if target.exists() or target.is_symlink():
        raise ValueError('มีดิสก์ที่จองไว้แล้ว เก็บไฟล์เดิมไว้เพื่อป้องกันข้อมูลสูญหาย')
    try:
        os.link(candidate, target)
        return
    except OSError as exc:
        # SMB/CIFS/NFS/FAT32/ExFAT/Android often disallow hard links; fall back to atomic replace on same volume.
        if exc.errno not in (errno.EPERM, errno.EACCES, errno.EOPNOTSUPP, errno.EXDEV, errno.EINVAL, errno.ENOSYS, None):
            # Windows ERROR_NOT_SUPPORTED (50) or ERROR_INVALID_FUNCTION (1)
            winerror = getattr(exc, 'winerror', None)
            if winerror not in (1, 5, 50, 87, 17, 1142):
                raise
        if target.exists() or target.is_symlink():
            raise ValueError('มีดิสก์ที่จองไว้แล้ว เก็บไฟล์เดิมไว้เพื่อป้องกันข้อมูลสูญหาย')
        os.replace(candidate, target)


def _reserve_single(directory, target_entry, *, allow_fallback=True):
    root = validate_storage_target(target_entry['root'])
    kind = target_entry.get('kind', 'local')
    fstype = target_entry.get('fstype', '')
    size = int(target_entry.get('requested_bytes', 0))
    if not target_entry.get('online'):
        raise ValueError(f'ไม่สามารถเข้าถึง {root}: {target_entry.get("error") or "ออฟไลน์"}')
    if size < MIN_RESERVE_BYTES:
        raise ValueError(f'ไดรฟ์ {root} ต้องได้พื้นที่อย่างน้อย 64 MiB')

    root_path = Path(root)
    if root_path.is_symlink():
        raise ValueError(f'ปลายทาง {root} ต้องไม่เป็น Symlink')

    path = backing_path_for(directory, root, kind=kind, fstype=fstype)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.parent.is_symlink():
        raise ValueError(f'โฟลเดอร์ปลายทาง {path.parent} ต้องไม่เป็น Symlink')
    if path.exists() or path.is_symlink():
        raise ValueError(f'มีไฟล์จองพื้นที่บน {root} อยู่แล้ว เก็บไฟล์เดิมไว้เพื่อป้องกันข้อมูลสูญหาย')

    use_vhdx = _supports_windows_vhdx(kind, fstype, root) and path.suffix.lower() == '.vhdx'
    with TemporaryDirectory(prefix='.reserve-', dir=path.parent) as working:
        candidate = Path(working) / path.name
        if use_vhdx:
            try:
                _windows_vhdx(candidate, size)
            except OSError:
                if not allow_fallback:
                    raise
                # Fall back to universal .img preallocation when virtdisk/NTFS VHDX isn't available.
                candidate.unlink(missing_ok=True)
                path = path.with_suffix('.img')
                if path.exists() or path.is_symlink():
                    raise ValueError(f'มีไฟล์จองพื้นที่บน {root} อยู่แล้ว เก็บไฟล์เดิมไว้เพื่อป้องกันข้อมูลสูญหาย')
                candidate = Path(working) / path.name
                _chunked_zero_fill(candidate, size)
        elif hasattr(os, 'posix_fallocate') and kind != 'network':
            try:
                with candidate.open('xb') as stream:
                    os.posix_fallocate(stream.fileno(), 0, size)
                    os.fsync(stream.fileno())
                if candidate.stat().st_blocks * 512 < size:
                    raise OSError('ระบบไฟล์ไม่ยืนยันว่าจองบล็อกดิสก์ครบ')
            except OSError:
                if not allow_fallback:
                    raise
                candidate.unlink(missing_ok=True)
                _chunked_zero_fill(candidate, size)
        else:
            _chunked_zero_fill(candidate, size)
        _publish_file(candidate, path)
    return path


def reserve(directory, share, selected_paths=None, custom_paths=None, target_path=None, progress=None):
    if share.paused:
        raise ValueError('เปิด Share Resource ก่อนจองพื้นที่ดิสก์')
    status = storage_status(directory, share, selected_paths=selected_paths, custom_paths=custom_paths)
    drives = status['drives']

    if target_path:
        norm_target = validate_storage_target(target_path)
        key = _path_key(norm_target)
        match = next((d for d in drives if _path_key(d['root']) == key), None)
        if match is None:
            match = _probe_target(directory, share, norm_target, kind=_infer_custom_kind(norm_target), custom=True, selected=True)
        if progress:
            progress(f'กำลังจองพื้นที่ดิสก์บน {match["root"]} …')
        _reserve_single(directory, match)
    else:
        chosen = [d for d in drives if d['selected'] and d['online']]
        if not chosen:
            raise ValueError('กรุณาเลือกไดรฟ์หรือ NAS ที่ออนไลน์อย่างน้อย 1 รายการก่อนจองพื้นที่')
        todo = [d for d in chosen if d['reserved_bytes'] == 0 and d['requested_bytes'] >= MIN_RESERVE_BYTES]
        if not todo:
            if any(d['reserved_bytes'] > 0 for d in chosen):
                raise ValueError('มีดิสก์ที่จองไว้แล้วในไดรฟ์ที่เลือก เก็บไฟล์เดิมไว้เพื่อป้องกันข้อมูลสูญหาย')
            raise ValueError('เปอร์เซ็นต์ที่เลือกต้องได้พื้นที่อย่างน้อย 64 MiB ในอย่างน้อย 1 ไดรฟ์')
        for item in todo:
            if progress:
                progress(f'กำลังจองพื้นที่ดิสก์บน {item["root"]} …')
            _reserve_single(directory, item)

    return storage_status(directory, share, selected_paths=selected_paths, custom_paths=custom_paths)


ALLOWED_BACKING_NAMES = {'pasadhi-share.img', 'pasadhi-share.vhdx'}


def _find_drive_entry(status, target_path):
    norm = validate_storage_target(target_path)
    key = _path_key(norm)
    entry = next((d for d in status['drives'] if _path_key(d['root']) == key), None)
    if entry is None:
        raise ValueError(f'ไม่พบไดรฟ์หรือ NAS เป้าหมาย: {norm}')
    return entry


def plan_drive_operation(
    directory,
    share,
    target_path,
    operation,
    *,
    new_size_bytes=None,
    selected_paths=None,
    custom_paths=None,
    peer_workers=None,
):
    """Analyze impact of expand/shrink/cancel/wipe on a drive and compute LAN peer migration plan."""
    op = str(operation or '').strip().lower()
    if op not in {'expand', 'shrink', 'cancel', 'wipe'}:
        raise ValueError('คำสั่งจัดการไดรฟ์ไม่ถูกต้อง (รองรับ expand, shrink, cancel, wipe)')
    status = storage_status(directory, share, selected_paths=selected_paths, custom_paths=custom_paths)
    entry = _find_drive_entry(status, target_path)
    if not entry['online']:
        raise ValueError(f'ไม่สามารถเข้าถึง {entry["root"]}: {entry.get("error") or "ออฟไลน์"}')

    current = int(entry['reserved_bytes'])
    free = int(entry['free_bytes'])
    max_possible = current + free

    if op == 'expand':
        target_bytes = int(new_size_bytes or 0) // MIB * MIB
        if target_bytes <= current:
            raise ValueError('ขนาดใหม่สำหรับการขยายต้องมากกว่าพื้นที่ที่จองอยู่ปัจจุบัน')
        if target_bytes > max_possible:
            raise ValueError('พื้นที่ว่างบนไดรฟ์นี้ไม่เพียงพอสำหรับการขยายขนาดที่ระบุ')
        bytes_at_risk = 0
    elif op == 'shrink':
        if current <= 0:
            raise ValueError('ไดรฟ์นี้ยังไม่ได้จองพื้นที่ จึงไม่สามารถย่อได้')
        target_bytes = int(new_size_bytes or 0) // MIB * MIB
        if target_bytes < MIN_RESERVE_BYTES:
            raise ValueError('ขนาดหลังย่อต้องไม่น้อยกว่า 64 MiB (หากต้องการยกเลิกทั้งหมดให้เลือก "ยกเลิก")')
        if target_bytes >= current:
            raise ValueError('ขนาดใหม่สำหรับการย่อต้องน้อยกว่าพื้นที่ที่จองอยู่ปัจจุบัน')
        bytes_at_risk = current - target_bytes
    elif op in ('cancel', 'wipe'):
        target_bytes = 0 if op == 'cancel' else current
        bytes_at_risk = current
    else:
        target_bytes = current
        bytes_at_risk = 0

    # Evaluate peer machines in the LAN group that can receive migrated data first.
    peers_selected = []
    migrated_bytes = 0
    remaining = bytes_at_risk
    for worker in (peer_workers or []):
        if not isinstance(worker, dict) or not worker.get('online') or worker.get('is_self'):
            continue
        offered = (worker.get('resource') or {}).get('offered') or {}
        peer_disk_gib = float(offered.get('disk_gib', worker.get('disk_gib', 0)) or 0)
        peer_bytes = int(peer_disk_gib * 1024**3) // MIB * MIB
        if peer_bytes <= 0:
            continue
        take = min(remaining, peer_bytes)
        if take > 0:
            peers_selected.append({
                'id': str(worker.get('id') or 'peer'),
                'host': str(worker.get('host') or ''),
                'available_bytes': peer_bytes,
                'allocated_bytes': take,
            })
            migrated_bytes += take
            remaining -= take
            if remaining <= 0:
                break

    shortfall_bytes = max(0, bytes_at_risk - migrated_bytes)
    can_migrate_all = bytes_at_risk == 0 or shortfall_bytes == 0
    needs_peer_expansion = shortfall_bytes > 0
    requires_loss_confirm = op in {'shrink', 'cancel', 'wipe'} and (shortfall_bytes > 0 or op == 'wipe')

    if op == 'expand':
        warning_th = f'พร้อมขยายพื้นที่บน {entry["root"]} เป็น {target_bytes / 1024**3:.2f} GiB แบบไม่กระทบระบบอื่น (ข้อมูลไม่สูญหาย)'
    elif op == 'wipe':
        warning_th = (
            f'คำเตือน: การล้างข้อมูลบน {entry["root"]} ({current / 1024**3:.2f} GiB) '
            + (f'สามารถย้ายข้อมูลไปเครื่องอื่นในกลุ่มก่อนได้ {migrated_bytes / 1024**3:.2f} GiB ' if migrated_bytes > 0 else 'ไม่พบพื้นที่ปลายทางบนเครื่องอื่นในกลุ่ม ')
            + (f'และยังขาดพื้นที่อีก {shortfall_bytes / 1024**3:.2f} GiB — สามารถส่งคำขออนุมัติขยาย Disk ไปยังเครื่องในกลุ่มได้ หรือหากยืนยันล้างข้อมูล ข้อมูลบางส่วนจะสูญหายถาวร'
               if shortfall_bytes > 0 else '— หากยืนยันล้างข้อมูล ข้อมูลบนไดรฟ์นี้จะถูกล้างถาวร')
        )
    elif shortfall_bytes > 0:
        warning_th = (
            f'คำเตือน: พื้นที่เครื่องอื่นในกลุ่มไม่เพียงพอสำหรับย้ายข้อมูลก่อนปรับ/ยกเลิก {entry["root"]} '
            f'(ต้องการย้าย {bytes_at_risk / 1024**3:.2f} GiB · ย้ายได้ {migrated_bytes / 1024**3:.2f} GiB · ขาด {shortfall_bytes / 1024**3:.2f} GiB) — '
            'สามารถส่งคำขออนุมัติขยาย Disk ไปยังเครื่องอื่นในกลุ่มก่อนได้ หรือหากยืนยันดำเนินการต่อ ข้อมูลบางส่วนจะสูญหายถาวร'
        )
    else:
        warning_th = (
            f'พร้อมย้ายข้อมูล {migrated_bytes / 1024**3:.2f} GiB ไปยังเครื่องอื่นในกลุ่ม ({len(peers_selected)} เครื่อง) '
            f'ก่อนดำเนินการ {op} บน {entry["root"]} โดยไม่กระทบระบบอื่น'
        )

    return {
        'operation': op,
        'target': entry['root'],
        'path': entry['path'],
        'current_bytes': current,
        'target_bytes': target_bytes,
        'bytes_at_risk': bytes_at_risk,
        'migrated_bytes': migrated_bytes,
        'shortfall_bytes': shortfall_bytes,
        'can_migrate_all': can_migrate_all,
        'needs_peer_expansion_approval': needs_peer_expansion,
        'requires_permanent_loss_confirmation': requires_loss_confirm,
        'peers_selected': peers_selected,
        'warning_th': warning_th,
    }


def _zero_fill_handle(stream, count_bytes):
    zero_block = b'\x00' * CHUNK_SIZE
    remaining = count_bytes
    while remaining > 0:
        chunk = zero_block if remaining >= CHUNK_SIZE else b'\x00' * remaining
        stream.write(chunk)
        remaining -= len(chunk)


def execute_drive_operation(
    directory,
    share,
    target_path,
    operation,
    *,
    new_size_bytes=None,
    selected_paths=None,
    custom_paths=None,
    peer_workers=None,
    request_peer_expand=False,
    confirm_permanent_data_loss=False,
    migrate_callback=None,
    expand_request_callback=None,
):
    """Safely expand, shrink, cancel, or wipe a PASADHI drive reservation without affecting other systems."""
    plan = plan_drive_operation(
        directory,
        share,
        target_path,
        operation,
        new_size_bytes=new_size_bytes,
        selected_paths=selected_paths,
        custom_paths=custom_paths,
        peer_workers=peer_workers,
    )
    op = plan['operation']
    backing = Path(plan['path'])
    if backing.is_symlink() or backing.name not in ALLOWED_BACKING_NAMES:
        raise ValueError('ไฟล์พื้นที่แชร์ไม่ถูกต้องหรือเป็น Symlink')

    expand_sent = None
    if request_peer_expand and plan['needs_peer_expansion_approval'] and expand_request_callback is not None:
        expand_sent = expand_request_callback(plan)

    if plan['requires_permanent_loss_confirmation'] and not confirm_permanent_data_loss:
        return {
            'ok': False,
            'requires_confirmation': True,
            'plan': plan,
            'expand_request': expand_sent,
            'storage': storage_status(directory, share, selected_paths=selected_paths, custom_paths=custom_paths),
        }

    # Attempt non-disruptive peer migration before modifying/cancelling/wiping local disk.
    migration_result = None
    if plan['bytes_at_risk'] > 0 and plan['peers_selected'] and migrate_callback is not None:
        migration_result = migrate_callback(plan)

    if op == 'expand':
        target_bytes = plan['target_bytes']
        backing.parent.mkdir(parents=True, exist_ok=True)
        if not backing.exists():
            with TemporaryDirectory(prefix='.expand-', dir=backing.parent) as working:
                cand = Path(working) / 'pasadhi-share.img'
                _chunked_zero_fill(cand, target_bytes)
                _publish_file(cand, backing.parent / 'pasadhi-share.img')
        elif backing.suffix.lower() == '.img':
            delta = target_bytes - backing.stat().st_size
            if delta > 0:
                with backing.open('r+b') as stream:
                    stream.seek(0, os.SEEK_END)
                    _zero_fill_handle(stream, delta)
                    stream.flush()
                    os.fsync(stream.fileno())
        else:
            # Convert fixed VHDX cleanly to an expanded preallocated .img without corrupting live system.
            img_path = backing.with_suffix('.img')
            with TemporaryDirectory(prefix='.expand-', dir=backing.parent) as working:
                cand = Path(working) / img_path.name
                _chunked_zero_fill(cand, target_bytes)
                os.replace(cand, img_path)
            backing.unlink(missing_ok=True)
    elif op == 'shrink':
        target_bytes = plan['target_bytes']
        if not backing.is_file():
            raise ValueError('ไม่พบไฟล์พื้นที่จองบนไดรฟ์นี้')
        if backing.suffix.lower() == '.img':
            with backing.open('r+b') as stream:
                stream.truncate(target_bytes)
                stream.flush()
                os.fsync(stream.fileno())
        else:
            img_path = backing.with_suffix('.img')
            with TemporaryDirectory(prefix='.shrink-', dir=backing.parent) as working:
                cand = Path(working) / img_path.name
                _chunked_zero_fill(cand, target_bytes)
                os.replace(cand, img_path)
            backing.unlink(missing_ok=True)
    elif op == 'cancel':
        if backing.is_file() and not backing.is_symlink():
            backing.unlink()
    elif op == 'wipe':
        if backing.is_file() and not backing.is_symlink():
            size = backing.stat().st_size
            with backing.open('r+b') as stream:
                stream.seek(0)
                _zero_fill_handle(stream, size)
                stream.flush()
                os.fsync(stream.fileno())

    updated = storage_status(directory, share, selected_paths=selected_paths, custom_paths=custom_paths)
    return {
        'ok': True,
        'requires_confirmation': False,
        'operation': op,
        'plan': plan,
        'migration': migration_result,
        'expand_request': expand_sent,
        'storage': updated,
    }
