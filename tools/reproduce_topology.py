"""V5-B local reproduction of the exposed grid. No formal launch or publication."""
from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import platform
import subprocess
import sys
import time
import unittest
import uuid


ROOT = Path(__file__).resolve().parents[1]
SOURCE = "7f64d533b23d108debe4f4cf299bb1d1590466aa"
DIGEST = "8675a2235f1b96ff1722dfbbc06612d30df732f04a4eebbad67acd8c82333244"
DOMAIN = "invented-v5b-topology-transfer-v1"
GROUPS = ("coefficients", "attachment", "core", "both")
ARMS = ("compiled", "min_fill", "isolated", "unit", "affine", "separate")
TESTS = tuple("tests_lm.test_v05_topology_" + name
              for name in ("tasks", "exact", "kernels", "scale"))
FILES = (
    "fold_lm/__init__.py", "fold_lm/v05/__init__.py", "fold_lm/v05/c366_positive_transfer.py",
    "fold_lm/v05_benchmarks/__init__.py", "fold_lm/v05_benchmarks/c364_factor_graph.py",
    "fold_lm/v05_benchmarks/c364_local_operator_contract.py",
    "fold_lm/v05_benchmarks/c364_operator_data.py",
    "fold_lm/v05_benchmarks/positive_transfer_reference.py",
    "fold_lm/v05_benchmarks/topology_exact.py", "fold_lm/v05_benchmarks/topology_kernels.py",
    "fold_lm/v05_benchmarks/topology_tasks.py",
    "tools/topology_transfer_development.py", "tools/topology_scale_diagnostic.py",
    *(name.replace(".", "/") + ".py" for name in TESTS),
)


def require(valid, message):
    if not valid:
        raise ValueError(message)


def snapshot(root, dest):
    """Read only the reviewed files. Accept either LF or Windows CRLF."""
    sources = {}
    digest = sha256()
    for name in sorted(FILES):
        data = (root / name).read_bytes().replace(b"\r\n", b"\n")
        digest.update(name.encode("ascii") + b"\0" + sha256(data).digest())
        sources[name] = data
    require(digest.hexdigest() == DIGEST, "Topology source differs from the reviewed revision")
    dest.mkdir()
    for name, data in sources.items():
        path = dest / name
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_bytes(data)
    # Keep installed packages with matching names out of these two namespaces.
    for name in ("tests_lm", "tools"):
        (dest / name / "__init__.py").touch(exist_ok=False)


def save(path, value):
    text = json.dumps(value, allow_nan=False, ensure_ascii=False, indent=2) + "\n"
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(text)
    require(json.loads(path.read_bytes()) == value, f"Readback failed for {path.name}")


def worker(phase):
    # Every child starts in its own interpreter with the same isolated source.
    out = Path.cwd()
    sys.path.insert(0, str(out / "src"))
    if phase == "tests":
        suite = unittest.defaultTestLoader.loadTestsFromNames(TESTS)
        with (out / "tests.log").open("x", encoding="utf-8") as log:
            result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
        require(result.testsRun == 24 and result.wasSuccessful() and not result.skipped
                and not result.expectedFailures, "See tests.log. Full comparison was not started.")
        print("tests = 24/24")
    elif phase == "comparison":
        from tools.topology_transfer_development import measure
        save(out / "comparison.json", measure())
    elif phase == "scale":
        from tools.topology_scale_diagnostic import diagnose
        save(out / "scale.json", diagnose())
    else:
        raise ValueError("Unknown reproduction stage")


def validate_comparison(a):
    require(a["development_only"] is True and a["domain"] == DOMAIN
            and (a["tasks"], a["unique_numeric_inputs"], a["passes"], a["calibration"]["teacher_rows"])
            == (1440, 360, 6, 320) and set(a["summary"]) == set(GROUPS)
            and all(0 <= a[k] <= 1e-12 for k in ("max_exact", "max_relabel")),
            "Invalid comparison scope or exact controls")
    for cells in a["summary"].values():
        for depth, count in (("all", 360), ("1", 120), ("2", 120), ("4", 120)):
            require(set(cells[depth]) == set(ARMS), "Incomplete method set")
            for row in cells[depth].values():
                require(row["tasks"] == count and len(row["pass_us"]) == 6
                        and all(0 < t < math.inf for t in row["pass_us"])
                        and math.isclose(row["mean_us"], sum(row["pass_us"]) / 6, rel_tol=1e-12),
                        "Unexpected task counts or timings")


def validate_scale(a, b):
    require(b["post_hoc"] is True and b["domain"] == DOMAIN
            and 0 <= b["max_marginal_change"] <= 1e-12 and set(b["absolute_log_z"]) == set(GROUPS),
            "Invalid common-shift diagnostic")
    for group, row in b["absolute_log_z"].items():
        counts = [row[k] for k in ("improved", "worse", "tied")]
        unit = a["summary"][group]["all"]["unit"]["error"]["log_z"]
        require(all(type(n) is int and n >= 0 for n in counts)
                and sum(counts) == row["tasks"] == 360
                and abs(row["fixed_mean"] - unit["mean"]) <= 1e-12
                and abs(row["fixed_max"] - unit["maximum"]) <= 1e-12,
                "Inconsistent scale diagnostic or fixed control")


def reproduce():
    start = time.perf_counter()
    now = datetime.now(timezone.utc)
    out = ROOT / "runs" / f"topology-dev-{now:%Y%m%d-%H%M%S}-{uuid.uuid4().hex[:10]}"
    out.mkdir(parents=True)
    print("=== FOLD V5-B local development reproduction ===")
    print("output =", out)
    print("[1/4] Checking the 17 reviewed source files")
    snapshot(ROOT, out / "src")
    for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ[key] = "1"
    import numpy as np
    print("Python", platform.python_version(), "/ NumPy", np.__version__)

    def run(phase):
        command = [sys.executable, "-I", "-B", "-X", "utf8", "-u",
                   str(Path(__file__).resolve()), "--worker", phase]
        path = out / (phase + ".stderr.log")
        with path.open("xb") as errors:
            process = subprocess.run(command, cwd=out, stderr=errors)
        if process.returncode:
            raise SystemExit(f"{phase} stopped (exit {process.returncode}). Keep {out}. See {path.name}.")

    print("[2/4] Running 24 focused tests")
    run("tests")
    print("[3/4] Measuring 1,440 tasks x 6 methods x 6 passes. Please wait.")
    run("comparison")
    a = json.loads((out / "comparison.json").read_bytes())
    validate_comparison(a)
    print("[4/4] Checking common shifts on the same inputs")
    run("scale")
    b = json.loads((out / "scale.json").read_bytes())
    validate_scale(a, b)
    report = dict(scope="V5-B DEVELOPMENT ONLY", source=SOURCE, source_sha256=DIGEST,
                  tests=24, utc=now.isoformat(), os=platform.system(),
                  python=platform.python_version(), numpy=np.__version__, threads_requested=1,
                  elapsed_s=time.perf_counter() - start, comparison=a, scale=b)
    path = out / "review.json"
    save(path, report)
    for arm in ARMS:
        mean = sum(a["summary"][g]["all"][arm]["mean_us"] for g in GROUPS) / len(GROUPS)
        print(f"{arm:10s} {mean:.2f} us/task")
    print("absolute logZ error =", {k: sum(r[k] for r in b["absolute_log_z"].values())
                                    for k in ("improved", "worse", "tied")})
    print("review_file =", path)
    print("review_sha256 =", sha256(path.read_bytes()).hexdigest())
    print("automatic_publication = False")
    print("development_run = COMPLETE")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        reproduce()
    elif len(sys.argv) == 3 and sys.argv[1] == "--worker":
        worker(sys.argv[2])
    else:
        raise SystemExit("Run reproduce_topology.py without arguments.")
