# C359 frozen real-language data contract

Date: 2026-12-11 Japan time. Scope: the bounded English causal-byte
learnability question. This data contract does not establish language ability,
core usefulness, Shared Basis quality, Japanese performance or Gate F.

## Source identity and acquisition limit

Use **WikiText-2 raw v1**. The raw release precedes the vocabulary-based
replacement of out-of-vocabulary words by an unknown token. Its original
TRAIN / validation / TEST assignment is retained. A subset of complete
article identities is selected before taking bounded body prefixes; paragraphs
or adjacent windows are never redistributed between splits.

Primary records:

- [Salesforce fixed dataset card](https://huggingface.co/datasets/Salesforce/wikitext/blob/b08601e04326c79dfdd32d625aee71d232d685c3/README.md).
- [Original checksum metadata](https://huggingface.co/datasets/Salesforce/wikitext/blob/c8a1c90b2b6554c017d92ca208fc0c03460685be/dataset_infos.json).
- [Original paper, Merity et al.](https://arxiv.org/abs/1609.07843).
- [Fixed ggml-org mirror](https://huggingface.co/datasets/ggml-org/ci/blob/927b3642933080f1b0e811e2f916e14c292992f9/wikitext-2-raw-v1.zip).

The sole registered acquisition URL is:

```
https://huggingface.co/datasets/ggml-org/ci/resolve/927b3642933080f1b0e811e2f916e14c292992f9/wikitext-2-raw-v1.zip
```

| Item | Frozen value |
| --- | --- |
| Archive bytes | 4721645 |
| Archive SHA256 | ef7edb566e3e2b2d31b29c1fdb0c89a4cc683597484c3dc2517919c615435a11 |
| Source articles | TRAIN 600 / DEV 60 / TEST 60 |
| Raw file bytes | TRAIN 10940747 / DEV 1146846 / TEST 1290590 |

The mirror's archive digest and size match the original Salesforce checksum
metadata. The mirror is a transport of those same bytes, not a replacement
corpus. Retrieval must stop on unavailable data, an unexpected redirect,
wrong size, excess bytes, timeout or wrong hash. There is no alternate-dataset
fallback, automatic retry or package installation. Python standard-library
HTTPS and ZIP support suffice.

Requests use a 30-second socket timeout, check a 120-second elapsed deadline
between reads, and permit at most five redirects to HTTPS Hugging Face hosts.
Reads stop at the exact byte budget plus one detection byte; any excess is
rejected. Final content identity is mandatory even if Content-Length matches.
Signed redirect URLs are not persisted into the deterministic manifest.

## Attribution and unresolved upstream license declarations

The **same fixed Salesforce card** declares `cc-by-sa-3.0` and `gfdl` in its
metadata, but its licensing-information body states CC BY-SA 4.0. The older
checksum metadata also states 4.0. These declarations are inconsistent.
This implementation records both declarations and their sources; it does
not claim to have completely resolved the upstream license inconsistency.

Attribution remains to Wikipedia contributors and Merity et al. The source
card, paper, mirror and checksum metadata are recorded in every manifest.
The archive, corpus, extracted prefixes and generated cache remain local-only;
they are not committed to this repository or embedded in public run logs.
The ambiguity is not silently converted into a permissive license for reuse
or redistribution. No current Wikipedia page is fetched as a substitute for
the pinned historical text, and no exact Wikipedia revision ID is invented.

## Article and body construction

Archive member names, uncompressed sizes and SHA256 values are fixed in
`fold_lm/v05_benchmarks/c359_wikitext_data.py`. Only the expected directory and
three files are accepted; duplicate or additional ZIP members are rejected.
No ZIP path is extracted to the filesystem. Bytes are read under their
registered uncompressed limits and hashes are verified before parsing.

Source files must decode as strict UTF-8, contain LF without CR and have no BOM.
An article starts at a line matching ` = TITLE = ` with a single leading and
trailing equals sign, **immediately preceded and followed by a blank line**.
Without the blank-line conditions, table and formula lines are mistaken for
article titles and produce the incorrect counts 629 / 60 / 62. The registered
parser obtains 600 / 60 / 60 and rejects a different count.

Only blank source preambles before the first article are discarded. Remove
the article's first title line to obtain its body; preserve every remaining
body byte, including leading/trailing whitespace, paragraph and section
markers, capitalization and source tokenization artifacts. There is no
detokenization, lowercasing, Unicode normalization or whitespace collapse
in the actual model text.

Every article has a source ID, original split/ordinal/line range, title,
article hash/size and body hash/size in the manifest. IDs and provenance are
metadata and never additional model inputs.

## Frozen selection and duplication checks

Within each original split, sort by the SHA256 of the complete unmodified
body, breaking ties by source ID. Select the first fixed number of documents:

| Collection | Selected articles | Prefix limit per article | Actual UTF-8 bytes |
| --- | ---: | ---: | ---: |
| TRAIN | 128 | 2048 | 262144 |
| DEV | 16 | 512 | 8192 |
| TEST | 16 | 512 | 8192 |
| TRAIN_PROBE | First 16 selected TRAIN | 512 | 8192 |

Take the first at most the registered number of bytes, omitting only an
incomplete final UTF-8 codepoint. Full-source UTF-8 validity is checked first;
invalid interior bytes cannot be silently discarded. The observed selected
prefixes all reach their byte limits. Selection is independent of model
losses and is frozen before scientific learning.

Before selection, all 720 bodies undergo cross-split raw and normalized exact
duplicate checks. Normalization for this audit only is ASCII lowercasing and
byte-whitespace collapse. The near-duplicate audit uses sets of contiguous
five-token grams, with tokens defined by ASCII `[a-z0-9]+`. It rejects any
cross-split pair with Jaccard or smaller-document containment at least 4/5.
Integer numerators and denominators implement this boundary exactly.

The same checks apply to selected TRAIN / DEV / TEST prefixes. TRAIN_PROBE
intentionally repeats selected TRAIN content and is excluded from cross-split
rejection; it retains the same source IDs but different collection IDs.

| Mechanical audit | Source bodies | Selected prefixes |
| --- | ---: | ---: |
| Cross-split pairs checked | 75600 | 4352 |
| Exact / normalized duplicate pairs | 0 / 0 | 0 / 0 |
| Near-duplicate pairs at the fixed threshold | 0 | 0 |
| Maximum Jaccard | 198/1417 | 17/393 |
| Maximum containment | 198/630 | 17/81 |

These checks establish the stated mechanical criteria, not semantic
independence, absence of shared facts or zero common phrasing. Prefix sampling
has a position bias. This is not a score on the entire standard WikiText test
set, and byte losses must not be called standard word-level perplexity.

## Causal windows

Each selected document produces `[BOS=257] + UTF8 bytes + [EOS=258]`.
PAD is 256 and the loss ignore index is -100. With sequence length 128,
offsets are 0, 128, 256, and so on. At each offset, inputs are up to 128
tokens and targets are the next up to 128 tokens. The final window is short;
the data layer does not pad it. The model collator adds PAD and masks every
added target. **State resets at every window**; this experiment makes no
long-context/stateful-streaming claim.

Every selected source byte and one EOS per document is a target exactly once
in an evaluation pass. BOS is an input only. A text length divisible by 128
therefore has one additional final window whose sole target is EOS.

| Collection | Windows | Targets including EOS |
| --- | ---: | ---: |
| TRAIN | 2176 | 262272 |
| TRAIN_PROBE | 80 | 8208 |
| DEV | 80 | 8208 |
| TEST | 80 | 8208 |

The downstream protocol must report source-byte and EOS counts separately
when distinguishing byte-only loss from loss including boundaries. Window
IDs, offsets, input/target IDs and order are covered by per-collection hashes
in the frozen manifest. TEST is not used for checkpoint, seed, budget or
hyperparameter selection; mechanical data validation performs no inference.

## Cache, API and frozen manifest

Default cache: `data/c359-wikitext-byte-v1/`, containing exactly:

- `archive.zip`
- `documents.json`
- `manifest.json`

| Artifact | Bytes | SHA256 |
| --- | ---: | --- |
| documents.json | 345009 | 19ccc8ccedfc6c853333b6d2adb8f2bb84c08ebf1ca6814f12b6c580e70dc895 |
| manifest.json | 263658 | 18bd139d355dffcdb056805b3b7933e34d678df00f073d270562719e5ff230b3 |

Both JSON files use UTF-8, `ensure_ascii=False`, sorted keys, compact separators,
finite numbers and one final LF. The manifest contains no current timestamp,
local path or varying download information. The constant
`EXPECTED_MANIFEST_SHA256` is frozen to the value above.

`prepare_data(destination, archive=None, allow_download=True)` returns
`{"manifest": ..., "documents": {"TRAIN": [...], "DEV": [...], "TEST": [...],
"TRAIN_PROBE": [...]}}`. Each selected document has `id`, `text`, source
identity and the full-body/prefix hashes and sizes. `load_prepared(destination,
verify=True)` returns the same structure. Both modes always verify archive,
manifest and document hashes; `verify=True` additionally reconstructs the
corpus, selection, duplicate checks and windows from the archive.

`make_windows(documents, seq_len=128)` returns rows with `id`, `doc_id`,
`offset`, `inputs` and `targets`. `training_windows(prepared)` provides TRAIN;
`evaluation_windows(prepared)` provides TRAIN_PROBE / DEV / TEST.

A valid existing cache is read and verified without replacement. Partial,
modified, extra-file or symlink caches are rejected and preserved. A new cache
is built and hash-checked in a sibling staging directory, then published by
renaming the directory. A failed staging directory is preserved for inspection.
Acquisition failure does not reserve a scientific attempt. The parent launcher
must complete branch/source/environment guards before preparation and reserve
the attempt only after successful data preparation.

`tools/prepare_c359_data.py` accepts `--destination`, `--archive` and
`--no-download`. It reports only preparation status, the manifest digest and
aggregate counts, not document titles, passages, token arrays or predictions.
It constructs no model and grants no independent scientific execution authority.

## Authoring verification

The data module's tests use a completely synthetic archive and synthetic
text, replace all source/selection pins within the isolated test fixtures,
and make no real network request. They cover article boundary semantics,
source-byte preservation, Unicode cuts, duplication thresholds, exact causal
target coverage, cache integrity, no-overwrite behavior, failed staging and
bounded transport validation. Real-source authoring checks are restricted to
the data preparation and deterministic manifest reconstruction described here.
