"""Saved-only C362 reconstruction from authenticated JSON and raw logits.

There is no Torch import, owner construction, forward, or update in this
module.  Native callers hold the source, prepared-input and output leases;
this verifier also authenticates the bytes it consumes.  Its deterministic
summary counts the 54 manifest payloads, independently of whether summary
and receipt have already been written.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path, PurePosixPath
import re

import numpy as np

from . import c362_shared_basis_contract as contract

require = contract.require
canonical_bytes = contract.canonical_bytes
digest = contract.digest
PREPARED_DIRECTORY = "data/c360-wikitext-byte-v1"
JSON_LIMIT = 64 * 1024 * 1024
MANIFEST_LIMIT = 2 * 1024 * 1024
STAGES = ("INITIAL", "FINAL", "REPLAY")
_HEX64 = re.compile(r"[0-9a-f]{64}\Z")
_HEX40 = re.compile(r"[0-9a-f]{40}\Z")


def _same(actual, expected, message):
    require(canonical_bytes(actual) == canonical_bytes(expected), message)


def _fields(value, names, message):
    require(type(value) is dict and set(value) == set(names), message)


def _hex(value, message, *, head=False):
    require(type(value) is str and (_HEX40 if head else _HEX64).fullmatch(value), message)


def _integer(value, expected, message):
    require(type(value) is int and value == expected, message)


def _finite(value, message):
    require(type(value) in (int, float) and math.isfinite(value) and value >= 0, message)


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def _decode_json(raw):
    return json.loads(raw.decode("utf-8"), object_pairs_hook=_pairs,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))


def _regular(path):
    path = Path(path)
    require(path.is_file() and not path.is_symlink(), "regular saved file required")
    return path


def _bounded_bytes(path, limit):
    path = _regular(path)
    require(0 < path.stat().st_size <= limit, "bounded nonempty saved file")
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    require(0 < len(raw) <= limit, "saved byte limit")
    return raw


def read_json(path, max_bytes=JSON_LIMIT):
    return _decode_json(_bounded_bytes(path, max_bytes))


def sha256_file(path):
    h = hashlib.sha256()
    with _regular(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def _inside(root, path):
    root, path = Path(root).absolute(), Path(path).absolute()
    require(root.is_dir() and not root.is_symlink(), "regular repository root")
    try:
        relative = path.relative_to(root)
    except ValueError as error:
        raise ValueError("saved path outside repository") from error
    require(relative.parts and all(part not in (".", "..") for part in relative.parts),
            "strict descendant path")
    current = root
    for part in relative.parts:
        current = current / part
        require(not current.is_symlink(), "symlink in saved path")
    require(path.resolve().is_relative_to(root.resolve()), "resolved saved path outside repository")
    return path, relative.as_posix()


def file_descriptor(root, path, role):
    path, relative = _inside(root, path)
    path = _regular(path)
    require(type(role) is str and role, "explicit descriptor role")
    return dict(path=relative, bytes=path.stat().st_size, sha256=sha256_file(path), role=role)


def _descriptor(root, row, expected_path, role):
    _fields(row, ("path", "bytes", "sha256", "role"), "exact file descriptor")
    require(type(row["path"]) is str and row["path"] == expected_path
            and str(PurePosixPath(row["path"])) == row["path"]
            and not PurePosixPath(row["path"]).is_absolute()
            and ".." not in PurePosixPath(row["path"]).parts
            and "\\" not in row["path"] and row["role"] == role,
            "registered repository-relative path and role")
    require(type(row["bytes"]) is int and 0 < row["bytes"] <= JSON_LIMIT,
            "bounded exact descriptor byte count")
    _hex(row["sha256"], "descriptor SHA256")
    path, _ = _inside(root, Path(root) / row["path"])
    require(_regular(path).stat().st_size == row["bytes"]
            and sha256_file(path) == row["sha256"], "saved file byte/hash authentication")
    return path


def _authenticated_json(root, row):
    raw = _bounded_bytes(Path(root) / row["path"], row["bytes"])
    require(len(raw) == row["bytes"] and hashlib.sha256(raw).hexdigest() == row["sha256"],
            "JSON bytes authenticated before parsing")
    return _decode_json(raw)


def _configuration(configuration, fixture):
    c = dict(contract.native_configuration() if configuration is None else configuration)
    contract.validate_configuration(c)
    require(c["fixture"] is fixture, "explicit native/fixture configuration boundary")
    return c


def _ordered_targets(windows, window):
    require(type(windows) is list and windows, "nonempty ordered windows")
    labels, documents, seen = [], [], set()
    for row in windows:
        require(type(row) is dict and type(row.get("id")) is str and row["id"]
                and row["id"] not in seen and type(row.get("doc_id")) is str,
                "unique identified window")
        seen.add(row["id"])
        x, y = row["inputs"], row["targets"]
        require(type(x) is list and type(y) is list and 0 < len(x) == len(y) <= window,
                "aligned bounded window")
        require(all(type(v) is int and 0 <= v < contract.VOCAB
                    and v not in (contract.PAD, contract.EOS) for v in x)
                and all(type(v) is int and (0 <= v < 256 or v == contract.EOS) for v in y),
                "byte/BOS inputs and byte/EOS targets")
        require(x[1:] == y[:-1] and contract.BOS not in x[1:]
                and contract.EOS not in y[:-1], "causal contiguous target order")
        labels.extend(y)
        documents.extend([row["doc_id"]] * len(y))
    return labels, documents


def build_dataset(root, prepared=None, configuration=None):
    """Rebuild TRAIN and explicit TRAIN_PROBE/DEV; never select TEST windows.

    A supplied ``prepared`` object is accepted only with a bounded fixture
    configuration.  Native loading authenticates/rebuilds the entire frozen
    C360 bundle, including its TEST bytes, without neural TEST use.
    """
    from . import c360_wikitext_data as data
    c = _configuration(configuration, prepared is not None)
    root = Path(root)
    inputs = []
    if prepared is None:
        directory, _ = _inside(root, root / PREPARED_DIRECTORY)
        require(directory.is_dir(), "prepared C360 directory")
        prepared = data.load_prepared(directory, verify=True)
        inputs = [file_descriptor(root, directory / name, "prepared-input")
                  for name in ("archive.zip", "documents.json", "manifest.json")]
        require(digest(prepared["manifest"]) == data.EXPECTED_MANIFEST_SHA256,
                "source-authenticated frozen C360 manifest")
    require(type(prepared) is dict and type(prepared.get("manifest")) is dict
            and type(prepared.get("documents")) is dict, "prepared data object")
    selected = {}
    for split in ("TRAIN", *contract.SPLITS):
        docs = prepared["documents"].get(split)
        require(type(docs) is list and docs
                and all(type(row) is dict and type(row.get("text")) is str
                        and row["text"] for row in docs), "nonempty explicitly selected documents")
        require(len(docs) <= (128 if split == "TRAIN" else 16), "bounded selected document count")
        selected[split] = data.make_windows(docs, seq_len=c["window"])
    train_labels, _ = _ordered_targets(selected["TRAIN"], c["window"])
    train = dict(articles=len(prepared["documents"]["TRAIN"]), windows=len(selected["TRAIN"]),
        bytes=sum(v < 256 for v in train_labels), targets=len(train_labels),
        windows_sha256=digest(selected["TRAIN"]))
    evaluations, labels, document_ids = {}, {}, {}
    for split in contract.SPLITS:
        labels[split], document_ids[split] = _ordered_targets(selected[split], c["window"])
        evaluations[split] = dict(articles=len(prepared["documents"][split]),
            windows=len(selected[split]), bytes=sum(v < 256 for v in labels[split]),
            eos=labels[split].count(contract.EOS), targets=len(labels[split]),
            labels_sha256=digest(labels[split]), windows_sha256=digest(selected[split]))
    if not c["fixture"]:
        _same({k: train[k] for k in ("articles", "windows", "bytes", "targets")},
              dict(articles=128, windows=2176, bytes=262144, targets=262272),
              "fixed native TRAIN population")
        for row in evaluations.values():
            _same({k: row[k] for k in ("articles", "windows", "bytes", "eos", "targets")},
                  dict(articles=16, windows=80, bytes=8192, eos=16, targets=8208),
                  "fixed native evaluation population")
    record = dict(schema="fold-c362-dataset-v1", test_fixture=c["fixture"],
        prepared_inputs=inputs, manifest_sha256=digest(prepared["manifest"]), train=train,
        evaluations=evaluations, test_neural_use=False, dev_exposed=True)
    return dict(record=record, binding=digest(record), train_windows=selected["TRAIN"],
        evaluation_windows={split: selected[split] for split in contract.SPLITS},
        labels=labels, document_ids=document_ids)


def tensor_values(record, shape, *, dtype="float64"):
    _fields(record, ("shape", "dtype", "values"), "exact tensor record")
    _same(record["shape"], list(shape), "exact tensor shape")
    require(record["dtype"] == dtype and type(record["values"]) is list
            and len(record["values"]) == math.prod(shape), "tensor dtype and flat element count")
    require(all(type(value) in (int, float) and math.isfinite(value)
                for value in record["values"]), "finite numeric tensor elements")
    return np.asarray(record["values"], dtype=np.float64).reshape(shape)


def _state(record, arm, c):
    shapes = contract.shape_registry(arm, c)
    _fields(record, shapes, "complete arm parameter state")
    result = {name: tensor_values(record[name], shape) for name, shape in shapes.items()}
    require(np.all(result["embedding.weight"][contract.PAD] == 0), "zero PAD embedding")
    return result


def _initialization(record, states, c):
    _fields(record, ("schema", "records"), "initialization record fields")
    require(record["schema"] == "fold-c362-initialization-v1", "initialization schema")
    common = sorted(set(contract.shape_registry("dense", c)) & set(contract.shape_registry("shared", c)))
    expected = [dict(seed=seed, common_names=common, materialized_routes=list(contract.ROUTES),
        equal=True, independent_storage=True, source_conversion_dtype="float32",
        effective_weight_dtype="float64") for seed in contract.SEEDS]
    _same(record["records"], expected, "paired initial ownership declaration")
    width, hidden = c["width"], c["width"] * c["hidden_mult"]
    maximum = 0.0
    for seed in contract.SEEDS:
        dense, shared = states[seed, "dense", "INITIAL"], states[seed, "shared", "INITIAL"]
        require(all(np.array_equal(dense[name], shared[name]) for name in common),
                "exact common initial parameters")
        for route in contract.ROUTES:
            prefix = f"core.module_set.{route}"
            for role in ("weight", "bias"):
                require(np.array_equal(dense[prefix + ".norm." + role],
                                       shared[f"core.norms.{route}." + role]),
                        "exact initial routed normalization")
            for role, dimension in (("up", hidden), ("down", width)):
                require(np.array_equal(dense[prefix + f".{role}.bias"],
                                       shared[f"core.{role}_biases"][route]),
                        "exact initial routed bias")
                projection = shared[f"core.{role}_projection"]
                effective = projection[:dimension] + shared[f"core.{role}_coeff"][route] @ projection[dimension:]
                difference = float(np.max(np.abs(dense[prefix + f".{role}.weight"] - effective)))
                require(math.isfinite(difference) and difference <= contract.REPLAY_TOLERANCE,
                        "paired initial effective routed weights")
                maximum = max(maximum, difference)
    return maximum


def _optimizer(record, arm, c, step):
    _fields(record, ("algorithm", "hyperparameters", "states"), "complete optimizer record")
    require(record["algorithm"] == "Adam", "registered Adam optimizer")
    _same(record["hyperparameters"], dict(lr=float(c["learning_rate"]), betas=[0.9, 0.999],
        eps=1e-8, weight_decay=0.0, foreach=False, amsgrad=False), "fixed Adam recipe")
    shapes = contract.shape_registry(arm, c)
    _fields(record["states"], shapes, "complete optimizer parameter ownership")
    for name, shape in shapes.items():
        row = record["states"][name]
        _fields(row, ("step", "exp_avg", "exp_avg_sq"), "exact Adam tensor state")
        _integer(row["step"], step, "every parameter has the exact Adam step")
        tensor_values(row["exp_avg"], shape)
        require(np.all(tensor_values(row["exp_avg_sq"], shape) >= 0), "nonnegative Adam second moments")


def _history(record, seed, c, windows, step):
    _fields(record, ("losses", "batch_window_ids", "target_counts", "byte_counts"), "complete training history")
    require(all(type(value) is list and len(value) == step for value in record.values()),
            "exact history length")
    for loss in record["losses"]:
        _finite(loss, "finite nonnegative recorded training loss")
    for update in range(1, step + 1):
        batch = [windows[index] for index in contract.sample_indices(seed, update, len(windows), c["batch_size"])]
        _same(record["batch_window_ids"][update - 1], [row["id"] for row in batch],
              "independently reconstructed update schedule")
        _integer(record["target_counts"][update - 1], sum(len(row["targets"]) for row in batch),
                 "exact supervised target count")
        _integer(record["byte_counts"][update - 1], sum(sum(v < 256 for v in row["targets"]) for row in batch),
                 "exact supervised byte count")
    return dict(forwards=step, backwards=step, optimizer_steps=step, core_calls=step * 2,
        rows=step * c["batch_size"], targets=sum(record["target_counts"]), bytes=sum(record["byte_counts"]))


def _checkpoint(record, owner, c, dataset, head):
    _fields(record, ("schema", "test_fixture", "seed", "arm", "completed_step", "configuration",
        "identities", "schedule_version", "training_windows_sha256", "model", "model_sha256",
        "optimizer", "torch_rng", "history", "measured_work", "next_batch_window_ids"), "complete checkpoint")
    require(record["schema"] == "fold-c362-checkpoint-v1" and record["test_fixture"] is c["fixture"],
            "checkpoint schema and native/fixture identity")
    _integer(record["seed"], owner["seed"], "checkpoint owner seed")
    require(record["arm"] == owner["arm"], "checkpoint owner arm")
    _same(record["configuration"], c, "checkpoint configuration")
    _same(record["identities"], dict(invocation_head=head,
        specification_sha256=digest(contract.specification()), dataset_binding=dataset["binding"]),
        "checkpoint source, specification and dataset identity")
    _integer(record["completed_step"], c["mid_step"], "midpoint checkpoint step")
    require(record["schedule_version"] == contract.SCHEDULE_VERSION
            and record["training_windows_sha256"] == digest(dataset["train_windows"]),
            "checkpoint training schedule binding")
    _state(record["model"], owner["arm"], c)
    require(record["model_sha256"] == digest(record["model"]), "checkpoint model digest")
    _optimizer(record["optimizer"], owner["arm"], c, c["mid_step"])
    expected = {key: values[:c["mid_step"]] for key, values in owner["history"].items()}
    _same(record["history"], expected, "checkpoint is the recorded history prefix")
    _same(record["measured_work"], _history(record["history"], owner["seed"], c,
        dataset["train_windows"], c["mid_step"]), "checkpoint actual work prefix")
    next_ids = [dataset["train_windows"][index]["id"] for index in contract.sample_indices(
        owner["seed"], c["mid_step"] + 1, len(dataset["train_windows"]), c["batch_size"])]
    _same(record["next_batch_window_ids"], next_ids, "checkpoint next update schedule")
    rng = record["torch_rng"]
    _fields(rng, ("shape", "dtype", "values"), "checkpoint RNG fields")
    require(rng["dtype"] == "uint8" and type(rng["values"]) is list
            and 1 <= len(rng["values"]) <= 65536
            and all(type(value) is int and 0 <= value <= 255 for value in rng["values"]),
            "bounded saved CPU RNG bytes")
    _same(rng["shape"], [len(rng["values"])], "RNG shape")
    expected_reload = dict(model_before_sha256=digest(record["model"]),
        model_after_sha256=digest(record["model"]),
        optimizer_before_sha256=digest(record["optimizer"]), optimizer_after_sha256=digest(record["optimizer"]),
        rng_before_sha256=digest(rng), rng_after_sha256=digest(rng))
    _same(owner["reload"], expected_reload, "same-owner model, optimizer and RNG lossless reload")


def _resources(record, arm, c):
    _fields(record, ("parameter_count", "parameter_logical_bytes", "optimizer_state_logical_bytes",
        "parameter_tensor_count", "optimizer_state_tensor_count", "training_seconds", "timing_scope",
        "device", "precision", "core_calls", "core_call_scope"), "complete per-fit resource account")
    count, tensors = contract.parameter_count(arm, c), len(contract.shape_registry(arm, c))
    for name, expected in dict(parameter_count=count, parameter_logical_bytes=count * 8,
        optimizer_state_logical_bytes=count * 16 + tensors * 4, parameter_tensor_count=tensors,
        optimizer_state_tensor_count=tensors * 3, core_calls=c["steps"] * 2).items():
        _integer(record[name], expected, "resource " + name)
    _finite(record["training_seconds"], "finite actual training time")
    require(record["device"] == "cpu" and record["precision"] == "float64"
            and record["timing_scope"] == "training updates and finite checks; excludes construction/checkpoint IO/evaluation"
            and record["core_call_scope"] == "training forwards only; each arm calls routes zero then one",
            "complete resource device, precision and timing scope")


def _raw(root, descriptor, rows):
    expected = rows * contract.VOCAB * 8
    _integer(descriptor["bytes"], expected, "raw logits exact byte count")
    raw = _bounded_bytes(Path(root) / descriptor["path"], expected)
    require(len(raw) == expected and hashlib.sha256(raw).hexdigest() == descriptor["sha256"],
            "raw logit bytes authenticated before numeric interpretation")
    result = np.frombuffer(raw, dtype="<f8").reshape(rows, contract.VOCAB)
    require(np.isfinite(result).all(), "finite raw logits")
    return result


def _metrics(raw, labels, documents):
    labels = np.asarray(labels, dtype=np.int64)
    losses = np.empty(len(labels), dtype=np.float64)
    for start in range(0, len(labels), 256):
        block = raw[start:start + 256]
        maximum = block.max(axis=1)
        losses[start:start + len(block)] = maximum + np.log(
            np.exp(block - maximum[:, None]).sum(axis=1)) - block[
                np.arange(len(block)), labels[start:start + len(block)]]
    require(np.isfinite(losses).all() and np.all(losses >= -1e-10), "finite nonnegative reconstructed NLL")
    byte_mask, eos_mask = labels < 256, labels == contract.EOS
    require(byte_mask.any() and eos_mask.any() and np.all(byte_mask | eos_mask), "byte/EOS metric population")
    def part(mask):
        count, total = int(np.sum(mask)), float(np.sum(losses[mask], dtype=np.float64))
        require(count > 0 and math.isfinite(total), "finite nonempty metric population")
        return dict(targets=count, nll_sum=total, nll=total / count)
    by_document = []
    ids = np.asarray(documents)
    for doc in dict.fromkeys(documents):
        bm, em = (ids == doc) & byte_mask, (ids == doc) & eos_mask
        require(int(np.sum(em)) == 1 and bm.any(), "one EOS and nonempty bytes per document")
        by_document.append(dict(doc_id=doc, byte=part(bm), eos=part(em)))
    byte = part(byte_mask)
    byte["bits_per_byte"] = byte["nll"] / math.log(2.0)
    return dict(byte=byte, eos=part(eos_mask), targets=len(labels), documents=by_document)


def _comparison(root, left, right, rows, tolerance):
    a, b = _raw(root, left, rows), _raw(root, right, rows)
    maximum, flips = 0.0, 0
    for start in range(0, rows, 256):
        aa, bb = a[start:start + 256], b[start:start + 256]
        maximum = max(maximum, float(np.max(np.abs(aa - bb))))
        flips += int(np.sum(np.argmax(aa, axis=1) != np.argmax(bb, axis=1)))
    require(math.isfinite(maximum) and maximum <= tolerance, "saved numerical consistency tolerance")
    return dict(max_abs_error=maximum, tolerance=tolerance, argmax_flips=flips, passed=True)


def _payload_roles():
    result = {name + ".json": name for name in ("models", "initialization", "fits", "evaluations", "dataset", "work")}
    for seed in contract.SEEDS:
        for arm in contract.ARMS:
            result[f"checkpoints/{seed}-{arm}.json"] = "checkpoint"
            for stage in (*STAGES, *(("GEMM_NATIVE",) if arm == "shared" else ())):
                for split in contract.SPLITS:
                    result[f"logits/{seed}-{arm}-{stage.lower()}-{split.lower()}.f64"] = "logits"
    return result


def _closure(folder, expected):
    actual, directories = set(), set()
    total = 0
    for path in folder.rglob("*"):
        require(not path.is_symlink(), "no symlink science outputs")
        relative = path.relative_to(folder).as_posix()
        if path.is_dir():
            directories.add(relative)
        else:
            _regular(path)
            actual.add(relative)
            total += path.stat().st_size
    require(directories == {"checkpoints", "logits"}
            and expected <= actual <= expected | {"summary.json", "receipt.json"},
            "complete output closure with no unregistered files")
    require("receipt.json" not in actual or "summary.json" in actual, "receipt requires saved summary")
    require(total <= contract.MAX_SCIENCE_BYTES, "all actual science files within byte cap")
    return actual


def _envelope(value, schema, c, *, binding=None):
    require(value.get("schema") == schema and value.get("test_fixture") is c["fixture"],
            "native/fixture evidence schema")
    _same(value["configuration"], c, "fixed evidence configuration")
    if binding is not None:
        require(value["dataset_binding"] == binding, "evidence dataset binding")


def _verify(root, folder, head, prepared, configuration, fixture):
    _hex(head, "invocation HEAD", head=True)
    c = _configuration(configuration, fixture)
    root = Path(root).absolute()
    folder, prefix = _inside(root, folder)
    require(folder.is_dir(), "existing science folder")
    manifest_path = folder / "artifact-manifest.json"
    manifest = read_json(manifest_path, MANIFEST_LIMIT)
    _fields(manifest, ("schema", "invocation_head", "specification_sha256", "test_fixture", "files"),
            "exact artifact manifest")
    specification_sha = digest(contract.specification())
    require(manifest["schema"] == "fold-c362-artifact-manifest-v1"
            and manifest["invocation_head"] == head and manifest["specification_sha256"] == specification_sha
            and manifest["test_fixture"] is fixture, "source/specification/native artifact manifest")
    roles = _payload_roles()
    require(type(manifest["files"]) is list and len(manifest["files"]) == len(roles) == 54,
            "exact 54 manifest payloads")
    by_name = {}
    expected_paths = {prefix + "/" + name: name for name in roles}
    for row in manifest["files"]:
        require(type(row) is dict and type(row.get("path")) is str
                and row["path"] in expected_paths, "registered manifest payload")
        name = expected_paths[row["path"]]
        require(name not in by_name, "unique manifest payload")
        _descriptor(root, row, row["path"], roles[name])
        by_name[name] = row
    require(set(by_name) == set(roles), "complete payload name set")
    actual = _closure(folder, set(roles) | {"artifact-manifest.json"})
    dataset = build_dataset(root, prepared, c)
    payload = {name[:-5]: _authenticated_json(root, by_name[name])
               for name in roles if "/" not in name}
    _same(payload["dataset"], dataset["record"], "independently reconstructed dataset and target order")

    models = payload["models"]
    _fields(models, ("schema", "test_fixture", "configuration", "records"), "model inventory fields")
    _envelope(models, "fold-c362-models-v1", c)
    require(type(models["records"]) is list and len(models["records"]) == 12, "twelve initial/final states")
    state_rows, states = {}, {}
    expected_owners = [(seed, arm) for seed in contract.SEEDS for arm in contract.ARMS]
    for row in models["records"]:
        _fields(row, ("seed", "arm", "stage", "state", "state_sha256"), "saved owner state fields")
        key = row["seed"], row["arm"], row["stage"]
        require(type(row["seed"]) is int and key[:2] in expected_owners
                and row["stage"] in ("INITIAL", "FINAL") and key not in states, "unique registered saved owner state")
        require(row["state_sha256"] == digest(row["state"]), "saved model state digest")
        states[key] = _state(row["state"], row["arm"], c)
        state_rows[key] = row
    require(set(states) == {(seed, arm, stage) for seed, arm in expected_owners
                           for stage in ("INITIAL", "FINAL")}, "all saved initial/final owners")
    initial_weight_error = _initialization(payload["initialization"], states, c)
    for seed, arm in expected_owners:
        require(state_rows[seed, arm, "INITIAL"]["state_sha256"] != state_rows[seed, arm, "FINAL"]["state_sha256"],
                "training changes each owner state")
        for token in (contract.PAD, contract.EOS):
            require(np.array_equal(states[seed, arm, "INITIAL"]["embedding.weight"][token],
                                   states[seed, arm, "FINAL"]["embedding.weight"][token]),
                    "unused PAD/EOS input embedding rows are unchanged")

    fits = payload["fits"]
    _fields(fits, ("schema", "test_fixture", "configuration", "dataset_binding", "records"), "fit inventory fields")
    _envelope(fits, "fold-c362-fits-v1", c, binding=dataset["binding"])
    require(type(fits["records"]) is list and len(fits["records"]) == 6, "six complete fits")
    _same([(row["seed"], row["arm"]) for row in fits["records"]],
          [(seed, arm) for seed in contract.SEEDS for arm in contract.fit_order(seed)], "registered fit rotation order")
    resources, training_work = [], []
    for row in fits["records"]:
        _fields(row, ("seed", "arm", "completed_step", "history", "measured_work", "optimizer", "resources",
            "final_state_sha256", "checkpoint", "reload", "checkpoint_seconds", "construction_seconds"),
            "complete saved fit")
        seed, arm = row["seed"], row["arm"]
        _integer(row["completed_step"], c["steps"], "exact completed update count")
        require(row["final_state_sha256"] == state_rows[seed, arm, "FINAL"]["state_sha256"], "fit to FINAL state binding")
        work = _history(row["history"], seed, c, dataset["train_windows"], c["steps"])
        _same(row["measured_work"], work, "observed complete fit work")
        training_work.append(work)
        _optimizer(row["optimizer"], arm, c, c["steps"])
        checkpoint_name = f"checkpoints/{seed}-{arm}.json"
        _same(row["checkpoint"], by_name[checkpoint_name], "fit checkpoint descriptor binding")
        _checkpoint(_authenticated_json(root, by_name[checkpoint_name]), row, c, dataset, head)
        _resources(row["resources"], arm, c)
        for field in ("checkpoint_seconds", "construction_seconds"):
            _finite(row[field], "finite fit " + field)
        resources.append(dict(seed=seed, arm=arm, **row["resources"],
            checkpoint_seconds=row["checkpoint_seconds"], construction_seconds=row["construction_seconds"]))

    evaluations = payload["evaluations"]
    _fields(evaluations, ("schema", "test_fixture", "configuration", "dataset_binding", "records"), "evaluation inventory fields")
    _envelope(evaluations, "fold-c362-evaluations-v1", c, binding=dataset["binding"])
    require(type(evaluations["records"]) is list and len(evaluations["records"]) == 42, "exact 42 raw evaluations")
    expected_evaluations = {(seed, arm, stage, split) for seed, arm in expected_owners
        for stage in (*STAGES, *(("GEMM_NATIVE",) if arm == "shared" else ())) for split in contract.SPLITS}
    eval_map, metrics = {}, {}
    for row in evaluations["records"]:
        _fields(row, ("seed", "arm", "stage", "split", "model_state_sha256", "labels_sha256", "windows_sha256",
            "rows", "columns", "dtype", "logits", "forwards", "core_calls", "forward_seconds", "output_seconds"),
            "complete raw evaluation record")
        key = row["seed"], row["arm"], row["stage"], row["split"]
        require(type(row["seed"]) is int and key in expected_evaluations and key not in eval_map,
                "unique registered raw evaluation")
        seed, arm, stage, split = key
        split_data = dataset["record"]["evaluations"][split]
        require(row["model_state_sha256"] == state_rows[seed, arm, "INITIAL" if stage == "INITIAL" else "FINAL"]["state_sha256"]
                and row["labels_sha256"] == split_data["labels_sha256"]
                and row["windows_sha256"] == split_data["windows_sha256"], "raw evaluation owner and target binding")
        _integer(row["rows"], split_data["targets"], "raw target rows")
        _integer(row["columns"], contract.VOCAB, "raw vocabulary columns")
        require(row["dtype"] == "<f8", "little-endian float64 raw logits")
        name = f"logits/{seed}-{arm}-{stage.lower()}-{split.lower()}.f64"
        _same(row["logits"], by_name[name], "raw descriptor manifest binding")
        batches = math.ceil(split_data["windows"] / c["batch_size"])
        _integer(row["forwards"], batches, "actual evaluation batch forwards")
        _integer(row["core_calls"], batches * 2, "two route calls per evaluation forward")
        for field in ("forward_seconds", "output_seconds"):
            _finite(row[field], "finite evaluation " + field)
        metrics[key] = _metrics(_raw(root, row["logits"], row["rows"]), dataset["labels"][split], dataset["document_ids"][split])
        eval_map[key] = row
    require(set(eval_map) == expected_evaluations, "complete registered evaluation set")
    comparisons = []
    def compare(seed, arm, kind, split, left_key, right_key, tolerance):
        left, right = eval_map[left_key], eval_map[right_key]
        comparisons.append(dict(seed=seed, arm=arm, kind=kind, split=split,
            **_comparison(root, left["logits"], right["logits"], left["rows"], tolerance)))
    for seed in contract.SEEDS:
        for split in contract.SPLITS:
            compare(seed, "dense/shared", "paired_initial", split, (seed, "dense", "INITIAL", split),
                    (seed, "shared", "INITIAL", split), contract.REPLAY_TOLERANCE)
        for arm in contract.ARMS:
            for split in contract.SPLITS:
                compare(seed, arm, "saved_replay", split, (seed, arm, "FINAL", split),
                        (seed, arm, "REPLAY", split), contract.REPLAY_TOLERANCE)
        for split in contract.SPLITS:
            compare(seed, "shared", "gemm_native", split, (seed, "shared", "FINAL", split),
                    (seed, "shared", "GEMM_NATIVE", split), contract.GEMM_TOLERANCE)

    work = payload["work"]
    _fields(work, ("schema", "test_fixture", "configuration", "specification_sha256", "invocation_head",
        "dataset_binding", "work", "replay", "gemm_state", "resources"), "complete scientific work record")
    _envelope(work, "fold-c362-work-v1", c, binding=dataset["binding"])
    require(work["invocation_head"] == head and work["specification_sha256"] == specification_sha,
            "work invocation and specification binding")
    training_forwards = sum(row["forwards"] for row in training_work)
    evaluation_forwards = sum(row["forwards"] for row in eval_map.values())
    total_forwards = training_forwards + evaluation_forwards
    expected_work = dict(model_constructions=12, optimizer_constructions=6,
        backward_calls=sum(row["backwards"] for row in training_work),
        optimizer_updates=sum(row["optimizer_steps"] for row in training_work),
        training_forwards=training_forwards, evaluation_forwards=evaluation_forwards,
        neural_forwards=total_forwards, core_calls=sum(row["core_calls"] for row in training_work)
            + sum(row["core_calls"] for row in eval_map.values()),
        parent_models_loaded=0, test_neural_evaluations=0, memory_sessions_executed=0)
    _same(work["work"], expected_work, "complete observed scientific work matches saved fit/evaluation counters")
    _same(work["replay"], [dict(seed=seed, arm=arm,
        restored_state_sha256=state_rows[seed, arm, "FINAL"]["state_sha256"],
        unchanged_state_sha256=state_rows[seed, arm, "FINAL"]["state_sha256"])
        for seed, arm in expected_owners], "fresh replay owners preserve restored FINAL states")
    _same(work["gemm_state"], [dict(seed=seed, arm="shared",
        before_sha256=state_rows[seed, "shared", "FINAL"]["state_sha256"],
        after_sha256=state_rows[seed, "shared", "FINAL"]["state_sha256"])
        for seed in contract.SEEDS], "GEMM evaluation preserves shared FINAL states")
    measured_resources = work["resources"]
    _fields(measured_resources, ("science_seconds", "peak_rss_bytes", "rss_source", "rss_scope",
        "initial_construction_seconds", "checkpoint_seconds", "raw_logit_bytes"), "complete scientific resource facts")
    for field in ("science_seconds", "initial_construction_seconds", "checkpoint_seconds"):
        _finite(measured_resources[field], "finite measured " + field)
    require(type(measured_resources["peak_rss_bytes"]) is int and measured_resources["peak_rss_bytes"] > 0
            and all(type(measured_resources[field]) is str and measured_resources[field]
                    for field in ("rss_source", "rss_scope")), "explicit measured peak RSS and scope")
    raw_bytes = sum(row["bytes"] for name, row in by_name.items() if roles[name] == "logits")
    _integer(measured_resources["raw_logit_bytes"], raw_bytes, "all raw logits accounted")

    per_owner = []
    for seed, arm in expected_owners:
        row = dict(seed=seed, arm=arm)
        for stage in (*STAGES, *(("GEMM_NATIVE",) if arm == "shared" else ())):
            row[stage] = {split: metrics[seed, arm, stage, split] for split in contract.SPLITS}
        row["train_probe_improvement"] = (row["INITIAL"]["TRAIN_PROBE"]["byte"]["nll"]
                                           - row["FINAL"]["TRAIN_PROBE"]["byte"]["nll"])
        per_owner.append(row)
    per_seed = []
    for seed in contract.SEEDS:
        dense, shared = (metrics[seed, arm, "FINAL", "DEV"]["byte"]["nll"] for arm in contract.ARMS)
        per_seed.append(dict(seed=seed, dense_dev_byte_nll=dense, shared_dev_byte_nll=shared,
                             shared_dense_ratio=shared / dense if dense > 0 else None))
    pooled = {}
    for arm in contract.ARMS:
        rows = [metrics[seed, arm, "FINAL", "DEV"]["byte"] for seed in contract.SEEDS]
        count, nll = sum(row["targets"] for row in rows), sum(row["nll_sum"] for row in rows)
        pooled[arm] = dict(byte_targets=count, nll_sum=nll, byte_nll=nll / count)
    dense, shared = pooled["dense"]["byte_nll"], pooled["shared"]["byte_nll"]
    pooled["shared_dense_ratio"] = shared / dense if dense > 0 else None
    ratio = contract.parameter_count("shared", c) / contract.parameter_count("dense", c)
    gates = dict(
        train_probe=dict(passed=all(row["train_probe_improvement"] >= 0.05 for row in per_owner),
            minimum_required=0.05, observed_minimum=min(row["train_probe_improvement"] for row in per_owner)),
        parameter_bytes=dict(passed=ratio <= 0.90, maximum_ratio=0.90, observed_ratio=ratio,
            logical_bytes={arm: contract.parameter_count(arm, c) * 8 for arm in contract.ARMS}),
        dev=dict(passed=shared <= 1.01 * dense, maximum_ratio=1.01,
                 dense_byte_nll=dense, shared_byte_nll=shared, observed_ratio=pooled["shared_dense_ratio"]))
    summary = dict(schema="fold-c362-scientific-summary-v1", status="PASS" if all(
        row["passed"] for row in gates.values()) else "FAIL", scientific_execution_valid=True,
        experiment_id=contract.EXPERIMENT_ID, revision=contract.REVISION, invocation_head=head,
        specification_sha256=specification_sha, test_fixture=fixture, configuration=c,
        dataset_binding=dataset["binding"], dataset=dataset["record"], gates=gates,
        per_owner=per_owner, per_seed=per_seed, pooled_comparison=pooled,
        initial_effective_weight_max_abs_error=initial_weight_error, comparisons=comparisons,
        work=expected_work, resources=dict(fits=resources, evaluations=[
            {key: row[key] for key in ("seed", "arm", "stage", "split", "forwards", "core_calls",
                                      "forward_seconds", "output_seconds")}
            for row in evaluations["records"]], **measured_resources,
            timing_scopes=dict(
                forward_seconds="evaluation iterator advancement: packing, model, valid-target selection and guards",
                output_seconds="NumPy conversion, bytes encoding, write and fsync; excludes descriptor hashing",
                construction_seconds="per-fit TrainingSession and optimizer construction; excludes paired owner construction",
                initial_construction_seconds="total construction and function matching of all three initial owner pairs",
                science_seconds="producer elapsed time through work snapshot; before saved verification, summary and receipt",
                receipt_science_seconds="producer elapsed time through receipt construction; includes first saved verification")),
        artifacts=dict(payload_count=len(by_name), payload_bytes=sum(row["bytes"] for row in by_name.values()),
            raw_logit_files=sum(role == "logits" for role in roles.values()), raw_logit_bytes=raw_bytes,
            checkpoint_bytes=sum(row["bytes"] for name, row in by_name.items() if roles[name] == "checkpoint")),
        saved_verifier=dict(model_constructions=0, neural_forwards=0, backward_calls=0, optimizer_updates=0),
        dev_exposed=True, test_neural_use=False, quality_evaluation_is_new_unseen=False,
        gate_f_candidate=False, production_adoption=False, gpu_training_qualified=False,
        scope=contract.specification()["gate_scope"])
    require(len(canonical_bytes(summary)) <= contract.MAX_PUBLIC_SUMMARY_BYTES, "bounded public scientific summary")
    if "summary.json" in actual:
        _same(read_json(folder / "summary.json", contract.MAX_PUBLIC_SUMMARY_BYTES), summary,
              "saved summary equals independent deterministic reconstruction")
    if "receipt.json" in actual:
        receipt = read_json(folder / "receipt.json", contract.MAX_PUBLIC_SUMMARY_BYTES)
        _fields(receipt, ("schema", "experiment_id", "revision", "invocation_head", "specification_sha256",
            "dataset_binding", "summary", "summary_sha256", "files", "work", "science_seconds"),
            "exact closed science receipt")
        require(receipt["schema"] == "fold-c362-science-receipt-v1"
                and receipt["experiment_id"] == contract.EXPERIMENT_ID and receipt["revision"] == contract.REVISION
                and receipt["invocation_head"] == head and receipt["specification_sha256"] == specification_sha
                and receipt["dataset_binding"] == dataset["binding"]
                and receipt["summary_sha256"] == digest(summary), "science receipt identity and summary digest")
        _same(receipt["summary"], summary, "receipt independently reconstructed summary")
        _same(receipt["work"], expected_work, "receipt exact work")
        _finite(receipt["science_seconds"], "finite receipt science time")
        require(receipt["science_seconds"] >= measured_resources["science_seconds"], "receipt closes after measured work")
        require(type(receipt["files"]) is list and len(receipt["files"]) == 56, "receipt closes exactly 56 outputs")
        closed = {row["path"]: row for row in by_name.values()}
        closed.update({prefix + "/artifact-manifest.json": file_descriptor(root, manifest_path, "artifact-manifest"),
                       prefix + "/summary.json": file_descriptor(root, folder / "summary.json", "summary")})
        seen = set()
        for row in receipt["files"]:
            require(type(row) is dict and type(row.get("path")) is str
                    and row["path"] in closed and row["path"] not in seen, "unique closed receipt outputs")
            _same(row, closed[row["path"]], "receipt output matches actual manifest/summary/payload bytes")
            seen.add(row["path"])
        require(seen == set(closed), "complete closed receipt output set")
    _closure(folder, set(roles) | {"artifact-manifest.json"})
    return summary


def verify_outputs(root, folder, head):
    """Native saved-only verification; fixture bundles are rejected."""
    return _verify(root, folder, head, None, None, False)


def verify_fixture_outputs(root, folder, head, prepared, configuration):
    """Explicit invented-data verification, never a native scientific result."""
    require(prepared is not None, "explicit invented prepared data required")
    return _verify(root, folder, head, prepared, configuration, True)
