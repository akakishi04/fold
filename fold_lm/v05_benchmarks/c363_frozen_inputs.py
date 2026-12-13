"""Authenticated C363 inputs with no model, training or inference activation.

Native bytes are bounded and authenticated before decoding. The only native
inputs are the registered archive, C362 models inventory, and C362 receipt.
All returned FINAL states are immutable canonical bytes, not mutable aliases.
"""
from __future__ import annotations

import hashlib
import math
from pathlib import Path

import numpy as np

from . import c359_wikitext_data as c359
from . import c360_wikitext_data as c360
from . import c362_shared_basis_evidence as saved
from . import c363_frozen_contract as contract

require = contract.require
canonical_bytes = contract.canonical_bytes
digest = contract.digest
DIRECT_DEPENDENCY_PATHS = (
    "fold_lm/v05_benchmarks/c359_wikitext_data.py",
    "fold_lm/v05_benchmarks/c360_wikitext_data.py",
    "fold_lm/v05_benchmarks/c362_shared_basis_contract.py",
    "fold_lm/v05_benchmarks/c362_shared_basis_evidence.py",
    "fold_lm/v05_benchmarks/c363_frozen_contract.py",
)


def _configuration(configuration, fixture):
    c = dict(contract.native_configuration() if configuration is None else configuration)
    contract.validate_configuration(c)
    require(c["fixture"] is fixture, "explicit native/fixture input boundary")
    return c


def _read_authenticated(root, relative, size, sha256, role):
    path, path_text = saved._inside(root, Path(root) / relative)
    require(path.is_file() and not path.is_symlink(), "required regular input file: " + relative)
    require(path.stat().st_size == size, "input byte count: " + relative)
    raw = saved._bounded_bytes(path, size)
    require(len(raw) == size, "input byte count: " + relative)
    require(hashlib.sha256(raw).hexdigest() == sha256, "input SHA256: " + relative)
    return raw, dict(path=path_text, bytes=size, sha256=sha256, role=role)


def _native_documents(raw):
    """Rebuild the complete source and fix the last 28 ranked TEST articles."""
    source = c360._load_source(raw)
    require({key: len(value) for key, value in source.items()} ==
            {"TRAIN": 600, "DEV": 60, "TEST": 60}, "fixed source article populations")
    title_splits = {}
    for split in c360.SOURCE_SPLITS:
        for row in source[split]:
            title = row["title"]
            require(title not in title_splits or title_splits[title] == split,
                    "cross-split title duplicate")
            title_splits[title] = split
    source_audit = c359._audit_duplicates(source)
    ranked = sorted(source["TEST"], key=lambda row: (row["body_sha256"], row["id"]))
    ranked_ids = tuple(row["id"] for row in ranked)
    expected_ids = (contract.C359_OBSERVED_TEST_SOURCE_IDS +
                    contract.C360_OBSERVED_TEST_SOURCE_IDS + contract.SELECTED_TEST_SOURCE_IDS)
    require(ranked_ids == expected_ids and len(set(ranked_ids)) == 60,
            "exact prior exposure and remaining full-source TEST frontier")
    selected = []
    for row in ranked[contract.TEST_RANK_START:contract.TEST_RANK_STOP]:
        text = c359._utf8_prefix(row["text"].encode("utf-8"), contract.PREFIX_BYTES)
        text_bytes = text.encode("utf-8")
        selected.append(dict(id=f"C363/TEST/{row['source_ordinal']:04d}",
            source_id=row["id"], source_ordinal=row["source_ordinal"], source_split="TEST",
            body_bytes=row["body_bytes"], body_sha256=row["body_sha256"],
            prefix_limit=contract.PREFIX_BYTES, utf8_bytes=len(text_bytes),
            sha256=hashlib.sha256(text_bytes).hexdigest(), text=text))
    require(digest(selected) == contract.DOCUMENTS_SHA256, "fixed selected TEST document bytes")
    prior, _ = c360._select_documents(source)
    require(tuple(row["source_id"] for row in prior["TEST"]) ==
            contract.C360_OBSERVED_TEST_SOURCE_IDS, "exact C360 observed TEST inventory")
    prefix_audit = c359._audit_duplicates(
        dict(TRAIN=prior["TRAIN"], DEV=prior["DEV"], TEST=selected))
    exposure = dict(order="ascending full body SHA256, then source ID",
        rank_start=contract.TEST_RANK_START, rank_stop=contract.TEST_RANK_STOP,
        source_test_ranked_ids=list(ranked_ids),
        c359_observed_test_source_ids=list(contract.C359_OBSERVED_TEST_SOURCE_IDS),
        c360_c361_observed_test_source_ids=list(contract.C360_OBSERVED_TEST_SOURCE_IDS),
        c362_test_neural_evaluations=0, selected_source_ids=list(contract.SELECTED_TEST_SOURCE_IDS),
        selected_prior_overlap=0, prior_mechanical_parsing=True,
        claim="selected articles were not neurally evaluated by registered C359-C362 workflows",
        remaining_unscored_source_test_articles_after_this_run=0)
    return selected, exposure, dict(source=source_audit, selected_prefix=prefix_audit)


def _fixture_documents(rows):
    require(type(rows) is list and 0 < len(rows) <= 28, "bounded invented TEST document list")
    selected, ids = [], set()
    for row in rows:
        saved._fields(row, ("id", "text"), "invented document id/text fields")
        doc_id, text = row["id"], row["text"]
        require(type(doc_id) is str and 0 < len(doc_id) <= 128
                and "\n" not in doc_id and "\r" not in doc_id and doc_id not in ids,
                "unique nonempty invented document ID")
        require(type(text) is str and 0 < len(text.encode("utf-8")) <= contract.PREFIX_BYTES,
                "bounded nonempty invented UTF-8 text")
        ids.add(doc_id)
        raw = text.encode("utf-8")
        selected.append(dict(id=doc_id, text=text, utf8_bytes=len(raw),
                             sha256=hashlib.sha256(raw).hexdigest()))
    return selected


def build_dataset(root, *, fixture_documents=None, configuration=None):
    """Return fixed ordered TEST windows and metadata; perform no neural work."""
    fixture = fixture_documents is not None
    c = _configuration(configuration, fixture)
    if fixture:
        selected = _fixture_documents(fixture_documents)
        archive = None
        exposure = dict(invented_fixture=True, native_corpus_loaded=False)
        audits = None
    else:
        raw, archive = _read_authenticated(root, contract.ARCHIVE_PATH,
            contract.ARCHIVE_BYTES, contract.ARCHIVE_SHA256, "c363-fixed-archive")
        selected, exposure, audits = _native_documents(raw)
    windows = c360.make_windows(selected, seq_len=c["window"])
    labels, document_ids = saved._ordered_targets(windows, c["window"])
    counts = dict(articles=len(selected), bytes=sum(token < 256 for token in labels),
        eos=labels.count(contract.EOS), targets=len(labels), windows=len(windows),
        batches=math.ceil(len(windows) / c["batch_size"]))
    require(counts["bytes"] == sum(row["utf8_bytes"] for row in selected)
            and counts["eos"] == counts["articles"]
            and counts["targets"] == counts["bytes"] + counts["eos"],
            "each UTF-8 byte and one final EOS counted once")
    window_hash, label_hash = digest(windows), digest(labels)
    if not fixture:
        saved._same(counts, contract.native_counts(), "fixed native TEST counts")
        require(window_hash == contract.WINDOWS_SHA256 and label_hash == contract.LABELS_SHA256,
                "fixed native TEST window and target order")
    record = dict(schema="fold-c363-dataset-v1", test_fixture=fixture,
        archive=archive, exposure=exposure, duplicate_audits=audits,
        documents=[{key: value for key, value in row.items() if key != "text"} for row in selected],
        documents_sha256=digest(selected), counts=counts,
        windows_sha256=window_hash, labels_sha256=label_hash)
    return dict(record=record, binding=digest(record), windows=windows,
                labels=labels, document_ids=document_ids)


def _parse_models(raw, configuration, *, fixture):
    """Validate C362's exact writer ordering; return only canonical FINAL states."""
    c = _configuration(configuration, fixture)
    models = saved._decode_json(raw)
    saved._fields(models, ("schema", "test_fixture", "configuration", "records"),
                  "exact C362 model inventory fields")
    require(models["schema"] == "fold-c362-models-v1"
            and models["test_fixture"] is fixture, "native/fixture C362 model inventory")
    saved._same(models["configuration"], c, "parent model configuration")
    rows = models["records"]
    keys = [(seed, arm, "INITIAL") for seed in contract.SEEDS for arm in contract.ARMS]
    keys += [(seed, arm, "FINAL") for seed in contract.SEEDS for arm in contract.parent.fit_order(seed)]
    require(type(rows) is list and len(rows) == len(keys), "exact twelve INITIAL/FINAL records")
    arrays, records = {}, {}
    for row, expected in zip(rows, keys):
        saved._fields(row, ("seed", "arm", "stage", "state", "state_sha256"),
                      "exact parent owner state fields")
        require(type(row["seed"]) is int and (row["seed"], row["arm"], row["stage"]) == expected,
                "exact parent writer order and owner identity")
        require(row["state_sha256"] == digest(row["state"]), "parent state SHA256")
        arrays[expected] = saved._state(row["state"], row["arm"], c)
        records[expected] = row
    common = sorted(set(contract.shape_registry("dense", c)) & set(contract.shape_registry("shared", c)))
    for seed in contract.SEEDS:
        require(all(np.array_equal(arrays[seed, "dense", "INITIAL"][name],
                                   arrays[seed, "shared", "INITIAL"][name]) for name in common),
                "paired parent INITIAL common state")
        for arm in contract.ARMS:
            first, final = records[seed, arm, "INITIAL"], records[seed, arm, "FINAL"]
            require(first["state_sha256"] != final["state_sha256"], "parent FINAL differs from INITIAL")
            for token in (contract.PAD, contract.EOS):
                require(np.array_equal(arrays[seed, arm, "INITIAL"]["embedding.weight"][token],
                                       arrays[seed, arm, "FINAL"]["embedding.weight"][token]),
                        "unused parent PAD/EOS input rows unchanged")
    return {(seed, arm): canonical_bytes(records[seed, arm, "FINAL"]["state"])
            for seed in contract.SEEDS for arm in contract.ARMS}


def _parse_receipt(raw):
    receipt = saved._decode_json(raw)
    saved._fields(receipt, ("schema", "experiment_id", "revision", "invocation_head",
        "specification_sha256", "dataset_binding", "summary", "summary_sha256", "files",
        "work", "science_seconds"), "exact C362 science receipt fields")
    require(receipt["schema"] == "fold-c362-science-receipt-v1"
            and receipt["experiment_id"] == contract.parent.EXPERIMENT_ID
            and receipt["revision"] == contract.parent.REVISION
            and receipt["invocation_head"] == contract.PARENT_EXECUTION_HEAD
            and receipt["specification_sha256"] == digest(contract.parent.specification()),
            "accepted C362 receipt identity")
    summary = receipt["summary"]
    require(type(summary) is dict and receipt["summary_sha256"] == contract.PARENT_SUMMARY_SHA256
            and digest(summary) == contract.PARENT_SUMMARY_SHA256, "accepted C362 summary SHA256")
    require(summary["schema"] == "fold-c362-scientific-summary-v1"
            and summary["status"] == "PASS" and summary["scientific_execution_valid"] is True
            and summary["test_fixture"] is False and summary["test_neural_use"] is False,
            "accepted native C362 PASS without neural TEST")
    saved._same(summary["configuration"], contract.native_configuration(), "accepted parent configuration")
    for key in ("experiment_id", "revision", "invocation_head", "specification_sha256", "dataset_binding", "work"):
        saved._same(summary[key], receipt[key], "parent receipt/summary " + key)
    files = receipt["files"]
    require(type(files) is list and all(type(row) is dict for row in files), "parent receipt descriptors")
    model_files = [row for row in files if row.get("role") == "models"]
    saved._same(model_files, [dict(path=contract.PARENT_MODELS_PATH,
        bytes=contract.PARENT_MODELS_BYTES, sha256=contract.PARENT_MODELS_SHA256, role="models")],
        "receipt binds exact parent models bytes")
    return receipt


def load_parent(root, *, fixture_models=None, configuration=None):
    """Authenticate accepted C362 FINAL states; missing parents never trigger a fit."""
    fixture = fixture_models is not None
    c = _configuration(configuration, fixture)
    if fixture:
        require(type(fixture_models) is dict, "explicit invented model bundle")
        raw = canonical_bytes(fixture_models)
        require(0 < len(raw) <= contract.PARENT_MODELS_BYTES, "bounded invented model inventory")
        sources, identities, accepted_summary = [], None, None
    else:
        raw, models_source = _read_authenticated(root, contract.PARENT_MODELS_PATH,
            contract.PARENT_MODELS_BYTES, contract.PARENT_MODELS_SHA256, "c363-parent-models")
        receipt_raw, receipt_source = _read_authenticated(root, contract.PARENT_RECEIPT_PATH,
            contract.PARENT_RECEIPT_BYTES, contract.PARENT_RECEIPT_SHA256, "c363-parent-receipt")
        receipt = _parse_receipt(receipt_raw)
        sources = [models_source, receipt_source]
        identities, accepted_summary = contract.parent_identities(), receipt["summary_sha256"]
    states = _parse_models(raw, c, fixture=fixture)
    final_hashes = [dict(seed=seed, arm=arm, state_sha256=hashlib.sha256(states[seed, arm]).hexdigest())
                   for seed in contract.SEEDS for arm in contract.ARMS]
    record = dict(schema="fold-c363-parent-binding-v1", test_fixture=fixture,
        sources=sources, parent_identities=identities, configuration=c, parent_stage="FINAL",
        models_inventory_sha256=hashlib.sha256(raw).hexdigest(), accepted_summary_sha256=accepted_summary,
        final_state_hashes=final_hashes,
        writer_semantics=("invented shape-valid INITIAL/FINAL states; no training"
            if fixture else "INITIAL6 before fit; FINAL6 after 512 updates in fit_order; no checkpoints or refits"))
    return dict(record=record, binding=digest(record), states=states)
