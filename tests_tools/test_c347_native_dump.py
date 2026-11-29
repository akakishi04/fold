"""Synthetic minidump metadata fixtures, outside the FOLD scientific regression."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import struct
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from tools import c347_native_dump as d


BASE = 0x00007FF900000000
PID = 100756
TID = 54324


def dump_fixture(*, modules=None, address=BASE + 0x123, operation=0,
                 invalid_address=0x20, code=0xC0000005, parameters=None,
                 pid=PID, misc=True, misc_flags=3, version=0xA793,
                 extra_streams=(), context=b"C" * 32):
    """Build documented pack4 structures independently of the production reader."""
    modules = modules if modules is not None else [
        (BASE, 0x20000, r"C:\Python\python313.dll", (3, 13, 15, 0))]
    number = 2 + int(misc) + len(extra_streams)
    data = bytearray(32 + number * 12)
    locations = {"directory": 32, "names": [], "module_rows": []}

    def append(raw):
        offset = len(data)
        data.extend(raw)
        return offset

    context_rva = append(context) if context else 0
    module_records = []
    for base, size, name, file_version in modules:
        name_bytes = name.encode("utf-16-le")
        name_rva = append(struct.pack("<I", len(name_bytes)) + name_bytes + b"\x00\x00")
        locations["names"].append(name_rva)
        fixed = (0,) * 13 if file_version is None else (
            0xFEEF04BD, 0x10000,
            file_version[0] << 16 | file_version[1],
            file_version[2] << 16 | file_version[3], *([0] * 9))
        row = struct.pack("<QIIII", base, size, 0, 1795850000, name_rva)
        row += struct.pack("<13I", *fixed) + struct.pack("<IIIIQQ", 0, 0, 0, 0, 0, 0)
        assert len(row) == 108
        module_records.append(row)
    module_bytes = struct.pack("<I", len(module_records)) + b"".join(module_records)
    module_rva = append(module_bytes)
    locations["modules"] = module_rva
    locations["module_rows"] = [module_rva + 4 + i * 108 for i in range(len(modules))]
    if parameters is None:
        parameters = [operation, invalid_address] if code == 0xC0000005 else []
    raw_exception = struct.pack("<IIIIQQII15QII", TID, 0, code, 0, 0, address,
                                len(parameters), 0,
                                *(list(parameters) + [0] * (15 - len(parameters))),
                                len(context), context_rva)
    exception_rva = append(raw_exception)
    locations["exception"] = exception_rva
    streams = [(4, len(module_bytes), module_rva), (6, len(raw_exception), exception_rva)]
    if misc:
        misc_bytes = struct.pack("<6I", 24, misc_flags, pid, 1795850000, 1, 2)
        misc_rva = append(misc_bytes)
        locations["misc"] = misc_rva
        streams.append((15, len(misc_bytes), misc_rva))
    for kind, raw in extra_streams:
        streams.append((kind, len(raw), append(raw)))
    struct.pack_into("<4sIIIIIQ", data, 0, b"MDMP", version, len(streams), 32, 0, 1795853184, 0)
    for index, stream in enumerate(streams):
        struct.pack_into("<III", data, 32 + index * 12, *stream)
    locations["streams"] = streams
    return data, locations


class NativeDumpTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.path = self.root / "probe.dmp"

    def parse(self, data, expected_pid=PID):
        self.path.write_bytes(data)
        result = d.parse_minidump(self.path, expected_pid)
        json.dumps(result, allow_nan=False)
        return result

    def invalid(self, data, marker=None):
        result = self.parse(data)
        self.assertEqual(result["status"], "INVALID", result)
        if marker:
            self.assertIn(marker, result["error"])
        return result

    def test_valid_x64_metadata_and_unchanged_original(self):
        data, _ = dump_fixture()
        result = self.parse(data)
        self.assertEqual(result["status"], "OK", result)
        self.assertEqual(result["source_status"], "UNCHANGED")
        self.assertEqual(result["bytes"], len(data))
        self.assertEqual(result["sha256"], hashlib.sha256(data).hexdigest())
        self.assertEqual(result["process_id"], PID)
        self.assertEqual(result["pid_binding"], "MATCH")
        self.assertEqual(result["exception"]["thread_id"], TID)
        self.assertEqual(result["fault_module"]["basename"], "python313.dll")
        self.assertEqual(result["fault_module"]["base"], BASE)
        self.assertEqual(result["fault_module"]["rva"], 0x123)
        self.assertEqual(result["fault_module"]["version"], [3, 13, 15, 0])
        self.assertFalse(result["native_stack_unwound"])
        self.assertEqual(self.path.read_bytes(), data)
        self.assertEqual([p.name for p in self.root.iterdir()], ["probe.dmp"])

    def test_fault_instruction_is_not_inaccessible_data_address(self):
        data, _ = dump_fixture(address=BASE + 0x456, invalid_address=0x20)
        result = self.parse(data)
        self.assertEqual(result["exception"]["address"], BASE + 0x456)
        self.assertEqual(result["exception"]["access_violation"]["invalid_address"], 0x20)
        self.assertEqual(result["fault_module"]["rva"], 0x456)

    def test_access_operation_read_write_execute_and_unknown(self):
        for code, operation in ((0, "READ"), (1, "WRITE"), (8, "EXECUTE"), (17, "UNKNOWN")):
            with self.subTest(code=code):
                result = self.parse(dump_fixture(operation=code)[0])
                self.assertEqual(result["status"], "OK")
                self.assertEqual(result["exception"]["access_violation"]["operation"], operation)

    def test_other_native_exception_does_not_invent_access_parameters(self):
        result = self.parse(dump_fixture(code=0xC00000FD)[0])
        self.assertEqual(result["status"], "OK")
        self.assertEqual(result["exception"]["code_hex"], "0xC00000FD")
        self.assertIsNone(result["exception"]["access_violation"])

    def test_alignment_storage_does_not_impose_an_undocumented_zero_requirement(self):
        data, places = dump_fixture()
        struct.pack_into("<I", data, places["exception"] + 4, 0x12345678)
        struct.pack_into("<I", data, places["exception"] + 36, 0x87654321)
        result = self.parse(data)
        self.assertEqual(result["status"], "OK")
        self.assertEqual(result["pid_binding"], "MATCH")
        self.assertEqual(result["exception"]["code"], 0xC0000005)
        self.assertEqual(result["exception"]["address"], BASE + 0x123)
        self.assertEqual(result["exception"]["alignment_word"], 0x12345678)
        self.assertEqual(result["exception"]["unused_alignment_word"], 0x87654321)

    def test_missing_misc_or_unused_pid_flag_is_partial(self):
        for settings in ({"misc": False}, {"misc_flags": 0}):
            with self.subTest(settings=settings):
                result = self.parse(dump_fixture(**settings)[0])
                self.assertEqual(result["status"], "PARTIAL")
                self.assertEqual(result["pid_binding"], "MISSING")
                self.assertIsNone(result["process_id"])

    def test_pid_mismatch_is_invalid_and_thread_id_is_never_pid(self):
        data, _ = dump_fixture()
        for wanted in (42, TID):
            with self.subTest(wanted=wanted):
                result = self.parse(data, wanted)
                self.assertEqual(result["status"], "INVALID")
                self.assertEqual(result["pid_binding"], "MISMATCH")
                self.assertEqual(result["process_id"], PID)
                self.assertIsNotNone(result["exception"])

    def test_optional_expected_pid_does_not_claim_identity_binding(self):
        result = self.parse(dump_fixture()[0], None)
        self.assertEqual(result["status"], "OK")
        self.assertEqual(result["pid_binding"], "NOT_REQUESTED")

    def test_module_range_is_half_open(self):
        for address, expected in ((BASE, "MATCH"), (BASE + 0x1FFFF, "MATCH"),
                                  (BASE - 1, "UNKNOWN"), (BASE + 0x20000, "UNKNOWN")):
            with self.subTest(address=address):
                result = self.parse(dump_fixture(address=address)[0])
                self.assertEqual(result["fault_module_status"], expected)
                self.assertEqual(result["status"], "OK" if expected == "MATCH" else "PARTIAL")

    def test_overlapping_images_are_ambiguous(self):
        modules = [(BASE, 0x1000, "one.dll", None),
                   (BASE + 0x100, 0x1000, "two.dll", (1, 2, 3, 4))]
        result = self.parse(dump_fixture(modules=modules)[0])
        self.assertEqual(result["status"], "PARTIAL")
        self.assertEqual(result["fault_module_status"], "AMBIGUOUS")
        self.assertEqual(len(result["fault_module_candidates"]), 2)
        self.assertIsNone(result["fault_module"])

    def test_zero_module_inventory_and_missing_context_are_partial(self):
        for settings, warning in (({"modules": []}, "FAULT_MODULE_UNKNOWN"),
                                  ({"context": b""}, "THREAD_CONTEXT_UNAVAILABLE")):
            with self.subTest(settings=settings):
                result = self.parse(dump_fixture(**settings)[0])
                self.assertEqual(result["status"], "PARTIAL")
                self.assertIn(warning, result["warnings"])

    def test_unknown_optional_stream_and_high_version_bits_are_supported(self):
        result = self.parse(dump_fixture(version=0x1234A793, extra_streams=((0x10000, b"optional"),))[0])
        self.assertEqual(result["status"], "OK")
        self.assertEqual(result["header"]["version_low"], 0xA793)
        self.assertEqual(result["streams"][-1]["stream_type"], 0x10000)

    def test_signature_and_low_version_must_match(self):
        data, _ = dump_fixture(version=0xA794)
        self.invalid(data, "UNSUPPORTED_VERSION")
        data, _ = dump_fixture()
        data[:4] = b"BAD!"
        self.invalid(data, "INVALID_SIGNATURE")

    def test_truncated_file_and_short_required_stream_are_invalid(self):
        data, _ = dump_fixture()
        for sliced in (data[:16], data[:40], data[:-1]):
            with self.subTest(length=len(sliced)):
                self.invalid(sliced)
        for index, short in ((0, 3), (1, 167), (2, 23)):
            data, _ = dump_fixture()
            struct.pack_into("<I", data, 32 + index * 12 + 4, short)
            self.invalid(data, "TRUNCATED")

    def test_huge_directory_and_module_counts_are_rejected_before_allocation(self):
        for count in (0, 65, 0xFFFFFFFF):
            data, _ = dump_fixture()
            struct.pack_into("<I", data, 8, count)
            self.invalid(data, "STREAM_COUNT_LIMIT")
        data, places = dump_fixture()
        struct.pack_into("<I", data, places["modules"], 4097)
        self.invalid(data, "MODULE_COUNT_LIMIT")

    def test_module_count_must_fit_declared_stream_size(self):
        data, places = dump_fixture()
        struct.pack_into("<I", data, places["modules"], 2)
        self.invalid(data, "TRUNCATED_MODULE_ARRAY")

    def test_duplicate_required_and_unknown_streams_are_rejected(self):
        for kind in (6, 0x10000):
            extras = ((kind, b"x"),) if kind == 6 else ((kind, b"x"), (kind, b"y"))
            self.invalid(dump_fixture(extra_streams=extras)[0], "DUPLICATE_STREAM_TYPE")

    def test_missing_required_exception_or_module_stream_is_invalid(self):
        for index, marker in ((0, "MISSING_MODULE_LIST_STREAM"), (1, "MISSING_EXCEPTION_STREAM")):
            data, _ = dump_fixture()
            struct.pack_into("<I", data, 32 + index * 12, 0x10001)
            self.invalid(data, marker)

    def test_optional_stream_and_directory_rvas_are_still_bounded(self):
        data, _ = dump_fixture(extra_streams=((0x10000, b"x"),))
        struct.pack_into("<I", data, 32 + 3 * 12 + 8, len(data) + 1)
        self.invalid(data, "OUT_OF_BOUNDS")
        data, _ = dump_fixture()
        struct.pack_into("<I", data, 12, 16)
        self.invalid(data, "INVALID_DIRECTORY_RVA")
        data, _ = dump_fixture()
        struct.pack_into("<I", data, 12, len(data))
        self.invalid(data, "OUT_OF_BOUNDS")

    def test_utf16_lengths_and_data_are_checked(self):
        for length in (0, 3, 32770):
            data, places = dump_fixture()
            struct.pack_into("<I", data, places["names"][0], length)
            self.invalid(data, "INVALID_UTF16_LENGTH")
        for value in (b"\x00\xd8", b"\x00\x00"):
            data, places = dump_fixture()
            name = places["names"][0]
            struct.pack_into("<I", data, name, 2)
            data[name + 4:name + 6] = value
            self.invalid(data)
        data, places = dump_fixture()
        struct.pack_into("<I", data, places["module_rows"][0] + 20, len(data) - 2)
        self.invalid(data, "OUT_OF_BOUNDS")

    def test_exception_parameters_and_context_are_bounded(self):
        for count, marker in ((16, "EXCEPTION_PARAMETER_LIMIT"), (1, "ACCESS_VIOLATION_PARAMETERS_MISSING")):
            data, places = dump_fixture()
            struct.pack_into("<I", data, places["exception"] + 32, count)
            self.invalid(data, marker)
        data, places = dump_fixture()
        struct.pack_into("<I", data, places["exception"] + 164, len(data))
        self.invalid(data, "OUT_OF_BOUNDS")

    def test_misc_info_length_and_flagged_zero_pid_are_invalid(self):
        for size in (20, 25, 0xFFFFFFFF):
            data, places = dump_fixture()
            struct.pack_into("<I", data, places["misc"], size)
            self.invalid(data, "INVALID_MISC_INFO_SIZE")
        self.invalid(dump_fixture(pid=0)[0], "INVALID_MISC_PROCESS_ID")

    def test_module_address_overflow_and_bad_version_info_are_invalid(self):
        modules = [((1 << 64) - 2, 4, "overflow.dll", None)]
        self.invalid(dump_fixture(modules=modules)[0], "MODULE_ADDRESS_OVERFLOW")
        data, places = dump_fixture()
        struct.pack_into("<I", data, places["module_rows"][0] + 24, 0xDEADBEEF)
        self.invalid(data, "INVALID_VERSION_INFO_SIGNATURE")

    def test_module_secondary_locations_are_bounded(self):
        for offset in (76, 84):
            data, places = dump_fixture()
            struct.pack_into("<II", data, places["module_rows"][0] + offset, 16, len(data) - 1)
            self.invalid(data, "OUT_OF_BOUNDS")

    def test_links_directories_and_missing_files_are_not_read(self):
        self.path.write_bytes(dump_fixture()[0])
        link = self.root / "linked.dmp"
        link.symlink_to(self.path)
        parent_link = self.root / "linked-parent"
        parent_link.symlink_to(self.root, target_is_directory=True)
        for path in (link, parent_link / self.path.name, self.root, self.root / "missing.dmp"):
            with self.subTest(path=path):
                result = d.parse_minidump(path, PID)
                self.assertEqual(result["status"], "INVALID")
                self.assertIsNone(result["sha256"])

    def test_reparse_attribute_is_rejected_before_open(self):
        self.path.write_bytes(dump_fixture()[0])
        original = Path.lstat
        def flagged(path):
            info = original(path)
            if path == self.path:
                return SimpleNamespace(st_mode=info.st_mode, st_file_attributes=0x400)
            return info
        with patch.object(Path, "lstat", flagged), patch.object(d, "_open_file", side_effect=AssertionError("opened")):
            result = d.parse_minidump(self.path, PID)
        self.assertEqual(result["status"], "INVALID")
        self.assertIn("UNSAFE_FILE", result["error"])

    def test_source_replacement_before_read_is_detected(self):
        self.path.write_bytes(dump_fixture()[0])
        replacement = self.root / "replacement.dmp"
        replacement.write_bytes(self.path.read_bytes())
        original = d._open_file
        def replaced(path):
            os.replace(replacement, path)
            return original(path)
        with patch.object(d, "_open_file", replaced), patch.object(d, "_hash_stream", side_effect=AssertionError("hashed")):
            result = d.parse_minidump(self.path, PID)
        self.assertEqual(result["status"], "INVALID")
        self.assertEqual(result["source_status"], "CHANGED")
        self.assertIn("SOURCE_CHANGED_BEFORE_READ", result["error"])

    def test_source_change_during_metadata_parse_is_detected(self):
        self.path.write_bytes(dump_fixture()[0])
        original = d._Reader.read
        def changed(reader, offset, count, label):
            raw = original(reader, offset, count, label)
            if label == "header":
                with self.path.open("ab") as stream:
                    stream.write(b"changed")
            return raw
        with patch.object(d._Reader, "read", changed):
            result = d.parse_minidump(self.path, PID)
        self.assertEqual(result["status"], "INVALID")
        self.assertEqual(result["source_status"], "CHANGED")

    def test_size_limit_prevents_open_and_hash(self):
        with self.path.open("wb") as stream:
            stream.truncate((256 << 20) + 1)
        with patch.object(d, "_open_file", side_effect=AssertionError("opened")):
            result = d.parse_minidump(self.path, PID)
        self.assertEqual(result["status"], "TOO_LARGE")
        self.assertEqual(result["bytes"], (256 << 20) + 1)
        self.assertIsNone(result["sha256"])

    def test_reader_hashes_in_chunks_and_never_loads_whole_dump(self):
        data, _ = dump_fixture()
        data.extend(b"\x00" * (3 << 20))
        self.path.write_bytes(data)
        original = d._open_file
        reads = []
        class BoundedStream:
            def __init__(self, source): self.source = source
            def __enter__(self): return self
            def __exit__(self, *args): self.source.close()
            def seek(self, *args): return self.source.seek(*args)
            def fileno(self): return self.source.fileno()
            def read(self, size=-1):
                if not 0 <= size <= 1 << 20:
                    raise AssertionError("unbounded read")
                reads.append(size)
                return self.source.read(size)
        with patch.object(d, "_open_file", lambda path: BoundedStream(original(path))):
            result = d.parse_minidump(self.path, PID)
        self.assertEqual(result["status"], "OK")
        self.assertGreater(reads.count(1 << 20), 1)
        self.assertEqual(result["sha256"], hashlib.sha256(data).hexdigest())

    def test_invalid_expected_pids_remain_json_serializable(self):
        data, _ = dump_fixture()
        for pid in (True, False, 0, -1, 1 << 32, "100756", [], {1, 2}):
            with self.subTest(pid=repr(pid)):
                result = self.parse(data, pid)
                self.assertEqual(result["status"], "INVALID")
                self.assertIn("INVALID_EXPECTED_PID", result["error"])

    def test_read_error_is_explicit_and_original_is_preserved(self):
        data, _ = dump_fixture()
        self.path.write_bytes(data)
        with patch.object(d, "_open_file", side_effect=PermissionError("fixture denial")):
            result = d.parse_minidump(self.path, PID)
        self.assertEqual(result["status"], "INVALID")
        self.assertIn("PermissionError", result["error"])
        self.assertEqual(self.path.read_bytes(), data)


if __name__ == "__main__":
    unittest.main()
