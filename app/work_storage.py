"""Explicit local disk reservation using the operating system's allocator."""
import ctypes as c
from ctypes import wintypes as w
import os
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

MIB = 1024**2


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


def backing_path(directory):
    extension = '.vhdx' if sys.platform == 'win32' else '.img'
    return directory / 'storage' / ('pasadhi-share' + extension)


def storage_status(directory, share):
    path = backing_path(directory)
    volume = next((parent for parent in path.parents if parent.is_dir()), Path.home())
    usage = shutil.disk_usage(volume)
    available = usage.free // MIB * MIB
    size = path.stat().st_size if path.is_file() and not path.is_symlink() else 0
    proposed = ((available + size) * share.disk_pct // 100) // MIB * MIB
    return {'mode': 'fixed-vhdx' if sys.platform == 'win32' else 'preallocated-image',
            'supported': sys.platform == 'win32' or hasattr(os, 'posix_fallocate'),
            'free_bytes': available, 'reserved_bytes': size, 'requested_bytes': proposed,
            'path': str(path), 'volume': path.anchor}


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


def reserve(directory, share):
    path = backing_path(directory)
    if share.paused:
        raise ValueError('เปิด Share Resource ก่อนจองพื้นที่ดิสก์')
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.parent.is_symlink() or not path.is_absolute() or str(path).startswith('\\\\'):
        raise ValueError('เลือกพื้นที่ดิสก์ภายในเครื่อง')
    if path.exists() or path.is_symlink():
        raise ValueError('มีดิสก์ที่จองไว้แล้ว เก็บไฟล์เดิมไว้เพื่อป้องกันข้อมูลสูญหาย')
    status = storage_status(directory, share)
    size = status['requested_bytes']
    if size < 64 * MIB:
        raise ValueError('เปอร์เซ็นต์ที่เลือกต้องได้พื้นที่อย่างน้อย 64 MiB')
    with TemporaryDirectory(prefix='.reserve-', dir=path.parent) as working:
        candidate = Path(working) / path.name
        if sys.platform == 'win32':
            _windows_vhdx(candidate, size)
        elif hasattr(os, 'posix_fallocate'):
            with candidate.open('xb') as stream:
                os.posix_fallocate(stream.fileno(), 0, size)
                os.fsync(stream.fileno())
            if candidate.stat().st_blocks * 512 < size:
                raise OSError('ระบบไฟล์ไม่ยืนยันว่าจองบล็อกดิสก์ครบ')
        else:
            raise ValueError('ระบบนี้ยังไม่รองรับการจองพื้นที่จริงใน Work')
        # Publish without overwriting an existing drive from a concurrent process.
        os.link(candidate, path)
    return storage_status(directory, share)
