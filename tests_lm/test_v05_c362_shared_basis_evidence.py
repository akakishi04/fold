"""Invented, saved-only C362 evidence fixtures; no model or corpus execution."""
from __future__ import annotations

from contextlib import contextmanager
import copy
import hashlib
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from fold_lm.v05_benchmarks import c362_shared_basis_contract as contract
from fold_lm.v05_benchmarks import c362_shared_basis_evidence as evidence

HEAD = "a" * 40


class ForbiddenTestDocuments:
    def __iter__(self):
        raise AssertionError("TEST documents may not be selected")

    def __getitem__(self, key):
        raise AssertionError("TEST documents may not be selected")


def configuration(width=32):
    return dict(contract.native_configuration(), width=width, rank=1, window=4,
                batch_size=2, steps=2, mid_step=1, fixture=True)


def prepared_data():
    return dict(manifest=dict(schema="invented-c362-test-only", corpus="never-native"),
        documents={"TRAIN": [dict(id="invented/train/0", text="abab"),
                              dict(id="invented/train/1", text="baba")],
                   "TRAIN_PROBE": [dict(id="invented/probe/0", text="ab")],
                   "DEV": [dict(id="invented/dev/0", text="ba")],
                   "TEST": ForbiddenTestDocuments()})


def tensor(array):
    value = np.asarray(array, dtype=np.float64)
    return dict(shape=list(value.shape), dtype="float64", values=value.ravel().tolist())


def initial_states(c):
    shared = {name: np.zeros(shape, dtype=np.float64)
              for name, shape in contract.shape_registry("shared", c).items()}
    shared["core.up_projection"][:] = 0.125
    shared["core.down_projection"][:] = 0.25
    shared["core.up_coeff"][:] = 0.5
    shared["core.down_coeff"][:] = 0.25
    dense = {name: np.zeros(shape, dtype=np.float64)
             for name, shape in contract.shape_registry("dense", c).items()}
    for name in set(dense) & set(shared):
        dense[name] = shared[name].copy()
    for route in contract.ROUTES:
        prefix = f"core.module_set.{route}"
        for kind in ("weight", "bias"):
            dense[prefix + ".norm." + kind] = shared[f"core.norms.{route}." + kind].copy()
        for role, size in (("up", c["width"] * 2), ("down", c["width"])):
            projection = shared[f"core.{role}_projection"]
            dense[prefix + f".{role}.weight"] = (projection[:size]
                + shared[f"core.{role}_coeff"][route] @ projection[size:])
            dense[prefix + f".{role}.bias"] = shared[f"core.{role}_biases"][route].copy()
    return {arm: {name: tensor(value) for name, value in values.items()}
            for arm, values in (("dense", dense), ("shared", shared))}


def optimizer(arm, c, step):
    return dict(algorithm="Adam", hyperparameters=dict(lr=float(c["learning_rate"]),
        betas=[0.9, 0.999], eps=1e-8, weight_decay=0.0, foreach=False, amsgrad=False),
        states={name: dict(step=step, exp_avg=tensor(np.zeros(shape)),
                          exp_avg_sq=tensor(np.zeros(shape)))
                for name, shape in contract.shape_registry(arm, c).items()})


def history(seed, c, windows):
    rows = dict(losses=[], batch_window_ids=[], target_counts=[], byte_counts=[])
    for step in range(1, c["steps"] + 1):
        batch = [windows[i] for i in contract.sample_indices(seed, step, len(windows), c["batch_size"])]
        rows["losses"].append(1.0)
        rows["batch_window_ids"].append([row["id"] for row in batch])
        rows["target_counts"].append(sum(len(row["targets"]) for row in batch))
        rows["byte_counts"].append(sum(sum(v < 256 for v in row["targets"]) for row in batch))
    return rows


def measured_work(history, c):
    steps = len(history["losses"])
    return dict(forwards=steps, backwards=steps, optimizer_steps=steps, core_calls=steps * 2,
        rows=steps * c["batch_size"], targets=sum(history["target_counts"]), bytes=sum(history["byte_counts"]))


def fit_resources(arm, c):
    count, tensors = contract.parameter_count(arm, c), len(contract.shape_registry(arm, c))
    return dict(parameter_count=count, parameter_logical_bytes=count * 8,
        optimizer_state_logical_bytes=count * 16 + tensors * 4,
        parameter_tensor_count=tensors, optimizer_state_tensor_count=tensors * 3,
        training_seconds=0.0, timing_scope="training updates and finite checks; excludes construction/checkpoint IO/evaluation",
        device="cpu", precision="float64", core_calls=c["steps"] * 2,
        core_call_scope="training forwards only; each arm calls routes zero then one")


class SavedFixture:
    """Construct complete invented bytes without using the producer or Torch."""

    def __init__(self, root, *, width=32, improvement=True, dev_good=True):
        self.root = root
        self.folder = root / "runs" / "invented" / "science"
        self.folder.mkdir(parents=True)
        (self.folder / "checkpoints").mkdir()
        (self.folder / "logits").mkdir()
        self.configuration, self.prepared = configuration(width), prepared_data()
        c = self.configuration
        self.dataset = dataset = evidence.build_dataset(root, self.prepared, c)
        self.descriptors = {}
        spec_sha = contract.digest(contract.specification())
        self.save("dataset.json", dataset["record"], "dataset")
        initial = initial_states(c)
        states, state_hashes = [], {}
        for seed in contract.SEEDS:
            for arm in contract.ARMS:
                for stage in ("INITIAL", "FINAL"):
                    state = copy.deepcopy(initial[arm])
                    if stage == "FINAL":
                        state["decoder.bias"]["values"][0] = 1.0
                    state_hashes[seed, arm, stage] = contract.digest(state)
                    states.append(dict(seed=seed, arm=arm, stage=stage, state=state,
                                       state_sha256=contract.digest(state)))
        self.save("models.json", dict(schema="fold-c362-models-v1", test_fixture=True,
            configuration=c, records=states), "models")
        common = sorted(set(contract.shape_registry("dense", c)) & set(contract.shape_registry("shared", c)))
        self.save("initialization.json", dict(schema="fold-c362-initialization-v1", records=[
            dict(seed=seed, common_names=common, materialized_routes=[0, 1], equal=True,
                 independent_storage=True, source_conversion_dtype="float32", effective_weight_dtype="float64")
            for seed in contract.SEEDS]), "initialization")
        fits = []
        identities = dict(invocation_head=HEAD, specification_sha256=spec_sha, dataset_binding=dataset["binding"])
        for seed in contract.SEEDS:
            for arm in contract.fit_order(seed):
                trajectory = history(seed, c, dataset["train_windows"])
                prefix = {name: values[:c["mid_step"]] for name, values in trajectory.items()}
                midpoint = copy.deepcopy(initial[arm])
                midpoint["decoder.bias"]["values"][0] = 0.5
                mid_optimizer = optimizer(arm, c, c["mid_step"])
                rng = dict(shape=[4], dtype="uint8", values=[1, 2, 3, 4])
                checkpoint = dict(schema="fold-c362-checkpoint-v1", test_fixture=True,
                    seed=seed, arm=arm, completed_step=c["mid_step"], configuration=c,
                    identities=identities, schedule_version=contract.SCHEDULE_VERSION,
                    training_windows_sha256=contract.digest(dataset["train_windows"]),
                    model=midpoint, model_sha256=contract.digest(midpoint), optimizer=mid_optimizer,
                    torch_rng=rng, history=prefix, measured_work=measured_work(prefix, c),
                    next_batch_window_ids=[dataset["train_windows"][i]["id"] for i in contract.sample_indices(
                        seed, c["mid_step"] + 1, len(dataset["train_windows"]), c["batch_size"])])
                name = f"checkpoints/{seed}-{arm}.json"
                descriptor = self.save(name, checkpoint, "checkpoint")
                reload = {}
                for key, value in (("model", midpoint), ("optimizer", mid_optimizer), ("rng", rng)):
                    reload[key + "_before_sha256"] = reload[key + "_after_sha256"] = contract.digest(value)
                fits.append(dict(seed=seed, arm=arm, completed_step=c["steps"], history=trajectory,
                    measured_work=measured_work(trajectory, c), optimizer=optimizer(arm, c, c["steps"]),
                    resources=fit_resources(arm, c), final_state_sha256=state_hashes[seed, arm, "FINAL"],
                    checkpoint=descriptor, reload=reload, checkpoint_seconds=0.0, construction_seconds=0.0))
        self.save("fits.json", dict(schema="fold-c362-fits-v1", test_fixture=True,
            configuration=c, dataset_binding=dataset["binding"], records=fits), "fits")
        evaluations = []
        for seed in contract.SEEDS:
            for arm in contract.ARMS:
                for stage in ("INITIAL", "FINAL", "REPLAY", *(("GEMM_NATIVE",) if arm == "shared" else ())):
                    for split in contract.SPLITS:
                        labels = dataset["labels"][split]
                        raw = np.zeros((len(labels), contract.VOCAB), dtype="<f8")
                        boost = 0.0 if stage == "INITIAL" else 1.0
                        if not improvement and split == "TRAIN_PROBE":
                            boost = 0.0
                        if not dev_good and arm == "shared" and split == "DEV" and stage != "INITIAL":
                            boost = 0.0
                        raw[np.arange(len(labels)), labels] = boost
                        name = f"logits/{seed}-{arm}-{stage.lower()}-{split.lower()}.f64"
                        (self.folder / name).write_bytes(raw.tobytes())
                        descriptor = evidence.file_descriptor(root, self.folder / name, "logits")
                        self.descriptors[name] = descriptor
                        population = dataset["record"]["evaluations"][split]
                        forwards = math.ceil(population["windows"] / c["batch_size"])
                        evaluations.append(dict(seed=seed, arm=arm, stage=stage, split=split,
                            model_state_sha256=state_hashes[seed, arm, "INITIAL" if stage == "INITIAL" else "FINAL"],
                            labels_sha256=population["labels_sha256"], windows_sha256=population["windows_sha256"],
                            rows=len(labels), columns=contract.VOCAB, dtype="<f8", logits=descriptor,
                            forwards=forwards, core_calls=forwards * 2, forward_seconds=0.0, output_seconds=0.0))
        self.save("evaluations.json", dict(schema="fold-c362-evaluations-v1", test_fixture=True,
            configuration=c, dataset_binding=dataset["binding"], records=evaluations), "evaluations")
        forwards = sum(row["forwards"] for row in evaluations)
        train = 6 * c["steps"]
        work = dict(model_constructions=12, optimizer_constructions=6, backward_calls=train,
            optimizer_updates=train, training_forwards=train, evaluation_forwards=forwards,
            neural_forwards=train + forwards, core_calls=(train + forwards) * 2,
            parent_models_loaded=0, test_neural_evaluations=0, memory_sessions_executed=0)
        self.save("work.json", dict(schema="fold-c362-work-v1", test_fixture=True, configuration=c,
            specification_sha256=spec_sha, invocation_head=HEAD, dataset_binding=dataset["binding"], work=work,
            replay=[dict(seed=seed, arm=arm, restored_state_sha256=state_hashes[seed, arm, "FINAL"],
                unchanged_state_sha256=state_hashes[seed, arm, "FINAL"])
                for seed in contract.SEEDS for arm in contract.ARMS],
            gemm_state=[dict(seed=seed, arm="shared", before_sha256=state_hashes[seed, "shared", "FINAL"],
                after_sha256=state_hashes[seed, "shared", "FINAL"]) for seed in contract.SEEDS],
            resources=dict(science_seconds=0.0, peak_rss_bytes=1024, rss_source="invented fixture bytes",
                rss_scope="invented fixture only", initial_construction_seconds=0.0, checkpoint_seconds=0.0,
                raw_logit_bytes=sum(row["logits"]["bytes"] for row in evaluations))), "work")
        self.seal()

    def save(self, name, value, role):
        path = self.folder / name
        path.write_bytes(contract.canonical_bytes(value))
        descriptor = evidence.file_descriptor(self.root, path, role)
        self.descriptors[name] = descriptor
        return descriptor

    def read(self, name):
        return evidence.read_json(self.folder / name)

    def seal(self):
        manifest = dict(schema="fold-c362-artifact-manifest-v1", invocation_head=HEAD,
            specification_sha256=contract.digest(contract.specification()), test_fixture=True,
            files=sorted(self.descriptors.values(), key=lambda row: row["path"]))
        (self.folder / "artifact-manifest.json").write_bytes(contract.canonical_bytes(manifest))

    def rewrite(self, name, value):
        self.save(name, value, self.descriptors[name]["role"])
        if name.startswith("checkpoints/"):
            fits = self.read("fits.json")
            for row in fits["records"]:
                if row["checkpoint"]["path"] == self.descriptors[name]["path"]:
                    row["checkpoint"] = self.descriptors[name]
            self.save("fits.json", fits, "fits")
        self.seal()

    def raw_mutation(self, key, mutate):
        evaluations = self.read("evaluations.json")
        row = next(row for row in evaluations["records"]
                   if (row["seed"], row["arm"], row["stage"], row["split"]) == key)
        path = self.root / row["logits"]["path"]
        raw = np.frombuffer(path.read_bytes(), dtype="<f8").copy().reshape(row["rows"], contract.VOCAB)
        mutate(raw)
        path.write_bytes(raw.tobytes())
        descriptor = evidence.file_descriptor(self.root, path, "logits")
        self.descriptors[path.relative_to(self.folder).as_posix()] = descriptor
        row["logits"] = descriptor
        self.rewrite("evaluations.json", evaluations)

    def verify(self):
        return evidence.verify_fixture_outputs(self.root, self.folder, HEAD, self.prepared, self.configuration)

    def close(self, summary):
        summary_path = self.folder / "summary.json"
        summary_path.write_bytes(contract.canonical_bytes(summary))
        files = list(self.descriptors.values()) + [
            evidence.file_descriptor(self.root, self.folder / "artifact-manifest.json", "artifact-manifest"),
            evidence.file_descriptor(self.root, summary_path, "summary")]
        receipt = dict(schema="fold-c362-science-receipt-v1", experiment_id=contract.EXPERIMENT_ID,
            revision=contract.REVISION, invocation_head=HEAD, specification_sha256=contract.digest(contract.specification()),
            dataset_binding=self.dataset["binding"], summary=summary, summary_sha256=contract.digest(summary),
            files=sorted(files, key=lambda row: row["path"]), work=summary["work"], science_seconds=0.0)
        (self.folder / "receipt.json").write_bytes(contract.canonical_bytes(receipt))


@contextmanager
def fixture(**kwargs):
    with tempfile.TemporaryDirectory(prefix="c362-saved-invented-") as temporary:
        yield SavedFixture(Path(temporary), **kwargs)


class C362SharedBasisEvidenceTests(unittest.TestCase):
    def test_dataset_reconstructs_explicit_target_order_without_selecting_test(self):
        prepared = prepared_data()
        prepared["documents"]["TRAIN_PROBE"][0]["text"] = "aé"
        with tempfile.TemporaryDirectory() as temporary:
            dataset = evidence.build_dataset(Path(temporary), prepared, configuration())
        self.assertEqual(dataset["labels"]["TRAIN_PROBE"], [97, 195, 169, contract.EOS])
        self.assertEqual(set(dataset["evaluation_windows"]), {"TRAIN_PROBE", "DEV"})
        self.assertEqual(dataset["record"]["prepared_inputs"], [])
        self.assertEqual(dataset["binding"], contract.digest(dataset["record"]))
        self.assertEqual(dataset["record"]["evaluations"]["TRAIN_PROBE"]["bytes"], 3)
        self.assertFalse(dataset["record"]["test_neural_use"])

    def test_complete_saved_fixture_is_deterministic_before_and_after_closure(self):
        with fixture() as saved:
            before = saved.verify()
            self.assertEqual(before["status"], "PASS")
            self.assertEqual(before["artifacts"]["payload_count"], 54)
            self.assertEqual(before["artifacts"]["raw_logit_files"], 42)
            self.assertEqual(len(before["comparisons"]), 24)
            self.assertEqual(before["saved_verifier"]["neural_forwards"], 0)
            expected_nll = math.log(258 + math.e) - 1.0
            self.assertAlmostEqual(before["pooled_comparison"]["dense"]["byte_nll"], expected_nll)
            saved.close(before)
            after = saved.verify()
            self.assertEqual(contract.canonical_bytes(before), contract.canonical_bytes(after))
            self.assertEqual(len([path for path in saved.folder.rglob("*") if path.is_file()]), 57)

    def test_only_three_gates_produce_valid_scientific_fail(self):
        for options, failed in ((dict(improvement=False), "train_probe"),
                                (dict(width=8), "parameter_bytes"), (dict(dev_good=False), "dev")):
            with self.subTest(failed=failed), fixture(**options) as saved:
                summary = saved.verify()
                self.assertEqual(summary["status"], "FAIL")
                self.assertTrue(summary["scientific_execution_valid"])
                self.assertEqual([key for key, gate in summary["gates"].items() if not gate["passed"]], [failed])
                saved.close(summary)
                self.assertEqual(saved.verify(), summary)

    def test_native_entrypoint_rejects_fixture_before_native_input_access(self):
        with fixture() as saved, patch(
                "fold_lm.v05_benchmarks.c360_wikitext_data.load_prepared",
                side_effect=AssertionError("native inputs must not be touched")) as load:
            with self.assertRaisesRegex(ValueError, "native artifact manifest"):
                evidence.verify_outputs(saved.root, saved.folder, HEAD)
            load.assert_not_called()
            with self.assertRaisesRegex(ValueError, "native/fixture"):
                evidence.build_dataset(saved.root, saved.prepared, contract.native_configuration())

    def test_payload_authentication_precedes_json_parse_and_numeric_decode(self):
        with fixture() as saved:
            path = saved.folder / "models.json"
            original = path.read_bytes()
            path.write_bytes(b"!" + original[1:])
            with self.assertRaisesRegex(ValueError, "byte/hash authentication"):
                saved.verify()
            path.write_bytes(original)
            target = next(saved.folder.glob("logits/*.f64"))
            original = target.read_bytes()
            target.write_bytes(b"!" + original[1:])
            with self.assertRaisesRegex(ValueError, "byte/hash authentication"):
                saved.verify()

    def test_duplicate_json_keys_and_nonfinite_logits_are_rejected(self):
        with fixture() as saved:
            path = saved.folder / "initialization.json"
            raw = path.read_bytes().replace(b'{"records":', b'{"schema":"duplicate","records":', 1)
            path.write_bytes(raw)
            saved.descriptors["initialization.json"] = evidence.file_descriptor(saved.root, path, "initialization")
            saved.seal()
            with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
                saved.verify()
        with fixture() as saved:
            saved.raw_mutation((contract.SEEDS[0], "dense", "INITIAL", "DEV"),
                               lambda raw: raw.__setitem__((0, 0), np.nan))
            with self.assertRaisesRegex(ValueError, "finite raw logits"):
                saved.verify()

    def test_state_shape_dtype_ownership_and_effective_initial_weights(self):
        mutations = (
            (lambda row: row["state"]["embedding.weight"].__setitem__("dtype", "float32"), "dtype"),
            (lambda row: row["state"]["embedding.weight"].__setitem__("shape", [1, 1]), "shape"),
            (lambda row: row["state"]["decoder.bias"]["values"].__setitem__(0, True), "finite numeric"),
            (lambda row: row["state"].pop("core.gate_logits"), "complete arm"),
            (lambda row: row["state"]["core.module_set.0.up.weight"]["values"].__setitem__(0, 3.0), "effective routed"),
        )
        with fixture() as saved:
            original = saved.read("models.json")
            for mutate, message in mutations:
                with self.subTest(message=message):
                    models = copy.deepcopy(original)
                    row = models["records"][0]
                    mutate(row)
                    row["state_sha256"] = contract.digest(row["state"])
                    saved.rewrite("models.json", models)
                    with self.assertRaisesRegex(ValueError, message):
                        saved.verify()

    def test_fit_schedule_adam_state_and_resource_account_are_checked(self):
        def drop_state(row):
            row["optimizer"]["states"].pop("embedding.weight")
        mutations = (
            (lambda row: row["history"]["batch_window_ids"][0].__setitem__(0, "other-window"), "update schedule"),
            (drop_state, "optimizer parameter ownership"),
            (lambda row: row["optimizer"]["states"]["embedding.weight"].__setitem__("step", 3), "exact Adam step"),
            (lambda row: row["optimizer"]["states"]["embedding.weight"]["exp_avg_sq"]["values"].__setitem__(0, -1.0), "second moments"),
            (lambda row: row["resources"].__setitem__("optimizer_state_logical_bytes", 0), "resource optimizer"),
            (lambda row: row["measured_work"].__setitem__("core_calls", 0), "observed complete fit work"),
        )
        with fixture() as saved:
            original = saved.read("fits.json")
            for mutate, message in mutations:
                with self.subTest(message=message):
                    fits = copy.deepcopy(original)
                    mutate(fits["records"][0])
                    saved.rewrite("fits.json", fits)
                    with self.assertRaisesRegex(ValueError, message):
                        saved.verify()

    def test_checkpoint_source_prefix_next_batch_and_reload_are_bound(self):
        mutations = (
            (lambda row: row["identities"].__setitem__("invocation_head", "b" * 40), "checkpoint source"),
            (lambda row: row["history"]["losses"].__setitem__(0, 2.0), "history prefix"),
            (lambda row: row["next_batch_window_ids"].__setitem__(0, "foreign"), "next update schedule"),
            (lambda row: row["torch_rng"]["values"].__setitem__(0, 256), "RNG bytes"),
        )
        with fixture() as saved:
            name = f"checkpoints/{contract.SEEDS[0]}-dense.json"
            original = saved.read(name)
            for mutate, message in mutations:
                with self.subTest(message=message):
                    checkpoint = copy.deepcopy(original)
                    mutate(checkpoint)
                    saved.rewrite(name, checkpoint)
                    with self.assertRaisesRegex(ValueError, message):
                        saved.verify()
            saved.rewrite(name, original)
            fits = saved.read("fits.json")
            fits["records"][0]["reload"]["optimizer_after_sha256"] = "0" * 64
            saved.rewrite("fits.json", fits)
            with self.assertRaisesRegex(ValueError, "lossless reload"):
                saved.verify()

    def test_raw_evaluation_bindings_and_all_numerical_prerequisites(self):
        mutations = (
            (lambda row: row.__setitem__("split", "TEST"), "unique registered raw"),
            (lambda row: row.__setitem__("labels_sha256", "0" * 64), "target binding"),
            (lambda row: row.__setitem__("dtype", "<f4"), "little-endian float64"),
            (lambda row: row.__setitem__("core_calls", 1), "two route calls"),
        )
        with fixture() as saved:
            original = saved.read("evaluations.json")
            for mutate, message in mutations:
                with self.subTest(message=message):
                    evaluations = copy.deepcopy(original)
                    mutate(evaluations["records"][0])
                    saved.rewrite("evaluations.json", evaluations)
                    with self.assertRaisesRegex(ValueError, message):
                        saved.verify()
        for arm, stage in (("shared", "INITIAL"), ("dense", "REPLAY"), ("shared", "GEMM_NATIVE")):
            with self.subTest(stage=stage), fixture() as saved:
                saved.raw_mutation((contract.SEEDS[0], arm, stage, "DEV"),
                                   lambda raw: raw.__setitem__((0, 0), raw[0, 0] + 1e-6))
                with self.assertRaisesRegex(ValueError, "numerical consistency tolerance"):
                    saved.verify()

    def test_output_closure_and_saved_summary_receipt_cannot_drift(self):
        with fixture() as saved:
            summary = saved.verify()
            extra = saved.folder / "unregistered.txt"
            extra.write_text("invented extra")
            with self.assertRaisesRegex(ValueError, "output closure"):
                saved.verify()
            extra.unlink()
            saved.close(summary)
            modified = copy.deepcopy(summary)
            modified["artifacts"]["payload_bytes"] += 1
            (saved.folder / "summary.json").write_bytes(contract.canonical_bytes(modified))
            with self.assertRaisesRegex(ValueError, "deterministic reconstruction"):
                saved.verify()
            saved.close(summary)
            receipt = saved.read("receipt.json")
            receipt["files"][0]["sha256"] = "0" * 64
            (saved.folder / "receipt.json").write_bytes(contract.canonical_bytes(receipt))
            with self.assertRaisesRegex(ValueError, "actual manifest/summary/payload bytes"):
                saved.verify()
        with fixture() as saved:
            manifest = saved.read("artifact-manifest.json")
            manifest["files"][0]["path"] = "../outside.json"
            (saved.folder / "artifact-manifest.json").write_bytes(contract.canonical_bytes(manifest))
            with self.assertRaisesRegex(ValueError, "registered manifest payload"):
                saved.verify()

    def test_fresh_saved_only_import_has_no_torch_or_model_dependency(self):
        root = Path(__file__).resolve().parents[1]
        script = (
            "import sys; sys.path.insert(0, " + repr(str(root)) + "); "
            "import fold_lm.v05_benchmarks.c362_shared_basis_evidence as e; "
            "assert 'torch' not in sys.modules; "
            "assert 'fold_lm.v05.causal_byte_shared_basis' not in sys.modules; "
            "print(e.digest({'saved_only': True}))"
        )
        result = subprocess.run([sys.executable, "-I", "-B", "-c", script],
                                capture_output=True, text=True, check=True)
        self.assertEqual(result.stdout.strip(), hashlib.sha256(
            contract.canonical_bytes(dict(saved_only=True))).hexdigest())
        self.assertEqual(result.stderr, "")


if __name__ == "__main__":
    unittest.main()
