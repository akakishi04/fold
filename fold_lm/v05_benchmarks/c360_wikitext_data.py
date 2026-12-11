"""Frozen C360 byte data with an unscored frontier beyond observed C359 TEST.

Only mechanical parsing, hashing and synthetic tests are permitted in authoring.
Import performs no I/O or model work. Corpus/cache contents remain local-only.
The accepted C359 helper module is immutable and is a direct source dependency.
"""

from __future__ import annotations

import io
from pathlib import Path
import re
import tempfile
import time
import urllib.request
import zipfile

from . import c359_wikitext_data as c359


SCHEMA = "fold-c360-wikitext-byte-data-v1"
DOCUMENTS_SCHEMA = "fold-c360-wikitext-documents-v1"
ARCHIVE_URL = c359.ARCHIVE_URL
ARCHIVE_BYTES = 4721645
ARCHIVE_SHA256 = "ef7edb566e3e2b2d31b29c1fdb0c89a4cc683597484c3dc2517919c615435a11"
EXPECTED_MANIFEST_SHA256 = "715268f2866d3e05183b160efb351e0edfcc375accdca2f02e249ed1d4770f21"
C359_MANIFEST_SHA256 = "18bd139d355dffcdb056805b3b7933e34d678df00f073d270562719e5ff230b3"
C359_EXCLUDED_TEST_SOURCE_IDS = (
    "WT2R1/TEST/0014", "WT2R1/TEST/0042", "WT2R1/TEST/0017", "WT2R1/TEST/0049",
    "WT2R1/TEST/0039", "WT2R1/TEST/0005", "WT2R1/TEST/0058", "WT2R1/TEST/0009",
    "WT2R1/TEST/0006", "WT2R1/TEST/0019", "WT2R1/TEST/0043", "WT2R1/TEST/0051",
    "WT2R1/TEST/0004", "WT2R1/TEST/0027", "WT2R1/TEST/0012", "WT2R1/TEST/0048",
)
SOURCE_MEMBERS = {key: dict(value) for key, value in c359.SOURCE_MEMBERS.items()}
SELECTION = {
    "TRAIN": {"count": 128, "max_utf8_bytes": 2048},
    "DEV": {"count": 16, "max_utf8_bytes": 512},
    "TEST": {"count": 16, "max_utf8_bytes": 512},
    "TRAIN_PROBE": {"count": 16, "max_utf8_bytes": 512},
}
SOURCE_SPLITS = ("TRAIN", "DEV", "TEST")
EVALUATION_SPLITS = ("TRAIN_PROBE", "DEV", "TEST")
PAD, BOS, EOS, IGNORE_INDEX = 256, 257, 258, -100
SEQUENCE_LENGTH = 128
JSON_LIMIT = 4 * 1024 * 1024
DIRECT_DEPENDENCY_PATHS = ("fold_lm/v05_benchmarks/c359_wikitext_data.py",)

# These accepted functions have invariant arguments/semantics. No accepted
# module globals are patched, including by C360's artificial fixture tests.
_require = c359._require
_sha = c359._sha
canonical_bytes = c359.canonical_bytes
_read_bounded = c359._read_bounded
_json_from_bytes = c359._json_from_bytes
_parse_documents = c359._parse_documents
_audit_duplicates = c359._audit_duplicates
_utf8_prefix = c359._utf8_prefix
_write_new = c359._write_new
_BoundedRedirects = c359._BoundedRedirects


def _validate_archive(raw: bytes) -> None:
    _require(len(raw) == ARCHIVE_BYTES, "Archive byte count mismatch")
    _require(_sha(raw) == ARCHIVE_SHA256, "Archive SHA256 mismatch")


def _selected(document: dict, collection: str, limit: int) -> dict:
    text = _utf8_prefix(document["text"].encode("utf-8"), limit)
    raw = text.encode("utf-8")
    return {"id": f"C360/{collection}/{document['source_ordinal']:04d}",
            "source_id": document["id"], "source_split": document["source_split"],
            "source_ordinal": document["source_ordinal"], "body_sha256": document["body_sha256"],
            "body_bytes": document["body_bytes"], "prefix_limit": limit,
            "utf8_bytes": len(raw), "sha256": _sha(raw), "text": text}


def make_windows(documents: list, seq_len: int = SEQUENCE_LENGTH) -> list[dict]:
    """Each target byte and final EOS occur once; every window resets state."""
    return c359.make_windows(documents, seq_len=seq_len)


def training_windows(prepared: dict) -> list[dict]:
    return make_windows(prepared["documents"]["TRAIN"])


def evaluation_windows(prepared: dict) -> dict[str, list[dict]]:
    return {split: make_windows(prepared["documents"][split]) for split in EVALUATION_SPLITS}


def _load_source(archive_raw: bytes) -> dict[str, list[dict]]:
    _validate_archive(archive_raw)
    source = {}
    with zipfile.ZipFile(io.BytesIO(archive_raw)) as archive:
        entries = archive.infolist()
        expected_names = {"wikitext-2-raw/", *(entry["name"] for entry in SOURCE_MEMBERS.values())}
        _require(len(entries) == len(expected_names) and {e.filename for e in entries} == expected_names,
                 "Unexpected or duplicate ZIP member")
        directory = archive.getinfo("wikitext-2-raw/")
        _require(directory.is_dir() and directory.file_size == 0, "Unexpected ZIP directory")
        for split in SOURCE_SPLITS:
            registered = SOURCE_MEMBERS[split]
            entry = archive.getinfo(registered["name"])
            _require(not entry.is_dir() and not entry.flag_bits & 1 and entry.file_size == registered["bytes"],
                     "ZIP member size/type mismatch")
            with archive.open(entry) as stream:
                raw = stream.read(registered["bytes"] + 1)
            _require(len(raw) == registered["bytes"] and _sha(raw) == registered["sha256"],
                     "ZIP member byte/hash mismatch")
            source[split] = _parse_documents(raw, split, registered["documents"])
    return source


def _select_documents(source: dict[str, list[dict]]) -> tuple[dict, dict]:
    ranked = {split: sorted(source[split], key=lambda row: (row["body_sha256"], row["id"]))
              for split in SOURCE_SPLITS}
    excluded = C359_EXCLUDED_TEST_SOURCE_IDS
    _require(bool(excluded) and len(set(excluded)) == len(excluded), "Invalid C359 TEST exclusion set")
    _require(tuple(row["id"] for row in ranked["TEST"][:len(excluded)]) == excluded,
             "C359 observed TEST does not match the registered full-source frontier")
    documents = {}
    for split in SOURCE_SPLITS:
        rule = SELECTION[split]
        offset = len(excluded) if split == "TEST" else 0
        _require(type(rule["count"]) is int and rule["count"] > 0, "Selection count must be positive")
        _require(len(ranked[split]) >= offset + rule["count"], "Insufficient source documents beyond frontier")
        documents[split] = [_selected(row, split, rule["max_utf8_bytes"])
                            for row in ranked[split][offset:offset + rule["count"]]]
    probe = SELECTION["TRAIN_PROBE"]
    _require(type(probe["count"]) is int and 0 < probe["count"] <= SELECTION["TRAIN"]["count"],
             "Probe exceeds selected TRAIN or is empty")
    _require(probe["max_utf8_bytes"] <= SELECTION["TRAIN"]["max_utf8_bytes"], "Probe prefix exceeds TRAIN")
    documents["TRAIN_PROBE"] = [_selected(row, "TRAIN_PROBE", probe["max_utf8_bytes"])
                                for row in ranked["TRAIN"][:probe["count"]]]
    selected_ids = [row["source_id"] for row in documents["TEST"]]
    _require(not set(selected_ids).intersection(excluded), "Observed C359 TEST leaked into C360 TEST")
    frontier = {
        "parent_experiment": "C359", "parent_manifest_sha256": C359_MANIFEST_SHA256,
        "observed_parent_test_source_ids": list(excluded),
        "source_test_ranked_ids": [row["id"] for row in ranked["TEST"]],
        "selected_test_rank_start": len(excluded),
        "selected_test_rank_stop": len(excluded) + SELECTION["TEST"]["count"],
        "selected_test_source_ids": selected_ids, "excluded_parent_test_overlap": 0,
        "pre_fit_observation": "mechanical parsing and hashing only; no neural TEST before all nine fits freeze",
    }
    return documents, frontier


def _source_metadata(row: dict) -> dict:
    # Titles remain transient duplicate-audit inputs. Neither titles nor bodies
    # are written into the manifest; corpus-bearing documents.json stays local.
    return {**{key: value for key, value in row.items() if key not in {"text", "title"}},
            "title_sha256": _sha(row["title"].encode("utf-8"))}


def _build_bundle(archive_raw: bytes) -> dict:
    source = _load_source(archive_raw)
    title_splits = {}
    for split in SOURCE_SPLITS:
        for document in source[split]:
            title = document["title"]
            _require(title not in title_splits or title_splits[title] == split, "Cross-split title duplicate")
            title_splits[title] = split
    source_audit = _audit_duplicates(source)
    documents, frontier = _select_documents(source)
    prefix_audit = _audit_duplicates(documents)
    document_bytes = canonical_bytes({"schema": DOCUMENTS_SCHEMA, "documents": documents})
    windows = {split: make_windows(documents[split]) for split in (*SOURCE_SPLITS, "TRAIN_PROBE")}
    manifest = {
        "schema": SCHEMA, "dataset": "WikiText-2 raw v1", "language": "English",
        "source_archive": {"url": ARCHIVE_URL, "bytes": ARCHIVE_BYTES, "sha256": ARCHIVE_SHA256,
                           "members": {key: dict(value) for key, value in SOURCE_MEMBERS.items()}},
        "provenance": {
            "dataset_card": c359.LICENSE_CARD_URL, "original_checksum_metadata": c359.SOURCE_CHECKSUM_URL,
            "paper": "https://arxiv.org/abs/1609.07843", "authors": "Wikipedia contributors; Merity et al. (2016)",
            "license_header_declarations": ["CC-BY-SA-3.0", "GFDL"],
            "license_body_declaration": "CC-BY-SA-4.0",
            "license_status": "Upstream card declarations conflict; no claim of complete license resolution",
            "redistribution": "Corpus/cache local-only; source attribution and conflict retained",
        },
        "processing": {
            "source_split_mapping": {"wiki.train.raw": "TRAIN", "wiki.valid.raw": "DEV", "wiki.test.raw": "TEST"},
            "article_boundary": "exact first-level title line, immediately preceded and followed by a blank line",
            "body_transform": "remove only the first title line; retain original UTF-8 LF body bytes",
            "selection_order": "ascending full body SHA256, then source ID; original splits preserved",
            "selection": {key: dict(value) for key, value in SELECTION.items()},
            "selection_rank_offsets": {"TRAIN": 0, "DEV": 0, "TEST": len(C359_EXCLUDED_TEST_SOURCE_IDS)},
            "probe_rule": "first selected TRAIN documents, shorter prefixes, distinct collection IDs",
            "prefix_transform": "first at most registered bytes, truncate only incomplete final UTF-8 codepoint",
            "duplicate_normalization": "ASCII lowercase and byte-whitespace collapse, audit only",
            "near_duplicate_rule": "ASCII [a-z0-9]+ token 5-gram sets; cross-split Jaccard or containment >=4/5 rejects",
            "probe_duplicate_rule": "TRAIN_PROBE intentionally aliases TRAIN; excluded from cross-split rejection",
            "tokens": {"byte_min": 0, "byte_max": 255, "PAD": PAD, "BOS": BOS, "EOS": EOS, "ignore_index": IGNORE_INDEX},
            "windows": {"sequence_length": SEQUENCE_LENGTH, "stride": SEQUENCE_LENGTH,
                        "state_reset": "every window", "padding": "none in data rows; model collator masks PAD",
                        "targets": "every selected UTF-8 byte plus one EOS per document, once per evaluation"},
        },
        "evaluation_roles": {
            "TRAIN_PROBE": "exposed diagnostic; first sixteen TRAIN articles",
            "DEV": "previously exposed C359 DEV; descriptive only; no model or hyperparameter selection",
            "TEST": "primary C360 holdout; excludes observed C359 TEST IDs; no neural use until all nine fits freeze",
        },
        "holdout_frontier": frontier,
        "source_documents": {split: [_source_metadata(row) for row in source[split]] for split in SOURCE_SPLITS},
        "duplicate_audits": {"source": source_audit, "selected_prefix": prefix_audit},
        "selected": {split: {"documents": len(documents[split]),
                             "utf8_bytes": sum(row["utf8_bytes"] for row in documents[split]),
                             "window_count": len(windows[split]),
                             "target_count": sum(len(row["targets"]) for row in windows[split]),
                             "window_sha256": _sha(canonical_bytes(windows[split])),
                             "document_ids": [row["id"] for row in documents[split]]}
                     for split in (*SOURCE_SPLITS, "TRAIN_PROBE")},
        "documents_file": {"name": "documents.json", "bytes": len(document_bytes), "sha256": _sha(document_bytes)},
    }
    _require(len(document_bytes) <= JSON_LIMIT and len(canonical_bytes(manifest)) <= JSON_LIMIT, "Prepared JSON exceeds budget")
    return {"manifest": manifest, "documents": documents}


def _check_frozen(manifest_raw: bytes) -> None:
    _require(re.fullmatch(r"[0-9a-f]{64}", EXPECTED_MANIFEST_SHA256) is not None, "Data manifest not frozen")
    _require(_sha(manifest_raw) == EXPECTED_MANIFEST_SHA256, "Prepared manifest differs from frozen registration")


def load_prepared(destination: Path, verify: bool = True) -> dict:
    """Hashes are mandatory; verify also rebuilds the full source/frontier."""
    _require(type(verify) is bool, "verify must be boolean")
    destination = Path(destination)
    _require(destination.is_dir() and not destination.is_symlink(), "Prepared cache is absent or not a regular directory")
    _require({entry.name for entry in destination.iterdir()} == {"archive.zip", "documents.json", "manifest.json"},
             "Incomplete or unexpected prepared cache; preserve it for inspection")
    archive_raw = _read_bounded(destination / "archive.zip", ARCHIVE_BYTES)
    _validate_archive(archive_raw)
    manifest_raw = _read_bounded(destination / "manifest.json", JSON_LIMIT)
    _check_frozen(manifest_raw)
    manifest = _json_from_bytes(manifest_raw)
    _require(manifest.get("schema") == SCHEMA, "Prepared manifest schema mismatch")
    documents_raw = _read_bounded(destination / "documents.json", JSON_LIMIT)
    registered = manifest["documents_file"]
    _require(len(documents_raw) == registered["bytes"] and _sha(documents_raw) == registered["sha256"],
             "Prepared documents byte/hash mismatch")
    document_file = _json_from_bytes(documents_raw)
    _require(document_file.get("schema") == DOCUMENTS_SCHEMA, "Prepared document schema mismatch")
    result = {"manifest": manifest, "documents": document_file["documents"]}
    if verify:
        rebuilt = _build_bundle(archive_raw)
        _require(canonical_bytes(rebuilt) == canonical_bytes(result), "Prepared corpus reconstruction mismatch")
    return result


def _download_archive() -> bytes:
    deadline = time.monotonic() + 120.0
    opener = urllib.request.build_opener(_BoundedRedirects())
    request = urllib.request.Request(ARCHIVE_URL, headers={"User-Agent": "FOLD-C360-data/1", "Accept-Encoding": "identity"})
    chunks, received = [], 0
    with opener.open(request, timeout=30) as response:
        _require(response.status == 200, "Dataset download did not return HTTP 200")
        declared = response.headers.get("Content-Length")
        _require(declared is None or int(declared) == ARCHIVE_BYTES, "Downloaded Content-Length differs from registration")
        while True:
            _require(time.monotonic() < deadline, "Dataset download total timeout")
            chunk = response.read(min(65536, ARCHIVE_BYTES + 1 - received))
            if not chunk:
                break
            chunks.append(chunk)
            received += len(chunk)
            _require(received <= ARCHIVE_BYTES, "Dataset download exceeds registered byte budget")
    raw = b"".join(chunks)
    _validate_archive(raw)
    return raw


def _reuse_c359_archive(destination: Path) -> bytes | None:
    parent = destination.parent / "c359-wikitext-byte-v1"
    if not parent.exists() and not parent.is_symlink():
        return None
    _require(parent.is_dir() and not parent.is_symlink(), "C359 reuse cache must be a regular directory")
    raw = _read_bounded(parent / "archive.zip", ARCHIVE_BYTES)
    _validate_archive(raw)
    return raw


def prepare_data(destination: Path, archive: Path | None = None, allow_download: bool = True) -> dict:
    """Verify or prepare atomically, reusing the exact sibling C359 archive first.

    Source/environment guards precede preparation; native scientific attempt
    reservation follows successful preparation. Existing caches are never fixed
    or overwritten. A bad explicit or discovered archive cannot trigger fallback.
    """
    _require(type(allow_download) is bool, "allow_download must be boolean")
    destination = Path(destination)
    supplied = None
    if archive is not None:
        supplied = _read_bounded(Path(archive), ARCHIVE_BYTES)
        _validate_archive(supplied)
    if destination.exists() or destination.is_symlink():
        return load_prepared(destination)
    if supplied is None:
        supplied = _reuse_c359_archive(destination)
    _require(supplied is not None or allow_download, "Cache absent and dataset download disabled")
    raw = supplied if supplied is not None else _download_archive()
    result = _build_bundle(raw)
    manifest_raw = canonical_bytes(result["manifest"])
    _check_frozen(manifest_raw)
    documents_raw = canonical_bytes({"schema": DOCUMENTS_SCHEMA, "documents": result["documents"]})
    destination.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=f".{destination.name}.preparing-", dir=destination.parent))
    # Retain failed staging directories for inspection; publish all files together.
    _write_new(staging / "archive.zip", raw)
    _write_new(staging / "documents.json", documents_raw)
    _write_new(staging / "manifest.json", manifest_raw)
    load_prepared(staging, verify=False)
    _require(not destination.exists() and not destination.is_symlink(), "Cache appeared during preparation; staging retained")
    staging.rename(destination)
    return result
