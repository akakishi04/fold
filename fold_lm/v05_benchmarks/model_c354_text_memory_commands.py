"""C354: learn command kind while keeping accepted value/memory components fixed.

Commands and fact payloads are separate declared input fields. The learned model
receives command UTF-8 bytes only. Its actual class, including wrong classes,
drives an independent session; oracle state is never copied into that session.
No training, checkpoint IO or experiment is started at import.
"""
from __future__ import annotations

from collections import Counter
from contextlib import contextmanager
from dataclasses import asdict
import hashlib
import math
from pathlib import Path
import time

import torch

from fold_lm.v05 import memory_command_selector as selector
from fold_lm.v05 import text_memory_commands as commands
from fold_lm.v05 import text_memory_session as sessions
from fold_lm.v05_benchmarks import c354_command_data as data
from fold_lm.v05_benchmarks import c354_command_evidence as evidence
from fold_lm.v05_benchmarks import model_c352_text_memory_connection as parent
from fold_lm.v05_benchmarks import model_c353_session_resume as persistence

EXPERIMENT_ID = "C354-v5f-text-memory-commands"
STAGE = "V5-F-TEXT-MEMORY-COMMANDS"
REVISION = "C354-R0"
SUMMARY_SCHEMA = "fold-c354-text-memory-commands-summary-v1"
SEEDS = (354001, 354002, 354003, 354004, 354005)
STEPS = 400
LABELS = ("ASSERT", "REPLACE", "RETRACT", "END_SCOPE", "NOOP")
COMMAND_LABELS = ("NOOP", "ASSERT", "NOOP", "REPLACE", "NOOP", "RETRACT", "END_SCOPE", "NOOP")
STAGES = ("noop_empty", "asserted", "committed", "noop_committed", "replaced", "noop_replaced",
          "retracted", "ended", "noop_ended")
OUTPUTS = ("command-plan.json", "command-dataset.json", "selector-training.json", "selector-models.json",
           "command-evaluations.json", "command-trajectories.json", "command-components.json", "validation-summary.json")
OWN = ("fold_lm/v05/memory_command_selector.py", "fold_lm/v05/text_memory_commands.py",
       "fold_lm/v05_benchmarks/c354_command_data.py", "fold_lm/v05_benchmarks/model_c354_text_memory_commands.py",
       "fold_lm/v05_benchmarks/c354_command_evidence.py", "tests_lm/test_v05_c354_command_evidence.py",
       "tests_lm/test_v05_c354_memory_command_selector.py", "tests_lm/test_v05_c354_text_memory_commands.py",
       "tests_lm/test_v05_c354_text_memory_commands_science.py", "docs/c354-text-memory-commands-preregistration.md")

require = parent.require
blob = parent.blob
digest = parent.digest


def plain(value):
    return parent.json.loads(blob(value))


def same(left, right):
    return blob(left) == blob(right)


def cases():
    return parent.cases()


def work_inventory():
    return dict(unique_commands=128, train_commands=64, holdout_commands=64,
                new_selector_seeds=list(SEEDS), new_training_steps=len(SEEDS) * STEPS,
                training_rows=len(SEEDS) * STEPS * 64, training_nonpadding_tokens=5688000,
                text_seeds=list(parent.TEXT_SEEDS), memory_stacks=3,
                pairing="index-aligned new selector seed and accepted text seed; all three memory stacks",
                trajectories=1800, arms=2, learned_commands=14400, oracle_commands=14400,
                explicit_commits=3600, post_step_states=32400, fresh_query_decisions=64800,
                prebound_lease_probes=64800, checkpoint_restores=0,
                direct_command_evaluation_rows=640, saved_selector_replay_rows=640,
                direct_command_evaluation_forwards=10, saved_selector_replay_forwards=10,
                selector_model_constructions=15,
                past_scientific_cohorts_reexecuted=False)


def manifest():
    return dict(experiment_id=EXPERIMENT_ID, stage=STAGE, revision=REVISION,
        labels=list(LABELS), selector_seeds=list(SEEDS), selector_parameters=9221,
        selector_architecture=dict(base="ShortByteLanguageModel", slots=128, width=16,
            modules=2, internal_steps=2, output_classes=5, dtype="float64", device="cpu"),
        training=dict(steps_per_seed=STEPS, batch_size=64, optimizer="Adam", lr=.01,
            betas=[.9, .999], eps=1e-8, weight_decay=0., class_weights=[1., 1., 1., 1., 1. / 12.],
            final_step_only=True, heldout_tuning=False, training_input="TRAIN command bytes and class targets only"),
        selector_configuration=selector.configuration(), selector_state_shapes=registered_state_shapes(),
        data_contract=data.manifest(),
        dataset_sha256=digest(data.dataset()), cases_sha256=digest(cases()),
        split="lexical_variant == frame is TRAIN; other compositions HOLDOUT",
        work=work_inventory(), command_sequence=list(COMMAND_LABELS), stages=list(STAGES),
        command_times=[1 + 3 * i for i in range(8)],
        payload_boundary="initial payload until REPLACE message is offered; replacement payload thereafter",
        runtime_inputs="command_text, unchanged two-fact Observation, trusted source and time",
        selector_inputs="command_text only; no payload, source, time, state, label, case or phase",
        comparator="oracle-kind dispatcher; same frozen text/value/memory/session, independently executed",
        numeric_tolerance=1e-10, selector_replay_tolerance=1e-12,
        primary_gate=dict(all_seed_holdout_commands_correct=True, all_runtime_commands_correct=True,
            all_trajectories_state_answer_operation_equal=True, no_false_mutation_on_noop=True,
            noop_downstream_forwards_zero=True, freshness_guards=True),
        semantic_accuracy_separate=True, gate_f_candidate=False, production_adoption=False,
        frozen_parent_training_steps=0, frozen_parent_checkpoint_writes=0,
        outputs=list(OUTPUTS), own=list(OWN))


@contextmanager
def torch_context():
    old_threads = torch.get_num_threads()
    try:
        torch.set_num_threads(2)
        with torch.random.fork_rng(devices=[]):
            yield
    finally:
        torch.set_num_threads(old_threads)


def state_tensors(model):
    return {name: dict(dtype=str(t.dtype), shape=list(t.shape), values=t.detach().cpu().tolist())
            for name, t in sorted(model.state_dict().items())}


def registered_state_shapes():
    result = {"backbone.byte_embedding.weight": [259, 16], "backbone.core.gate_logits": [16],
        "backbone.decoder.weight": [5, 16], "backbone.decoder.bias": [5],
        "backbone.local_encoder.weight_hh_l0": [48, 16], "backbone.local_encoder.weight_ih_l0": [48, 16],
        "backbone.local_encoder.bias_hh_l0": [48], "backbone.local_encoder.bias_ih_l0": [48],
        "backbone.readout_norm.weight": [16], "backbone.readout_norm.bias": [16]}
    for prefix in ("backbone.core.shared", "backbone.core.module_set.0", "backbone.core.module_set.1"):
        for suffix, shape in (("norm.weight", [16]), ("norm.bias", [16]), ("up.weight", [32, 16]),
                              ("up.bias", [32]), ("down.weight", [16, 32]), ("down.bias", [16])):
            result[prefix + "." + suffix] = shape
    return result


def tensor_state(value):
    schema = registered_state_shapes()
    require(type(value) is dict and set(value) == set(schema), "complete registered selector state")
    state = {}
    for name, row in value.items():
        require(type(name) is str and type(row) is dict and set(row) == {"dtype", "shape", "values"},
                "selector tensor record")
        require(row["dtype"] == "torch.float64" and type(row["shape"]) is list
                and all(type(x) is int and x >= 0 for x in row["shape"])
                and row["shape"] == schema[name], "selector tensor ABI")
        def valid_values(values, shape):
            if not shape:
                return type(values) is float and math.isfinite(values)
            return (type(values) is list and len(values) == shape[0]
                    and all(valid_values(v, shape[1:]) for v in values))
        require(valid_values(row["values"], schema[name]), "selector canonical finite values")
        tensor = torch.tensor(row["values"], dtype=torch.float64)
        require(list(tensor.shape) == row["shape"] and bool(torch.isfinite(tensor).all()), "selector finite tensor shape")
        state[name] = tensor
    require(sum(x.numel() for x in state.values()) == 9221, "selector parameter count")
    return state


def tensor_fingerprint(state):
    h = hashlib.sha256()
    for name, value in sorted(state.items()):
        raw = value.detach().cpu().contiguous()
        h.update(blob([name, str(raw.dtype), list(raw.shape)]))
        h.update(raw.numpy().tobytes())
    return h.hexdigest()


def command_rows(split):
    require(split in ("TRAIN", "HOLDOUT"), "command split")
    return [row for row in data.dataset() if row["split"] == split]


def schedule(case):
    """Assign all heldout command strings without selecting on any model result."""
    language_cases = [row for row in cases() if row["language"] == case["language"]]
    require(case in language_cases, "registered memory case")
    local_index = language_cases.index(case)
    holdout = [row for row in command_rows("HOLDOUT") if row["language"] == case["language"].upper()]
    rows, noop_index = [], 0
    for index, label in enumerate(COMMAND_LABELS):
        choices = [row for row in holdout if row["label"] == label]
        require(len(choices) == (24 if label == "NOOP" else 2), "balanced command choices")
        choice_index = (local_index * 4 + noop_index) % len(choices) if label == "NOOP" else local_index % 2
        if label == "NOOP":
            noop_index += 1
        rows.append(dict(command=choices[choice_index], command_index=index,
                         phase="initial" if index < 3 else "replacement", evidence_time=1 + 3 * index))
    return rows


def message_for(case, row):
    event = parent.observation(case, row["phase"])
    observation = parent.Observation(event.text, event.names, f"c354:{case['case_id']}:event-{row['command_index']:02d}")
    return commands.Message(row["command"]["text"], observation, row["evidence_time"])


def expected_steps(case):
    rows, stage_index = [], 0
    for row in schedule(case):
        rows.append(dict(label=STAGES[stage_index], message=commands.message_record(message_for(case, row)),
                         expected_operation=row["command"]["label"]))
        stage_index += 1
        if row["command_index"] == 1:
            rows.append(dict(label=STAGES[stage_index], message=None, expected_operation="COMMIT"))
            stage_index += 1
    return rows


def query_snapshot(session, label):
    decisions = [dict(query=query, **asdict(session.query(query))) for query in parent.FACTORS]
    semantic = session.bank.to_memory_state(session.state)
    exported = session.d.base.memory.export_observed(semantic)
    reduced, full = session.bank.read(session.state), session.bank.full_reference(session.state)
    error = None if reduced.value is None or full.value is None else float((reduced.value - full.value).abs().max())
    return plain(dict(label=label, decisions=decisions,
        records=[dict(scope=r.scope_id, factor=r.factor_id, relation=r.relation_key, assumed=r.assumed,
            source=r.provenance.source_id, provenance_kind=r.provenance.kind.value,
            provenance_revision=r.provenance.revision, provenance_time=r.provenance.evidence_time)
            for r in semantic.records], tombstones=[list(x) for x in semantic.tombstones],
        ended_scopes=list(semantic.ended_scopes), clocks=[session.state.memory_revision,
            session.state.evidence_revision, session.state.evidence_time, session.state.h2.storage_epoch],
        export_kinds=[r.provenance.kind.value for r in exported.evidence.observations],
        export_bindings=[asdict(x) for x in exported.bindings],
        export_clock=[exported.evidence.revision, exported.evidence.evidence_time],
        numeric_status=reduced.status.value, numeric_reference_status=full.status.value,
        numeric_value=None if reduced.value is None else reduced.value.tolist(),
        numeric_reference=None if full.value is None else full.value.tolist(), numeric_error=error,
        numeric_ok=reduced.status == full.status and error is not None and error <= 1e-10))


def _step(session, label, act):
    leases = [session.bind(query) for query in parent.FACTORS]
    outcome = act()
    probes = [dict(query=query, **asdict(session.execute(lease)))
              for query, lease in zip(parent.FACTORS, leases, strict=True)]
    snapshot = query_snapshot(session, label)
    return plain(dict(label=label, command_result=outcome, lease_probes=probes, snapshot=snapshot,
                      work_after_queries=dict(sorted(session.work.items()))))


def trajectory(case, text_model, stack, command_model, *, oracle=False):
    event = parent.observation(case, "initial")
    binding = sessions.binding_for(text_model, stack)
    session = sessions.TextMemorySession(text_model, stack, event.names, binding)
    result, stage_index = [], 0
    for row in schedule(case):
        message = message_for(case, row)
        act = (lambda: commands.oracle_dispatch(session, message, row["command"]["label"])) if oracle else (
              lambda: commands.dispatch(session, message, command_model))
        result.append(_step(session, STAGES[stage_index], act))
        stage_index += 1
        if row["command_index"] == 1:
            result.append(_step(session, STAGES[stage_index], lambda: commands.commit_maintenance(session)))
            stage_index += 1
    require(stage_index == len(STAGES), "complete free-running command trajectory")
    return dict(binding=binding, names=list(event.names), steps=result, final_work=dict(sorted(session.work.items())))


def inventory(folder, names=OUTPUTS):
    target = Path(folder)
    return [dict(file=name, sha256=parent.sha_file(target / name), serialized_bytes=(target / name).stat().st_size)
            for name in names]


def write_json(folder, name, value):
    raw = blob(value)
    path = Path(folder) / name
    with path.open("xb") as stream:
        stream.write(raw)


def read_json(folder, name):
    path = Path(folder) / name
    value = parent.read_json(path)
    require(path.read_bytes() == blob(value), "canonical scientific output: " + name)
    return value


def _fixture(fixture):
    selected = cases() if fixture is None else fixture
    require(type(selected) is list and bool(selected), "nonempty registered fixture")
    require(len({row["case_id"] for row in selected}) == len(selected)
            and all(row in cases() for row in selected), "unchanged unique registered memory cases")
    return plain(selected)


def plan_for(fixture=None):
    return dict(schema="fold-c354-command-plan-v1", manifest=manifest(), cases=_fixture(fixture),
                software_fixture_only=fixture is not None)


def batch_evaluate(model, rows):
    tokens = selector.encode_commands([row["text"] for row in rows])
    work = dict(calls=0, rows=0, nonpadding_tokens=0)
    def hook(_model, args, _output):
        require(len(args) == 1 and args[0] is tokens, "command-only evaluation batch")
        work["calls"] += 1
        work["rows"] += len(tokens)
        work["nonpadding_tokens"] += int((tokens != selector.PAD).sum())
    handle = model.register_forward_hook(hook)
    try:
        with torch.inference_mode():
            logits = selector._logits(model(tokens), len(rows))
    finally:
        handle.remove()
    require(work["calls"] == 1, "one observed command evaluation batch")
    return dict(row_ids=[row["id"] for row in rows], logits=logits.tolist(), measured_work=work)


def _train_and_evaluate(*, trainer=None):
    train_rows = command_rows("TRAIN")
    trained, traces, states, evaluations = {}, [], [], []
    for seed in SEEDS:
        mode = f"train-start updates={STEPS}" if trainer is None else "software-fixture zero-fit orchestration"
        print(f"[C354] selector seed={seed} {mode}", flush=True)
        initial_model = selector.CommandSelector(seed)
        initial = state_tensors(initial_model)
        del initial_model
        fit = selector.train_selector if trainer is None else trainer
        model, trace = fit([row["text"] for row in train_rows], [row["label"] for row in train_rows],
                           seed, steps=STEPS, emit=lambda line: print(line, flush=True))
        require(tensor_fingerprint(tensor_state(initial)) == trace["initial_sha256"], "fresh registered initialization")
        final = state_tensors(model)
        require(tensor_fingerprint(tensor_state(final)) == trace["final_sha256"], "trained selector JSON identity")
        original = {split: batch_evaluate(model, command_rows(split)) for split in ("TRAIN", "HOLDOUT")}
        replay = selector.CommandSelector(seed)
        replay.load_state_dict(tensor_state(final), strict=True)
        replay.eval().requires_grad_(False)
        require(selector.model_fingerprint(replay) == trace["final_sha256"], "strict saved selector reload")
        evaluated = {}
        for split in ("TRAIN", "HOLDOUT"):
            repeated = batch_evaluate(replay, command_rows(split))
            evaluated[split] = dict(original=original[split], replay=repeated)
        states.append(dict(seed=seed, initial=initial, final=final))
        traces.append(trace)
        evaluations.append(dict(seed=seed, splits=evaluated))
        trained[seed] = replay
        del model
        print(f"[C354] selector seed={seed} final-state replay complete", flush=True)
    return trained, traces, states, evaluations


@contextmanager
def counted_selectors(models):
    work = dict(calls=0, rows=0, nonpadding_tokens=0)
    def hook(_model, args, _output):
        require(len(args) == 1 and isinstance(args[0], torch.Tensor), "command-only runtime forward")
        work["calls"] += 1
        work["rows"] += len(args[0])
        work["nonpadding_tokens"] += int((args[0] != selector.PAD).sum())
    handles = [model.register_forward_hook(hook) for model in models.values()]
    try:
        yield work
    finally:
        for handle in handles:
            handle.remove()


def run_science(folder, text_models, stacks, *, fixture=None, trainer=None):
    """Native default executes the complete registered workload; fixtures are software only."""
    require(list(text_models) == list(parent.TEXT_SEEDS) and len(stacks) == 3, "complete fixed frozen cohort")
    require(trainer is None or fixture is not None, "software trainer requires explicit fixture")
    target = Path(folder)
    target.mkdir(parents=False, exist_ok=True)
    require(not any((target / name).exists() for name in OUTPUTS), "C354 outputs already exist")
    plan = plan_for(fixture)
    before = parent.fingerprints(text_models, stacks)
    started = time.perf_counter()
    with torch_context():
        trained, traces, states, evaluated = _train_and_evaluate(trainer=trainer)
        selector_before = {str(seed): selector.model_fingerprint(model) for seed, model in trained.items()}
        rows = []
        route_started = time.perf_counter()
        with parent.counted_models(text_models, stacks) as measured, counted_selectors(trained) as command_work:
            for index, case in enumerate(plan["cases"], 1):
                for seed, text_seed in zip(SEEDS, parent.TEXT_SEEDS, strict=True):
                    for stack_index, stack in enumerate(stacks):
                        # Candidate completes before the oracle is run. No expected
                        # state, baseline answers or predictions enter its session.
                        candidate = trajectory(case, text_models[text_seed], stack, trained[seed])
                        oracle = trajectory(case, text_models[text_seed], stack, None, oracle=True)
                        rows.append(dict(case_id=case["case_id"], seed=seed, text_seed=text_seed,
                                         stack=stack_index, candidate=candidate, oracle=oracle))
                if fixture is None and (index % 12 == 0 or index == len(plan["cases"])):
                    print(f"[C354] memory cases={index}/{len(plan['cases'])} trajectory-pairs={len(rows)}", flush=True)
        route_seconds = time.perf_counter() - route_started
        after = parent.fingerprints(text_models, stacks)
        selector_after = {str(seed): selector.model_fingerprint(model) for seed, model in trained.items()}
        require(before == after and selector_before == selector_after, "frozen models changed during routes")
        components = dict(schema="fold-c354-components-v1", frozen_before=before, frozen_after=after,
            selector_before=selector_before, selector_after=selector_after,
            frozen_tensor_storage=persistence._tensor_storage(text_models, stacks),
            measured_frozen_forwards=measured, measured_command_forwards=command_work,
            route_seconds=route_seconds, compute_seconds=time.perf_counter() - started,
            new_selector_logical_tensor_bytes=5 * 9221 * 8,
            peak_process_memory_measured=False, raw_integrity_io_measured=False)
    outputs = [plan, data.dataset(), traces, states, evaluated, dict(rows=rows), components]
    summary = summarize(*outputs, fixture=fixture)
    for name, value in zip(OUTPUTS, [*outputs, summary], strict=True):
        write_json(target, name, value)
    return dict(summary=summary, artifacts=inventory(target))


def _keys(value, names, label):
    require(type(value) is dict and set(value) == set(names), label + " fields")


def _finite(value, label):
    require(type(value) in (int, float) and math.isfinite(value) and value >= 0, label)
    return value


def validate_training(plan, traces, states):
    require(type(traces) is list and [x["seed"] for x in traces] == list(SEEDS)
            and type(states) is list and [x["seed"] for x in states] == list(SEEDS), "complete ordered trained seeds")
    rows = command_rows("TRAIN")
    tokens = selector.encode_commands([row["text"] for row in rows])
    labels = torch.tensor([LABELS.index(row["label"]) for row in rows], dtype=torch.int64)
    weights = torch.tensor([1., 1., 1., 1., 1. / 12.], dtype=torch.float64)
    input_hash = selector.tensor_fingerprint(dict(tokens=tokens, targets=labels, weights=weights))
    reported = []
    for trace, state in zip(traces, states, strict=True):
        _keys(trace, ("seed", "steps", "train_rows", "training_tensors_sha256", "initial_sha256", "final_sha256",
            "weights_changed", "parameter_count", "losses", "measured_work", "optimizer_creations",
            "evaluation_calls_during_fit", "wall_seconds"), "training trace")
        _keys(state, ("seed", "initial", "final"), "selector states")
        initial, final = tensor_state(state["initial"]), tensor_state(state["final"])
        initial_sha, final_sha = tensor_fingerprint(initial), tensor_fingerprint(final)
        require(trace["initial_sha256"] == initial_sha and trace["final_sha256"] == final_sha
                and trace["weights_changed"] is (initial_sha != final_sha), "selector initial/final fingerprints")
        steps = trace["steps"]
        require(type(steps) is int and (steps == STEPS or plan["software_fixture_only"] and steps == 0),
                "complete native fit or explicit zero-fit software fixture")
        require(trace["train_rows"] == 64 and trace["training_tensors_sha256"] == input_hash
                and trace["parameter_count"] == 9221 and trace["evaluation_calls_during_fit"] == 0
                and trace["optimizer_creations"] == (1 if steps else 0), "fixed fit inputs and work")
        require(type(trace["losses"]) is list and len(trace["losses"]) == steps, "complete training loss trace")
        for loss in trace["losses"]:
            _finite(loss, "finite nonnegative training loss")
        require(same(trace["measured_work"], dict(forward_calls=steps, rows=steps * 64,
            backward_calls=steps, optimizer_steps=steps, nonpadding_tokens=steps * int((tokens != selector.PAD).sum()))),
            "actual training work inventory")
        _finite(trace["wall_seconds"], "training duration")
        reported.append(dict(seed=trace["seed"], initial_sha256=initial_sha, final_sha256=final_sha,
            steps=steps, weights_changed=trace["weights_changed"], measured_work=trace["measured_work"],
            initial_loss=trace["losses"][0] if steps else None,
            last_update_loss=trace["losses"][-1] if steps else None, wall_seconds=trace["wall_seconds"]))
    return reported


def validate_evaluations(evaluations):
    require(type(evaluations) is list and [row["seed"] for row in evaluations] == list(SEEDS), "ordered evaluation seeds")
    output, total_work, replay_work = [], Counter(), Counter()
    for value in evaluations:
        _keys(value, ("seed", "splits"), "command evaluation")
        _keys(value["splits"], ("TRAIN", "HOLDOUT"), "command evaluation splits")
        splits = {}
        for split in ("TRAIN", "HOLDOUT"):
            rows = command_rows(split)
            sample = value["splits"][split]
            _keys(sample, ("original", "replay"), "final selector replay")
            for part, work in (("original", total_work), ("replay", replay_work)):
                batch = sample[part]
                _keys(batch, ("row_ids", "logits", "measured_work"), "command batch")
                require(batch["row_ids"] == [row["id"] for row in rows], "complete ordered command IDs")
                require(type(batch["logits"]) is list and len(batch["logits"]) == len(rows), "complete command logits")
                for logits in batch["logits"]:
                    require(type(logits) is list and len(logits) == 5 and
                            all(type(x) is float and math.isfinite(x) for x in logits), "finite five-class saved logits")
                expected = dict(calls=1, rows=64, nonpadding_tokens=sum(len(row["text"].encode("utf-8")) + 2 for row in rows))
                require(same(batch["measured_work"], expected), "command evaluation hook work")
                work.update(expected)
            delta = max(abs(a - b) for first, last in zip(sample["original"]["logits"], sample["replay"]["logits"], strict=True)
                        for a, b in zip(first, last, strict=True))
            require(delta <= 1e-12, "strict final selector replay drift")
            matrix = [[0] * 5 for _ in LABELS]
            by_class, by_language, by_mode = {}, {}, {}
            for row, logits in zip(rows, sample["original"]["logits"], strict=True):
                predicted = max(range(5), key=logits.__getitem__)
                target = LABELS.index(row["label"])
                matrix[target][predicted] += 1
                for groups, key in ((by_class, row["label"]), (by_language, row["language"]), (by_mode, row["mode"])):
                    counts = groups.setdefault(key, dict(total=0, correct=0))
                    counts["total"] += 1
                    counts["correct"] += int(predicted == target)
            splits[split] = dict(total=64, correct=sum(matrix[i][i] for i in range(5)), confusion=matrix,
                by_class=by_class, by_language=by_language, by_mode=by_mode, final_state_replay_max_abs_error=delta,
                false_mutation_proposals=sum(matrix[4][:4]))
        output.append(dict(seed=value["seed"], splits=splits))
    return output, dict(total_work), dict(replay_work)


def trajectory_parity(candidate, oracle):
    fields = ("before", "after", "prediction", "outcome", "rejection_reason", "operations", "extraction",
              "session_work", "measured_models")
    states = answers = operations = 0
    for left, right in zip(candidate["steps"], oracle["steps"], strict=True):
        a, b = left["command_result"], right["command_result"]
        states += int(same(a["after"], b["after"]))
        answers += int(same(left["snapshot"], right["snapshot"]) and same(left["lease_probes"], right["lease_probes"]))
        operations += int(all(same(a[key], b[key]) for key in fields))
    return dict(states_equal=states, answers_equal=answers, operations_equal=operations,
                exact=states == answers == operations == len(STAGES))


def _sum_model_work(total, value):
    require(set(value) == {"text", *parent.MEMORY_FAMILIES}, "complete model-family work")
    for family, row in value.items():
        _keys(row, ("calls", "rows"), "model-family counter")
        require(all(type(x) is int and x >= 0 for x in row.values()), "nonnegative model work")
        total.setdefault(family, Counter()).update(row)


def _component_binding(components, text_seed, stack):
    models = dict(text=components["frozen_before"]["text"][str(text_seed)])
    models.update(components["frozen_before"]["memory"][str(stack)])
    return models


def summarize(plan, dataset, training, states, evaluations, routes, components, *, fixture=None):
    require(same(plan, plan_for(fixture)), "full registered fixture/plan required")
    require(same(dataset, data.dataset()), "complete fixed command dataset and split")
    training_report = validate_training(plan, training, states)
    command_report, eval_work, replay_work = validate_evaluations(evaluations)
    _keys(components, ("schema", "frozen_before", "frozen_after", "selector_before", "selector_after",
        "frozen_tensor_storage", "measured_frozen_forwards", "measured_command_forwards", "route_seconds",
        "compute_seconds", "new_selector_logical_tensor_bytes", "peak_process_memory_measured",
        "raw_integrity_io_measured"), "components")
    require(components["schema"] == "fold-c354-components-v1"
            and same(components["frozen_before"], components["frozen_after"])
            and same(components["selector_before"], components["selector_after"]), "frozen component fingerprints")
    frozen = components["frozen_before"]
    _keys(frozen, ("text", "memory"), "frozen families")
    _keys(frozen["text"], (str(s) for s in parent.TEXT_SEEDS), "frozen text seeds")
    _keys(frozen["memory"], ("0", "1", "2"), "frozen memory stacks")
    all_digests = list(frozen["text"].values())
    for stack in frozen["memory"].values():
        _keys(stack, parent.MEMORY_FAMILIES, "frozen memory families")
        all_digests.extend(stack.values())
    require(all(type(x) is str and sessions.HEX64.fullmatch(x) for x in all_digests), "frozen digest ABI")
    require(same(components["selector_before"], {str(row["seed"]): row["final_sha256"] for row in training_report}),
            "runtime selector bound to saved final state")
    frozen_bytes = persistence._check_tensor_storage(components["frozen_tensor_storage"])
    require(type(components["new_selector_logical_tensor_bytes"]) is int
            and components["new_selector_logical_tensor_bytes"] == 5 * 9221 * 8
            and components["peak_process_memory_measured"] is False
            and components["raw_integrity_io_measured"] is False, "explicit model storage boundaries")
    for name in ("route_seconds", "compute_seconds"):
        _finite(components[name], "measured science interval")
    require(components["compute_seconds"] >= components["route_seconds"], "nested science intervals")
    _keys(routes, ("rows",), "trajectory artifact")
    wanted = [(case["case_id"], seed, text_seed, stack) for case in plan["cases"]
              for seed, text_seed in zip(SEEDS, parent.TEXT_SEEDS, strict=True) for stack in range(3)]
    require(type(routes["rows"]) is list and
            [(r["case_id"], r["seed"], r["text_seed"], r["stack"]) for r in routes["rows"]] == wanted,
            "complete ordered free-running cohort")
    case_map = {case["case_id"]: case for case in plan["cases"]}
    group_rows, totals = {}, {arm: Counter() for arm in ("candidate", "oracle")}
    semantic = {arm: {name: Counter() for name in ("primary", "original6_stress")}
                for arm in ("candidate", "oracle")}
    forward_totals, runtime_command_work, parity_counts = {}, Counter(), Counter()
    noop_forward_calls = 0
    for row in routes["rows"]:
        _keys(row, ("case_id", "seed", "text_seed", "stack", "candidate", "oracle"), "trajectory pair")
        case = case_map[row["case_id"]]
        expected = expected_steps(case)
        per_arm = {}
        for arm in ("candidate", "oracle"):
            actual = row[arm]
            require(same(actual["binding"]["models"], _component_binding(components, row["text_seed"], row["stack"])),
                    "trajectory uses registered frozen model identity")
            metrics = evidence.validate_trajectory(case, actual, expected, oracle=arm == "oracle")
            per_arm[arm] = metrics
            _sum_model_work(forward_totals, metrics["measured_models"])
            if arm == "candidate":
                runtime_command_work.update(metrics["command_selector_work"])
                noop_forward_calls += metrics["noop_downstream_forward_calls"]
            else:
                require(all(x == 0 for x in metrics["command_selector_work"].values()), "oracle reached command model")
            for name in ("commands_total", "commands_correct", "noop_total", "false_mutation_proposals",
                         "noop_actual_mutations", "actual_mutations", "write_slots", "write_slots_correct",
                         "fresh_decisions", "fresh_decisions_correct", "lease_probes", "stale_lease_probes",
                         "current_lease_probes", "numeric_descriptor_checks"):
                totals[arm][name] += metrics[name]
            totals[arm]["exact_command_trajectories"] += int(metrics["commands_exact"])
            totals[arm]["lease_guard_trajectories"] += int(metrics["lease_guards"])
            sem = semantic[arm][case["stratum"]]
            sem.update(trajectories=1, exact=int(metrics["semantic_exact"]), decisions=metrics["fresh_decisions"],
                       correct=metrics["fresh_decisions_correct"], write_slots=metrics["write_slots"],
                       write_slots_correct=metrics["write_slots_correct"])
        parity = trajectory_parity(row["candidate"], row["oracle"])
        parity_counts.update({k: int(v) for k, v in parity.items()})
        group_key = (row["seed"], row["text_seed"], row["stack"], case["language"], case["length"])
        group = group_rows.setdefault(group_key, Counter())
        group.update(trajectories=1, identical=int(parity["exact"]),
            commands=per_arm["candidate"]["commands_total"], correct_commands=per_arm["candidate"]["commands_correct"],
            false_mutation_proposals=per_arm["candidate"]["false_mutation_proposals"],
            candidate_semantic_exact=int(per_arm["candidate"]["semantic_exact"]),
            oracle_semantic_exact=int(per_arm["oracle"]["semantic_exact"]))
    measured = {family: dict(value) for family, value in forward_totals.items()}
    require(same(measured, components["measured_frozen_forwards"]), "observed frozen forward hooks reconcile")
    require(same(dict(runtime_command_work), components["measured_command_forwards"]), "observed runtime selector hooks reconcile")
    count = len(wanted)
    require(totals["candidate"]["commands_total"] == totals["oracle"]["commands_total"] == count * 8
            and totals["candidate"]["fresh_decisions"] == totals["oracle"]["fresh_decisions"] == count * 18
            and totals["candidate"]["lease_probes"] == totals["oracle"]["lease_probes"] == count * 18,
            "registered operation/query/probe totals")
    gates = dict(all_seed_holdout_commands_correct=all(r["splits"]["HOLDOUT"]["correct"] == 64 for r in command_report),
        all_runtime_commands_correct=totals["candidate"]["commands_correct"] == count * 8,
        all_trajectories_state_answer_operation_equal=parity_counts["exact"] == count,
        no_false_mutation_on_noop=totals["candidate"]["false_mutation_proposals"] == 0
                                and totals["candidate"]["noop_actual_mutations"] == 0,
        noop_downstream_forwards_zero=noop_forward_calls == 0,
        freshness_guards=all(totals[arm]["lease_guard_trajectories"] == count for arm in totals))
    groups = [dict(seed=key[0], text_seed=key[1], stack=key[2], language=key[3], length=key[4], **value)
              for key, value in sorted(group_rows.items())]
    training_work = Counter()
    for row in training_report:
        training_work.update(row["measured_work"])
    return plain(dict(schema=SUMMARY_SCHEMA, experiment_id=EXPERIMENT_ID, stage=STAGE, revision=REVISION,
        scientific_status="PASS" if all(gates.values()) else "FAIL", criteria=gates,
        software_fixture_only=fixture is not None, manifest_sha256=digest(manifest()),
        dataset_sha256=digest(dataset), cases_sha256=digest(plan["cases"]),
        command_selection=command_report, training=training_report,
        new_training_steps=sum(row["steps"] for row in training_report), new_selector_models=5,
        frozen_parent_training_steps=0, frozen_parent_checkpoint_writes=0,
        frozen_models_unchanged=True, frozen_fingerprints=frozen,
        trajectories=count, groups=groups, runtime={arm: dict(value) for arm, value in totals.items()},
        parity=dict(parity_counts), semantic_quality=semantic,
        measured_work=dict(command_training=dict(training_work), command_evaluation=eval_work,
            saved_selector_replay=replay_work, runtime_command_selection=dict(runtime_command_work),
            frozen_models=measured, noop_dispatch_downstream_calls=noop_forward_calls),
        storage=dict(frozen_model_logical_tensor_bytes=frozen_bytes,
            retained_new_selector_logical_tensor_bytes=5 * 9221 * 8,
            initial_selector_audit_logical_tensor_bytes=5 * 9221 * 8,
            serialized_initial_final_selector_bytes=len(blob(states)),
            serialized_route_evidence_bytes=len(blob(routes)),
            model_tensor_bytes_are_not_process_residency=True,
            route_evidence_is_not_live_session_memory=True, peak_ram_vram_measured=False,
            raw_integrity_io_measured=False, candidate_scan_measured=False),
        seconds=dict(training=sum(row["wall_seconds"] for row in training_report),
            routes=components["route_seconds"], computation_before_saved_validation=components["compute_seconds"],
            intervals_overlap=True, complete_launcher_time=False),
        gate_f_candidate=False, production_adoption=False,
        accepted_c350_valid_negative_unchanged=True, accepted_c352_c353_unchanged=True,
        command_adapter_persistence_tested=False, general_language_claim=False))


def verify_outputs(folder, artifacts, *, fixture=None):
    require(type(artifacts) is list and [row["file"] for row in artifacts] == list(OUTPUTS), "complete scientific inventory")
    for row in artifacts:
        _keys(row, ("file", "sha256", "serialized_bytes"), "output descriptor")
    require(same(artifacts, inventory(folder)), "saved artifact bytes/hash mismatch")
    values = [read_json(folder, name) for name in OUTPUTS]
    rebuilt = summarize(*values[:-1], fixture=fixture)
    require(same(rebuilt, values[-1]), "saved summary reconstruction mismatch")
    return rebuilt
