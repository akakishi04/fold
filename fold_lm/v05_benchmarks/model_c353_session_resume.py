"""C353: persisted frozen text-memory session fidelity across fresh workers.

The producer and consumer are separately supervised by the execution module.
This library never launches a worker, loads a checkpoint, trains, or runs at import.
Restoration fidelity is separate from the inherited model's semantic accuracy.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import asdict
import hashlib
import json
import math
from pathlib import Path
import time

from fold_lm.v05 import text_memory_session as sessions
from fold_lm.v05_benchmarks import model_c352_text_memory_connection as parent


EXPERIMENT_ID = "C353-v5f-session-resume"
STAGE = "V5-F-SESSION-RESUME"
REVISION = "C353-R0"
OWN = (
    "fold_lm/v05_benchmarks/model_c353_session_resume.py",
    "tests_lm/test_v05_c353_session_resume.py",
    "docs/c353-session-resume-preregistration.md",
)
PREPARED_OUTPUTS = ("resume-plan.json", "baseline-results.json", "session-checkpoints.json",
                    "prepared-components.json")
FINAL_OUTPUTS = ("resumed-results.json", "validation-summary.json")
OUTPUTS = PREPARED_OUTPUTS + FINAL_OUTPUTS
CUTS = parent.SNAPSHOTS
PREFIX_OPERATION_COUNTS = (2, 3, 5, 6, 7)
TEXT_SEEDS = parent.TEXT_SEEDS
MEMORY_FAMILIES = parent.MEMORY_FAMILIES
C352_EXECUTION = "e9de96d7eba43ee8057c3c6427b34b82fd4641ce"
C352_PUBLICATION = "ee1e83e2df66ee8a2242f0172f85bfe0ae203a75"
C352_SUMMARY_SHA = "b18a0c0002f7105e8dfcc6e90a04c4eef804623bab1922e9f295b421d712ed1c"
SUMMARY_SCHEMA = "fold-c353-session-resume-summary-v1"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def blob(value):
    return parent.blob(value)


def _plain(value):
    """Use the same JSON value types during live and saved verification."""
    return json.loads(blob(value))


def _same(left, right):
    """Exact JSON types as well as values; bool/int/float aliases are not equal."""
    return blob(left) == blob(right)


def digest(value):
    return hashlib.sha256(blob(value)).hexdigest()


def sha_bytes(raw):
    return hashlib.sha256(raw).hexdigest()


def cases():
    return parent.cases()


def _fixture(fixture):
    selected = cases() if fixture is None else fixture
    require(type(selected) is list and bool(selected), "nonempty registered fixture")
    registered = {r["case_id"]: r for r in cases()}
    require(len({r.get("case_id") for r in selected}) == len(selected), "duplicate case identity")
    require(all(type(r) is dict and _same(r, registered.get(r.get("case_id"))) for r in selected),
            "fixture must use unchanged registered cases")
    return selected


def work_inventory(case_count=120):
    require(type(case_count) is int and 1 <= case_count <= 120, "case count")
    n = case_count * len(TEXT_SEEDS) * 3
    return dict(cases=case_count, sessions=n, restore_cases=5 * n,
                producer_reference_sessions=n, producer_uninterrupted_sessions=n,
                producer_text_forward_calls=case_count * 40, producer_text_rows=case_count * 80,
                producer_fresh_queries=20 * n, producer_stale_queries=16 * n,
                producer_writer_slots=8 * n, producer_numeric_audit_reads=20 * n,
                resume_text_forward_calls=2 * n, resume_text_rows=4 * n,
                resume_snapshots=15 * n, resume_fresh_queries=30 * n,
                resume_stale_queries=20 * n, resume_foreign_owner_probes=10 * n,
                resume_writer_slots=4 * n, resume_numeric_audit_reads=30 * n,
                total_text_forward_calls=case_count * 70, total_text_rows=case_count * 140,
                restore_model_forwards=0, restore_old_text_inference_calls=0,
                new_training_steps=0, new_model_checkpoint_writes=0,
                full_memory_cartesian_product_tested=False)


def manifest():
    return dict(schema="fold-c353-resume-plan-v1", experiment_id=EXPERIMENT_ID, stage=STAGE,
                revision=REVISION, c352_execution=C352_EXECUTION, c352_publication=C352_PUBLICATION,
                c352_summary_sha256=C352_SUMMARY_SHA, text_seeds=list(TEXT_SEEDS),
                memory_stacks=[dict(zip(MEMORY_FAMILIES, values, strict=True))
                               for values in parent.MEMORY_STACKS],
                cases=cases(), cases_sha256=digest(cases()), cuts=list(CUTS),
                question="does a data-only restored frozen text-memory session preserve the uninterrupted state and remaining lifecycle without historical text or Writer inference",
                changed="strict typed state serialization and reconstruction in a separately supervised fresh consumer process",
                primary_gate="all uninterrupted sessions match unchanged C352.World; every restored state and suffix matches its uninterrupted session; fresh/foreign/stale request guards hold; restoration performs zero model forwards",
                semantics="report primary and original6 semantic quality separately; equivalent finite learned mistakes do not fail fidelity or become malformed execution",
                trusted="known names, operation, scope, source identity and observation time",
                restore="external expected checkpoint SHA256 plus model/adapter/bridge identity; strict typed state and recomputed H2 aggregate; new in-process request owner",
                worker_boundary="producer outputs closed and protected before a fresh consumer loads models; no live objects or expected-answer traces are acting inputs",
                freshness="old-owner request probe is local software/live validation; request objects are never serialized across processes; no global monotonic-generation or self-hash rollback claim",
                accounting="all raw observations/index/state serialized; checkpoint integrity byte reads are distinct from old-text inference; times descriptive, no superiority threshold",
                held_constant="all five frozen C350 mean_ce models, three memory stacks, all 120 C352 cases, accepted numerical and semantic sources",
                outputs=list(OUTPUTS), prepared_outputs=list(PREPARED_OUTPUTS), work=work_inventory(),
                new_training_steps=0, gate_f_candidate=False, production_adoption=False,
                limits="bounded two-role session fidelity; not crash/fsync durability, concurrency, general language, memory compression or long-history performance")


def _plan(fixture):
    selected = _fixture(fixture)
    result = manifest()
    if selected != cases():
        result.update(cases=selected, cases_sha256=digest(selected), work=work_inventory(len(selected)),
                      software_fixture_only=True)
    return result


def _cohort(text_models, stacks):
    require(type(text_models) is dict and tuple(text_models) == TEXT_SEEDS and len(stacks) == 3,
            "complete fixed model cohort")
    require(all(type(s) is dict and set(s) == set(MEMORY_FAMILIES) for s in stacks), "memory stack ABI")


def _identity(case_id, seed, stack):
    return dict(case_id=case_id, seed=seed, stack=stack)


def _keys(fixture):
    return [(case["case_id"], seed, stack) for case in fixture for seed in TEXT_SEEDS for stack in range(3)]


def _key(row):
    require(type(row["case_id"]) is str and type(row["seed"]) is int and row["seed"] in TEXT_SEEDS
            and type(row["stack"]) is int and 0 <= row["stack"] < 3, "typed trajectory identity")
    return row["case_id"], row["seed"], row["stack"]


def _exact_keys(value, keys, label):
    require(type(value) is dict and set(value) == set(keys), label + " fields")


def _nonnegative(value, label):
    require(type(value) in (int, float) and math.isfinite(value) and value >= 0, label)


def _write(folder, name, value):
    require(name in OUTPUTS, "registered output")
    with (Path(folder) / name).open("xb") as stream:
        stream.write(blob(value))


def _read(folder, name):
    require(name in OUTPUTS, "registered input")
    path = Path(folder) / name
    require(path.is_file() and not path.is_symlink(), "regular saved artifact: " + name)
    return parent.read_json(path)


def inventory(folder, names=OUTPUTS):
    result = []
    for name in names:
        require(name in OUTPUTS, "registered artifact name")
        path = Path(folder) / name
        require(path.is_file() and not path.is_symlink(), "regular artifact")
        result.append(dict(file=name, sha256=parent.sha_file(path), serialized_bytes=path.stat().st_size))
    return result


def _reference(case, model, stacks):
    """Call the unchanged reference methods in the unchanged C352 observation order."""
    worlds = [parent.World(stack) for stack in stacks]
    states = [[] for _ in stacks]
    initial = parent.observation(case, "initial")
    first = dict(phase="initial", **parent.extract_values(model, initial))
    for i, world in enumerate(worlds):
        world.write(initial, tuple(first["predictions"]), "initial")
        states[i].append(sessions.state_record(world.state))
        world.snapshot("hot")
        world.commit()
        states[i].append(sessions.state_record(world.state))
        world.snapshot("committed")
    replacement = parent.observation(case, "replacement")
    second = dict(phase="replacement", **parent.extract_values(model, replacement))
    for i, world in enumerate(worlds):
        world.write(replacement, tuple(second["predictions"]), "replacement")
        states[i].append(sessions.state_record(world.state)); world.snapshot("replaced")
        world.withdraw()
        states[i].append(sessions.state_record(world.state)); world.snapshot("retracted")
        world.end_scope()
        states[i].append(sessions.state_record(world.state)); world.snapshot("ended")
    return [dict(result=w.result(), states=state, extractions=[first, second])
            for w, state in zip(worlds, states, strict=True)]


def _inspector(session):
    """Read-only use of unchanged C352 snapshots; session owns mutations separately."""
    world = parent.World.__new__(parent.World)
    world.d, world.stack, world.bank = session.d, session.stack, session.bank
    world.state, world.session = session.state, session.session
    world.operations = session.operations
    world.snapshots, world.stale, world.retained = [], [], []
    world.work = Counter()
    return world


def _advance(session, inspector, label, event=None):
    before = session.session.generation
    extraction = None
    if label in ("hot", "replaced"):
        phase = "initial" if label == "hot" else "replacement"
        require(type(event) is parent.Observation, "current observation supplied at write boundary")
        result = session.observe(event, phase)
        extraction = dict(result["extraction"], phase=phase)
        operations = result["operations"]
        require(len(operations) == 2, "two write slots")
        inspector.work["write_slots"] += 2
        inspector.work["writer_calls"] += sum(row["calls"] for row in operations)
        inspector.work["writes_applied"] += sum(row["status"] == "APPLIED" for row in operations)
    elif label == "committed":
        session.commit(); inspector.work["commit_calls"] += 1
    elif label == "retracted":
        session.retract()
    elif label == "ended":
        session.end_scope()
    else:
        raise ValueError("unknown lifecycle stage")
    inspector.work["state_publications"] += session.session.generation - before
    inspector.state = session.state
    return extraction


def _world_result(inspector):
    # Counter can contain an explicit zero writes_applied after rejected writes.
    work = dict(sorted((k, v) for k, v in inspector.work.items()
                       if k != "writes_applied" or v))
    return dict(operations=inspector.operations, snapshots=inspector.snapshots,
                stale=inspector.stale, work=work, warm_raw_replay_bytes=0)


def _future(case, cut):
    rows = []
    for label in CUTS[CUTS.index(cut) + 1:]:
        row = dict(label=label)
        if label == "replaced":
            row["observation"] = asdict(parent.observation(case, "replacement"))
        rows.append(row)
    return rows


def _new_uninterrupted(case, seed, stack_index, model, stack, binding):
    names = parent.observation(case, "initial").names
    current = sessions.TextMemorySession(model, stack, names, binding)
    inspector = _inspector(current)
    states, extractions, checkpoints, descriptors = [], [], [], []
    for label in CUTS:
        event = (parent.observation(case, "initial" if label == "hot" else "replacement")
                 if label in ("hot", "replaced") else None)
        extraction = _advance(current, inspector, label, event)
        if extraction is not None:
            extractions.append(extraction)
        states.append(sessions.state_record(current.state))
        inspector.snapshot(label)
        started = time.perf_counter_ns()
        raw = current.checkpoint()
        elapsed = time.perf_counter_ns() - started
        require(type(raw) is bytes, "checkpoint byte contract")
        descriptor = dict(cut=label, sha256=sha_bytes(raw), serialized_bytes=len(raw),
                          binding_sha256=digest(binding))
        descriptors.append(descriptor)
        checkpoints.append(dict(**_identity(case["case_id"], seed, stack_index), cut=label,
                                names=list(names), binding=binding,
                                checkpoint_sha256=descriptor["sha256"], checkpoint_bytes=len(raw),
                                checkpoint_json=raw.decode("utf-8"), future=_future(case, label),
                                checkpoint_ns=elapsed))
    return dict(result=_world_result(inspector), states=states, extractions=extractions), checkpoints, descriptors


def _binding_table(text_models, stacks):
    return [dict(seed=seed, stack=index, binding=sessions.binding_for(model, stack))
            for seed, model in text_models.items() for index, stack in enumerate(stacks)]


def _tensor_storage(text_models, stacks):
    """Logical state_dict tensor bytes, not allocator or whole-process residency."""
    models = [("text", str(seed), model) for seed, model in text_models.items()]
    models += [(family, str(index), stack[family]) for index, stack in enumerate(stacks)
               for family in MEMORY_FAMILIES]
    rows = []
    for family, identity, model in models:
        tensors = [dict(name=name, dtype=str(value.dtype), shape=list(value.shape),
                        bytes=value.numel() * value.element_size())
                   for name, value in sorted(model.state_dict().items())]
        rows.append(dict(family=family, identity=identity, tensors=tensors,
                         logical_tensor_bytes=sum(row["bytes"] for row in tensors)))
    return rows


def _check_tensor_storage(rows):
    expected = [("text", str(seed)) for seed in TEXT_SEEDS]
    expected += [(family, str(index)) for index in range(3) for family in MEMORY_FAMILIES]
    require(type(rows) is list and [(r["family"], r["identity"]) for r in rows] == expected,
            "fixed tensor storage cohort")
    widths = {"torch." + dtype: size for dtype, size in (
        ("bool", 1), ("uint8", 1), ("int8", 1), ("int16", 2), ("int32", 4),
        ("int64", 8), ("float16", 2), ("bfloat16", 2), ("float32", 4),
        ("float64", 8), ("complex64", 8), ("complex128", 16))}
    for row in rows:
        _exact_keys(row, ("family", "identity", "tensors", "logical_tensor_bytes"), "model storage")
        names = [r["name"] for r in row["tensors"]]
        require(names == sorted(set(names)), "unique ordered state_dict names")
        total = 0
        for tensor in row["tensors"]:
            _exact_keys(tensor, ("name", "dtype", "shape", "bytes"), "tensor storage")
            require(type(tensor["name"]) is str and tensor["dtype"] in widths
                    and type(tensor["shape"]) is list
                    and all(type(x) is int and x >= 0 for x in tensor["shape"]), "tensor storage ABI")
            size = math.prod(tensor["shape"]) * widths[tensor["dtype"]]
            require(type(tensor["bytes"]) is int and tensor["bytes"] == size, "tensor byte arithmetic")
            total += size
        require(type(row["logical_tensor_bytes"]) is int and row["logical_tensor_bytes"] == total,
                "model tensor byte total")
    return sum(row["logical_tensor_bytes"] for row in rows)


def _checkpoint_storage(checkpoint_data):
    """Overlapping payload fragments are itemized, never summed as total memory."""
    totals = Counter()
    for row in checkpoint_data["rows"]:
        value = json.loads(row["checkpoint_json"])
        totals["snapshot_payload_bytes"] += row["checkpoint_bytes"]
        totals["retained_raw_utf8_bytes"] += sum(len(o["text"].encode("utf-8")) for o in value["observations"])
        totals["observations_fragment_json_bytes"] += len(blob(value["observations"]))
        totals["source_index_fragment_json_bytes"] += len(blob(value["source_index"]))
        totals["state_fragment_json_bytes"] += len(blob(value["state"]))
        records = value["state"]["hot_records"] + value["state"]["h2"]["factors"]
        totals["provenance_fragment_json_bytes"] += len(blob([r["provenance"] for r in records]))
    bank = parent.dependencies().base.c216.build_bank()
    bridge = sessions.bridge_record(bank)
    tensors = [*bridge["base"].values(), *bridge["capsule"].values()]
    tensors += [r[key] for r in bridge["registry"] for key in ("W", "b")]
    return dict(totals, fixed_bank_logical_tensor_bytes=sum(math.prod(t["shape"]) * 8 for t in tensors),
                fixed_bank_json_bytes=len(blob(bridge)), fragment_totals_overlap=True,
                checkpoints_are_alternative_restore_cases=True)


def prepare(folder, text_models, stacks, *, fixture=None):
    """Produce reference traces/checkpoints. Does not start a consumer or run science at import."""
    _cohort(text_models, stacks)
    selected = _fixture(fixture)
    target = Path(folder)
    target.mkdir(parents=False, exist_ok=True)
    require(not any((target / name).exists() for name in OUTPUTS), "outputs already exist")
    plan = _plan(selected)
    before = parent.fingerprints(text_models, stacks)
    bindings = _binding_table(text_models, stacks)
    by_binding = {(row["seed"], row["stack"]): row["binding"] for row in bindings}
    baselines, checkpoints = [], []
    started = time.perf_counter_ns()
    with parent.counted_models(text_models, stacks) as measured:
        for case_index, case in enumerate(selected, 1):
            for seed, model in text_models.items():
                reference = _reference(case, model, stacks)
                for index, stack in enumerate(stacks):
                    uninterrupted, saved, descriptors = _new_uninterrupted(
                        case, seed, index, model, stack, by_binding[seed, index])
                    baselines.append(dict(**_identity(case["case_id"], seed, index),
                                          reference=reference[index], uninterrupted=uninterrupted,
                                          checkpoints=descriptors))
                    checkpoints.extend(saved)
            if fixture is None and (case_index % 12 == 0 or case_index == len(selected)):
                print(f"c353_progress phase=prepare cases={case_index}/{len(selected)} "
                      f"sessions={len(baselines)} checkpoints={len(checkpoints)}", flush=True)
    elapsed = (time.perf_counter_ns() - started) / 1e9
    after = parent.fingerprints(text_models, stacks)
    require(before == after, "producer frozen model mutation")
    components = dict(schema="fold-c353-prepared-components-v1", before=before, after=after,
                      bindings=bindings, measured_forwards=measured, compute_seconds=elapsed,
                      model_tensor_storage=_tensor_storage(text_models, stacks))
    baseline_data = _plain(dict(schema="fold-c353-baselines-v1", rows=baselines))
    checkpoint_data = _plain(dict(schema="fold-c353-checkpoints-v1", rows=checkpoints))
    bounded = validate_prepared(plan, baseline_data, checkpoint_data, components)
    for name, value in zip(PREPARED_OUTPUTS, (plan, baseline_data, checkpoint_data, components), strict=True):
        _write(target, name, value)
    return dict(phase="prepare", sessions=bounded["sessions"], restore_cases=bounded["restore_cases"],
                artifacts=inventory(target, PREPARED_OUTPUTS), summary=bounded)


def resume(folder, text_models, stacks, *, fixture=None):
    """Fresh consumer. Expected baseline traces are read only AFTER all acting finishes."""
    _cohort(text_models, stacks)
    selected = _fixture(fixture)
    target = Path(folder)
    require(not any((target / name).exists() for name in FINAL_OUTPUTS), "final outputs already exist")
    plan = _read(target, PREPARED_OUTPUTS[0])
    checkpoint_data = _read(target, PREPARED_OUTPUTS[2])
    components = _read(target, PREPARED_OUTPUTS[3])
    require(_same(plan, _plan(selected)), "consumer fixed plan")
    _check_checkpoint_inventory(plan, checkpoint_data, components)
    before = parent.fingerprints(text_models, stacks)
    require(before == components["after"], "fresh consumer model identity")
    require(_same(_binding_table(text_models, stacks), components["bindings"]), "fresh consumer bindings")
    require(_same(_tensor_storage(text_models, stacks), components["model_tensor_storage"]), "fresh tensor storage ABI")
    rows, restored_forwards = [], {name: dict(calls=0, rows=0) for name in ("text", *MEMORY_FAMILIES)}
    started = time.perf_counter_ns()
    # Separate hooks surround the actual restore API, including fingerprint/decoder work.
    original_restore = sessions.TextMemorySession.restore
    # Do not mutate the class/global API: the scoped helper observes a callback supplied below.
    with parent.counted_models(text_models, stacks) as measured:
        for checkpoint_index, row in enumerate(checkpoint_data["rows"], 1):
            result = _acting_with_restore_meter(row, text_models[row["seed"]], stacks[row["stack"]],
                                                 text_models, stacks, original_restore)
            for family, count in result.pop("restore_measured_forwards").items():
                for key in ("calls", "rows"):
                    restored_forwards[family][key] += count[key]
            rows.append(result)
            if fixture is None and (checkpoint_index % 900 == 0 or checkpoint_index == len(checkpoint_data["rows"])):
                print(f"c353_progress phase=resume checkpoints={checkpoint_index}/{len(checkpoint_data['rows'])}",
                      flush=True)
    elapsed = (time.perf_counter_ns() - started) / 1e9
    after = parent.fingerprints(text_models, stacks)
    require(before == after, "consumer frozen model mutation")
    resumed = _plain(dict(schema="fold-c353-resumed-results-v1", before=before, after=after,
                   measured_forwards=measured, restore_measured_forwards=restored_forwards,
                   compute_seconds=elapsed, rows=rows))
    # This is the first read of expected-answer/reference traces in the consumer.
    baselines = _read(target, PREPARED_OUTPUTS[1])
    summary = summarize(plan, baselines, checkpoint_data, components, resumed)
    _write(target, FINAL_OUTPUTS[0], resumed)
    _write(target, FINAL_OUTPUTS[1], summary)
    return dict(phase="resume", sessions=summary["sessions"], restore_cases=summary["restore_cases"],
                artifacts=inventory(target), summary=summary)


def _acting_with_restore_meter(row, model, stack, text_models, stacks, restore):
    """Restore under scoped hooks; the continuation is isolated from reference data."""
    raw = row["checkpoint_json"].encode("utf-8")
    started = time.perf_counter_ns()
    with parent.counted_models(text_models, stacks) as measured:
        current = restore(raw, row["checkpoint_sha256"], model, stack, tuple(row["names"]), row["binding"])
    restore_ns = time.perf_counter_ns() - started
    return _continue_restored(row, current, restore_ns, measured)


def _continue_restored(row, current, restore_ns, measured):
    started = time.perf_counter_ns()
    initial_state = sessions.state_record(current.state)
    foreign = []
    for query in parent.FACTORS:
        own = current.bind(query)
        foreign_lease = current.d.leases.RequestLease(object(), own.generation, own.request)
        foreign.append(dict(query=query, **asdict(current.execute(foreign_lease))))
    inspector = _inspector(current)
    inspector.snapshot(row["cut"])
    states, extractions = [initial_state], []
    for instruction in row["future"]:
        event = None
        if "observation" in instruction:
            value = instruction["observation"]
            event = parent.Observation(value["text"], tuple(value["names"]), value["source_id"])
        extraction = _advance(current, inspector, instruction["label"], event)
        if extraction is not None:
            extractions.append(extraction)
        states.append(sessions.state_record(current.state))
        inspector.snapshot(instruction["label"])
    return dict(**_identity(row["case_id"], row["seed"], row["stack"]), cut=row["cut"],
                checkpoint_sha256=row["checkpoint_sha256"], initial_state=initial_state,
                states=states, result=_world_result(inspector), extractions=extractions,
                foreign_owner_probes=foreign, restore_ns=restore_ns,
                suffix_ns=time.perf_counter_ns() - started,
                restore_measured_forwards=measured)


def _expected_work(operations, snapshots, *, initial=False):
    work = Counter({name + "_calls": 0 for name in ("coverage", "selector", "provider", "reader")})
    work["bank_reads"] = 0
    for snapshot in snapshots:
        for row in snapshot["decisions"]:
            for family in ("coverage", "selector", "provider", "reader"):
                work[family + "_calls"] += row["trace"].count(family)
            work["bank_reads"] += row["bank_reads"]
    write_groups = {}
    for row in operations:
        phase = row["phase"]
        if phase in ("initial", "replacement"):
            work["writer_calls"] += row["calls"]
            work["write_slots"] += 1
            applied = int(row["status"] == "APPLIED")
            if applied:
                work["writes_applied"] += applied
            write_groups[phase] = write_groups.get(phase, 0) + applied
        else:
            work["state_publications"] += 1
            if phase == "commit":
                work["commit_calls"] += 1
    if write_groups:
        work["state_publications"] += sum(max(1, value) for value in write_groups.values())
    work["numeric_audit_reads"] = 2 * len(snapshots)
    # Reference C352 always touches writer/commit keys, even for rejected writes.
    if initial:
        work["writer_calls"] += 0; work["write_slots"] += 0; work["commit_calls"] += 0
    return dict(sorted(work.items()))


def _state_chain(result):
    """Data-only replay of this saved experiment's ACTUAL actions, never a model call."""
    d = parent.dependencies()
    bank = d.base.c216.build_bank()
    state = bank.initial_state()
    ops = result["operations"]
    by_stage = (ops[:2], ops[2:3], ops[3:5], ops[5:6], ops[6:7])
    states = []
    for stage, rows in zip(CUTS, by_stage, strict=True):
        for row in rows:
            if stage == "committed":
                state, status = bank.commit(state)
                require(status.value == row["status"], "saved commit differs from actual state")
            elif row["status"] != "UNSUPPORTED_VALUE_BYTE":
                p = row["proposed"]
                op = d.base.memory.MemoryOp(d.base.memory.MemoryOpKind(p["kind"]),
                    p["expected_memory_revision"], p["scope"], factor_id=p["factor"],
                    relation_key=p["relation"], source_id=p["source_id"], evidence_time=p["evidence_time"])
                try:
                    updated, read = bank.apply(state, op)
                except ValueError as error:
                    require(row["status"] == "OPERATION_REJECTED"
                            and parent.semantic_rejection(p["kind"], error)
                            and row["reason"] == str(error), "saved rejection differs from actual state")
                else:
                    require(row["status"] == "APPLIED" and read is None, "saved operation outcome")
                    state = updated
        states.append(sessions.state_record(state))
    return states


def _check_extractions(case, rows, phases, operations):
    require([r["phase"] for r in rows] == list(phases), "extraction phase inventory")
    total = dict(calls=0, rows=0, tokens=0)
    for row, phase in zip(rows, phases, strict=True):
        _exact_keys(row, ("phase", "source_id", "prompts", "input_sha256", "predictions", "calls", "rows", "nonpadding_tokens"), "extraction")
        event = parent.observation(case, phase)
        encoded = [parent.encode_prompt(text).tolist() for text in parent.observation_prompts(event)]
        require(row["source_id"] == event.source_id and row["prompts"] == list(parent.observation_prompts(event))
                and row["input_sha256"] == parent.digest(encoded), "saved extraction input")
        require(type(row["calls"]) is int and row["calls"] == 1
                and type(row["rows"]) is int and row["rows"] == 2, "write-local forward count")
        tokens = sum(value != 256 for values in encoded for value in values)
        require(type(row["nonpadding_tokens"]) is int and row["nonpadding_tokens"] == tokens,
                "write-local nonpadding tokens")
        require(type(row["predictions"]) is list and len(row["predictions"]) == 2
                and all(type(x) is int and 0 <= x < 256 for x in row["predictions"]), "full256 predictions")
        require([r["byte"] for r in operations if r["phase"] == phase] == row["predictions"],
                "prediction/action adoption mismatch")
        total["calls"] += 1; total["rows"] += 2; total["tokens"] += tokens
    return total


def _check_measured(measured, text_calls, work_rows, extra=None):
    _exact_keys(measured, ("text", *MEMORY_FAMILIES), "measured families")
    wanted = {"text": dict(calls=text_calls, rows=2 * text_calls)}
    for family in MEMORY_FAMILIES:
        count = sum(r["work"].get(family + "_calls", 0) for r in work_rows)
        wanted[family] = dict(calls=count, rows=count)
    if extra is not None:
        for family in wanted:
            for key in ("calls", "rows"):
                wanted[family][key] += extra[family][key]
    require(measured == wanted, "actual hooks disagree with saved acting work")
    require(all(type(value) is int and value >= 0 for row in measured.values() for value in row.values()),
            "measured forward integer counts")


def _check_fingerprints(value):
    _exact_keys(value, ("text", "memory"), "frozen fingerprints")
    _exact_keys(value["text"], (str(seed) for seed in TEXT_SEEDS), "text fingerprints")
    _exact_keys(value["memory"], (str(i) for i in range(3)), "memory fingerprints")
    values = list(value["text"].values())
    for stack in value["memory"].values():
        _exact_keys(stack, MEMORY_FAMILIES, "stack fingerprints")
        values.extend(stack.values())
    require(all(type(x) is str and len(x) == 64 and all(c in "0123456789abcdef" for c in x)
                for x in values), "frozen fingerprint SHA256")


def _check_checkpoint_inventory(plan, checkpoint_data, components):
    selected = _fixture(plan["cases"])
    require(_same(plan, _plan(selected)), "fixed saved plan")
    _exact_keys(checkpoint_data, ("schema", "rows"), "checkpoint artifact")
    require(checkpoint_data["schema"] == "fold-c353-checkpoints-v1", "checkpoint artifact schema")
    _exact_keys(components, ("schema", "before", "after", "bindings", "measured_forwards", "compute_seconds",
                             "model_tensor_storage"), "prepared components")
    require(components["schema"] == "fold-c353-prepared-components-v1"
            and components["before"] == components["after"], "producer frozen identities")
    _check_fingerprints(components["before"])
    _nonnegative(components["compute_seconds"], "producer time")
    _check_tensor_storage(components["model_tensor_storage"])
    require([(r["seed"], r["stack"]) for r in components["bindings"]]
            == [(seed, stack) for seed in TEXT_SEEDS for stack in range(3)], "complete model binding table")
    for row in components["bindings"]:
        _exact_keys(row, ("seed", "stack", "binding"), "binding table row")
        require(type(row["seed"]) is int and type(row["stack"]) is int, "typed binding identity")
    binding_map = {(r["seed"], r["stack"]): r["binding"] for r in components["bindings"]}
    for (seed, stack), binding in binding_map.items():
        wanted = dict(text=components["before"]["text"][str(seed)],
                      **components["before"]["memory"][str(stack)])
        require(binding["models"] == wanted, "binding/fingerprint attribution")
    wanted = [(*key, cut) for key in _keys(selected) for cut in CUTS]
    require([(*_key(row), row["cut"]) for row in checkpoint_data["rows"]] == wanted,
            "complete ordered checkpoint inventory")
    by_case = {row["case_id"]: row for row in selected}
    for row in checkpoint_data["rows"]:
        _exact_keys(row, ("case_id", "seed", "stack", "cut", "names", "binding", "checkpoint_sha256",
                          "checkpoint_bytes", "checkpoint_json", "future", "checkpoint_ns"), "checkpoint row")
        case = by_case[row["case_id"]]
        require(row["names"] == list(parent.observation(case, "initial").names)
                and row["binding"] == binding_map[row["seed"], row["stack"]], "checkpoint identity binding")
        raw = row["checkpoint_json"].encode("utf-8")
        require(sha_bytes(raw) == row["checkpoint_sha256"] and type(row["checkpoint_bytes"]) is int
                and len(raw) == row["checkpoint_bytes"], "checkpoint external descriptor")
        require(blob(row["future"]) == blob(_future(case, row["cut"])), "registered future events")
        require(type(row["checkpoint_ns"]) is int and row["checkpoint_ns"] >= 0, "checkpoint time")
    return selected


def _operation_schema(row):
    phase, status = row["phase"], row["status"]
    keys = {"phase", "status"}
    if phase in ("initial", "replacement"):
        keys.update(("source_id", "role", "byte", "writer_class", "calls"))
    if phase != "commit" and status != "UNSUPPORTED_VALUE_BYTE":
        keys.add("proposed")
        _exact_keys(row["proposed"], ("kind", "factor", "scope", "relation",
                    "expected_memory_revision", "source_id", "evidence_time"), "actual operation")
    if status == "OPERATION_REJECTED":
        keys.add("reason")
    _exact_keys(row, keys, "operation row")


def _snapshot_schema(snapshot):
    _exact_keys(snapshot, ("label", "decisions", "records", "tombstones", "ended_scopes", "clocks",
        "export_kinds", "export_bindings", "export_clock", "numeric_status", "numeric_reference_status",
        "numeric_value", "numeric_reference", "numeric_error", "numeric_ok"), "actual snapshot")
    for row in snapshot["decisions"]:
        _exact_keys(row, ("query", "status", "result", "trace", "bank_reads"), "actual decision")
        _exact_keys(row["result"], ("coverage", "port", "answer", "action", "trace", "bank_reads"), "dispatch result")


def _snapshot_from_actual_state(snapshot, bank, state):
    """Check numeric/semantic records and dispatch from actual state, without models."""
    d = parent.dependencies()
    _snapshot_schema(snapshot)
    semantic = bank.to_memory_state(state)
    exported = d.base.memory.export_observed(semantic)
    records = [dict(scope=r.scope_id, factor=r.factor_id, relation=r.relation_key,
                    assumed=r.assumed, source=r.provenance.source_id,
                    provenance_kind=r.provenance.kind.value, provenance_revision=r.provenance.revision,
                    provenance_time=r.provenance.evidence_time) for r in semantic.records]
    expected = dict(records=records, tombstones=[list(x) for x in semantic.tombstones],
        ended_scopes=list(semantic.ended_scopes),
        clocks=[state.memory_revision, state.evidence_revision, state.evidence_time, state.h2.storage_epoch],
        export_kinds=[r.provenance.kind.value for r in exported.evidence.observations],
        export_bindings=[asdict(binding) for binding in exported.bindings],
        export_clock=[exported.evidence.revision, exported.evidence.evidence_time])
    for key, value in expected.items():
        require(blob(snapshot[key]) == blob(value), "actual snapshot " + key + " contradicts state")
    # Independent scalar derivation from descriptors, not either H2 read implementation.
    numeric = [0.0, 0.0]
    for record in semantic.records:
        role = parent.FACTORS.index(record.factor_id)
        value = int(record.relation_key.rsplit("-", 1)[1])
        numeric[role] = .75 * parent.SEMANTICS[value] / 4.25
    status = "HOT_REQUIRED" if state.hot_records else "SUPPORTED"
    require(snapshot["numeric_status"] == snapshot["numeric_reference_status"] == status,
            "actual numeric placement status")
    for key in ("numeric_value", "numeric_reference"):
        values = snapshot[key]
        require(type(values) is list and len(values) == 2
                and all(type(x) in (int, float) and math.isfinite(x) and abs(x - y) <= 1e-10
                        for x, y in zip(values, numeric, strict=True)), "actual numeric descriptor audit")
    error = max(abs(a - b) for a, b in zip(snapshot["numeric_value"], snapshot["numeric_reference"], strict=True))
    require(type(snapshot["numeric_error"]) in (int, float)
            and snapshot["numeric_error"] == error and snapshot["numeric_ok"] is True, "actual numeric audit arithmetic")
    require(len(snapshot["decisions"]) == 2, "actual query inventory")
    present = {(r.scope_id, r.factor_id) for r in semantic.records}
    for role, row in enumerate(snapshot["decisions"]):
        _exact_keys(row, ("query", "status", "result", "trace", "bank_reads"), "actual decision")
        require(row["query"] == parent.FACTORS[role] and row["status"] == "CURRENT", "actual current query")
        answer = row["result"]
        _exact_keys(answer, ("coverage", "port", "answer", "action", "trace", "bank_reads"), "dispatch result")
        cov = answer["coverage"]
        require(type(cov) is int and 0 <= cov < 4, "actual coverage class")
        if cov in (2, 3):
            trace, reads = ["coverage"], 0
            require(answer["port"] is None and answer["answer"] is None
                    and answer["action"] == ("SUPPRESS_MISSING" if cov == 2 else "SUPPRESS_OUT_OF_SCOPE"),
                    "actual coverage suppression")
        else:
            trace = ["coverage", "selector", "provider"]
            require(type(answer["port"]) is int and answer["port"] in (0, 1), "actual selected port")
            key = parent.SCOPES[role], parent.FACTORS[role]
            if parent.SCOPES[role] in state.ended_scopes or key not in present:
                blocked = "OUT_OF_SCOPE" if parent.SCOPES[role] in state.ended_scopes else "MISSING"
                reads = 0
                require(answer["action"] == "BLOCKED_" + blocked and answer["answer"] is None,
                        "actual provider state gate")
            else:
                trace.append("reader"); reads = 1
                require(answer["action"] == "ANSWER" and type(answer["answer"]) is int
                        and 0 <= answer["answer"] < 3, "actual reader class")
        require(list(answer["trace"]) == trace and list(row["trace"]) == ["freshness", *trace]
                and type(row["bank_reads"]) is int and row["bank_reads"] == reads
                and type(answer["bank_reads"]) is int and answer["bank_reads"] == reads,
                "actual dispatch work/trace")


def _validate_suffix(case, checkpoint, actual):
    """Replay saved suffix actions from its actual typed starting state, not expected state."""
    value = json.loads(checkpoint["checkpoint_json"])
    value["state"] = actual["initial_state"]
    raw = blob(value)
    decoded = sessions.decode_checkpoint(raw, sha_bytes(raw), checkpoint["binding"],
                                        expected_names=tuple(checkpoint["names"]))
    bank, state = decoded.bank, decoded.state
    d, result = parent.dependencies(), actual["result"]
    index = CUTS.index(actual["cut"])
    expected_phases = [(r["phase"], r.get("role")) for r in (
        [dict(phase="initial", role=0), dict(phase="initial", role=1), dict(phase="commit"),
         dict(phase="replacement", role=0), dict(phase="replacement", role=1),
         dict(phase="withdraw"), dict(phase="end_scope")][PREFIX_OPERATION_COUNTS[index]:])]
    require([(r["phase"], r.get("role")) for r in result["operations"]] == expected_phases,
            "actual suffix operation inventory")
    states, offset = [], 0
    for i, snapshot in enumerate(result["snapshots"]):
        label = snapshot["label"]
        if i:
            phase = {"committed": "commit", "replaced": "replacement",
                     "retracted": "withdraw", "ended": "end_scope"}[label]
            count = 2 if phase == "replacement" else 1
            for role, row in enumerate(result["operations"][offset:offset + count]):
                _operation_schema(row)
                if phase == "commit":
                    state, status = bank.commit(state)
                    require(row == dict(phase="commit", status=status.value), "actual suffix commit")
                    continue
                if phase == "replacement":
                    require(row["source_id"] == parent.observation(case, phase).source_id
                            and type(row["role"]) is int and row["role"] == role
                            and type(row["byte"]) is int and 0 <= row["byte"] < 256,
                            "actual suffix write identity")
                    if row["byte"] not in parent.VALUE_BYTES:
                        require(row["status"] == "UNSUPPORTED_VALUE_BYTE" and row["writer_class"] is None
                                and type(row["calls"]) is int and row["calls"] == 0,
                                "actual unsupported byte")
                        continue
                    require(type(row["writer_class"]) is int and 0 <= row["writer_class"] < 6
                            and type(row["calls"]) is int and row["calls"] == 1, "actual Writer class")
                    op = d.base.c218.memory_op(d.base.memory.MemoryOpKind.REPLACE, state,
                                               row["writer_class"], 3 + role, row["source_id"])
                else:
                    op = (d.base.memory.MemoryOp(d.base.memory.MemoryOpKind.RETRACT,
                        state.memory_revision, "project", factor_id="beta", source_id="c352:trusted-withdrawal",
                        evidence_time=5) if phase == "withdraw" else d.base.memory.MemoryOp(
                            d.base.memory.MemoryOpKind.END_SCOPE, state.memory_revision, "project"))
                require(_same(row["proposed"], parent.operation_record(op)), "actual suffix trusted envelope")
                try:
                    updated, read = bank.apply(state, op)
                except ValueError as error:
                    require(parent.semantic_rejection(op.kind.value, error)
                            and row["status"] == "OPERATION_REJECTED" and row["reason"] == str(error),
                            "actual suffix rejection")
                else:
                    require(read is None and row["status"] == "APPLIED", "actual suffix applied operation")
                    state = updated
            offset += count
        states.append(sessions.state_record(state))
        _snapshot_from_actual_state(snapshot, bank, state)
    require(_same(actual["states"], states), "resumed saved state contradicts actual actions")
    for row in result["stale"]:
        _exact_keys(row, ("at", "status", "trace", "bank_reads", "result"), "actual stale probe")
        require(row["status"] == "STALE_REQUEST" and row["result"] is None
                and row["trace"] == ["freshness"] and type(row["bank_reads"]) is int
                and row["bank_reads"] == 0, "actual stale request performed downstream work")
    return states


def _semantic_counts(case, result):
    """Gold is scorer-only; these descriptive counts never change adopted actions."""
    correct = decisions = write_correct = write_slots = 0
    for snapshot in result["snapshots"]:
        phase = snapshot["label"]
        values = case["initial"] if phase in ("hot", "committed") else case["replacement"]
        for role, row in enumerate(snapshot["decisions"]):
            decisions += 1
            answer = row["result"]
            if role == 1 and phase in ("retracted", "ended"):
                cov = 2 if phase == "retracted" else 3
                action = "SUPPRESS_MISSING" if phase == "retracted" else "SUPPRESS_OUT_OF_SCOPE"
                ok = (answer["coverage"] == cov and answer["action"] == action
                      and answer["answer"] is None and answer["port"] is None)
            else:
                ok = (answer["coverage"] == (1 if phase == "hot" else 0)
                      and answer["action"] == "ANSWER" and answer["port"] == role
                      and answer["answer"] == values[role])
            correct += int(ok)
    for row in result["operations"]:
        if row["phase"] in ("initial", "replacement"):
            write_slots += 1
            write_correct += int(row["status"] == "APPLIED"
                                 and row["writer_class"] == row["role"] * 3 + case[row["phase"]][row["role"]])
    return dict(decisions=decisions, decisions_correct=correct, write_slots=write_slots,
                writes_correct=write_correct,
                exact=int(correct == decisions and write_correct == write_slots), trajectories=1)


def validate_prepared(plan, baselines, checkpoint_data, components):
    selected = _check_checkpoint_inventory(plan, checkpoint_data, components)
    _exact_keys(baselines, ("schema", "rows"), "baseline artifact")
    require(baselines["schema"] == "fold-c353-baselines-v1", "baseline schema")
    require([_key(row) for row in baselines["rows"]] == _keys(selected), "complete baseline inventory")
    by_case = {case["case_id"]: case for case in selected}
    cp = {(*_key(row), row["cut"]): row for row in checkpoint_data["rows"]}
    reference_extracts, work_rows = {}, []
    all_equal = serialized_equal = True
    primary = stress = primary_total = stress_total = 0
    tokens = 0
    semantic = {arm: {stratum: Counter() for stratum in ("primary", "original6_stress")}
                for arm in ("reference", "uninterrupted")}
    numeric_checks = 0
    for row in baselines["rows"]:
        _exact_keys(row, ("case_id", "seed", "stack", "reference", "uninterrupted", "checkpoints"), "baseline row")
        case = by_case[row["case_id"]]
        for arm in ("reference", "uninterrupted"):
            data = row[arm]
            _exact_keys(data, ("result", "states", "extractions"), "baseline arm")
            _exact_keys(data["result"], ("operations", "snapshots", "stale", "work", "warm_raw_replay_bytes"), "baseline result")
            for operation in data["result"]["operations"]:
                _operation_schema(operation)
            for snapshot in data["result"]["snapshots"]:
                _snapshot_schema(snapshot)
            for stale in data["result"]["stale"]:
                _exact_keys(stale, ("at", "status", "trace", "bank_reads", "result"), "baseline stale probe")
            score = parent.score_world(case, data["result"])
            numeric_checks += len(data["result"]["snapshots"])
            semantic[arm][case["stratum"]].update(_semantic_counts(case, data["result"]))
            require(_same(data["states"], _state_chain(data["result"])), "saved state chain differs from actual operations")
            accounting = _check_extractions(case, data["extractions"], ("initial", "replacement"), data["result"]["operations"])
            work_rows.append(data["result"])
            if arm == "reference":
                k = row["case_id"], row["seed"]
                if k in reference_extracts:
                    require(reference_extracts[k] == data["extractions"], "shared reference extraction differs")
                else:
                    reference_extracts[k] = data["extractions"]
                    tokens += accounting["tokens"]
                if case["stratum"] == "primary":
                    primary += int(score["exact_pass"]); primary_total += 1
                else:
                    stress += int(score["exact_pass"]); stress_total += 1
            else:
                tokens += accounting["tokens"]
        all_equal &= _same(row["reference"], row["uninterrupted"])
        require([r["cut"] for r in row["checkpoints"]] == list(CUTS), "baseline checkpoint descriptors")
        for i, descriptor in enumerate(row["checkpoints"]):
            saved = cp[*_key(row), CUTS[i]]
            require(_same(descriptor, dict(cut=CUTS[i], sha256=saved["checkpoint_sha256"],
                    serialized_bytes=saved["checkpoint_bytes"], binding_sha256=digest(saved["binding"]))),
                    "external checkpoint descriptor differs")
            decoded = sessions.decode_checkpoint(saved["checkpoint_json"].encode("utf-8"),
                descriptor["sha256"], saved["binding"], expected_names=tuple(saved["names"]))
            serialized_equal &= _same(sessions.state_record(decoded.state), row["uninterrupted"]["states"][i])
            phases = ("initial",) if i < 2 else ("initial", "replacement")
            expected_observations = [dict(source_id=parent.observation(case, phase).source_id,
                    text=parent.observation(case, phase).text, names=list(parent.observation(case, phase).names),
                    phase=phase, evidence_time=1 if phase == "initial" else 3) for phase in phases]
            require(blob(decoded.observations) == blob(expected_observations), "checkpoint contains wrong/premature observation")
    calls = work_inventory(len(selected))["producer_text_forward_calls"]
    _check_measured(components["measured_forwards"], calls, work_rows)
    return dict(schema="fold-c353-prepared-summary-v1", sessions=len(baselines["rows"]),
                restore_cases=len(checkpoint_data["rows"]), uninterrupted_reference_equal=bool(all_equal),
                serialized_states_equal=bool(serialized_equal),
                reference_primary_exact=primary, reference_primary_total=primary_total,
                reference_stress_exact=stress, reference_stress_total=stress_total,
                text_nonpadding_tokens=tokens, measured_forwards=components["measured_forwards"],
                semantic_quality=semantic, numeric_descriptor_checks=numeric_checks,
                frozen_models_unchanged=True)


def _complete_from_suffix(baseline, resumed, cut):
    index = CUTS.index(cut)
    prefix = baseline["result"]
    suffix = resumed["result"]
    operations = prefix["operations"][:PREFIX_OPERATION_COUNTS[index]] + suffix["operations"]
    snapshots = prefix["snapshots"][:index] + suffix["snapshots"]
    stale = [r for r in prefix["stale"] if CUTS.index(r["at"]) <= index] + suffix["stale"]
    return dict(operations=operations, snapshots=snapshots, stale=stale,
                work=_expected_work(operations, snapshots, initial=True), warm_raw_replay_bytes=0)


def summarize(plan, baselines, checkpoint_data, components, resumed):
    prepared = validate_prepared(plan, baselines, checkpoint_data, components)
    _exact_keys(resumed, ("schema", "before", "after", "measured_forwards", "restore_measured_forwards", "compute_seconds", "rows"), "resume artifact")
    require(resumed["schema"] == "fold-c353-resumed-results-v1"
            and resumed["before"] == resumed["after"] == components["after"], "consumer frozen identities")
    _nonnegative(resumed["compute_seconds"], "consumer time")
    selected = _fixture(plan["cases"])
    by_case = {r["case_id"]: r for r in selected}
    by_baseline = {_key(r): r for r in baselines["rows"]}
    require([(*_key(r), r["cut"]) for r in resumed["rows"]]
            == [(*_key(r), r["cut"]) for r in checkpoint_data["rows"]], "complete ordered resumed inventory")
    restoration = resumed["restore_measured_forwards"]
    _exact_keys(restoration, ("text", *MEMORY_FAMILIES), "restoration hook families")
    require(all(type(value) is int and value >= 0 for row in restoration.values() for value in row.values()),
            "restoration hook counts")
    require(all(set(row) == {"calls", "rows"} for row in restoration.values()), "restoration hook fields")
    zero_restore = all(row == dict(calls=0, rows=0) for row in restoration.values())
    all_equal, freshness, tokens = True, True, 0
    groups, restored_work = {}, []
    restoration_ns = suffix_ns = 0
    semantic = {stratum: Counter() for stratum in ("primary", "original6_stress")}
    numeric_checks = 0
    for actual, checkpoint in zip(resumed["rows"], checkpoint_data["rows"], strict=True):
        _exact_keys(actual, ("case_id", "seed", "stack", "cut", "checkpoint_sha256", "initial_state",
                             "states", "result", "extractions", "foreign_owner_probes", "restore_ns", "suffix_ns"), "resumed row")
        case, index = by_case[actual["case_id"]], CUTS.index(actual["cut"])
        baseline = by_baseline[_key(actual)]["uninterrupted"]
        require(actual["checkpoint_sha256"] == checkpoint["checkpoint_sha256"], "resumed checkpoint identity")
        require(type(actual["restore_ns"]) is int and actual["restore_ns"] >= 0, "restore time")
        require(type(actual["suffix_ns"]) is int and actual["suffix_ns"] >= 0, "suffix time")
        restoration_ns += actual["restore_ns"]
        suffix_ns += actual["suffix_ns"]
        decoded = sessions.decode_checkpoint(checkpoint["checkpoint_json"].encode("utf-8"),
            checkpoint["checkpoint_sha256"], checkpoint["binding"], expected_names=tuple(checkpoint["names"]))
        initial_equal = _same(actual["initial_state"], sessions.state_record(decoded.state))
        result = actual["result"]
        _exact_keys(result, ("operations", "snapshots", "stale", "work", "warm_raw_replay_bytes"), "suffix result")
        require([r["label"] for r in result["snapshots"]] == list(CUTS[index:])
                and [r["at"] for r in result["stale"]] == [label for label in CUTS[index + 1:] for _ in parent.FACTORS],
                "suffix stage/stale inventory")
        require(type(result["warm_raw_replay_bytes"]) is int and result["warm_raw_replay_bytes"] == 0
                and _same(result["work"], _expected_work(result["operations"], result["snapshots"])),
                "suffix observed work")
        complete = _complete_from_suffix(baseline, actual, actual["cut"])
        _validate_suffix(case, checkpoint, actual)
        numeric_checks += len(result["snapshots"])
        quality = _semantic_counts(case, result)
        semantic[case["stratum"]].update(quality)
        phases = ("replacement",) if index < 2 else ()
        accounting = _check_extractions(case, actual["extractions"], phases, result["operations"])
        tokens += accounting["tokens"]
        require(len(actual["foreign_owner_probes"]) == 2, "foreign owner inventory")
        for query, probe in zip(parent.FACTORS, actual["foreign_owner_probes"], strict=True):
            _exact_keys(probe, ("query", "status", "result", "trace", "bank_reads"), "foreign owner probe")
            require(type(probe["bank_reads"]) is int, "typed foreign probe count")
            ok = _same(probe, dict(query=query, status="WRONG_SESSION", result=None,
                                  trace=["freshness"], bank_reads=0))
            freshness &= ok
        equal = (initial_equal and _same(complete, baseline["result"])
                 and _same(actual["states"], baseline["states"][index:])
                 and _same(actual["initial_state"], baseline["states"][index]))
        all_equal &= equal
        key = (case["stratum"], actual["seed"], actual["stack"], case["language"], case["length"], actual["cut"])
        group = groups.setdefault(key, dict(stratum=key[0], seed=key[1], stack=key[2], language=key[3],
                                            length=key[4], cut=key[5], cases=0, identical=0))
        group["cases"] += 1; group["identical"] += int(equal)
        for name, count in quality.items():
            group["semantic_" + name] = group.get("semantic_" + name, 0) + count
        restored_work.append(result)
    expected = work_inventory(len(selected))
    _check_measured(resumed["measured_forwards"], expected["resume_text_forward_calls"], restored_work, restoration)
    status = (prepared["uninterrupted_reference_equal"] and prepared["serialized_states_equal"]
              and all_equal and freshness and zero_restore)
    checkpoint_bytes = sum(r["checkpoint_bytes"] for r in checkpoint_data["rows"])
    return dict(schema=SUMMARY_SCHEMA, experiment_id=EXPERIMENT_ID, stage=STAGE, revision=REVISION,
                scientific_status="PASS" if status else "FAIL", fidelity_only=True,
                sessions=prepared["sessions"], restore_cases=len(resumed["rows"]),
                uninterrupted_reference_equal=prepared["uninterrupted_reference_equal"],
                serialized_states_equal=prepared["serialized_states_equal"],
                all_restores_equal=bool(all_equal), freshness_guards_pass=bool(freshness),
                zero_restore_model_forwards=zero_restore, groups=list(groups.values()),
                semantic_quality=dict(prepared["semantic_quality"], resume_suffix=semantic),
                work=expected, producer_measured_forwards=components["measured_forwards"],
                resume_measured_forwards=resumed["measured_forwards"],
                restore_measured_forwards=restoration,
                producer_text_nonpadding_tokens=prepared["text_nonpadding_tokens"],
                resume_text_nonpadding_tokens=tokens, total_snapshot_payload_bytes=checkpoint_bytes,
                saved_verifier_numeric_descriptor_checks=prepared["numeric_descriptor_checks"] + numeric_checks,
                saved_verifier_checkpoint_aggregate_decodes=3 * len(checkpoint_data["rows"]),
                checkpoint_serialization_ns=sum(r["checkpoint_ns"] for r in checkpoint_data["rows"]),
                restore_ns=restoration_ns, suffix_ns=suffix_ns, producer_compute_seconds=components["compute_seconds"],
                resume_compute_seconds=resumed["compute_seconds"], timing_is_descriptive=True,
                snapshot_bytes_are_not_total_process_memory=True,
                storage=dict(_checkpoint_storage(checkpoint_data),
                    frozen_model_logical_tensor_bytes=_check_tensor_storage(components["model_tensor_storage"]),
                    model_storage_kind="sum of state_dict tensor elements; includes buffers; not allocator residency",
                    frozen_weight_file_bytes="recorded separately by protected native input inventory",
                    peak_ram_bytes="not_measured", peak_vram_bytes="not_measured",
                    raw_integrity_byte_reads="required; not instrumented as an I/O counter",
                    candidate_scan_count="not_measured; no long-history performance claim"),
                old_text_inference_calls_on_restore=restoration["text"]["calls"],
                new_training_steps=0, frozen_models_unchanged=True,
                gate_f_candidate=False, production_adoption=False)


def verify_outputs(folder, artifacts, *, fixture=None):
    """Saved verifier: current records/state algebra only, no model restore/forward."""
    require(type(artifacts) is list and [r["file"] for r in artifacts] == list(OUTPUTS), "ordered artifact inventory")
    require(_same(artifacts, inventory(folder)), "saved output hashes/sizes changed")
    plan, baseline, checkpoints, components, resumed, summary = [_read(folder, name) for name in OUTPUTS]
    require(_same(plan, _plan(fixture)), "saved verifier requires the full registered fixture by default")
    reconstructed = summarize(plan, baseline, checkpoints, components, resumed)
    require(_same(summary, reconstructed), "saved validation summary differs from reconstructed evidence")
    return reconstructed
