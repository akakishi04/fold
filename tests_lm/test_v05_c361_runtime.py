"""C361 runtime boundary fixtures: temporary bytes and mocked Windows APIs."""
from __future__ import annotations

from contextlib import contextmanager
import copy
import ctypes
import hashlib
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from tools import c361_runtime as runtime


def record(path):
    raw = path.read_bytes()
    return dict(path=str(path), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


class RecordingCache:
    """Stand-in for the real native lease cache; hash actual temporary bytes."""

    def __init__(self):
        self.paths = []

    def sha(self, path):
        self.paths.append(path)
        return hashlib.sha256(path.read_bytes()).hexdigest()


@contextmanager
def fake_windows_images(paths, inventories, *, needed_override=None, truncated=False):
    """Exercise the actual ctypes enumeration loop without loading WinDLLs."""
    calls = []

    def enumerate_modules(process, handles, capacity, needed, flags):
        index = min(len(calls), len(inventories) - 1)
        selected = inventories[index]
        calls.append((process, capacity, flags))
        for slot, module_id in enumerate(selected):
            handles[slot] = module_id
        needed._obj.value = (len(selected) * ctypes.sizeof(ctypes.c_void_p)
                             if needed_override is None else needed_override)
        return 1

    def module_filename(handle, buffer, capacity):
        buffer.value = str(paths[handle])
        return capacity - 1 if truncated else len(buffer.value)

    kernel = SimpleNamespace(GetCurrentProcess=Mock(return_value=1234),
                             GetModuleFileNameW=Mock(side_effect=module_filename),
                             CloseHandle=Mock())
    psapi = SimpleNamespace(EnumProcessModulesEx=Mock(side_effect=enumerate_modules))

    def library(name, *, use_last_error):
        if not use_last_error:
            raise AssertionError("WinDLL error capture must be enabled")
        return {"kernel32": kernel, "psapi": psapi}[name]

    # Replacing only this module's os binding avoids changing pathlib's host
    # flavour while the actual temporary files remain valid on Linux/Windows.
    fake_os = SimpleNamespace(name="nt", path=SimpleNamespace(normcase=lambda name: name.lower()))
    with patch.object(runtime, "os", fake_os), patch.object(ctypes, "WinDLL", library, create=True):
        yield kernel, psapi, calls


class C361RuntimeTests(unittest.TestCase):
    def test_child_identity_changes_only_workspace_and_does_not_alias_parent(self):
        qualified = dict(environment={"CUBLAS_WORKSPACE_CONFIG": None, "OMP_NUM_THREADS": "2"},
                         python={"version": "invented", "paths": ["kept"]}, dtype="float32")
        before = copy.deepcopy(qualified)
        child = runtime.child_base_identity(qualified)
        expected = copy.deepcopy(qualified)
        expected["environment"]["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"
        self.assertEqual(child, expected)
        self.assertEqual(qualified, before)
        child["environment"]["OMP_NUM_THREADS"] = "changed"
        child["python"]["paths"].append("changed")
        self.assertEqual(qualified, before)

    def test_hold_images_requires_existing_absolute_matching_bytes_and_cache_hash(self):
        with tempfile.TemporaryDirectory() as folder:
            path = (Path(folder) / "invented.dll").resolve()
            path.write_bytes(b"invented-runtime")
            descriptor = record(path)
            cache = RecordingCache()
            runtime.hold_images([descriptor], cache)
            self.assertEqual(cache.paths, [path])
            with self.assertRaisesRegex(ValueError, "duplicate"):
                runtime.hold_images([descriptor, dict(descriptor)], cache)
            self.assertEqual(cache.paths, [path])
            for changed in (dict(descriptor, bytes=descriptor["bytes"] + 1),
                            dict(descriptor, sha256="0" * 64),
                            dict(descriptor, path="relative.dll")):
                with self.subTest(changed=changed), self.assertRaises(ValueError):
                    runtime.hold_images([changed], cache)
            missing = dict(descriptor, path=str(path.with_name("missing.dll")))
            with self.assertRaises((FileNotFoundError, ValueError)):
                runtime.hold_images([missing], cache)
            self.assertFalse(path.with_name("missing.dll").exists())

    def test_check_images_allows_protected_subset_and_rejects_new_images(self):
        with tempfile.TemporaryDirectory() as folder:
            paths = [(Path(folder) / name).resolve() for name in ("a.dll", "b.dll", "new.dll")]
            for index, path in enumerate(paths):
                path.write_bytes(bytes([index]) * 8)
            protected = [record(path) for path in paths[:2]]
            before = copy.deepcopy(protected)
            with patch.object(runtime, "loaded_images", return_value=[str(paths[0])]):
                result = runtime.check_images(protected)
            self.assertEqual(result, dict(images=1, inventory_sha256=runtime.b.digest([protected[0]])))
            with patch.object(runtime, "loaded_images", return_value=[str(paths[0]), str(paths[2])]):
                with self.assertRaisesRegex(ValueError, "unprotected"):
                    runtime.check_images(protected)
            self.assertEqual(protected, before)

    def test_check_images_rejects_same_size_tamper_and_duplicate_protection(self):
        with tempfile.TemporaryDirectory() as folder:
            path = (Path(folder) / "runtime.dll").resolve()
            path.write_bytes(b"original")
            descriptor = record(path)
            with patch.object(runtime, "loaded_images", return_value=[str(path)]):
                with self.assertRaisesRegex(ValueError, "duplicate"):
                    runtime.check_images([descriptor, dict(descriptor)])
                path.write_bytes(b"modified")
                self.assertEqual(path.stat().st_size, descriptor["bytes"])
                with self.assertRaisesRegex(ValueError, "changed"):
                    runtime.check_images([descriptor])
                path.unlink()
                with self.assertRaises((FileNotFoundError, ValueError)):
                    runtime.check_images([descriptor])

    def test_image_records_bind_full_inventory_size_and_actual_hash(self):
        with tempfile.TemporaryDirectory() as folder:
            paths = [(Path(folder) / name).resolve() for name in ("a.dll", "b.dll")]
            for index, path in enumerate(paths):
                path.write_bytes(b"image" + bytes([index]))
            hash_file = Mock(side_effect=runtime.b.sha256_file)
            with patch.object(runtime, "loaded_images", return_value=[str(path) for path in paths]):
                actual = runtime.image_records(hash_file=hash_file)
            self.assertEqual(actual, [record(path) for path in paths])
            self.assertEqual([call.args[0] for call in hash_file.call_args_list], paths)

    def test_loaded_images_stabilize_after_growth_and_keep_borrowed_handles_open(self):
        with tempfile.TemporaryDirectory() as folder:
            paths = {1: (Path(folder) / "a.dll").resolve(), 2: (Path(folder) / "b.dll").resolve()}
            for path in paths.values():
                path.write_bytes(b"invented")
            with fake_windows_images(paths, [[1], [1, 2], [2, 1]]) as (kernel, psapi, calls):
                actual = runtime.loaded_images()
            self.assertEqual(actual, sorted(str(path) for path in paths.values()))
            self.assertEqual(len(calls), 3)
            self.assertTrue(all(process == 1234 and flags == 3 for process, _, flags in calls))
            self.assertIs(kernel.GetCurrentProcess.restype, ctypes.c_void_p)
            self.assertEqual(kernel.GetModuleFileNameW.argtypes,
                             [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_uint32])
            self.assertIs(psapi.EnumProcessModulesEx.restype, ctypes.c_int32)
            kernel.CloseHandle.assert_not_called()

    def test_loaded_images_reject_bad_counts_and_an_unstable_inventory(self):
        with tempfile.TemporaryDirectory() as folder:
            paths = {1: (Path(folder) / "a.dll").resolve(), 2: (Path(folder) / "b.dll").resolve()}
            for path in paths.values():
                path.write_bytes(b"invented")
            oversized = (runtime.MAX_IMAGES + 1) * ctypes.sizeof(ctypes.c_void_p)
            for count in (0, 1, oversized):
                with self.subTest(count=count), \
                     fake_windows_images(paths, [[1]], needed_override=count) as (kernel, _, _):
                    with self.assertRaisesRegex(ValueError, "count bound"):
                        runtime.loaded_images()
                    kernel.GetModuleFileNameW.assert_not_called()
                    kernel.CloseHandle.assert_not_called()
            with fake_windows_images(paths, [[1], [1, 2], [1], [1, 2]]) as (kernel, _, calls):
                with self.assertRaisesRegex(ValueError, "did not stabilize"):
                    runtime.loaded_images()
                self.assertEqual(len(calls), 4)
                kernel.CloseHandle.assert_not_called()

    def test_loaded_images_reject_truncated_paths_and_nonwindows_environment(self):
        with tempfile.TemporaryDirectory() as folder:
            path = (Path(folder) / "a.dll").resolve()
            path.write_bytes(b"invented")
            with fake_windows_images({1: path}, [[1]], truncated=True) as (kernel, _, _):
                with self.assertRaisesRegex(ValueError, "truncated"):
                    runtime.loaded_images()
                kernel.CloseHandle.assert_not_called()
        with patch.object(runtime, "os", SimpleNamespace(name="posix")):
            with self.assertRaisesRegex(ValueError, "Windows"):
                runtime.loaded_images()

    def test_gpu_probe_discovers_then_leases_before_separate_deciding_work(self):
        from fold_lm.v05 import c361_precision_adapter as adapter
        from tools import verification_baseline as shared

        for bad_lease in (False, True):
            with self.subTest(bad_lease=bad_lease), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary).resolve()
                path = root / "nvcuda.dll"
                path.write_bytes(b"invented image bytes")
                descriptor = record(path)
                events = []
                held = False
                lease_open = False
                discovery = dict(forwards=9, core_calls=6, model_constructions=9, deciding=False)
                deciding = dict(cases=[dict(arm="invented-protected-case", witness=17)],
                                forwards=21, core_calls=14, model_constructions=9)

                def configure(device):
                    self.assertEqual(device, "cuda:0")
                    events.append("configure")
                    return dict(invented_runtime=True)

                def discover():
                    self.assertFalse(lease_open)
                    events.append("discovery")
                    return dict(discovery)

                def driver_version():
                    events.append("driver")
                    return 13000

                def images():
                    events.append("inventory")
                    return [dict(descriptor)]

                def protected_cases():
                    self.assertTrue(lease_open and held)
                    events.append("protected")
                    return copy.deepcopy(deciding)

                def hash_under_lease(image_path):
                    nonlocal held
                    self.assertTrue(lease_open)
                    self.assertEqual(image_path, path)
                    events.append("recheck" if held else "held")
                    held = True
                    return "0" * 64 if bad_lease else hashlib.sha256(path.read_bytes()).hexdigest()

                @contextmanager
                def leased(actual_root, actual_folder, label):
                    nonlocal lease_open
                    self.assertEqual((actual_root, actual_folder, label),
                                     (root, root, "c361-gpu-prerequisite"))
                    events.append("open")
                    lease_open = True
                    try:
                        yield SimpleNamespace(sha=hash_under_lease)
                    finally:
                        events.append("close")
                        lease_open = False

                with patch.object(adapter, "configure_runtime", side_effect=configure), \
                     patch.object(runtime, "_discovery_cases", side_effect=discover), \
                     patch.object(runtime, "_driver_api_version", side_effect=driver_version), \
                     patch.object(runtime, "image_records", side_effect=images), \
                     patch.object(runtime, "loaded_images", return_value=[str(path)]), \
                     patch.object(runtime, "_qualification_cases", side_effect=protected_cases) as qualify, \
                     patch.object(shared, "locked_cache", side_effect=leased), \
                     patch.object(runtime.importlib, "import_module", return_value=SimpleNamespace()):
                    if bad_lease:
                        with self.assertRaisesRegex(ValueError, "lease/hash mismatch"):
                            runtime.gpu_probe(root, root)
                        qualify.assert_not_called()
                    else:
                        result = runtime.gpu_probe(root, root)
                        self.assertEqual(result["discovery"], discovery)
                        self.assertFalse(result["discovery"]["deciding"])
                        self.assertEqual(result["cases"], deciding["cases"])
                        self.assertEqual((result["forwards"], result["core_calls"], result["model_constructions"]),
                                         (21, 14, 9))
                        self.assertEqual(result["status"], "PASS")
                prefix = ["configure", "discovery", "driver", "inventory", "open", "held"]
                self.assertEqual(events, prefix + (["close"] if bad_lease else
                                                  ["protected", "recheck", "driver", "close"]))


if __name__ == "__main__":
    unittest.main()
