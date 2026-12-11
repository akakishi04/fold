"""Acquire/verify the bounded C359 data cache; never construct a model."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from fold_lm.v05_benchmarks.c359_wikitext_data import (  # noqa: E402
    EXPECTED_MANIFEST_SHA256, prepare_data,
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--destination", type=Path, default=ROOT / "data" / "c359-wikitext-byte-v1")
    parser.add_argument("--archive", type=Path, help="Optional previously downloaded, exact registered ZIP")
    parser.add_argument("--no-download", action="store_true")
    arguments = parser.parse_args()
    prepared = prepare_data(arguments.destination, archive=arguments.archive,
                            allow_download=not arguments.no_download)
    print("c359_data_preparation = PASS")
    print("c359_data_manifest_sha256 = " + EXPECTED_MANIFEST_SHA256)
    for split, counts in prepared["manifest"]["selected"].items():
        print(f"c359_data_{split.lower()} = documents:{counts['documents']} "
              f"utf8_bytes:{counts['utf8_bytes']} windows:{counts['window_count']} "
              f"targets:{counts['target_count']}")
    print("scientific_models_constructed = 0")
    print("scientific_attempt_reserved = False")


if __name__ == "__main__":
    main()
