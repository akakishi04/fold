"""C365: finite, post-hoc diagnosis of immutable C364 saved trajectories.

No model is instantiated, restored, fitted or evaluated.  The exact numerical
oracle is applied to each saved arm's actual incoming table.  Counterfactuals
repair only the final output of that unchanged trajectory.  They are oracle
diagnostics, not executable replacement models or new held-out evidence.
"""
from __future__ import annotations

from collections import defaultdict
from functools import lru_cache
import hashlib
import math
import os
from pathlib import Path
import re
import sys
import time

import numpy as np

from . import c364_factor_graph as graph
from . import c364_local_operator_contract as parent_contract
from . import c364_local_operator_evidence as parent_evidence
from . import c364_operator_data as parent_data


EXPERIMENT_ID = "C365-v5b-operator-error-diagnosis"
STAGE = "V5-B-NEXT-PRINCIPLE-CONSOLIDATION-DIAGNOSIS"
REVISION = "C365-R0"
PARENT_EXECUTION_HEAD = "ce5806396a09f24c5058df5ecd0adf84d56d6c11"
PARENT_PUBLICATION = "4e45e5a4ce496c696f4af3fa9b6af8d5762c20db"
PARENT_BINDING = "f0b1198446543e3ce122274ef9e7ac92a9b7c5b3d66ae561269f11153f284cf2"
PARENT_FOLDER = "runs/c364-r3-local-operator-consolidation-3bfd17547d73465a9e870c3f5c6ddf09/science"
PARENT_FILES = (
    ("dataset.json", 796074, PARENT_BINDING),
    ("models.json", 2580565, "55407b094199eb47d7ad344664479a84000653d4f5b259ac964ef0b63cf75216"),
    ("training.json", 719499, "ae4fd5ff5a7f6a6404a450e656dfb7d0010a7c6f83fe492b3958955e029c7be9"),
    ("evaluations.json", 18777675, "63a09405e13487761933efd6934453debac9e6fe3189844d711e419eab97d48b"),
    ("resources.json", 981, "fe82ef842f0e983c9efbc83e7c13fe8a81131b0b319a9093edf0d735df1fed65"),
    ("artifact-manifest.json", 1313, "a66524a9b7fcafd1373f3d0fb5dcc5465657ad6fbdccdad3659272bc5386ebfc"),
    ("summary.json", 33628, "5cc63465aeff3b268dc3db676162ab89123f4bf9e1c90738f54ae274f2f3b7a7"),
    ("receipt.json", 35871, "8f048255651b9245262ac864552df66eac1a78b15a6a01521af49e054cc0a56c"),
)
COEFFICIENT_PORTS = ((), (0,), (1,), (2,), (0, 1), (0, 2), (1, 2), (0, 1, 2))
ORDER_NAMES = ("scalar", "unary", "pair", "triple")
MASKS = tuple(range(16))
MAX_SCIENCE_BYTES = 256 * 1024 * 1024
MAX_PUBLIC_SUMMARY_BYTES = 1024 * 1024
SUMMARY_SCHEMA = "fold-c365-scientific-summary-v1"
RECORDS_SCHEMA = "fold-c365-diagnosis-records-v1"
MANIFEST_SCHEMA = "fold-c365-artifact-manifest-v1"
RECEIPT_SCHEMA = "fold-c365-science-receipt-v1"
require = parent_contract.require
canonical_bytes = parent_contract.canonical_bytes
digest = parent_contract.digest


def expected_work(configuration=None):
    cfg = parent_contract.validate_configuration(dict(
        parent_contract.native_configuration() if configuration is None else configuration))
    owners = len(cfg["seeds"]) * len(parent_contract.ARMS)
    tasks = cfg["cases_per_template"] * len(parent_contract.DEPTHS) * len(parent_contract.TEST_TEMPLATES)
    calls = cfg["cases_per_template"] * sum(parent_contract.DEPTHS) * len(parent_contract.TEST_TEMPLATES)
    tasks, calls = owners * (tasks + cfg["retention_count"]), owners * (calls + cfg["retention_count"])
    return dict(selected_trajectories=tasks, conditional_oracle_calls=calls,
                repair_queries=tasks * len(MASKS), exact_reference_queries=tasks,
                model_constructions=0, neural_forwards=0, training_forwards=0,
                evaluation_forwards=0, backward_calls=0, optimizer_constructions=0,
                optimizer_updates=0, parent_models_loaded=0)


def specification():
    gates = parent_contract.specification()["gates"]
    return dict(schema="fold-c365-scientific-specification-v1", experiment_id=EXPERIMENT_ID,
        revision=REVISION, stage=STAGE, parent_execution_head=PARENT_EXECUTION_HEAD,
        parent_publication=PARENT_PUBLICATION, parent_dataset_binding=PARENT_BINDING,
        parent_folder=PARENT_FOLDER,
        parent_files=[dict(name=n, bytes=b, sha256=s) for n, b, s in PARENT_FILES],
        purpose="which local interaction-order repairs suffice while inherited input error stays fixed",
        exposure="post-hoc exposed C364 FINAL trajectories; no new held-out population",
        cohort="both learned arms, all three seeds, every selected-motif TEST and RETENTION case",
        coefficient_ports=[list(p) for p in COEFFICIENT_PORTS], order_names=list(ORDER_NAMES),
        spin_order="C364 row-major bits (8,9,10), spins 2*bit-1",
        transform="coefficient[S]=mean_s(table[s]*product(spin[s,S]))",
        scalar_meaning="additive table offset, not logsumexp or partition scale",
        decomposition="local=P-C; inherited=C-E; total=P-E; C=exact(actual saved prior)",
        energy="mean table square equals sum coefficient squares; include signed 2*local*inherited",
        repair_masks=list(MASKS), repair_mask_bits="bit k repairs all degree-k local coefficients",
        repair_scope="final step only; unchanged incoming approximation and original exterior",
        minimal_masks="inclusion-minimal successful masks, without assuming monotone success",
        reference_sanity="separately query saved full-exact final table",
        task_thresholds={k: gates[k] for k in (
            "probability_mean_max", "probability_p95_max", "probability_max", "logz_p95_max", "logz_max")},
        threshold_scope="original final marginal/logZ limits only; no repaired coherent-trajectory or local-gate claim",
        work=expected_work(), arithmetic="cpu-float64-numpy", threads=2,
        parent_verification="immutable eight-file hashes plus original saved-output verifier; no neural execution",
        work_scope="diagnostic analysis counts; parent integrity reconstruction separately timed",
        max_science_bytes=MAX_SCIENCE_BYTES, max_public_summary_bytes=MAX_PUBLIC_SUMMARY_BYTES,
        status_semantics="COMPLETE is valid post-hoc diagnosis, not model PASS or adoption",
        automatic_retry=False, new_population=False, new_training=False,
        learned_structure_formation=False, novel_principle_proven=False,
        gate_f_candidate=False, production_adoption=False)


def science_file_names():
    return ("diagnosis-records.json", "summary.json", "artifact-manifest.json")


def _array(value, shape, name):
    raw = np.asarray(value)
    require(raw.dtype.kind in "iuf" and raw.shape == shape, name + " real shape")
    result = np.asarray(raw, dtype=np.float64)
    require(bool(np.isfinite(result).all()), name + " finite values")
    return result


def _close(actual, expected, name):
    left, right = np.asarray(actual, dtype=np.float64), np.asarray(expected, dtype=np.float64)
    require(left.shape == right.shape and bool(np.isfinite(left).all())
            and bool(np.isfinite(right).all())
            and bool(np.allclose(left, right, rtol=0, atol=1e-12)), name + " identity")


@lru_cache(maxsize=1)
def _basis():
    spins = 2.0 * ((np.arange(8)[:, None] >> np.array([2, 1, 0])) & 1) - 1.0
    result = np.column_stack([np.prod(spins[:, ports], axis=1) if ports else np.ones(8)
                              for ports in COEFFICIENT_PORTS])
    require(np.array_equal(result.T @ result, 8 * np.eye(8)), "orthogonal complete spin basis")
    result.flags.writeable = False
    return result


def walsh_coefficients(log_table):
    return _array(log_table, (8,), "boundary table") @ _basis() / 8.0


def walsh_table(coefficients):
    return _array(coefficients, (8,), "boundary coefficients") @ _basis().T


def error_components(prediction, conditional, exact):
    prediction = _array(prediction, (8,), "prediction")
    conditional = _array(conditional, (8,), "conditional exact")
    exact = _array(exact, (8,), "full exact")
    local, inherited, total = prediction - conditional, conditional - exact, prediction - exact
    _close(total, local + inherited, "local plus inherited")
    coefficients = {name: walsh_coefficients(value) for name, value in (
        ("local", local), ("inherited", inherited), ("total", total))}
    for name, value in (("local", local), ("inherited", inherited), ("total", total)):
        _close(walsh_table(coefficients[name]), value, name + " transform round trip")
        _close(float(np.mean(value * value)), float(np.sum(coefficients[name] ** 2)), name + " Parseval")
    energies = {name: [float(np.sum(value[[len(p) == order for p in COEFFICIENT_PORTS]] ** 2))
                       for order in range(4)] for name, value in coefficients.items()}
    cross = 2 * coefficients["local"] * coefficients["inherited"]
    energies["cross"] = [float(np.sum(cross[[len(p) == order for p in COEFFICIENT_PORTS]]))
                         for order in range(4)]
    _close(energies["total"], np.asarray(energies["local"]) + np.asarray(energies["inherited"])
           + np.asarray(energies["cross"]), "energy with interference")
    return dict(coefficients={k: v.tolist() for k, v in coefficients.items()}, energies=energies)


def repaired_final_table(prediction, local_coefficients, mask):
    require(type(mask) is int and mask in MASKS, "registered four-bit repair mask")
    prediction = _array(prediction, (8,), "final prediction")
    local = _array(local_coefficients, (8,), "local coefficients")
    selected = np.array([bool(mask & (1 << len(p))) for p in COEFFICIENT_PORTS])
    return prediction - walsh_table(np.where(selected, local, 0.0))


def minimal_successful_masks(successful):
    require(type(successful) in (list, tuple) and all(type(mask) is int and mask in MASKS
            for mask in successful) and len(set(successful)) == len(successful), "unique registered masks")
    return [mask for mask in sorted(successful)
            if not any(other != mask and other & mask == other for other in successful)]


def _sha256_file(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _safe_folder(root, folder, *, names=None, fresh=False):
    root, folder = Path(root).absolute(), Path(folder).absolute()
    require(folder != root and folder.is_relative_to(root) and ".." not in folder.parts,
            "canonical folder beneath repository root")
    cursor = folder
    while True:
        require(not cursor.is_symlink() and not (hasattr(cursor, "is_junction") and cursor.is_junction()),
                "unlinked folder ancestry")
        if cursor == root:
            break
        cursor = cursor.parent
    if fresh:
        require(not folder.exists(), "exclusive fresh diagnostic directory; no automatic retry")
        folder.mkdir(parents=True)
    elif names is not None:
        require(folder.is_dir(), "saved artifact directory required")
        children = list(folder.iterdir())
        require({p.name for p in children} == set(names), "exact saved artifact closure")
        require(all(p.is_file() and not p.is_symlink()
                    and not (hasattr(p, "is_junction") and p.is_junction()) for p in children),
                "regular artifact files")
        require(sum(p.stat().st_size for p in children) <= MAX_SCIENCE_BYTES, "bounded artifact bytes")
    return root, folder


def _descriptor(root, path, hash_file=None):
    callback = _sha256_file if hash_file is None else hash_file
    sha = callback(path)
    require(type(sha) is str and re.fullmatch(r"[0-9a-f]{64}", sha), "file SHA256")
    return dict(path=path.relative_to(root).as_posix(), bytes=path.stat().st_size,
                sha256=sha, role=path.stem)


def _inputs(root, folder, hash_file=None):
    root, folder = _safe_folder(root, folder, names=[n for n, _, _ in PARENT_FILES])
    return [_descriptor(root, folder / name, hash_file) for name, _, _ in PARENT_FILES]


def parent_inputs(root, hash_file=None):
    root = Path(root).absolute()
    result = _inputs(root, root / PARENT_FOLDER, hash_file)
    expected = [dict(path=PARENT_FOLDER + "/" + n, bytes=b, sha256=s, role=Path(n).stem)
                for n, b, s in PARENT_FILES]
    require(result == expected, "exact published C364 eight-file identities")
    return result


def load_parent(root, hash_file=None, *, fixture=False, parent_folder=None):
    require(type(fixture) is bool, "explicit fixture flag")
    root = Path(root).absolute()
    if fixture:
        require(parent_folder is not None, "explicit invented parent folder")
        folder = Path(parent_folder).absolute()
        before = _inputs(root, folder, hash_file)
        parent_head = parent_evidence._read_json(folder / "receipt.json")["invocation_head"]
        verifier = parent_evidence.verify_fixture_outputs
    else:
        require(parent_folder is None, "native parent path is immutable")
        folder, parent_head = root / PARENT_FOLDER, PARENT_EXECUTION_HEAD
        before = parent_inputs(root, hash_file)
        verifier = parent_evidence.verify_outputs
    started = time.perf_counter()
    summary = verifier(root, folder, parent_head)
    dataset = parent_data.build_dataset(summary["configuration"])
    require(dataset["binding"] == summary["dataset_binding"] and summary["test_fixture"] is fixture,
            "parent deterministic data and fixture binding")
    if not fixture:
        require(dataset["binding"] == PARENT_BINDING and summary["status"] == "FAIL"
                and summary["scientific_execution_valid"] is True, "accepted native negative parent")
    evaluations = parent_evidence._read_json(folder / "evaluations.json")
    require(digest(evaluations) == next(x["sha256"] for x in before if x["role"] == "evaluations"),
            "canonical saved evaluations")
    after = _inputs(root, folder, hash_file) if fixture else parent_inputs(root, hash_file)
    require(after == before, "parent inputs unchanged through verification")
    return dict(dataset=dataset, evaluations=evaluations, parent_summary=summary,
                parent_inputs=before, parent_execution_head=parent_head,
                parent_publication="INVENTED_FIXTURE" if fixture else PARENT_PUBLICATION,
                test_fixture=fixture, parent_folder=folder.relative_to(root).as_posix(),
                parent_integrity_seconds=time.perf_counter() - started)


def _task_metrics(probability, logz):
    require(len(probability) > 0 and len(probability) == len(logz), "nonempty paired task metrics")
    p, z = np.asarray(probability, dtype=np.float64), np.asarray(logz, dtype=np.float64)
    require(bool(np.isfinite(p).all()) and bool(np.isfinite(z).all())
            and bool((p >= 0).all()) and bool((z >= 0).all()), "finite absolute task errors")
    result = dict(cases=len(p), probability_error_mean=float(np.mean(p)),
                  probability_error_p95=float(np.quantile(p, .95)), probability_error_max=float(np.max(p)),
                  logz_error_p95=float(np.quantile(z, .95)), logz_error_max=float(np.max(z)))
    gates = specification()["task_thresholds"]
    result["task_thresholds_satisfied"] = (
        result["probability_error_mean"] <= gates["probability_mean_max"]
        and result["probability_error_p95"] <= gates["probability_p95_max"]
        and result["probability_error_max"] <= gates["probability_max"]
        and result["logz_error_p95"] <= gates["logz_p95_max"]
        and result["logz_error_max"] <= gates["logz_max"])
    return result


def _identity(group):
    return dict(seed=group[0], arm=group[1], split=group[2], template=group[3], depth=group[4])


def analyze_parent(bundle, head, emit=None):
    """Recompute the complete diagnostic from a load_parent() validated bundle.

    Final-step-only oracle repairs never change an earlier saved prediction.
    Exact-call counts below describe this analysis; the original parent-file
    verifier independently reconstructs its own integrity checks before it.
    """
    require(type(head) is str and re.fullmatch(r"[0-9a-f]{40}", head), "invocation HEAD")
    require(emit is None or callable(emit), "optional progress callback")
    dataset, evaluations = bundle["dataset"], bundle["evaluations"]
    cfg = parent_contract.validate_configuration(dataset["configuration"])
    require(cfg["fixture"] is bundle["test_fixture"] and digest(dataset["record"]) == dataset["binding"],
            "validated parent dataset binding")
    require(digest(evaluations) == next(x["sha256"] for x in bundle["parent_inputs"]
                                      if x["role"] == "evaluations"), "saved parent evaluations unchanged")
    indexed = {}
    for row in evaluations["records"]:
        key = row["seed"], row["arm"], row["stage"], row["case_id"]
        require(key not in indexed, "unique saved evaluation identity")
        indexed[key] = row
    require(len(indexed) == len(cfg["seeds"]) * len(dataset["cases"]) * 5,
            "complete parent evaluation inventory")
    cases = [c for c in dataset["cases"] if c["motif"] == dataset["selected_motif"]]
    groups, energy_groups = {}, {}
    work = {k: 0 for k in expected_work(cfg)}
    records = []
    for seed in cfg["seeds"]:
        for arm in parent_contract.ARMS:
            last_group = None
            for case in cases:
                group = seed, arm, case["split"], case["template"], case["depth"]
                if last_group is not None and group != last_group and emit:
                    emit("c365_stratum_complete", _identity(last_group))
                last_group = group
                predicted_row = indexed[seed, arm, "FINAL", case["id"]]
                reference_row = indexed[seed, "exact", "REFERENCE", case["id"]]
                prediction = _array(predicted_row["outputs"], (case["depth"], 8), "saved FINAL trajectory")
                exact = _array(reference_row["outputs"], (case["depth"], 8), "saved exact trajectory")
                require(predicted_row["neural_calls"] == case["depth"] and predicted_row["exact_calls"] == 0,
                        "selected-motif complete learned trajectory")
                steps = []
                for step in range(case["depth"]):
                    features = np.array(case["features"][step:step + 1], dtype=np.float64, copy=True)
                    if step:
                        features[:, graph.INCOMING_SLICE] = graph.permute_boundary_table(
                            prediction[step - 1:step], case["permutations"][step - 1])
                    conditional = graph.exact_log_boundary(case["motif"], features)[0]
                    work["conditional_oracle_calls"] += 1
                    component = error_components(prediction[step], conditional, exact[step])
                    if step == 0:
                        _close(component["coefficients"]["inherited"], np.zeros(8), "first-step inherited zero")
                    steps.append(dict(step=step, conditional_log_table=conditional.tolist(),
                                      **{name + "_coefficients": val for name, val in component["coefficients"].items()}))
                    energy = energy_groups.setdefault(group + (step,), dict(calls=0,
                        **{name: np.zeros(4, dtype=np.float64) for name in ("local", "inherited", "total", "cross")}))
                    energy["calls"] += 1
                    for name in ("local", "inherited", "total", "cross"):
                        energy[name] += component["energies"][name]
                reference = parent_data.finalize(exact[-1], case["outer"])
                work["exact_reference_queries"] += 1
                _close(reference["marginal"], reference_row["marginal"], "saved exact reference query")
                _close(reference["log_z"], reference_row["log_z"], "saved exact reference logZ")
                repairs = []
                for mask in MASKS:
                    table = repaired_final_table(prediction[-1], steps[-1]["local_coefficients"], mask)
                    query = parent_data.finalize(table, case["outer"])
                    work["repair_queries"] += 1
                    if mask == 0:
                        _close(table, prediction[-1], "empty repair")
                        _close(query["marginal"], predicted_row["marginal"], "saved FINAL query")
                        _close(query["log_z"], predicted_row["log_z"], "saved FINAL logZ")
                    elif mask == 1:
                        _close(query["marginal"], repairs[0]["marginal"], "scalar repair probability invariance")
                    elif mask == 15:
                        _close(table, steps[-1]["conditional_log_table"], "all-local repair conditional endpoint")
                    pe = float(np.max(np.abs(np.asarray(query["marginal"]) - reference["marginal"])))
                    ze = abs(query["log_z"] - reference["log_z"])
                    repairs.append(dict(mask=mask, log_table=table.tolist(), **query,
                                        probability_error=pe, logz_error=ze))
                    values = groups.setdefault(group + (mask,), dict(probability=[], logz=[]))
                    values["probability"].append(pe)
                    values["logz"].append(ze)
                records.append(dict(**_identity(group), case_id=case["id"], steps=steps, repairs=repairs,
                                    exact_reference=reference))
                work["selected_trajectories"] += 1
            if last_group is not None and emit:
                emit("c365_stratum_complete", _identity(last_group))
    require(work == expected_work(cfg), "complete diagnostic work without neural execution")
    task_metrics, mask_groups = [], defaultdict(list)
    for key, values in sorted(groups.items()):
        group, mask = key[:5], key[5]
        row = dict(**_identity(group), mask=mask, **_task_metrics(values["probability"], values["logz"]))
        task_metrics.append(row)
        mask_groups[group].append(row)
    minimal = [dict(**_identity(group), successful_masks=[r["mask"] for r in rows if r["task_thresholds_satisfied"]],
                    minimal_successful_masks=minimal_successful_masks(
                        [r["mask"] for r in rows if r["task_thresholds_satisfied"]]))
               for group, rows in sorted(mask_groups.items())]
    energy_metrics = [dict(**_identity(key[:5]), step=key[5], calls=values["calls"],
                          **{name + "_energy_mean_by_order": (values[name] / values["calls"]).tolist()
                             for name in ("local", "inherited", "total", "cross")})
                      for key, values in sorted(energy_groups.items())]
    expected_strata = len(cfg["seeds"]) * len(parent_contract.ARMS) * (
        len(parent_contract.DEPTHS) * len(parent_contract.TEST_TEMPLATES) + 1)
    require(len(minimal) == expected_strata and len(task_metrics) == expected_strata * len(MASKS),
            "complete diagnostic strata and all repair subsets")
    parent_quality = {(r["seed"], r["arm"], r["split"], r["template"], r["depth"]): r
                      for r in bundle["parent_summary"]["quality"]}
    require(len(parent_quality) == expected_strata, "complete parent quality strata")
    for row in task_metrics:
        if row["mask"] == 0:
            parent_row = parent_quality[row["seed"], row["arm"], row["split"], row["template"], row["depth"]]
            require(row["cases"] == parent_row["cases"], "unchanged parent query cohort")
            for name in ("probability_error_mean", "probability_error_p95", "probability_error_max",
                         "logz_error_p95", "logz_error_max"):
                _close(row[name], parent_row[name], "empty repair parent " + name)
    arm_masks = []
    for arm in parent_contract.ARMS:
        arm_rows = [r for r in task_metrics if r["arm"] == arm]
        successful = [mask for mask in MASKS if all(r["task_thresholds_satisfied"]
                      for r in arm_rows if r["mask"] == mask)]
        common = 15 if successful else 0
        for mask in successful:
            common &= mask
        arm_masks.append(dict(arm=arm, successful_all_strata_masks=successful,
            minimal_all_strata_masks=minimal_successful_masks(successful),
            indispensable_defined=bool(successful),
            indispensable_orders=[ORDER_NAMES[k] for k in range(4) if common & (1 << k)],
            passing_strata_by_mask=[sum(r["task_thresholds_satisfied"] for r in arm_rows if r["mask"] == mask)
                                   for mask in MASKS], strata=expected_strata // len(parent_contract.ARMS)))
    binding = dict(parent_execution_head=bundle["parent_execution_head"],
                   parent_publication=bundle["parent_publication"],
                   parent_dataset_binding=dataset["binding"], parent_inputs=bundle["parent_inputs"])
    summary = dict(schema=SUMMARY_SCHEMA, experiment_id=EXPERIMENT_ID, revision=REVISION, stage=STAGE,
        invocation_head=head, specification_sha256=digest(specification()), **binding,
        status="COMPLETE", scientific_execution_valid=True, test_fixture=cfg["fixture"],
        parent_status=bundle["parent_summary"]["status"], exposure=specification()["exposure"],
        configuration=cfg, work=work, task_thresholds=specification()["task_thresholds"],
        task_metrics=task_metrics, minimal_masks=minimal, energy_metrics=energy_metrics, arm_masks=arm_masks,
        interpretation="oracle final-step diagnostics; no new model, coherent repaired rollout, quality promotion or causal energy attribution",
        scalar_meaning=specification()["scalar_meaning"], work_scope=specification()["work_scope"],
        parent_models_used_as="integrity metadata only; zero constructed or restored owners",
        new_population=False, new_training=False, new_capability_claim=False, production_adoption=False,
        learned_structure_formation=False, novel_principle_proven=False, gate_f_passed=False)
    require(len(canonical_bytes(summary)) <= MAX_PUBLIC_SUMMARY_BYTES, "bounded diagnostic summary")
    output = dict(schema=RECORDS_SCHEMA, invocation_head=head, specification_sha256=digest(specification()),
                  **binding, test_fixture=cfg["fixture"], records=records, work=work)
    return dict(records=output, summary=summary)


def _write_json(root, path, value):
    raw = canonical_bytes(value)
    require(len(raw) <= MAX_SCIENCE_BYTES, "bounded individual output")
    with path.open("xb") as stream:
        require(stream.write(raw) == len(raw), "complete diagnostic JSON write")
        stream.flush()
        os.fsync(stream.fileno())
    descriptor = _descriptor(root, path)
    require(descriptor["sha256"] == hashlib.sha256(raw).hexdigest(), "saved diagnostic bytes")
    return descriptor


def _run(root, folder, head, fixture, parent_folder=None, emit=None):
    started = time.perf_counter()
    root, folder = _safe_folder(root, folder, fresh=True)
    bundle = load_parent(root, fixture=fixture, parent_folder=parent_folder)
    if emit:
        emit("c365_parent_verified", dict(parent_execution_head=bundle["parent_execution_head"],
            parent_integrity_seconds=bundle["parent_integrity_seconds"], parent_files=len(bundle["parent_inputs"])))
    result = analyze_parent(bundle, head, emit)
    descriptors = [_write_json(root, folder / "diagnosis-records.json", result["records"]),
                   _write_json(root, folder / "summary.json", result["summary"])]
    manifest = dict(schema=MANIFEST_SCHEMA, invocation_head=head, specification_sha256=digest(specification()),
                    test_fixture=fixture, parent_inputs=bundle["parent_inputs"], files=descriptors)
    descriptors.append(_write_json(root, folder / "artifact-manifest.json", manifest))
    receipt = dict(schema=RECEIPT_SCHEMA, experiment_id=EXPERIMENT_ID, revision=REVISION,
        invocation_head=head, specification_sha256=digest(specification()),
        parent_inputs=bundle["parent_inputs"], parent_execution_head=bundle["parent_execution_head"],
        parent_publication=bundle["parent_publication"], summary=result["summary"],
        summary_sha256=digest(result["summary"]), files=descriptors, work=result["summary"]["work"],
        science_seconds=time.perf_counter() - started)
    _write_json(root, folder / "receipt.json", receipt)
    require(sum(p.stat().st_size for p in folder.iterdir()) <= MAX_SCIENCE_BYTES, "complete output byte cap")
    if emit:
        emit("c365_scientific_summary", result["summary"])
        emit("c365_science_elapsed_seconds", time.perf_counter() - started)
    return receipt


def run(root, folder, head, emit=None):
    require(sys.platform == "win32", "native C365 is Windows only; use explicit invented fixture")
    return _run(root, folder, head, False, emit=emit)


def run_fixture(root, folder, head, parent_folder, emit=None):
    return _run(root, folder, head, True, parent_folder=parent_folder, emit=emit)


def _verify(root, folder, head, fixture):
    root, folder = _safe_folder(root, folder, names=science_file_names() + ("receipt.json",))
    require((folder / "summary.json").stat().st_size <= MAX_PUBLIC_SUMMARY_BYTES, "bounded saved summary")
    records = parent_evidence._read_json(folder / "diagnosis-records.json")
    summary = parent_evidence._read_json(folder / "summary.json")
    receipt = parent_evidence._read_json(folder / "receipt.json")
    require(records.get("test_fixture") is fixture and summary.get("test_fixture") is fixture,
            "native diagnostic cannot accept fixture evidence")
    if fixture:
        refs = records.get("parent_inputs")
        require(type(refs) is list and len(refs) == len(PARENT_FILES), "fixture parent input list")
        parent_folders = {str(Path(row["path"]).parent) for row in refs}
        require(len(parent_folders) == 1, "one explicit fixture parent folder")
        parent_folder = root / next(iter(parent_folders))
    else:
        parent_folder = None
    bundle = load_parent(root, fixture=fixture, parent_folder=parent_folder)
    result = analyze_parent(bundle, head)
    require(records == result["records"] and summary == result["summary"],
            "saved diagnostic records and summary independently recomputed")
    manifest = parent_evidence._read_json(folder / "artifact-manifest.json")
    descriptors = [_descriptor(root, folder / name) for name in science_file_names()[:2]]
    expected_manifest = dict(schema=MANIFEST_SCHEMA, invocation_head=head, specification_sha256=digest(specification()),
                             test_fixture=fixture, parent_inputs=bundle["parent_inputs"], files=descriptors)
    require(manifest == expected_manifest, "exact diagnostic artifact manifest")
    fields = {"schema", "experiment_id", "revision", "invocation_head", "specification_sha256",
              "parent_inputs", "parent_execution_head", "parent_publication", "summary", "summary_sha256",
              "files", "work", "science_seconds"}
    require(type(receipt) is dict and set(receipt) == fields, "exact diagnostic receipt fields")
    require(type(receipt["science_seconds"]) is float and math.isfinite(receipt["science_seconds"])
            and receipt["science_seconds"] >= 0, "finite diagnostic time")
    expected_receipt = dict(schema=RECEIPT_SCHEMA, experiment_id=EXPERIMENT_ID, revision=REVISION,
        invocation_head=head, specification_sha256=digest(specification()),
        parent_inputs=bundle["parent_inputs"], parent_execution_head=bundle["parent_execution_head"],
        parent_publication=bundle["parent_publication"], summary=summary, summary_sha256=digest(summary),
        files=[_descriptor(root, folder / name) for name in science_file_names()], work=summary["work"],
        science_seconds=receipt["science_seconds"])
    require(receipt == expected_receipt, "exact diagnostic receipt and saved output closure")
    return summary


def verify_outputs(root, folder, head):
    return _verify(root, folder, head, False)


def verify_fixture_outputs(root, folder, head):
    return _verify(root, folder, head, True)
