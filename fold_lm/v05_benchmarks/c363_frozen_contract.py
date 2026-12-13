"""Pure C363 contract for one fixed-parent, previously unscored TEST pass.

Import performs no file access, corpus parsing, model construction or Torch
import. C362's accepted model identity and parameter registry are unchanged.
"""
from __future__ import annotations

from . import c362_shared_basis_contract as parent

require = parent.require
canonical_bytes = parent.canonical_bytes
digest = parent.digest
shape_registry = parent.shape_registry
native_configuration = parent.native_configuration
validate_configuration = parent.validate_configuration
parameter_count = parent.parameter_count
ARMS, SEEDS = parent.ARMS, parent.SEEDS
VOCAB, PAD, BOS, EOS, IGNORE = parent.VOCAB, parent.PAD, parent.BOS, parent.EOS, parent.IGNORE
WIDTH, WINDOW, BATCH_SIZE, RANK = parent.WIDTH, parent.WINDOW, parent.BATCH_SIZE, parent.RANK
ROUTES = parent.ROUTES
REPLAY_TOLERANCE = parent.REPLAY_TOLERANCE

EXPERIMENT_ID = "C363-v5f-frozen-shared-basis-unscored-test"
STAGE = "V5-F-FROZEN-SHARED-BASIS-TEST"
REVISION = "C363-R0"
SPLITS = ("TEST",)
STAGES = ("PRIMARY", "REPLAY")
MAX_SCIENCE_BYTES = 768 * 1024 * 1024
MAX_PUBLIC_SUMMARY_BYTES = 1024 * 1024
QUALITY_RATIO_MAX = 1.01
TEST_RANK_START, TEST_RANK_STOP, PREFIX_BYTES = 32, 60, 512

SOURCE_ANCHOR = "6c308c1a339c86028aec97a2543109b250b02f9d"
PARENT_ACCEPTANCE_HEAD = SOURCE_ANCHOR
PARENT_EXECUTION_HEAD = "084e25ccf46c39ec4bec99316f7d835a34e78e52"
PARENT_REVIEWED_HEAD = "46afb3d9958dbf41299978845b19293867b081ca"
PARENT_PUBLICATION_HEAD = "1a3427aa60d3db633cc3fbeff96db53a76200374"
PARENT_DIRECTORY = "runs/c362-shared-basis-byte-pilot-28b27c44fccd4fc28ee92c11bc856714/science"
PARENT_MODELS_PATH = PARENT_DIRECTORY + "/models.json"
PARENT_MODELS_BYTES = 25255880
PARENT_MODELS_SHA256 = "eb9ae2073011c41f40f5f1d95197359b0698053a67f9b26260dd9982f1e1daac"
PARENT_RECEIPT_PATH = PARENT_DIRECTORY + "/receipt.json"
PARENT_RECEIPT_BYTES = 162903
PARENT_RECEIPT_SHA256 = "709c9b988f6e9917b9eba931325eef020a75ca1bef3c143b317a1cb69900a1bd"
PARENT_SUMMARY_SHA256 = "111549465332e0ef908d21c12b8a66941ef2ab481981372db23e6b4d3a74557a"

ARCHIVE_PATH = "data/c360-wikitext-byte-v1/archive.zip"
ARCHIVE_BYTES = 4721645
ARCHIVE_SHA256 = "ef7edb566e3e2b2d31b29c1fdb0c89a4cc683597484c3dc2517919c615435a11"
ARCHIVE_URL = ("https://huggingface.co/datasets/ggml-org/ci/resolve/"
               "927b3642933080f1b0e811e2f916e14c292992f9/wikitext-2-raw-v1.zip")
C360_MANIFEST_SHA256 = "715268f2866d3e05183b160efb351e0edfcc375accdca2f02e249ed1d4770f21"
C359_OBSERVED_TEST_SOURCE_IDS = tuple("WT2R1/TEST/" + suffix for suffix in (
    "0014", "0042", "0017", "0049", "0039", "0005", "0058", "0009",
    "0006", "0019", "0043", "0051", "0004", "0027", "0012", "0048"))
C360_OBSERVED_TEST_SOURCE_IDS = tuple("WT2R1/TEST/" + suffix for suffix in (
    "0035", "0026", "0024", "0000", "0029", "0007", "0036", "0015",
    "0054", "0011", "0056", "0003", "0038", "0025", "0016", "0046"))
SELECTED_TEST_SOURCE_IDS = tuple("WT2R1/TEST/" + suffix for suffix in (
    "0031", "0021", "0023", "0010", "0022", "0008", "0030", "0041",
    "0013", "0052", "0034", "0050", "0032", "0040", "0057", "0059",
    "0045", "0044", "0001", "0047", "0018", "0020", "0037", "0053",
    "0055", "0028", "0002", "0033"))
DOCUMENTS_SHA256 = "73b7d9b0c4bdd121d5d8702894913c27800b1de4305def409f735a9ce68b86fa"
WINDOWS_SHA256 = "09af45f8e8d9a95b5fe6891f33b48df9f7eb05ee5606e7b4a597427402b9aede"
LABELS_SHA256 = "cd2616eaee8b37babe08b5c2541bdc2c83a9aa20885b72223aa20564fee28847"
DIRECT_DEPENDENCY_PATHS = ("fold_lm/v05_benchmarks/c362_shared_basis_contract.py",)


def native_counts():
    return dict(articles=28, bytes=14336, eos=28, targets=14364, windows=140, batches=18)


def native_work():
    return dict(model_constructions=12, parent_model_restores=12, unique_parent_models=6,
                optimizer_constructions=0, backward_calls=0, optimizer_updates=0,
                training_forwards=0, evaluation_forwards=216, neural_forwards=216,
                core_calls=432, memory_sessions_executed=0)


def parent_identities():
    return dict(experiment_id=parent.EXPERIMENT_ID, revision=parent.REVISION,
                execution_head=PARENT_EXECUTION_HEAD, reviewed_head=PARENT_REVIEWED_HEAD,
                publication_head=PARENT_PUBLICATION_HEAD, acceptance_head=PARENT_ACCEPTANCE_HEAD,
                summary_sha256=PARENT_SUMMARY_SHA256)


def specification():
    return dict(schema="fold-c363-scientific-specification-v1", experiment_id=EXPERIMENT_ID,
        stage=STAGE, revision=REVISION, source_anchor=SOURCE_ANCHOR,
        purpose="frozen C362 FINAL quality on every remaining unscored TEST article",
        configuration=native_configuration(), arms=list(ARMS), seeds=list(SEEDS),
        owner_stages=list(STAGES), evaluation_splits=list(SPLITS),
        parent=parent_identities(), parent_stage="FINAL", additional_fit=False,
        arithmetic="materialized", precision="float64", device="cpu", routes=list(ROUTES),
        archive=dict(path=ARCHIVE_PATH, bytes=ARCHIVE_BYTES, sha256=ARCHIVE_SHA256),
        parent_models=dict(path=PARENT_MODELS_PATH, bytes=PARENT_MODELS_BYTES,
                           sha256=PARENT_MODELS_SHA256),
        parent_receipt=dict(path=PARENT_RECEIPT_PATH, bytes=PARENT_RECEIPT_BYTES,
                            sha256=PARENT_RECEIPT_SHA256),
        selection=dict(order="ascending full body SHA256, then source ID", rank_start=TEST_RANK_START,
                       rank_stop=TEST_RANK_STOP, prefix_utf8_bytes=PREFIX_BYTES,
                       selected_source_ids=list(SELECTED_TEST_SOURCE_IDS),
                       excluded_c359_source_ids=list(C359_OBSERVED_TEST_SOURCE_IDS),
                       excluded_c360_source_ids=list(C360_OBSERVED_TEST_SOURCE_IDS)),
        counts=native_counts(), documents_sha256=DOCUMENTS_SHA256,
        windows_sha256=WINDOWS_SHA256, labels_sha256=LABELS_SHA256, work=native_work(),
        model_constructions=12, parent_model_restores=12, unique_parent_models=6,
        neural_forwards=216, core_calls=432, batches_per_owner=18,
        raw_logit_files=12, raw_logit_bytes=357146496,
        saved_replay_tolerance=REPLAY_TOLERANCE, replay_argmax_flips=0,
        gate=dict(pooled_shared_primary_test_byte_nll_ratio_max=QUALITY_RATIO_MAX),
        reporting="every seed, arm and article; byte/EOS metrics separate; timing descriptive",
        exposure="mechanically parsed before registration; not neurally evaluated by registered C359-C362 workflows",
        scope="bounded fixed-parent unseen-article evaluation; not statistical noninferiority, general language quality or production adoption",
        max_science_bytes=MAX_SCIENCE_BYTES, max_public_summary_bytes=MAX_PUBLIC_SUMMARY_BYTES,
        automatic_retry=False, extra_seeds_or_steps=False, new_model_selection=False,
        gemm_evaluation=False, gate_f_candidate=False, production_adoption=False)


def specification_sha256():
    return digest(specification())
