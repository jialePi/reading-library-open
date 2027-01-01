"""Windows support for replacing the M13 report while its old reader is open."""
import ctypes as ct
from ctypes import wintypes as wt
import msvcrt
import os

GENERIC_READ = 0x80000000
DELETE = 0x10000
SHARE_READ_WRITE_DELETE = 1 | 2 | 4
OPEN_EXISTING = 3
FILE_RENAME_INFO_EX = 22
FILE_RENAME_REPLACE_IF_EXISTS = 1
FILE_RENAME_POSIX_SEMANTICS = 2

kernel = ct.WinDLL("kernel32", use_last_error=True)
create = kernel.CreateFileW
create.argtypes = (wt.LPCWSTR, wt.DWORD, wt.DWORD, wt.LPVOID, wt.DWORD, wt.DWORD, wt.HANDLE)
create.restype = wt.HANDLE
rename = kernel.SetFileInformationByHandle
rename.argtypes = (wt.HANDLE, ct.c_int, wt.LPVOID, wt.DWORD)
rename.restype = wt.BOOL
close = kernel.CloseHandle
close.argtypes = (wt.HANDLE,)
close.restype = wt.BOOL


def _open(path, access):
    handle = create(str(path), access, SHARE_READ_WRITE_DELETE, None, OPEN_EXISTING, 0, None)
    if handle == wt.HANDLE(-1).value:
        raise ct.WinError(ct.get_last_error())
    return handle


def _shared_reader(path, flags):
    handle = _open(path, GENERIC_READ)
    try:
        # On success the Python file object owns the handle via its descriptor.
        return msvcrt.open_osfhandle(handle, os.O_BINARY | os.O_RDONLY)
    except OSError:
        close(handle)
        raise


def open_reader(path):
    return open(path, "rb", opener=_shared_reader)


def publish(stage, target):
    # FILE_RENAME_INFO ends in a variable-length UTF-16 path. Count bytes, not
    # Python characters, and let ctypes align the directory handle on Win64.
    name = str(target.absolute()).encode("utf-16-le")
    name_type = ct.c_ubyte * len(name)

    class RenameInfo(ct.Structure):
        _fields_ = [("Flags", wt.DWORD), ("RootDirectory", wt.HANDLE),
                    ("FileNameLength", wt.DWORD), ("FileName", name_type)]

    flags = FILE_RENAME_REPLACE_IF_EXISTS | FILE_RENAME_POSIX_SEMANTICS
    info = RenameInfo(flags, None, len(name), name_type.from_buffer_copy(name))
    handle = _open(stage, DELETE)
    try:
        if not rename(handle, FILE_RENAME_INFO_EX, ct.byref(info), ct.sizeof(info)):
            raise ct.WinError(ct.get_last_error())
    finally:
        close(handle)
