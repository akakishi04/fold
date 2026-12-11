"""Frozen, bounded WikiText-2 byte data for the C359 learnability question.

Importing this module performs no I/O, download, model construction or learning.
Raw corpus bytes stay outside Git. Test fixtures must replace the whole corpus.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
from pathlib import Path
import re
import tempfile
import time
import urllib.parse
import urllib.request
import zipfile


SCHEMA = "fold-c359-wikitext-byte-data-v1"
DOCUMENTS_SCHEMA = "fold-c359-wikitext-documents-v1"
ARCHIVE_URL = (
    "https://huggingface.co/datasets/ggml-org/ci/resolve/"
    "927b3642933080f1b0e811e2f916e14c292992f9/wikitext-2-raw-v1.zip"
)
ARCHIVE_BYTES = 4721645
ARCHIVE_SHA256 = "ef7edb566e3e2b2d31b29c1fdb0c89a4cc683597484c3dc2517919c615435a11"
EXPECTED_MANIFEST_SHA256 = "18bd139d355dffcdb056805b3b7933e34d678df00f073d270562719e5ff230b3"
SOURCE_MEMBERS = {
    "TRAIN": {
        "name": "wikitext-2-raw/wiki.train.raw", "bytes": 10940747,
        "sha256": "6707892fa3788b5ab9ed78ab5ff37d9fe825f6011a2ad4fcd6a6d467f0e7da57",
        "documents": 600,
    },
    "DEV": {
        "name": "wikitext-2-raw/wiki.valid.raw", "bytes": 1146846,
        "sha256": "4cd0f6876d07a413aa911261ff6d363c72d757d47f0fdd6015702014c89cb9c7",
        "documents": 60,
    },
    "TEST": {
        "name": "wikitext-2-raw/wiki.test.raw", "bytes": 1290590,
        "sha256": "173c87a53759e0201f33e0ccf978e510c2042d7f2cb78229d9a50d79b9e7dd08",
        "documents": 60,
    },
}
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
LICENSE_CARD_URL = (
    "https://huggingface.co/datasets/Salesforce/wikitext/blob/"
    "b08601e04326c79dfdd32d625aee71d232d685c3/README.md"
)
SOURCE_CHECKSUM_URL = (
    "https://huggingface.co/datasets/Salesforce/wikitext/blob/"
    "c8a1c90b2b6554c017d92ca208fc0c03460685be/dataset_infos.json"
)


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def _sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def canonical_bytes(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True,
                       separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")


def _read_bounded(path: Path, limit: int) -> bytes:
    _require(path.is_file() and not path.is_symlink(), "Expected a regular cache/source file")
    _require(path.stat().st_size <= limit, "File exceeds the registered byte limit")
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    _require(len(raw) <= limit, "File grew beyond the registered byte limit")
    return raw


def _unique_object(pairs: list) -> dict:
    result = {}
    for key, value in pairs:
        _require(key not in result, "Duplicate JSON object key")
        result[key] = value
    return result


def _json_from_bytes(raw: bytes) -> dict:
    value = json.loads(raw.decode("utf-8", errors="strict"), object_pairs_hook=_unique_object,
                       parse_constant=lambda _: (_ for _ in ()).throw(ValueError("Nonfinite JSON")))
    _require(type(value) is dict and canonical_bytes(value) == raw, "Noncanonical JSON cache")
    return value


def _validate_archive(raw: bytes) -> None:
    _require(len(raw) == ARCHIVE_BYTES, "Archive byte count mismatch")
    _require(_sha(raw) == ARCHIVE_SHA256, "Archive SHA256 mismatch")


def _parse_documents(raw: bytes, split: str, expected_count: int) -> list[dict]:
    raw.decode("utf-8", errors="strict")
    _require(b"\r" not in raw and not raw.startswith(b"\xef\xbb\xbf"), "Expected source UTF-8/LF without BOM")
    lines = raw.splitlines(keepends=True)
    headings = []
    for index, line in enumerate(lines):
        match = re.fullmatch(rb" = ([^=\n]+) = \n", line)
        before = index == 0 or not lines[index - 1].strip()
        after = index + 1 == len(lines) or not lines[index + 1].strip()
        if match and before and after:
            headings.append((index, match.group(1)))
    _require(len(headings) == expected_count, "Article boundary count mismatch")
    _require(headings and not b"".join(lines[:headings[0][0]]).strip(), "Nonblank preamble before first article")
    result = []
    for ordinal, (start, title) in enumerate(headings):
        stop = headings[ordinal + 1][0] if ordinal + 1 < len(headings) else len(lines)
        article = b"".join(lines[start:stop])
        body = b"".join(lines[start + 1:stop])
        _require(bool(body.strip()), "Empty article body")
        result.append({
            "id": f"WT2R1/{split}/{ordinal:04d}", "source_split": split,
            "source_ordinal": ordinal, "source_start_line": start, "source_end_line": stop,
            "title": title.decode("utf-8"), "article_sha256": _sha(article),
            "article_bytes": len(article), "body_sha256": _sha(body),
            "body_bytes": len(body), "text": body.decode("utf-8"),
        })
    return result


def _normalized(raw: bytes) -> bytes:
    # ASCII case and byte whitespace only; never used as model input.
    return b" ".join(raw.lower().split())


def _shingles(raw: bytes) -> set[tuple[bytes, ...]]:
    words = re.findall(rb"[a-z0-9]+", _normalized(raw))
    return {tuple(words[index:index + 5]) for index in range(max(0, len(words) - 4))}


def _audit_duplicates(groups: dict[str, list[dict]]) -> dict:
    rows = [(split, doc["id"], doc["text"].encode("utf-8"))
            for split in SOURCE_SPLITS for doc in groups[split]]
    for normalizer in (lambda raw: raw, _normalized):
        seen = {}
        for split, identity, raw in rows:
            key = _sha(normalizer(raw))
            _require(key not in seen or seen[key][0] == split, "Cross-split exact or normalized duplicate")
            seen[key] = (split, identity)
    prepared = [(split, identity, _shingles(raw)) for split, identity, raw in rows]
    maximum_j = {"shared": 0, "denominator": 1, "ids": []}
    maximum_c = {"shared": 0, "denominator": 1, "ids": []}
    pairs = 0
    for left, (split_a, id_a, set_a) in enumerate(prepared):
        for split_b, id_b, set_b in prepared[left + 1:]:
            if split_a == split_b:
                continue
            pairs += 1
            common = len(set_a & set_b)
            union = len(set_a) + len(set_b) - common
            smaller = min(len(set_a), len(set_b))
            _require(not union or 5 * common < 4 * union, "Cross-split 5-gram Jaccard at least 0.8")
            _require(not smaller or 5 * common < 4 * smaller, "Cross-split 5-gram containment at least 0.8")
            for denominator, maximum in ((union, maximum_j), (smaller, maximum_c)):
                if denominator and common * maximum["denominator"] > maximum["shared"] * denominator:
                    maximum.update(shared=common, denominator=denominator, ids=[id_a, id_b])
    return {"passed": True, "cross_split_pairs": pairs,
            "raw_exact_duplicates": 0, "normalized_exact_duplicates": 0,
            "near_duplicate_pairs": 0, "maximum_jaccard": maximum_j,
            "maximum_containment": maximum_c,
            "zero_five_gram_documents": sum(not grams for _, _, grams in prepared)}


def _utf8_prefix(raw: bytes, limit: int) -> str:
    _require(type(limit) is int and limit > 0, "Prefix limit must be positive")
    raw.decode("utf-8", errors="strict")
    # Full-source UTF-8 was checked; only an incomplete final codepoint may be omitted.
    prefix = raw[:limit].decode("utf-8", errors="ignore")
    _require(bool(prefix.encode("utf-8")), "Empty selected prefix")
    return prefix


def _selected(document: dict, collection: str, limit: int) -> dict:
    text = _utf8_prefix(document["text"].encode("utf-8"), limit)
    raw = text.encode("utf-8")
    return {"id": f"C359/{collection}/{document['source_ordinal']:04d}",
            "source_id": document["id"], "source_split": document["source_split"],
            "source_ordinal": document["source_ordinal"], "body_sha256": document["body_sha256"],
            "body_bytes": document["body_bytes"], "prefix_limit": limit,
            "utf8_bytes": len(raw), "sha256": _sha(raw), "text": text}


def make_windows(documents: list, seq_len: int = SEQUENCE_LENGTH) -> list[dict]:
    """Each target byte and the final EOS occur once; every window resets state."""
    _require(type(seq_len) is int and seq_len > 0, "Sequence length must be positive")
    rows = []
    seen = set()
    for document in documents:
        identity, text = document["id"], document["text"]
        _require(type(identity) is str and identity and identity not in seen, "Duplicate or invalid document ID")
        _require(type(text) is str, "Document text must be a UTF-8 string")
        seen.add(identity)
        tokens = [BOS, *text.encode("utf-8", errors="strict"), EOS]
        for offset in range(0, len(tokens) - 1, seq_len):
            inputs = tokens[offset:min(offset + seq_len, len(tokens) - 1)]
            targets = tokens[offset + 1:offset + seq_len + 1]
            _require(len(inputs) == len(targets) and bool(targets), "Window alignment failed")
            rows.append({"id": f"{identity}/offset-{offset:06d}", "doc_id": identity,
                         "offset": offset, "inputs": inputs, "targets": targets})
    return rows


def training_windows(prepared: dict) -> list[dict]:
    return make_windows(prepared["documents"]["TRAIN"])


def evaluation_windows(prepared: dict) -> dict[str, list[dict]]:
    return {split: make_windows(prepared["documents"][split]) for split in EVALUATION_SPLITS}


def _build_bundle(archive_raw: bytes) -> dict:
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
    title_splits = {}
    for split in SOURCE_SPLITS:
        for document in source[split]:
            title = document["title"]
            _require(title not in title_splits or title_splits[title] == split, "Cross-split title duplicate")
            title_splits[title] = split
    source_audit = _audit_duplicates(source)
    ranked = {split: sorted(source[split], key=lambda row: (row["body_sha256"], row["id"]))
              for split in SOURCE_SPLITS}
    documents = {}
    for split in SOURCE_SPLITS:
        rule = SELECTION[split]
        _require(len(ranked[split]) >= rule["count"], "Insufficient source documents")
        documents[split] = [_selected(row, split, rule["max_utf8_bytes"])
                            for row in ranked[split][:rule["count"]]]
    probe = SELECTION["TRAIN_PROBE"]
    _require(probe["count"] <= SELECTION["TRAIN"]["count"], "Probe exceeds selected TRAIN")
    documents["TRAIN_PROBE"] = [_selected(row, "TRAIN_PROBE", probe["max_utf8_bytes"])
                                for row in ranked["TRAIN"][:probe["count"]]]
    prefix_audit = _audit_duplicates(documents)
    document_file = {"schema": DOCUMENTS_SCHEMA, "documents": documents}
    document_bytes = canonical_bytes(document_file)
    windows = {split: make_windows(documents[split]) for split in (*SOURCE_SPLITS, "TRAIN_PROBE")}
    manifest = {
        "schema": SCHEMA, "dataset": "WikiText-2 raw v1", "language": "English",
        "source_archive": {"url": ARCHIVE_URL, "bytes": ARCHIVE_BYTES, "sha256": ARCHIVE_SHA256,
                           "members": {key: dict(value) for key, value in SOURCE_MEMBERS.items()}},
        "provenance": {
            "dataset_card": LICENSE_CARD_URL, "original_checksum_metadata": SOURCE_CHECKSUM_URL,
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
        "source_documents": {split: [{key: value for key, value in row.items() if key != "text"}
                                      for row in source[split]] for split in SOURCE_SPLITS},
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
    """Hashes are mandatory; verify also rebuilds the corpus/selection/window contract."""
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


class _BoundedRedirects(urllib.request.HTTPRedirectHandler):
    max_redirections = 5
    max_repeats = 1

    def redirect_request(self, request, fp, code, message, headers, newurl):
        parsed = urllib.parse.urlsplit(newurl)
        host = (parsed.hostname or "").lower()
        allowed = host == "huggingface.co" or host.endswith(".huggingface.co") or host.endswith(".hf.co")
        _require(parsed.scheme == "https" and allowed and not parsed.username and not parsed.password,
                 "Unregistered or non-HTTPS download redirect")
        return super().redirect_request(request, fp, code, message, headers, newurl)


def _download_archive() -> bytes:
    deadline = time.monotonic() + 120.0
    opener = urllib.request.build_opener(_BoundedRedirects())
    request = urllib.request.Request(ARCHIVE_URL, headers={"User-Agent": "FOLD-C359-data/1", "Accept-Encoding": "identity"})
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


def _write_new(path: Path, raw: bytes) -> None:
    with path.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def prepare_data(destination: Path, archive: Path | None = None, allow_download: bool = True) -> dict:
    """Prepare atomically, or verify an existing cache without overwriting it.

    A caller must finish source/environment guards before calling this function.
    Data acquisition precedes reservation of the native scientific attempt.
    """
    _require(type(allow_download) is bool, "allow_download must be boolean")
    destination = Path(destination)
    supplied = None
    if archive is not None:
        supplied = _read_bounded(Path(archive), ARCHIVE_BYTES)
        _validate_archive(supplied)
    if destination.exists() or destination.is_symlink():
        return load_prepared(destination)
    _require(supplied is not None or allow_download, "Cache absent and dataset download disabled")
    raw = supplied if supplied is not None else _download_archive()
    result = _build_bundle(raw)
    manifest_raw = canonical_bytes(result["manifest"])
    _check_frozen(manifest_raw)
    documents_raw = canonical_bytes({"schema": DOCUMENTS_SCHEMA, "documents": result["documents"]})
    destination.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=f".{destination.name}.preparing-", dir=destination.parent))
    # Never overwrite or clean an existing/partial cache. A failed new staging
    # directory is retained; successful publication moves all three files together.
    _write_new(staging / "archive.zip", raw)
    _write_new(staging / "documents.json", documents_raw)
    _write_new(staging / "manifest.json", manifest_raw)
    load_prepared(staging, verify=False)
    _require(not destination.exists() and not destination.is_symlink(), "Cache appeared during preparation; staging retained")
    staging.rename(destination)
    return result
