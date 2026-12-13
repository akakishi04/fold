"""Saved-only C363 evidence reconstruction; no model, Torch or neural work.

The accepted C362 numerical readers retain their authenticated float64 and
byte/EOS semantics. This child fixes a different input population and a
strictly frozen-parent, PRIMARY/fresh-REPLAY closure.
"""
from __future__ import annotations

import hashlib
import math
from pathlib import Path

from . import c362_shared_basis_evidence as saved
from . import c363_frozen_contract as contract
from . import c363_frozen_inputs as inputs

require = contract.require
canonical_bytes = contract.canonical_bytes
digest = contract.digest
read_json = saved.read_json
file_descriptor = saved.file_descriptor
sha256_file = saved.sha256_file
STAGES = ("PRIMARY", "REPLAY")
DIRECT_DEPENDENCY_PATHS = (
    "fold_lm/v05_benchmarks/c362_shared_basis_evidence.py",
    "fold_lm/v05_benchmarks/c363_frozen_contract.py",
    "fold_lm/v05_benchmarks/c363_frozen_inputs.py",
)


def payload_roles():
    roles = {name + ".json": name for name in
             ("parents", "dataset", "owners", "evaluations", "work")}
    for stage in STAGES:
        for seed in contract.SEEDS:
            for arm in contract.ARMS:
                roles[f"logits/{seed}-{arm}-{stage.lower()}-test.f64"] = "logits"
    return roles


def _closure(folder, expected):
    actual, directories, total = set(), set(), 0
    for path in folder.rglob("*"):
        require(not path.is_symlink(), "no symlink science outputs")
        relative = path.relative_to(folder).as_posix()
        if path.is_dir():
            directories.add(relative)
        else:
            saved._regular(path)
            actual.add(relative)
            total += path.stat().st_size
    require(directories == {"logits"}
            and expected <= actual <= expected | {"summary.json", "receipt.json"},
            "complete C363 output closure with no unregistered files")
    require("receipt.json" not in actual or "summary.json" in actual,
            "receipt requires saved summary")
    require(total <= contract.MAX_SCIENCE_BYTES, "all actual science files within byte cap")
    return actual


def _envelope(value, schema, configuration, parent_binding, dataset_binding):
    require(value["schema"] == schema
            and value["test_fixture"] is configuration["fixture"],
            "native/fixture C363 evidence schema")
    saved._same(value["configuration"], configuration, "fixed parent configuration")
    require(value["parent_binding"] == parent_binding
            and value["dataset_binding"] == dataset_binding,
            "evidence parent and dataset binding")


def _verify(root, folder, head, fixture_documents, fixture_models, configuration, fixture):
    saved._hex(head, "invocation HEAD", head=True)
    c = saved._configuration(configuration, fixture)
    root = Path(root).absolute()
    folder, prefix = saved._inside(root, folder)
    require(folder.is_dir(), "existing science folder")
    manifest_path = folder / "artifact-manifest.json"
    manifest = read_json(manifest_path, saved.MANIFEST_LIMIT)
    saved._fields(manifest, ("schema", "invocation_head", "specification_sha256",
        "test_fixture", "files"), "exact C363 artifact manifest")
    specification_sha = digest(contract.specification())
    require(manifest["schema"] == "fold-c363-artifact-manifest-v1"
            and manifest["invocation_head"] == head
            and manifest["specification_sha256"] == specification_sha
            and manifest["test_fixture"] is fixture,
            "source/specification/native artifact manifest")
    roles = payload_roles()
    require(type(manifest["files"]) is list and len(manifest["files"]) == len(roles) == 17,
            "exact seventeen manifest payloads")
    expected_paths = {prefix + "/" + name: name for name in roles}
    by_name = {}
    for row in manifest["files"]:
        require(type(row) is dict and type(row.get("path")) is str
                and row["path"] in expected_paths, "registered manifest payload")
        name = expected_paths[row["path"]]
        require(name not in by_name, "unique manifest payload")
        saved._descriptor(root, row, row["path"], roles[name])
        by_name[name] = row
    require(set(by_name) == set(roles), "complete manifest payload name set")
    actual = _closure(folder, set(roles) | {"artifact-manifest.json"})

    dataset = inputs.build_dataset(root, fixture_documents=fixture_documents, configuration=c)
    parent = inputs.load_parent(root, fixture_models=fixture_models, configuration=c)
    payload = {name[:-5]: saved._authenticated_json(root, by_name[name])
               for name in roles if "/" not in name}
    saved._same(payload["dataset"], dataset["record"],
                "independently reconstructed data selection and target order")
    saved._same(payload["parents"], parent["record"],
                "independently authenticated accepted parent FINAL states")
    counts = dataset["record"]["counts"]
    expected_owners = [(seed, arm, stage) for stage in STAGES
                       for seed in contract.SEEDS for arm in contract.ARMS]
    parent_hashes = {key: hashlib.sha256(value).hexdigest()
                     for key, value in parent["states"].items()}
    owners = payload["owners"]
    saved._fields(owners, ("schema", "test_fixture", "configuration", "parent_binding",
                          "dataset_binding", "records"), "exact owner inventory")
    _envelope(owners, "fold-c363-owner-bindings-v1", c, parent["binding"], dataset["binding"])
    require(type(owners["records"]) is list and len(owners["records"]) == 12,
            "twelve independently restored owner records")
    owner_map = {}
    for row, key in zip(owners["records"], expected_owners):
        saved._fields(row, ("seed", "arm", "stage", "parent_state_sha256", "restored_state_sha256",
            "after_state_sha256", "forwards", "core_calls", "construction_seconds", "restore_seconds"),
            "complete frozen owner record")
        saved._same([row["seed"], row["arm"], row["stage"]], list(key),
                    "registered PRIMARY then fresh REPLAY owner order")
        require(all(row[field] == parent_hashes[key[:2]] for field in
            ("parent_state_sha256", "restored_state_sha256", "after_state_sha256")),
            "each frozen owner equals its accepted FINAL parent before and after evaluation")
        saved._integer(row["forwards"], counts["batches"], "exact owner evaluation forwards")
        saved._integer(row["core_calls"], counts["batches"] * 2, "two routes per owner forward")
        for field in ("construction_seconds", "restore_seconds"):
            saved._finite(row[field], "finite owner " + field)
        owner_map[key] = row

    evaluations = payload["evaluations"]
    saved._fields(evaluations, ("schema", "test_fixture", "configuration", "parent_binding",
        "dataset_binding", "records"), "exact raw evaluation inventory")
    _envelope(evaluations, "fold-c363-evaluations-v1", c, parent["binding"], dataset["binding"])
    require(type(evaluations["records"]) is list and len(evaluations["records"]) == 12,
            "twelve complete TEST raw evaluations")
    eval_map, metrics = {}, {}
    for row, key in zip(evaluations["records"], expected_owners):
        saved._fields(row, ("seed", "arm", "stage", "split", "model_state_sha256", "labels_sha256",
            "windows_sha256", "rows", "columns", "dtype", "logits", "forwards", "core_calls",
            "forward_seconds", "output_seconds"), "complete TEST raw evaluation record")
        saved._same([row["seed"], row["arm"], row["stage"]], list(key),
                    "registered raw evaluation order")
        require(row["split"] == "TEST" and row["model_state_sha256"] == parent_hashes[key[:2]]
                and row["labels_sha256"] == dataset["record"]["labels_sha256"]
                and row["windows_sha256"] == dataset["record"]["windows_sha256"],
                "raw TEST evaluation owner and target binding")
        saved._integer(row["rows"], counts["targets"], "raw target rows")
        saved._integer(row["columns"], contract.VOCAB, "raw vocabulary columns")
        require(row["dtype"] == "<f8", "little-endian float64 logits")
        seed, arm, stage = key
        name = f"logits/{seed}-{arm}-{stage.lower()}-test.f64"
        saved._same(row["logits"], by_name[name], "raw descriptor manifest binding")
        saved._integer(row["forwards"], counts["batches"], "actual evaluation batch forwards")
        saved._integer(row["core_calls"], counts["batches"] * 2, "actual evaluation route calls")
        for field in ("forward_seconds", "output_seconds"):
            saved._finite(row[field], "finite evaluation " + field)
        metrics[key] = saved._metrics(saved._raw(root, row["logits"], row["rows"]),
                                     dataset["labels"], dataset["document_ids"])
        eval_map[key] = row
    comparisons = []
    for seed in contract.SEEDS:
        for arm in contract.ARMS:
            left, right = eval_map[seed, arm, "PRIMARY"], eval_map[seed, arm, "REPLAY"]
            comparison = saved._comparison(root, left["logits"], right["logits"], counts["targets"],
                                           contract.REPLAY_TOLERANCE)
            require(comparison["argmax_flips"] == 0, "fresh frozen replay has no argmax flips")
            comparisons.append(dict(seed=seed, arm=arm, kind="fresh_frozen_replay", split="TEST",
                                    **comparison))

    work = payload["work"]
    saved._fields(work, ("schema", "test_fixture", "configuration", "specification_sha256",
        "invocation_head", "parent_binding", "dataset_binding", "work", "resources"),
        "complete frozen scientific work record")
    _envelope(work, "fold-c363-work-v1", c, parent["binding"], dataset["binding"])
    require(work["invocation_head"] == head and work["specification_sha256"] == specification_sha,
            "work invocation and specification binding")
    forwards = sum(row["forwards"] for row in eval_map.values())
    expected_work = dict(model_constructions=12, parent_model_restores=12, unique_parent_models=6,
        optimizer_constructions=0, backward_calls=0, optimizer_updates=0, training_forwards=0,
        evaluation_forwards=forwards, neural_forwards=forwards, core_calls=forwards * 2,
        memory_sessions_executed=0)
    saved._same(work["work"], expected_work, "complete frozen work with zero training or optimizers")
    measured = work["resources"]
    saved._fields(measured, ("science_seconds", "peak_rss_bytes", "rss_source", "rss_scope",
        "owner_construction_seconds", "restore_seconds", "raw_logit_bytes"),
        "complete resource account")
    for field in ("science_seconds", "owner_construction_seconds", "restore_seconds"):
        saved._finite(measured[field], "finite measured " + field)
    for field, source in (("owner_construction_seconds", "construction_seconds"),
                          ("restore_seconds", "restore_seconds")):
        require(math.isclose(measured[field], sum(row[source] for row in owner_map.values()),
                             rel_tol=0.0, abs_tol=1e-12), "all owner timing costs accounted")
    require(type(measured["peak_rss_bytes"]) is int and measured["peak_rss_bytes"] > 0
            and all(type(measured[field]) is str and measured[field]
                    for field in ("rss_source", "rss_scope")), "explicit measured RSS and scope")
    raw_bytes = sum(row["bytes"] for name, row in by_name.items() if roles[name] == "logits")
    saved._integer(measured["raw_logit_bytes"], raw_bytes, "all raw logits accounted")

    per_owner = [dict(seed=seed, arm=arm,
                     **{stage: metrics[seed, arm, stage] for stage in STAGES})
                 for seed in contract.SEEDS for arm in contract.ARMS]
    per_seed = []
    for seed in contract.SEEDS:
        dense, shared = (metrics[seed, arm, "PRIMARY"]["byte"]["nll"] for arm in contract.ARMS)
        per_seed.append(dict(seed=seed, dense_test_byte_nll=dense, shared_test_byte_nll=shared,
            shared_dense_ratio=shared / dense if dense > 0 else None,
            eos_nll={arm: metrics[seed, arm, "PRIMARY"]["eos"]["nll"] for arm in contract.ARMS}))
    pooled = {}
    for arm in contract.ARMS:
        byte = [metrics[seed, arm, "PRIMARY"]["byte"] for seed in contract.SEEDS]
        eos = [metrics[seed, arm, "PRIMARY"]["eos"] for seed in contract.SEEDS]
        count, total = sum(row["targets"] for row in byte), sum(row["nll_sum"] for row in byte)
        eos_count, eos_total = sum(row["targets"] for row in eos), sum(row["nll_sum"] for row in eos)
        pooled[arm] = dict(byte_targets=count, nll_sum=total, byte_nll=total / count,
            bits_per_byte=total / count / math.log(2.0), eos_targets=eos_count,
            eos_nll_sum=eos_total, eos_nll=eos_total / eos_count)
    dense, shared = pooled["dense"]["byte_nll"], pooled["shared"]["byte_nll"]
    pooled["shared_dense_ratio"] = shared / dense if dense > 0 else None
    gate = dict(passed=shared <= contract.QUALITY_RATIO_MAX * dense, maximum_ratio=contract.QUALITY_RATIO_MAX,
        dense_test_byte_nll=dense, shared_test_byte_nll=shared,
        observed_ratio=pooled["shared_dense_ratio"])
    summary = dict(schema="fold-c363-scientific-summary-v1", status="PASS" if gate["passed"] else "FAIL",
        scientific_execution_valid=True, experiment_id=contract.EXPERIMENT_ID, revision=contract.REVISION,
        invocation_head=head, specification_sha256=specification_sha, test_fixture=fixture, configuration=c,
        parent_binding=parent["binding"], dataset_binding=dataset["binding"], parent=parent["record"],
        dataset=dataset["record"], gate=gate, per_owner=per_owner, per_seed=per_seed, pooled=pooled,
        comparisons=comparisons, work=expected_work,
        resources=dict(owners=[{field: row[field] for field in
            ("seed", "arm", "stage", "construction_seconds", "restore_seconds")}
            for row in owners["records"]], evaluations=[{field: row[field] for field in
            ("seed", "arm", "stage", "split", "forwards", "core_calls", "forward_seconds", "output_seconds")}
            for row in evaluations["records"]], **measured,
            timing_scopes=dict(
                forward_seconds="iterator advancement: packing, model, valid-target selection and guards",
                output_seconds="NumPy conversion, bytes encoding, write and fsync; excludes descriptor hashing",
                owner_construction_seconds="all twelve fresh owner constructions; excludes parent restore",
                restore_seconds="all twelve accepted FINAL restores and state identity checks",
                science_seconds="producer through work snapshot; before saved verification, summary and receipt",
                receipt_science_seconds="producer through receipt construction; includes first saved verification")),
        artifacts=dict(payload_count=len(by_name), payload_bytes=sum(row["bytes"] for row in by_name.values()),
            raw_logit_files=12, raw_logit_bytes=raw_bytes),
        saved_verifier=dict(model_constructions=0, neural_forwards=0, backward_calls=0, optimizer_updates=0),
        parent_learning_and_capacity_are_inherited=True, test_neural_use=True,
        registered_prior_test_neural_use=False, test_population_exhausted_after_this_run=True,
        gate_f_candidate=False, production_adoption=False, gpu_training_qualified=False,
        scope=contract.specification()["scope"])
    require(len(canonical_bytes(summary)) <= contract.MAX_PUBLIC_SUMMARY_BYTES,
            "bounded public scientific summary")
    if "summary.json" in actual:
        saved._same(read_json(folder / "summary.json", contract.MAX_PUBLIC_SUMMARY_BYTES), summary,
                    "saved summary equals independent deterministic reconstruction")
    if "receipt.json" in actual:
        receipt = read_json(folder / "receipt.json", contract.MAX_PUBLIC_SUMMARY_BYTES)
        saved._fields(receipt, ("schema", "experiment_id", "revision", "invocation_head",
            "specification_sha256", "dataset_binding", "parent_binding", "summary", "summary_sha256",
            "files", "work", "science_seconds"), "exact closed science receipt")
        require(receipt["schema"] == "fold-c363-science-receipt-v1"
                and receipt["experiment_id"] == contract.EXPERIMENT_ID
                and receipt["revision"] == contract.REVISION and receipt["invocation_head"] == head
                and receipt["specification_sha256"] == specification_sha
                and receipt["dataset_binding"] == dataset["binding"]
                and receipt["parent_binding"] == parent["binding"]
                and receipt["summary_sha256"] == digest(summary), "science receipt identity and digest")
        saved._same(receipt["summary"], summary, "receipt independently reconstructed summary")
        saved._same(receipt["work"], expected_work, "receipt exact frozen work")
        saved._finite(receipt["science_seconds"], "finite receipt science time")
        require(receipt["science_seconds"] >= measured["science_seconds"],
                "receipt closes after work snapshot")
        require(type(receipt["files"]) is list and len(receipt["files"]) == 19,
                "receipt closes exactly nineteen outputs")
        closed = {row["path"]: row for row in by_name.values()}
        closed.update({prefix + "/artifact-manifest.json": file_descriptor(root, manifest_path, "artifact_manifest"),
                       prefix + "/summary.json": file_descriptor(root, folder / "summary.json", "summary")})
        seen = set()
        for row in receipt["files"]:
            require(type(row) is dict and type(row.get("path")) is str
                    and row["path"] in closed and row["path"] not in seen,
                    "unique closed receipt outputs")
            saved._same(row, closed[row["path"]], "receipt authenticates actual output bytes")
            seen.add(row["path"])
        require(seen == set(closed), "complete closed receipt output set")
    _closure(folder, set(roles) | {"artifact-manifest.json"})
    return summary


def verify_outputs(root, folder, head):
    """Native saved-only verification; invented fixtures cannot qualify."""
    return _verify(root, folder, head, None, None, None, False)


def verify_fixture_outputs(root, folder, head, fixture_documents, fixture_models, configuration):
    """Explicit invented inputs only, never a native scientific observation."""
    require(fixture_documents is not None and fixture_models is not None,
            "explicit invented documents and parent states required")
    return _verify(root, folder, head, fixture_documents, fixture_models, configuration, True)
