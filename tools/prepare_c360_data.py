"""Acquire/verify C360's byte cache mechanically; never construct a model."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from fold_lm.v05_benchmarks.c360_wikitext_data import (  # noqa: E402
    EXPECTED_MANIFEST_SHA256, prepare_data,
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--destination", type=Path, default=ROOT / "data" / "c360-wikitext-byte-v1")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--archive", type=Path, help="Exact registered local ZIP")
    source.add_argument("--reuse-c359-cache", type=Path,
                        help="Read archive.zip from this C359 cache; validate its exact registered hash")
    parser.add_argument("--no-download", action="store_true")
    arguments = parser.parse_args()
    archive = arguments.archive
    if arguments.reuse_c359_cache is not None:
        parent = arguments.reuse_c359_cache
        if not parent.is_dir() or parent.is_symlink():
            parser.error("--reuse-c359-cache must be a regular directory")
        archive = parent / "archive.zip"
    prepared = prepare_data(arguments.destination, archive=archive,
                            allow_download=not arguments.no_download)
    print("c360_data_preparation = PASS")
    print("c360_data_manifest_sha256 = " + EXPECTED_MANIFEST_SHA256)
    for split, counts in prepared["manifest"]["selected"].items():
        print(f"c360_data_{split.lower()} = documents:{counts['documents']} "
              f"utf8_bytes:{counts['utf8_bytes']} windows:{counts['window_count']} "
              f"targets:{counts['target_count']}")
    print("c360_data_excluded_c359_test_overlap = 0")
    print("scientific_models_constructed = 0")
    print("scientific_attempt_reserved = False")


if __name__ == "__main__":
    main()
