"""Prospective verification evidence boundary; no experiment runs at import.

Historical acceptance, newly executed software checks, and current raw input
integrity are different claims.  A certificate is reusable only under an
independently reviewed, explicit SHA256 supplied by its consumer.
"""
from __future__ import annotations

import hashlib
from importlib.machinery import ModuleSpec
import importlib.util
import json
import locale
import os
from pathlib import Path, PurePosixPath
import platform
import re
import shutil
import subprocess
import sys
import sysconfig

QUALIFICATION_ID = "C350-VERIFICATION-BASELINE-1"
SCHEMA = "fold-verification-baseline-v1"
POLICY = "frozen-c350-source-and-current-contracts-fresh-module-processes-v1"
HISTORICAL_HEAD = "5ace50aa451bca94f37e4b6438285b66c8b591a6"
HISTORICAL_TREE = "c788e84a1241f56fff269d34f63ab0fc3fe92288"
HISTORICAL_PUBLICATION = "7b0aaea30269e3e08f89b59adda948e5ab2944c6"
HISTORICAL_ACCEPTANCE = "8367f1da57962fa61a64d05ec6cfcf1f68669e93"
HISTORICAL_FOLDER = "runs/c350-query-swap-aux-86ca8651c96d4eefb5f79c8ec66b4625"
HISTORICAL_SUMMARY_SHA = "aab3c8e03228b60167ea8a7f06a13584bc7bafb5d5173ee92aa26b3914a44b95"
HISTORICAL_ENVELOPE_SHA = "ee393709d7a641d3fd25a09ed4ebcf53ecd5bbeb7ecb835e2de519b567930cf3"
HISTORICAL_IDS_SHA = "c3610cee07be9d4a7d654b29a0b5e5cef6e812f547f37d203ad3e0046eebc6b6"
HISTORICAL_SOURCES_SHA = "d89f6a685c8717bdf433e491889777fc21f200339cad8735cb72f8844f2ddeb4"
HISTORICAL_MANIFEST_SHA = "47bcdee0a517733761b98f981b596ead5dc46aa729d67fa03ac41c5930c1229a"
HISTORICAL_PREFLIGHT_SHA = "762c223d40b9a5afc67a67ffac7876773c4dd75fb5269831d1d1b745f4733faa"
HISTORICAL_VALIDATION_SHA = "c2d68f8a516c5a868465b6a3ec270cfff0fac7e457700da8dbb304c65d45c7b2"
HISTORICAL_CLOSURE_SHA = "cd704a1bda9a7cf9a1d5e61cb3da7d11011653d9fbc916479d15bf12a4fc3b97"
DATA_FOLDER = "runs/c329-budget-66a7cc83726341aaa59542f02bc7a7e5/science"
DATA_FILES = ("dataset.json", "original-prompts.json", "interior-prompts.json")
SCIENCE_FILES = ("experiment-plan.json", "training-traces.json", "trained-models.pt",
                 "evaluations.pt", "measurements.json", "validation-summary.json")
BRANCH = "feat/sft-target-loss"
CURRENT_TEST_MODULES = (
    "tests_lm.test_verification_boundary",
    "tests_lm.test_verification_baseline",
    "tests_lm.test_verification_publication",
    "tests_lm.test_verification_transition",
)
# These controls are checked afresh.  Historical tests see their historical
# versions in a separate exact source tree; their PASS is not a current-state PASS.
MUTABLE_CONTROLS = frozenset({
    "AGENTS.md", "README.md", "docs/experiment-ledger-and-handoff.md",
    "docs/experiment-conversation-handoff-protocol.md", "docs/distribution-status.md",
    "docs/verification-baseline-readiness.md",
})
PUBLICATION_PREFIXES = ("docs/experiment-run-logs/", "docs/verification-run-logs/")
NON_BASELINE_CONSUMER_FILES = frozenset({
    "fold_lm/v05_benchmarks/model_c352_text_memory_connection.py",
    "tests_lm/test_v05_c352_text_memory_connection.py",
    "docs/c352-text-memory-connection-design.md",
})
EXECUTABLE_SUFFIXES = frozenset({".py", ".pyc", ".pyd", ".so", ".dll", ".ps1", ".pth"})
MAX_CERTIFICATE_BYTES = 8 * 1024 * 1024
HEX40 = re.compile(r"[0-9a-f]{40}\Z")
HEX64 = re.compile(r"[0-9a-f]{64}\Z")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def canonical_bytes(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                       allow_nan=False) + "\n").encode("utf-8")


def digest(value):
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def sha256_file(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def strict_loads(text):
    def unique(pairs):
        value = {}
        for key, item in pairs:
            require(key not in value, "duplicate JSON key: " + key)
            value[key] = item
        return value
    def invalid(value):
        raise ValueError("nonfinite JSON: " + value)
    return json.loads(text, object_pairs_hook=unique, parse_constant=invalid)


def read_json(path):
    return strict_loads(Path(path).read_text(encoding="utf-8"))


def write_new_json(path, value):
    with Path(path).open("xb") as stream:
        stream.write(canonical_bytes(value))


def git(root, *arguments):
    return subprocess.check_output(["git", "-C", str(root), *arguments],
                                   stderr=subprocess.STDOUT).decode("utf-8").strip()


def safe_relative(name):
    require(type(name) is str and name and "\\" not in name and ":" not in name
            and "\0" not in name, "invalid relative path")
    path = PurePosixPath(name)
    require(not path.is_absolute() and str(path) == name
            and all(part not in {"", ".", ".."} for part in path.parts), "unsafe relative path")
    return name


def regular_path(root, name):
    root = Path(root).absolute()
    path = root / safe_relative(name)
    for item in (path, *path.parents):
        require(not item.is_symlink() and not (hasattr(item, "is_junction") and item.is_junction()),
                "link/junction in protected path: " + str(item))
        if item == root:
            break
    require(path.is_file() and path.resolve().is_relative_to(root.resolve()), "missing protected file: " + name)
    return path


def git_blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()


def verify_source_bytes(path, oid):
    raw = Path(path).read_bytes()
    normalized = raw.replace(b"\r\n", b"\n")
    require(git_blob(raw) == oid or (raw == normalized.replace(b"\n", b"\r\n")
                                   and git_blob(normalized) == oid), "source byte/blob mismatch: " + str(path))
    return raw


def tree_blobs(root, head):
    require(type(head) is str and HEX40.fullmatch(head), "invalid source HEAD")
    raw = subprocess.check_output(["git", "-C", str(root), "ls-tree", "-r", "-z", head])
    result = {}
    for entry in raw.split(b"\0"):
        if not entry:
            continue
        header, name = entry.split(b"\t", 1)
        mode, kind, oid = header.split()
        name = safe_relative(name.decode("utf-8"))
        require(mode in {b"100644", b"100755"} and kind == b"blob", "nonregular tracked source: " + name)
        require(name not in result, "duplicate tree path")
        result[name] = oid.decode("ascii")
    require(result, "empty tracked source inventory")
    return result


def mutable_control(name):
    return name in MUTABLE_CONTROLS or name.startswith(PUBLICATION_PREFIXES)


def guard_tree(root, expected_head, *, branch=BRANCH):
    require(type(expected_head) is str and HEX40.fullmatch(expected_head), "invalid invocation HEAD")
    require(git(root, "branch", "--show-current") == branch, "wrong branch")
    require(git(root, "rev-parse", "HEAD") == expected_head, "stale invocation HEAD")
    require(not git(root, "status", "--porcelain", "--untracked-files=no"), "dirty tracked tree")


def reject_untracked_code(root, tracked):
    # Runs and virtual environments are outside importable project namespaces.
    # Every top-level package containing tracked executable sources is included.
    roots = {PurePosixPath(name).parts[0] for name in tracked
             if len(PurePosixPath(name).parts) > 1 and Path(name).suffix in EXECUTABLE_SUFFIXES}
    candidates = [p for p in Path(root).iterdir() if p.is_file()]
    for name in sorted(roots):
        folder = Path(root) / name
        if folder.is_dir():
            for directory, dirs, files in os.walk(folder, followlinks=False):
                for item in list(dirs):
                    child = Path(directory) / item
                    require(not child.is_symlink() and not (hasattr(child, "is_junction") and child.is_junction()),
                            "import namespace link: " + str(child))
                dirs[:] = [d for d in dirs if d != "__pycache__"]
                candidates.extend(Path(directory) / file for file in files)
    for path in candidates:
        name = path.relative_to(root).as_posix()
        if path.suffix.lower() in EXECUTABLE_SUFFIXES:
            require(name in tracked, "untracked executable import/launcher source: " + name)


def module_file_origins(module):
    """Return explicit file locations without querying dynamic module attributes.

    Virtual namespaces can inherit display labels such as ``_ops.py`` from
    their class.  Those labels are not imported files.  Real module metadata
    lives in the instance namespace or a file-located import specification.
    Check both locations when present; one must not conceal the other.
    """
    if module is None:
        return ()
    namespace = vars(module)
    origins = [namespace.get("__file__")]
    spec = namespace.get("__spec__")
    if isinstance(spec, ModuleSpec) and spec.has_location:
        origins.append(spec.origin)
    paths = []
    for origin in origins:
        if origin:
            path = Path(origin).resolve()
            if path not in paths:
                paths.append(path)
    return tuple(paths)


def source_snapshot(root, head, hash_file=sha256_file, *, separate_controls=True):
    root = Path(root).resolve()
    tree = tree_blobs(root, head)
    reject_untracked_code(root, tree)
    runtime_prefix = Path(sys.prefix).resolve()
    for module in tuple(sys.modules.values()):
        for path in module_file_origins(module):
            if path.is_relative_to(root) and not path.is_relative_to(runtime_prefix):
                require(path.relative_to(root).as_posix() in tree,
                        "loaded repository module outside tracked source protection: " + str(path))
    frozen, controls, unqualified = {}, {}, {}
    for name, oid in tree.items():
        path = regular_path(root, name)
        hashed = hash_file(path)
        raw = verify_source_bytes(path, oid)
        require(hashlib.sha256(raw).hexdigest() == hashed, "source changed during inventory")
        if separate_controls and mutable_control(name):
            target = controls
        elif separate_controls and name in NON_BASELINE_CONSUMER_FILES:
            target = unqualified
        else:
            target = frozen
        target[name] = {"blob": oid, "sha256": hashed, "bytes": len(raw)}
    return {"head": head, "tree": git(root, "rev-parse", head + "^{tree}"),
            "frozen": frozen, "controls": controls, "unqualified_consumer": unqualified,
            "frozen_sha256": digest(frozen), "controls_sha256": digest(controls),
            "unqualified_consumer_sha256": digest(unqualified)}


def review_bridge(root, current_head, reviewed_head):
    require(type(reviewed_head) is str and HEX40.fullmatch(reviewed_head), "missing reviewed source HEAD")
    subprocess.run(["git", "-C", str(root), "merge-base", "--is-ancestor", reviewed_head, current_head],
                   check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    reviewed = {k: v for k, v in tree_blobs(root, reviewed_head).items() if not mutable_control(k)}
    current = {k: v for k, v in tree_blobs(root, current_head).items() if not mutable_control(k)}
    require(reviewed == current, "noncontrol source changed after independent review")


def operational_guard(root, head):
    guard_tree(root, head)
    text = (Path(root) / "docs/experiment-ledger-and-handoff.md").read_text(encoding="utf-8")
    formal = re.findall(r"(?ms)^## Formal state\s+(.*?)(?=^## |\Z)", text)
    require(len(formal) == 1, "unique Formal state required")
    require(not re.search(r"C\d{3} ACTIVE / (?:NOT YET JUDGED|INVALID ATTEMPT RECOVERY)", formal[0]),
            "scientific experiment is ACTIVE")
    sections = re.findall(r"(?ms)^## Operational state\s+(.*?)(?=^## |\Z)", text)
    require(len(sections) == 1, "unique Operational state required")
    section = sections[0]
    require(section.count(QUALIFICATION_ID + " READY / NOT YET QUALIFIED") == 1,
            "baseline qualification is not READY")
    require(re.findall(r"(?m)^post_authoring_review\s*=\s*(\S+)\s*$", section) == ["PASS"],
            "independent post-authoring review has not passed")
    reviewed = re.findall(r"(?m)^reviewed_source_head\s*=\s*([0-9a-f]{40})\s*$", section)
    require(len(reviewed) == 1, "unique reviewed source HEAD required")
    review_bridge(root, head, reviewed[0])
    return reviewed[0]


def verify_direct_inputs(root, descriptors, hash_file=sha256_file):
    require(type(descriptors) is list and descriptors, "empty direct input closure")
    seen, result = set(), []
    for row in descriptors:
        require(type(row) is dict and set(row) == {"path", "sha256", "bytes", "role"}, "direct input fields")
        name = safe_relative(row["path"])
        require(name not in seen and type(row["sha256"]) is str and HEX64.fullmatch(row["sha256"])
                and type(row["bytes"]) is int and row["bytes"] >= 0
                and type(row["role"]) is str and row["role"], "invalid direct input descriptor")
        seen.add(name)
        path = regular_path(root, name)
        require(path.stat().st_size == row["bytes"] and hash_file(path) == row["sha256"],
                "direct input changed: " + name)
        result.append(dict(row))
    return result


def descriptor(root, path, role, hash_file=sha256_file, expected=None):
    name = Path(path).absolute().relative_to(Path(root).absolute()).as_posix()
    path = regular_path(root, name)
    actual = hash_file(path)
    require(expected is None or actual == expected, "accepted input hash mismatch: " + name)
    return {"path": name, "sha256": actual, "bytes": path.stat().st_size, "role": role}


def native_runtime_identity():
    require(os.name == "nt" and sys.platform == "win32", "native Windows qualification required")
    require(sys.flags.isolated == 1 and sys.dont_write_bytecode and sys.pycache_prefix
            and not Path(sys.pycache_prefix).exists(), "isolated interpreter with a fresh unused bytecode prefix required")
    import numpy as np
    import torch
    require(sys.version_info[:3] == (3, 13, 15) and str(torch.__version__) == "2.10.0+cu130"
            and np.__version__ == "2.3.5", "registered native runtime mismatch")
    torch.set_num_threads(2)
    torch.use_deterministic_algorithms(True)
    require(torch.get_num_threads() == 2 and torch.are_deterministic_algorithms_enabled(), "numeric runtime settings")
    project = Path(__file__).resolve().parents[1]
    base, prefix = Path(sys.base_prefix).resolve(), Path(sys.prefix).resolve()
    runtime_search = []
    for entry in sys.path:
        path = Path(entry).resolve()
        if path.is_relative_to(prefix):
            runtime_search.append(str(path))
            continue
        if path.is_relative_to(project):
            continue
        allowed = (path == base or path == base / "Lib" or path.is_relative_to(base / "DLLs")
                   or path.is_relative_to(prefix / "Lib/site-packages")
                   or (path.parent == base and path.suffix.lower() == ".zip"))
        require(allowed, "runtime search path outside fingerprinted roots: " + str(path))
        runtime_search.append(str(path))
    return {"python": sys.version, "implementation": platform.python_implementation(),
            "cache_tag": sys.implementation.cache_tag, "soabi": sysconfig.get_config_var("SOABI"),
            "executable": str(Path(sys.executable).resolve()), "base_prefix": str(Path(sys.base_prefix).resolve()),
            "prefix": str(Path(sys.prefix).resolve()), "platform": sys.platform,
            "isolated": sys.flags.isolated, "no_user_site": sys.flags.no_user_site,
            "ignore_environment": sys.flags.ignore_environment, "utf8_mode": sys.flags.utf8_mode,
            "fresh_unused_bytecode_prefix": True, "write_bytecode": False,
            "runtime_search_path": runtime_search,
            "windows": list(platform.win32_ver()), "machine": platform.machine(),
            "processor": platform.processor(), "pointer_bits": 8 * __import__("struct").calcsize("P"),
            "torch": str(torch.__version__), "numpy": np.__version__, "torch_config": torch.__config__.show(),
            "device": "cpu", "precision": "float64", "threads": torch.get_num_threads(),
            "interop_threads": torch.get_num_interop_threads(), "deterministic": True,
            "mkldnn": torch.backends.mkldnn.enabled,
            "default_dtype": str(torch.get_default_dtype()), "filesystem_encoding": sys.getfilesystemencoding(),
            "preferred_encoding": locale.getpreferredencoding(False),
            "environment": {key: os.environ.get(key) for key in (
                "OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "OMP_DYNAMIC",
                "MKL_DYNAMIC", "KMP_DUPLICATE_LIB_OK", "CUBLAS_WORKSPACE_CONFIG")},
            "path_sha256": hashlib.sha256(os.environ.get("PATH", "").encode("utf-8")).hexdigest()}


def include_runtime_file(path):
    """A fresh cache prefix bypasses source caches, not sourceless bytecode."""
    path = Path(path)
    if path.suffix.lower() not in {".pyc", ".pyo"}:
        return True
    if path.parent.name == "__pycache__":
        try:
            source = Path(importlib.util.source_from_cache(str(path)))
        except ValueError:
            return True
    else:
        source = path.with_suffix(".py")
    return not source.is_file()


def runtime_file_inventory(hash_file=sha256_file):
    """Actual installed bytes, including packages; RECORD is not treated as proof.

    Isolated workers use a fresh pycache prefix, so stale source-backed caches are not
    executed; sourceless bytecode is fingerprinted.  The OS build is an identity field; this is not a Windows image hash.
    """
    base, prefix = Path(sys.base_prefix).resolve(), Path(sys.prefix).resolve()
    python = Path(sys.executable).resolve()
    pwsh = os.environ.get("FOLD_TEST_PWSH") or shutil.which("pwsh") or shutil.which("pwsh.exe")
    git_exe = shutil.which("git") or shutil.which("git.exe")
    require(pwsh and git_exe, "PowerShell Core and Git executables required")
    tool_paths = {"pwsh": Path(pwsh).resolve(), "git": Path(git_exe).resolve()}
    roots = {"stdlib": base / "Lib", "python-dlls": base / "DLLs",
             "venv": prefix, "powershell": tool_paths["pwsh"].parent}
    # Git for Windows exposes a small cmd shim and its implementation below
    # mingw64/bin and usr/bin.  Include all regular files in both runtime folders.
    git_root = tool_paths["git"].parent.parent
    require((git_root / "mingw64/bin").is_dir() and (git_root / "usr/bin").is_dir(),
            "unsupported Git runtime layout; qualify an explicit new boundary")
    git_exec = Path(subprocess.check_output([str(tool_paths["git"]), "--exec-path"], text=True).strip()).resolve()
    roots.update({"git-mingw": git_root / "mingw64/bin", "git-usr": git_root / "usr/bin", "git-exec": git_exec})
    paths = {"executable/python": python, "executable/git": tool_paths["git"]}
    require((prefix / "pyvenv.cfg").is_file(), "project virtual-environment configuration required")
    for path in base.iterdir():
        if path.is_file() and include_runtime_file(path):
            paths["python-base/" + path.name] = path
    for label, root in roots.items():
        require(root.is_dir(), "missing runtime root: " + label)
        for directory, dirs, files in os.walk(root, followlinks=False):
            dirs[:] = [d for d in dirs if not (label == "stdlib" and d == "site-packages")]
            for name in dirs:
                child = Path(directory) / name
                require(not child.is_symlink() and not (hasattr(child, "is_junction") and child.is_junction()),
                        "runtime subdirectory link/junction: " + str(child))
            for name in files:
                path = Path(directory) / name
                if not include_runtime_file(path):
                    continue
                relative = path.relative_to(root).as_posix()
                regular_path(root, relative)
                paths[label + "/" + relative] = path
    require(paths and len(paths) <= 100000, "runtime file inventory bound")
    files = {name: [path.stat().st_size, hash_file(path)] for name, path in sorted(paths.items())}
    commands = {
        "git": subprocess.check_output([str(tool_paths["git"]), "--version"], text=True).strip(),
        "powershell": subprocess.check_output([str(tool_paths["pwsh"]), "-NoProfile", "-Command",
                                               "$PSVersionTable.PSVersion.ToString()"], text=True).strip(),
    }
    return {"roots": {key: str(value) for key, value in roots.items()},
            "tools": {key: str(value) for key, value in tool_paths.items()},
            "versions": commands, "files": files, "files_sha256": digest(files)}


def runtime_fingerprint(hash_file=sha256_file):
    identity = native_runtime_identity()
    return {"schema": "fold-verification-runtime-v1", "identity": identity,
            "inventory": runtime_file_inventory(hash_file),
            "scope": "actual Python base/stdlib/venv packages, PowerShell installation, Git executable/bin runtime; OS build identity only"}


def validate_plan(plan, *, historical=False):
    require(type(plan) is dict and set(plan) == {"schema", "scope", "source_head", "invocation_head",
                                               "test_ids_sha256", "groups"}, "test plan fields")
    require(plan["schema"] == "fold-verification-plan-v1" and plan["scope"] in {"historical", "current"}
            and all(type(plan[k]) is str and HEX40.fullmatch(plan[k]) for k in ("source_head", "invocation_head")),
            "test plan identity")
    require((plan["scope"] == "historical") is historical, "test plan scope")
    groups = plan["groups"]
    require(type(groups) is list and groups, "empty module plan")
    ids, modules = [], []
    for group in groups:
        require(type(group) is dict and set(group) == {"module", "test_ids"}
                and type(group["module"]) is str
                and re.fullmatch(r"(?:tests_lm|tests_tools)\.[A-Za-z0-9_]+", group["module"])
                and type(group["test_ids"]) is list and group["test_ids"]
                and all(type(t) is str and t.startswith(group["module"] + ".") for t in group["test_ids"]),
                "module test provenance")
        modules.append(group["module"])
        ids.extend(group["test_ids"])
    require(len(ids) == len(set(ids)) and len(modules) == len(set(modules))
            and digest(ids) == plan["test_ids_sha256"], "duplicate or unsealed test inventory")
    if historical:
        require(plan["source_head"] == HISTORICAL_HEAD and len(ids) == 7010 and len(groups) == 251
                and plan["test_ids_sha256"] == HISTORICAL_IDS_SHA, "exact historical 7010/251 inventory")
    else:
        require(plan["source_head"] == plan["invocation_head"]
                and tuple(modules) == CURRENT_TEST_MODULES, "complete current contract module inventory")
    return ids


def check_test_result(value, expected_ids):
    require(type(value) is dict and set(value) == {"tests", "failures", "errors", "skipped",
            "expected_failures", "unexpected_successes", "successful", "started_ids", "success_ids"},
            "module result fields")
    for key in ("tests", "failures", "errors", "skipped", "expected_failures", "unexpected_successes"):
        require(type(value[key]) is int, "test counters must be integers")
    require(value["tests"] == len(expected_ids) and value["successful"] is True
            and all(value[k] == 0 for k in ("failures", "errors", "skipped", "expected_failures", "unexpected_successes"))
            and value["started_ids"] == value["success_ids"] == expected_ids,
            "every selected test must start and succeed; no omitted or skipped tests")


def process_relation(launcher_pid, worker_pid, parent_pid):
    require(all(type(pid) is int and pid > 0 for pid in (launcher_pid, worker_pid, parent_pid))
            and worker_pid != parent_pid, "invalid process identity")
    if launcher_pid == worker_pid:
        return "direct"
    require(launcher_pid == parent_pid, "unrelated module process")
    return "redirected-child"


def validate_certificate(value):
    required = {"schema", "qualification_id", "policy", "status", "invocation_head", "reviewed_source_head",
                "historical_source", "current_source", "runtime", "direct_inputs", "historical_evidence",
                "executed", "saved_semantics", "native_probes", "claims", "phase_seconds", "verification"}
    require(type(value) is dict and set(value) == required, "certificate fields")
    require(value["schema"] == SCHEMA and value["qualification_id"] == QUALIFICATION_ID
            and value["policy"] == POLICY and value["status"] in {"CANDIDATE", "QUALIFIED"}, "certificate identity")
    require(all(type(value[k]) is str and HEX40.fullmatch(value[k]) for k in ("invocation_head", "reviewed_source_head")),
            "certificate HEAD identity")
    for key, head in (("historical_source", HISTORICAL_HEAD), ("current_source", value["invocation_head"])):
        row = value[key]
        require(type(row) is dict and set(row) == {"head", "tree", "frozen", "controls", "unqualified_consumer",
                                                  "frozen_sha256", "controls_sha256", "unqualified_consumer_sha256"}
                and row["head"] == head and digest(row["frozen"]) == row["frozen_sha256"]
                and digest(row["controls"]) == row["controls_sha256"]
                and digest(row["unqualified_consumer"]) == row["unqualified_consumer_sha256"], "certificate source inventory")
        require(row["frozen"] and not set(row["frozen"]) & (set(row["controls"]) | set(row["unqualified_consumer"]))
                and not set(row["controls"]) & set(row["unqualified_consumer"]), "source/control/consumer separation")
        if key == "current_source":
            require(set(row["unqualified_consumer"]) <= NON_BASELINE_CONSUMER_FILES
                    and not set(row["frozen"]) & NON_BASELINE_CONSUMER_FILES
                    and all(mutable_control(name) for name in row["controls"])
                    and not any(mutable_control(name) for name in row["frozen"]), "explicit prospective consumer boundary")
        for name, item in {**row["frozen"], **row["controls"], **row["unqualified_consumer"]}.items():
            safe_relative(name)
            require(set(item) == {"blob", "sha256", "bytes"} and type(item["blob"]) is str
                    and HEX40.fullmatch(item["blob"]) and type(item["sha256"]) is str
                    and HEX64.fullmatch(item["sha256"]) and type(item["bytes"]) is int and item["bytes"] >= 0,
                    "source descriptor")
    require(value["historical_source"]["tree"] == HISTORICAL_TREE
            and not value["historical_source"]["controls"]
            and not value["historical_source"]["unqualified_consumer"], "complete immutable historical tree")
    historical = value["historical_evidence"]
    require(historical["execution_head"] == HISTORICAL_HEAD
            and historical["publication_head"] == HISTORICAL_PUBLICATION
            and historical["acceptance_head"] == HISTORICAL_ACCEPTANCE
            and historical["summary_sha256"] == HISTORICAL_SUMMARY_SHA
            and historical["envelope_sha256"] == HISTORICAL_ENVELOPE_SHA
            and historical["test_ids_sha256"] == HISTORICAL_IDS_SHA
            and historical["source_pins_sha256"] == HISTORICAL_SOURCES_SHA
            and historical["validation_closure_sha256"] == HISTORICAL_CLOSURE_SHA
            and historical["tests"] == 7010 and historical["modules"] == 251
            and historical["scientific_status"] == "FAIL", "immutable C350 attribution")
    claims = {"c350_training_rerun": False, "c351_executed": False,
              "all_ancestor_payloads_rehashed": False, "historical_runtime_binary_identity_inferred": False,
              "new_full_historical_software_qualification": True,
              "current_shared_contracts_executed": True, "unqualified_consumer_tests_executed": False,
              "independent_verifier_required": True}
    require(value["claims"] == claims, "certificate claim boundary")
    require(set(value["executed"]) == {"historical", "current"}, "separate executed proof scopes")
    for scope in ("historical", "current"):
        run = value["executed"][scope]
        ids = validate_plan(run["plan"], historical=scope == "historical")
        require(run["plan"]["invocation_head"] == value["invocation_head"]
                and run["tests"] == len(ids) and run["modules"] == len(run["plan"]["groups"])
                and run["successful"] is True and len(run["proofs"]) == run["modules"], "executed scope evidence")
        for index, proof in enumerate(run["proofs"]):
            require(type(proof["index"]) is int and proof["index"] == index
                    and proof["exit_code"] == 0 and type(proof["exit_code"]) is int
                    and proof["relation"] == process_relation(proof["launcher_pid"], proof["pid"], proof["parent_pid"]),
                    "executed process evidence")
    require(value["runtime"]["schema"] == "fold-verification-runtime-v1"
            and digest(value["runtime"]["inventory"]["files"]) == value["runtime"]["inventory"]["files_sha256"],
            "runtime file inventory seal")
    require(value["saved_semantics"]["matched_accepted_summary"] is True
            and value["saved_semantics"]["no_neural"] is True
            and value["saved_semantics"]["ancestor_semantic_reruns"] == 0,
            "saved-only immediate parent reconstruction")
    if value["status"] == "CANDIDATE":
        require(value["verification"] is None, "candidate cannot claim completed independent verification")
    else:
        verification = value["verification"]
        require(verification["schema"] == "fold-verification-independent-v1"
                and verification["status"] == "PASS"
                and verification["invocation_head"] == value["invocation_head"]
                and verification["process_relation"] == process_relation(verification["launcher_pid"],
                                                    verification["pid"], verification["parent_pid"]),
                "completed independent verification required")
        candidate = dict(value, status="CANDIDATE", verification=None)
        require(verification["candidate_sha256"] == digest(candidate), "independent verification candidate binding")
    require(len(canonical_bytes(value)) <= MAX_CERTIFICATE_BYTES, "certificate exceeds public evidence budget")
    return value


def load_verified_baseline(root, certificate_path, expected_certificate_sha256, *, expected_head,
                           allowed_additions=(), consumer_source_pins=None, hash_file=sha256_file):
    """Consume a reviewed evidence cut, without replaying historical raw archives.

    The caller separately guards its current registered operation and hashes every
    new deciding input.  Additive source names must be explicitly preregistered.
    A deciding run passes its held native lease cache as hash_file; a plain call
    is a point-in-time read-only audit. Runtime bytes are always checked currently.
    """
    require(type(expected_certificate_sha256) is str and HEX64.fullmatch(expected_certificate_sha256),
            "explicit independently reviewed certificate SHA256 required")
    require(hash_file(certificate_path) == expected_certificate_sha256, "certificate hash mismatch")
    value = validate_certificate(read_json(certificate_path))
    require(value["status"] == "QUALIFIED", "baseline is not qualified")
    guard_tree(root, expected_head)
    subprocess.run(["git", "-C", str(root), "merge-base", "--is-ancestor", value["invocation_head"], expected_head],
                   check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    current = source_snapshot(root, expected_head, hash_file)
    frozen = value["current_source"]["frozen"]
    require(all(current["frozen"].get(name) == row for name, row in frozen.items()), "frozen baseline source changed")
    additions = set(current["frozen"]) - set(frozen)
    require(type(allowed_additions) in {tuple, list}, "additive source paths must be an explicit sequence")
    permitted = set(allowed_additions)
    require(len(permitted) == len(tuple(allowed_additions)) and all(safe_relative(x) for x in permitted)
            and additions == permitted and not permitted & set(frozen), "unregistered additive source scope")
    expected_consumer = {name: row["blob"] for name, row in current["unqualified_consumer"].items()}
    expected_consumer.update({name: current["frozen"][name]["blob"] for name in additions})
    require(({} if consumer_source_pins is None else consumer_source_pins) == expected_consumer,
            "explicit current consumer pins required; its contracts are not inherited baseline successes")
    # Existing package initializers, import names, fixtures and discovery files
    # are frozen.  New names are reviewed by the future registration, not inferred.
    observed_runtime = runtime_fingerprint(hash_file)
    require(canonical_bytes(observed_runtime) == canonical_bytes(value["runtime"]), "qualified runtime changed")
    return value
