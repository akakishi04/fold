"""Read bounded Windows minidump metadata for the operational C347 probe.

This standard-library reader does not load native code, unwind a stack, or infer
the cause of a crash. It never writes to the dump. Public API:
``parse_minidump(path, expected_pid=None) -> JSON-serializable dict``.
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path, PureWindowsPath
import stat
import struct


SCHEMA = "fold-c347-native-dump-v1"
MAX_BYTES = 256 << 20
MAX_STREAMS = 64
MAX_MODULES = 4096
MAX_STRING_BYTES = 32768
MINIDUMP_VERSION = 0xA793
MODULE_LIST_STREAM = 4
EXCEPTION_STREAM = 6
MISC_INFO_STREAM = 15
ACCESS_VIOLATION = 0xC0000005
HEADER = struct.Struct("<4sIIIIIQ")
DIRECTORY = struct.Struct("<III")
MODULE_BYTES = 108  # MINIDUMP_MODULE uses the Windows SDK's four-byte packing.
EXCEPTION_BYTES = 168
UINT64_END = 1 << 64


class InvalidDump(ValueError):
    """A bounded file or a required minidump structure is invalid."""


def _require(condition, message):
    if not condition:
        raise InvalidDump(message)


def _linked(info):
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0)
        & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))


def _identity(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_size,
            info.st_mtime_ns, info.st_ctime_ns,
            getattr(info, "st_file_attributes", 0))


def _ordinary_parents(path):
    for parent in path.parents:
        info = parent.lstat()
        _require(not _linked(info) and stat.S_ISDIR(info.st_mode),
                 "UNSAFE_PARENT: dump ancestors must be ordinary directories")


def _open_file(path):
    # Nonblocking/no-follow also avoid blocking on a substituted FIFO on POSIX.
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    descriptor = os.open(path, flags)
    try:
        return os.fdopen(descriptor, "rb")
    except (OSError, ValueError):
        os.close(descriptor)
        raise


class _Reader:
    def __init__(self, stream, size):
        self.stream, self.size = stream, size

    def bounds(self, offset, count, label):
        _require(type(offset) is int and type(count) is int and offset >= 0
                 and count >= 0 and offset <= self.size
                 and count <= self.size - offset, "OUT_OF_BOUNDS: " + label)

    def read(self, offset, count, label):
        self.bounds(offset, count, label)
        self.stream.seek(offset)
        raw = self.stream.read(count)
        _require(len(raw) == count, "TRUNCATED: " + label)
        return raw

    def string(self, rva, label):
        _require(rva >= HEADER.size, "INVALID_STRING_RVA: " + label)
        length, = struct.unpack("<I", self.read(rva, 4, label + " length"))
        _require(0 < length <= MAX_STRING_BYTES and length % 2 == 0,
                 "INVALID_UTF16_LENGTH: " + label)
        value = self.read(rva + 4, length, label).decode("utf-16-le", errors="strict")
        _require("\x00" not in value, "EMBEDDED_NUL: " + label)
        basename = PureWindowsPath(value).name
        _require(basename not in ("", ".", ".."), "EMPTY_MODULE_BASENAME: " + label)
        return basename


def _hash_stream(stream, size):
    stream.seek(0)
    digest = hashlib.sha256()
    remaining = size
    while remaining:
        chunk = stream.read(min(1 << 20, remaining))
        _require(bool(chunk), "TRUNCATED_DURING_HASH")
        digest.update(chunk)
        remaining -= len(chunk)
    _require(not stream.read(1), "SOURCE_GREW_DURING_HASH")
    return digest.hexdigest()


def _location(reader, size, rva, label):
    if size:
        _require(rva >= HEADER.size, "INVALID_RVA: " + label)
    reader.bounds(rva, size, label)
    return {"bytes": size, "rva": rva}


def _read_modules(reader, entry):
    _require(entry["bytes"] >= 4, "TRUNCATED_MODULE_LIST")
    count, = struct.unpack("<I", reader.read(entry["rva"], 4, "module count"))
    _require(count <= MAX_MODULES, "MODULE_COUNT_LIMIT")
    _require(4 + count * MODULE_BYTES <= entry["bytes"], "TRUNCATED_MODULE_ARRAY")
    result = []
    for index in range(count):
        offset = entry["rva"] + 4 + index * MODULE_BYTES
        raw = reader.read(offset, MODULE_BYTES, "module record")
        base, size, checksum, timestamp, name_rva = struct.unpack_from("<QIIII", raw)
        _require(base + size <= UINT64_END, "MODULE_ADDRESS_OVERFLOW")
        fixed = struct.unpack_from("<13I", raw, 24)
        _require(fixed[0] in (0, 0xFEEF04BD), "INVALID_VERSION_INFO_SIGNATURE")
        version = None
        if fixed[0] == 0xFEEF04BD:
            ms, ls = fixed[2:4]
            version = [ms >> 16, ms & 0xFFFF, ls >> 16, ls & 0xFFFF]
        for position, label in ((76, "CodeView record"), (84, "miscellaneous module record")):
            data_size, data_rva = struct.unpack_from("<II", raw, position)
            _location(reader, data_size, data_rva, label)
        result.append({"index": index, "basename": reader.string(name_rva, "module name"),
                       "base": base, "base_hex": f"0x{base:016X}", "size": size,
                       "checksum": checksum, "timestamp": timestamp, "version": version,
                       "version_string": ".".join(map(str, version)) if version is not None else None})
    return result


def _read_exception(reader, entry):
    _require(entry["bytes"] >= EXCEPTION_BYTES, "TRUNCATED_EXCEPTION_STREAM")
    raw = reader.read(entry["rva"], EXCEPTION_BYTES, "exception stream")
    thread_id, alignment, code, flags, record, address, count, unused = struct.unpack_from(
        "<IIIIQQII", raw)
    _require(thread_id > 0, "INVALID_EXCEPTION_THREAD_ID")
    _require(count <= 15, "EXCEPTION_PARAMETER_LIMIT")
    parameters = list(struct.unpack_from("<15Q", raw, 40)[:count])
    context_size, context_rva = struct.unpack_from("<II", raw, 160)
    context = _location(reader, context_size, context_rva, "exception thread context")
    access = None
    if code == ACCESS_VIOLATION:
        _require(count >= 2, "ACCESS_VIOLATION_PARAMETERS_MISSING")
        operation = {0: "READ", 1: "WRITE", 8: "EXECUTE"}.get(parameters[0], "UNKNOWN")
        access = {"operation": operation, "operation_code": parameters[0],
                  "invalid_address": parameters[1],
                  "invalid_address_hex": f"0x{parameters[1]:016X}"}
    return {"thread_id": thread_id, "alignment_word": alignment,
            "unused_alignment_word": unused, "code": code, "code_hex": f"0x{code:08X}",
            "flags": flags, "address": address, "address_hex": f"0x{address:016X}",
            "chained_record_address": record, "parameter_count": count,
            "parameters": parameters, "thread_context": context, "access_violation": access}


def _read_misc(reader, entry):
    _require(entry["bytes"] >= 24, "TRUNCATED_MISC_INFO")
    size, flags, pid, created, user, kernel = struct.unpack(
        "<6I", reader.read(entry["rva"], 24, "misc info"))
    _require(24 <= size <= entry["bytes"], "INVALID_MISC_INFO_SIZE")
    if flags & 1:
        _require(pid > 0, "INVALID_MISC_PROCESS_ID")
    return {"bytes": size, "flags": flags, "process_id": pid if flags & 1 else None,
            "process_create_time": created if flags & 2 else None,
            "process_user_time": user if flags & 2 else None,
            "process_kernel_time": kernel if flags & 2 else None}


def _parse(reader, report):
    signature, version, count, directory_rva, checksum, timestamp, flags = HEADER.unpack(
        reader.read(0, HEADER.size, "header"))
    _require(signature == b"MDMP", "INVALID_SIGNATURE")
    _require(version & 0xFFFF == MINIDUMP_VERSION, "UNSUPPORTED_VERSION")
    _require(0 < count <= MAX_STREAMS, "STREAM_COUNT_LIMIT")
    _require(directory_rva >= HEADER.size, "INVALID_DIRECTORY_RVA")
    reader.bounds(directory_rva, count * DIRECTORY.size, "stream directory")
    report["header"] = {"version": version, "version_low": version & 0xFFFF,
                        "stream_count": count, "directory_rva": directory_rva,
                        "checksum": checksum, "timestamp": timestamp, "flags": flags}
    by_type = {}
    for index in range(count):
        kind, size, rva = DIRECTORY.unpack(reader.read(
            directory_rva + index * DIRECTORY.size, DIRECTORY.size, "directory entry"))
        _require(kind not in by_type, "DUPLICATE_STREAM_TYPE: " + str(kind))
        entry = dict(stream_type=kind, **_location(reader, size, rva, "stream " + str(kind)))
        by_type[kind] = entry
        report["streams"].append(entry)
    _require(EXCEPTION_STREAM in by_type, "MISSING_EXCEPTION_STREAM")
    _require(MODULE_LIST_STREAM in by_type, "MISSING_MODULE_LIST_STREAM")
    report["exception"] = _read_exception(reader, by_type[EXCEPTION_STREAM])
    report["modules"] = _read_modules(reader, by_type[MODULE_LIST_STREAM])
    if MISC_INFO_STREAM in by_type:
        report["process_info"] = _read_misc(reader, by_type[MISC_INFO_STREAM])
        report["process_id"] = report["process_info"]["process_id"]
    if report["process_id"] is None:
        report["pid_binding"] = "MISSING"
        report["warnings"].append("DUMP_PROCESS_ID_UNAVAILABLE")
    elif report["expected_pid"] is None:
        report["pid_binding"] = "NOT_REQUESTED"
    elif report["process_id"] == report["expected_pid"]:
        report["pid_binding"] = "MATCH"
    else:
        report["pid_binding"] = "MISMATCH"
    address = report["exception"]["address"]
    candidates = []
    for module in report["modules"]:
        if module["base"] <= address < module["base"] + module["size"]:
            rva = address - module["base"]
            candidates.append(dict(module, rva=rva, rva_hex=f"0x{rva:X}"))
    report["fault_module_candidates"] = candidates
    report["fault_module_status"] = "MATCH" if len(candidates) == 1 else (
        "UNKNOWN" if not candidates else "AMBIGUOUS")
    if len(candidates) == 1:
        report["fault_module"] = candidates[0]
    else:
        report["warnings"].append("FAULT_MODULE_" + report["fault_module_status"])
    if report["exception"]["thread_context"]["bytes"] == 0:
        report["warnings"].append("THREAD_CONTEXT_UNAVAILABLE")
    _require(report["pid_binding"] != "MISMATCH", "PROCESS_ID_MISMATCH")
    report["status"] = "PARTIAL" if report["warnings"] else "OK"


def parse_minidump(path, expected_pid=None):
    """Return bounded exception/module evidence, or an explicit incomplete status.

    A missing process ID or unmatched/ambiguous fault module is PARTIAL. A supplied
    PID mismatch, malformed structure, unsafe file, or observed file change is
    INVALID. Files over 256 MiB are TOO_LARGE and are not read or hashed. Only the
    dump's captured PID is compared; the exception thread ID is never used as PID.
    """
    report = {"schema": SCHEMA, "status": "INVALID", "name": None, "bytes": None,
              "sha256": None, "limit_bytes": MAX_BYTES, "source_status": "NOT_READ",
              "expected_pid": expected_pid if type(expected_pid) is int else None,
              "process_id": None, "pid_binding": "UNAVAILABLE",
              "process_info": None, "header": None, "streams": [], "exception": None,
              "modules": [], "fault_module_status": "UNAVAILABLE", "fault_module": None,
              "fault_module_candidates": [], "native_stack_unwound": False,
              "interpretation": "Captured exception location and loaded-module metadata only; "
                                "no native stack unwinding or root-cause diagnosis.",
              "warnings": [], "error": None}
    try:
        _require(expected_pid is None or (type(expected_pid) is int and 0 < expected_pid < 1 << 32),
                 "INVALID_EXPECTED_PID")
        path = Path(os.path.abspath(os.fspath(path)))
        report["name"] = path.name
        _ordinary_parents(path)
        before = path.lstat()
        _require(not _linked(before) and stat.S_ISREG(before.st_mode), "UNSAFE_FILE")
        report["bytes"] = before.st_size
        if before.st_size > MAX_BYTES:
            report.update(status="TOO_LARGE", error="FILE_SIZE_LIMIT")
            return report
        with _open_file(path) as stream:
            opened = os.fstat(stream.fileno())
            _require(not _linked(opened) and stat.S_ISREG(opened.st_mode), "UNSAFE_OPENED_FILE")
            _require(_identity(before) == _identity(opened), "SOURCE_CHANGED_BEFORE_READ")
            report["source_status"] = "READING"
            try:
                report["sha256"] = _hash_stream(stream, before.st_size)
                _parse(_Reader(stream, before.st_size), report)
            except (InvalidDump, UnicodeError, struct.error, OSError) as exc:
                report.update(status="INVALID", error=f"{type(exc).__name__}: {exc}"[:2048])
            after_open = os.fstat(stream.fileno())
            _require(_identity(opened) == _identity(after_open), "SOURCE_CHANGED_DURING_READ")
        after_path = path.lstat()
        _require(not _linked(after_path) and _identity(before) == _identity(after_path),
                 "SOURCE_CHANGED_AFTER_READ")
        _ordinary_parents(path)
        report["source_status"] = "UNCHANGED"
    except (InvalidDump, UnicodeError, struct.error, OSError, TypeError, ValueError) as exc:
        report.update(status="INVALID", error=f"{type(exc).__name__}: {exc}"[:2048])
        if "SOURCE_CHANGED" in str(exc):
            report["source_status"] = "CHANGED"
    return report
