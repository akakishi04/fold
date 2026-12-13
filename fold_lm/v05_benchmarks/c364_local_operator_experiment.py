"""Finite C364 fitting, self-fed whole-task evaluation, and saved evidence.

Only explicit run() starts native science. run_fixture() uses a different,
fixed invented population and cannot yield native evidence. No import work.
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import re
import sys
import time

import numpy as np
import torch

from fold_lm.v05 import local_operator_consolidation as models
from . import c364_factor_graph as graph
from . import c364_local_operator_contract as contract
from . import c364_operator_data as data
from . import c364_local_operator_evidence as evidence

require = contract.require


def model_class():
    return models.BoundaryOperator


def specification():
    return contract.specification()


def _inside(root, folder):
    root, folder = Path(root).absolute(), Path(folder).absolute()
    relative = folder.relative_to(root)
    require(relative.parts and all(part not in (".", "..") for part in relative.parts),
            "science output inside root")
    cursor = root
    for part in (None,) + relative.parts:
        cursor = cursor if part is None else cursor / part
        require(not cursor.is_symlink() and not (hasattr(cursor, "is_junction") and cursor.is_junction()),
                "no linked output ancestry")
    require(not folder.exists() or (folder.is_dir() and not any(folder.iterdir())),
            "exclusive fresh output; no automatic retry")
    folder.mkdir(parents=True, exist_ok=True)
    return root, folder


def _descriptor(root, path, role):
    require(path.is_file() and not path.is_symlink(), "regular output file")
    raw = path.read_bytes()
    return dict(path=path.relative_to(root).as_posix(), bytes=len(raw),
                sha256=hashlib.sha256(raw).hexdigest(), role=role)


def _write_json(root, path, value, role):
    raw = contract.canonical_bytes(value)
    require(len(raw) <= contract.MAX_SCIENCE_BYTES, "bounded individual output")
    with path.open("xb") as stream:
        require(stream.write(raw) == len(raw), "complete JSON write")
        stream.flush()
        os.fsync(stream.fileno())
    result = _descriptor(root, path, role)
    require(result["sha256"] == hashlib.sha256(raw).hexdigest(), "saved JSON identity")
    return result


def _peak_rss():
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes
        class Counters(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD)] + [
                (name, ctypes.c_size_t) for name in (
                    "PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage",
                    "QuotaPagedPoolUsage", "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage",
                    "PagefileUsage", "PeakPagefileUsage")]
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.GetCurrentProcess.argtypes = ()
        kernel.GetCurrentProcess.restype = wintypes.HANDLE
        read = ctypes.WinDLL("psapi", use_last_error=True).GetProcessMemoryInfo
        read.argtypes = (wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD)
        read.restype = wintypes.BOOL
        value = Counters()
        value.cb = ctypes.sizeof(value)
        if not read(kernel.GetCurrentProcess(), ctypes.byref(value), value.cb):
            raise OSError(ctypes.get_last_error(), "GetProcessMemoryInfo")
        result, source = int(value.PeakWorkingSetSize), "Windows process-lifetime PeakWorkingSetSize"
    else:
        import resource
        result = int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
        result *= 1 if sys.platform == "darwin" else 1024
        source = "getrusage process-lifetime ru_maxrss"
    require(result > 0, "observed positive process peak RSS")
    return result, source


def _envelope(name, config, head, binding):
    return dict(schema=f"fold-c364-{name}-v1", configuration=config,
                invocation_head=head, specification_sha256=contract.digest(specification()),
                dataset_binding=binding)


def loss_tensor(prediction, target, outer):
    log_p = torch.log_softmax(target + outer, dim=1)
    log_q = torch.log_softmax(prediction + outer, dim=1)
    return torch.mean((prediction - target).square()) + 0.25 * torch.mean(
        torch.sum(log_p.exp() * (log_p - log_q), dim=1))


def _dev(owner, dataset, cfg, counters):
    started = time.perf_counter()
    owner.eval()
    chunks = []
    with torch.no_grad():
        for begin in range(0, cfg["dev_count"], cfg["batch_size"]):
            values = dataset["dev_x"][begin:begin + cfg["batch_size"]]
            chunks.append(owner(torch.from_numpy(values)).detach().numpy().copy())
            counters["evaluation_forwards"] += 1
    outputs = np.concatenate(chunks, axis=0)
    value = evidence.dev_loss(outputs, dataset["dev_y"], dataset["dev_outer"])
    return outputs.tolist(), value, time.perf_counter() - started


def execute_case(case, *, seed, arm, stage, owner=None, counters=None):
    """One full task. Only its own preceding output feeds a subsequent call.

    The timed interval includes copying/canonical ports, dispatch, all actual
    factor computations, insertion, and the retained-variable final query.
    No detached scoring oracle executes inside this interval.
    """
    wall, cpu = time.perf_counter(), time.process_time()
    require(arm == "exact" or (owner is not None and owner.arm == arm and owner.seed == seed),
            "complete task has the registered owner")
    outputs, previous = [], None
    neural_calls = exact_calls = 0
    for step in range(case["depth"]):
        local = np.array(case["features"][step:step + 1], dtype=np.float64, copy=True)
        if previous is not None:
            local[:, graph.INCOMING_SLICE] = graph.permute_boundary_table(
                previous, case["permutations"][step - 1])
        if arm != "exact" and case["motif"] == owner.motif:
            require(not owner.training and not torch.is_grad_enabled(), "explicit frozen task evaluation")
            previous = owner(torch.from_numpy(local)).detach().numpy().copy()
            neural_calls += 1
            if counters is not None:
                counters["evaluation_forwards"] += 1
        else:
            previous = graph.exact_log_boundary(case["motif"], local)
            exact_calls += 1
        require(previous.shape == (1, 8) and np.isfinite(previous).all(), "complete finite boundary")
        outputs.append(previous[0].tolist())
    final = data.finalize(previous[0], case["outer"])
    wall_seconds, cpu_seconds = time.perf_counter() - wall, time.process_time() - cpu
    return dict(seed=seed, arm=arm, stage=stage, case_id=case["id"], outputs=outputs,
                **final, wall_seconds=wall_seconds, cpu_seconds=cpu_seconds,
                neural_calls=neural_calls, exact_calls=exact_calls)


def evaluate_matched(dataset, seed, seed_index, owners, records, counters, emit=None):
    """Measure each complete task in rotating, adjacent arm order after fitting.

    Each primary case is run once by exact, tied FINAL and dedicated FINAL.
    Rotating their positions by case and seed prevents always measuring exact
    before fitting and neural arms immediately after their own training. The
    replay pass also rotates the two arms, independently of the primary pass.
    Ordering, progress reports and detached evidence checks remain outside
    execute_case's common complete-task timer.
    """
    require(type(seed_index) is int and seed_index >= 0, "nonnegative seed position")
    phases = (
        ("PRIMARY", (("exact", "REFERENCE", None), ("tied", "FINAL", "TRAINED"),
                     ("dedicated", "FINAL", "TRAINED"))),
        ("REPLAY", (("tied", "REPLAY", "REPLAY"), ("dedicated", "REPLAY", "REPLAY"))),
    )
    for arm in contract.ARMS:
        for role in ("TRAINED", "REPLAY"):
            require((seed, arm, role) in owners and not owners[seed, arm, role].training,
                    "all matched owners constructed, fitted/restored, and frozen")
    with torch.no_grad():
        for phase, base_order in phases:
            group = None
            for case_index, case in enumerate(dataset["cases"]):
                next_group = (case["split"], case["motif"], case["depth"], case["template"])
                if next_group != group:
                    if group is not None and emit:
                        emit("c364_task_group_complete", dict(seed=seed, phase=phase, group=list(group)))
                    group = next_group
                offset = (case_index + seed_index) % len(base_order)
                for arm, stage, role in base_order[offset:] + base_order[:offset]:
                    owner = None if role is None else owners[seed, arm, role]
                    records.append(execute_case(case, seed=seed, arm=arm, stage=stage,
                                                owner=owner, counters=counters))
            if group is not None and emit:
                emit("c364_task_group_complete", dict(seed=seed, phase=phase, group=list(group)))


def _run(root, folder, head, cfg, emit=None):
    started = time.perf_counter()
    config = contract.validate_configuration(dict(cfg))
    require(type(head) is str and re.fullmatch(r"[0-9a-f]{40}", head), "full source HEAD")
    require(torch.get_num_threads() == 2 and torch.are_deterministic_algorithms_enabled()
            and torch.get_default_dtype() == torch.float32, "qualified deterministic CPU arithmetic")
    require(emit is None or callable(emit), "progress callback")
    root, folder = _inside(root, folder)
    dataset = data.build_dataset(config)
    binding = dataset["binding"]
    payloads = dict(dataset=dataset["record"],
                    models=dict(_envelope("models", config, head, binding), owners=[]),
                    training=dict(_envelope("training", config, head, binding), records=[]),
                    evaluations=dict(_envelope("evaluations", config, head, binding), records=[]))
    if emit:
        emit("c364_dataset_ready", dict(binding=binding, selected_motif=dataset["selected_motif"],
            train_examples=config["train_count"], dev_examples=config["dev_count"],
            complete_tasks=len(dataset["cases"]), fixture=config["fixture"]))
    counters = {key: 0 for key in contract.expected_work(config)}
    retained, final_states = {}, {}
    train_tensors = [torch.from_numpy(dataset[key]) for key in ("train_x", "train_y", "train_outer")]
    for plan in contract.owner_plan(config):
        seed, arm, role = plan["seed"], plan["arm"], plan["role"]
        tick = time.perf_counter()
        owner = models.BoundaryOperator(seed, arm, plan["motif"], role=role,
                                        configuration={"fixture": config["fixture"]})
        construction_seconds = time.perf_counter() - tick
        counters["model_constructions"] += 1
        retained[(seed, arm, role)] = owner
        load_seconds = state_capture_seconds = 0.0
        if role == "TRAINED":
            tick = time.perf_counter()
            initial_hash = contract.digest(models.state_record(owner))
            state_capture_seconds += time.perf_counter() - tick
            initial_outputs, initial_loss, initial_seconds = _dev(owner, dataset, config, counters)
            tick = time.perf_counter()
            optimizer = torch.optim.Adam(owner.parameters(), lr=contract.LR, foreach=False)
            counters["optimizer_constructions"] += 1
            owner.train()
            losses, schedule = [], []
            for step in range(1, config["steps"] + 1):
                indices = contract.sample_indices(seed, step, config["train_count"], config["batch_size"])
                schedule.append(indices)
                inputs, targets, outer = [tensor[indices] for tensor in train_tensors]
                optimizer.zero_grad(set_to_none=True)
                prediction = owner(inputs)
                counters["training_forwards"] += 1
                loss = loss_tensor(prediction, targets, outer)
                require(bool(torch.isfinite(loss)), "finite scientific training loss")
                loss.backward()
                counters["backward_calls"] += 1
                optimizer.step()
                counters["optimizer_updates"] += 1
                losses.append(float(loss.detach()))
                if emit and (step == 1 or step % 256 == 0 or step == config["steps"]):
                    emit("c364_training_progress", dict(seed=seed, arm=arm, update=step,
                                                        total=config["steps"], loss=losses[-1]))
            training_seconds = time.perf_counter() - tick
            final_outputs, final_loss, final_seconds = _dev(owner, dataset, config, counters)
            tick = time.perf_counter()
            state = models.state_record(owner)
            state_hash = contract.digest(state)
            state_capture_seconds += time.perf_counter() - tick
            require(state_hash != initial_hash, "training changes actual parameters")
            final_states[(seed, arm)] = state
            payloads["training"]["records"].append(dict(seed=seed, arm=arm, motif=owner.motif,
                initial_state_sha256=initial_hash, final_state_sha256=state_hash,
                initial_dev_outputs=initial_outputs, final_dev_outputs=final_outputs,
                initial_dev_loss=initial_loss, final_dev_loss=final_loss, losses=losses,
                batch_schedule_sha256=contract.digest(schedule), updates=config["steps"],
                training_seconds=training_seconds, initial_dev_seconds=initial_seconds,
                final_dev_seconds=final_seconds))
        else:
            tick = time.perf_counter()
            models.load_state(owner, final_states[(seed, arm)])
            load_seconds = time.perf_counter() - tick
            tick = time.perf_counter()
            state = models.state_record(owner)
            state_hash = contract.digest(state)
            state_capture_seconds += time.perf_counter() - tick
            require(state == final_states[(seed, arm)], "exact FINAL state restored to fresh owner")
        owner.eval()
        before_eval = state_hash
        payloads["models"]["owners"].append(dict(seed=seed, arm=arm, motif=owner.motif, role=role,
            parameters=sum(p.numel() for p in owner.parameters()), state=state,
            state_sha256=state_hash, before_evaluation_sha256=before_eval,
            after_evaluation_sha256=None, construction_seconds=construction_seconds,
            load_seconds=load_seconds, state_capture_seconds=state_capture_seconds))
    # No timed complete-task evaluation occurs until every TRAINED/REPLAY
    # owner is ready. Model construction order and every registered count stay
    # unchanged; only the complete-task timing schedule is balanced.
    for seed_index, seed in enumerate(config["seeds"]):
        evaluate_matched(dataset, seed, seed_index, retained,
                         payloads["evaluations"]["records"], counters, emit=emit)
    for row in payloads["models"]["owners"]:
        owner = retained[row["seed"], row["arm"], row["role"]]
        tick = time.perf_counter()
        after_eval = contract.digest(models.state_record(owner))
        row["state_capture_seconds"] += time.perf_counter() - tick
        require(row["before_evaluation_sha256"] == after_eval,
                "whole-task evaluation keeps learned weights unchanged")
        row["after_evaluation_sha256"] = after_eval
    counters["neural_forwards"] = counters["training_forwards"] + counters["evaluation_forwards"]
    require(counters == contract.expected_work(config), "complete actual scientific work")
    peak, rss_source = _peak_rss()
    payloads["resources"] = dict(_envelope("resources", config, head, binding),
        preparation=dataset["preparation_seconds"], validation_seconds=0.0,
        process_peak_rss_bytes=peak, rss_source=rss_source,
        producer_seconds=time.perf_counter() - started, gpu_execution=False)
    tick = time.perf_counter()
    evidence.analyze_payloads(payloads, dataset, head)
    payloads["resources"]["validation_seconds"] = time.perf_counter() - tick
    peak, rss_source = _peak_rss()
    payloads["resources"]["process_peak_rss_bytes"] = peak
    payloads["resources"]["rss_source"] = (rss_source + "; sampled after fitting, evaluation, and first "
        "independent analysis; excludes later serialization and verification")
    payloads["resources"]["producer_seconds"] = time.perf_counter() - started
    summary = evidence.analyze_payloads(payloads, dataset, head)
    require(summary["work"] == counters, "independently reconstructed scientific work")
    descriptors = []
    for name in ("dataset", "models", "training", "evaluations", "resources"):
        descriptors.append(_write_json(root, folder / (name + ".json"), payloads[name], name))
    manifest = dict(schema="fold-c364-artifact-manifest-v1", invocation_head=head,
        specification_sha256=contract.digest(specification()), test_fixture=config["fixture"], files=descriptors)
    descriptors.append(_write_json(root, folder / "artifact-manifest.json", manifest, "artifact-manifest"))
    require(len(contract.canonical_bytes(summary)) <= contract.MAX_PUBLIC_SUMMARY_BYTES, "bounded public summary")
    descriptors.append(_write_json(root, folder / "summary.json", summary, "summary"))
    require([Path(row["path"]).name for row in descriptors] == list(contract.science_file_names()),
            "registered complete payload order")
    receipt = dict(schema="fold-c364-science-receipt-v1", experiment_id=contract.EXPERIMENT_ID,
        revision=contract.REVISION, invocation_head=head,
        specification_sha256=contract.digest(specification()), dataset_binding=binding,
        summary=summary, summary_sha256=contract.digest(summary), files=descriptors,
        work=counters, science_seconds=time.perf_counter() - started)
    _write_json(root, folder / "receipt.json", receipt, "receipt")
    total = sum(path.stat().st_size for path in folder.iterdir())
    require(total <= contract.MAX_SCIENCE_BYTES, "complete science directory byte cap")
    if config["fixture"]:
        checked = evidence.verify_fixture_outputs(root, folder, head)
    else:
        checked = evidence.verify_outputs(root, folder, head)
    require(checked == summary, "producer saved-file independent reconstruction")
    if emit:
        emit("c364_scientific_summary", summary)
        emit("c364_science_elapsed_seconds", time.perf_counter() - started)
    return receipt


def run(root, folder, head):
    require(sys.platform == "win32", "native C364 is Windows only; use explicit invented fixture")
    return _run(root, folder, head, contract.native_configuration(), emit=lambda k, v:
                print(k + " = " + contract.canonical_bytes(v).decode().rstrip(), flush=True))


def run_fixture(root, folder, head, emit=None):
    return _run(root, folder, head, contract.fixture_configuration(), emit=emit)
