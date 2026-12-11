# C360 frozen real-language data contract

Date: 2026-12-11 Japan time. Stage: **V5-F**, bounded causal-byte comparison.
C360 compares GRU64, GRU64 with the two-step high-precision fixed-routing core,
and GRU88 under one frozen TRAIN/schedule. This contract prepares the data; it
does not establish a model result, general language ability or Gate F.

## Relationship to accepted C359

The archive, original source split, article parser, title removal, strict UTF-8
handling, duplicate rules, byte vocabulary and target alignment are inherited
unchanged from [C359's accepted data contract](c359-data-contract.md).
C359's observed TEST is excluded from the C360 primary TEST by exact source
identity. The same TRAIN, TRAIN_PROBE and DEV bytes are retained. DEV is already
exposed and is descriptive only; it cannot select models, seeds, checkpoints,
training length or hyperparameters.

Within each original split, rank every complete article body by its full-body
SHA256, breaking ties by source ID. The registered C360 collections are:

| Collection | Source articles and rank interval, zero-based | Prefix bytes per article | Actual UTF-8 bytes | Windows | Targets including EOS |
| --- | --- | ---: | ---: | ---: | ---: |
| TRAIN | Same first 128 original TRAIN articles, `[0,128)` | 2048 | 262144 | 2176 | 262272 |
| TRAIN_PROBE | Same first 16 selected TRAIN articles | 512 | 8192 | 80 | 8208 |
| DEV | Same first 16 original DEV articles, `[0,16)`; exposed/descriptive | 512 | 8192 | 80 | 8208 |
| TEST | Next 16 original TEST articles, `[16,32)`; primary | 512 | 8192 | 80 | 8208 |

The TEST frontier is selected mechanically before scoring. All nine fits
(three arms, seeds 360001, 360002 and 360003) must finish and freeze before any
neural TEST forward. Mechanical parsing, window construction, duplicate audits
and hashing are permitted before fits. No registered-corpus fit or forward is
permitted during authoring or review. No score was used to choose this frontier.

The immutable C359 manifest SHA256 is
`18bd139d355dffcdb056805b3b7933e34d678df00f073d270562719e5ff230b3`.
The adapter pins these 16 observed C359 TEST source IDs, in original rank order:

```
WT2R1/TEST/0014 WT2R1/TEST/0042 WT2R1/TEST/0017 WT2R1/TEST/0049
WT2R1/TEST/0039 WT2R1/TEST/0005 WT2R1/TEST/0058 WT2R1/TEST/0009
WT2R1/TEST/0006 WT2R1/TEST/0019 WT2R1/TEST/0043 WT2R1/TEST/0051
WT2R1/TEST/0004 WT2R1/TEST/0027 WT2R1/TEST/0012 WT2R1/TEST/0048
```

C360 TEST uses the following distinct original source IDs, in rank order:

```
WT2R1/TEST/0035 WT2R1/TEST/0026 WT2R1/TEST/0024 WT2R1/TEST/0000
WT2R1/TEST/0029 WT2R1/TEST/0007 WT2R1/TEST/0036 WT2R1/TEST/0015
WT2R1/TEST/0054 WT2R1/TEST/0011 WT2R1/TEST/0056 WT2R1/TEST/0003
WT2R1/TEST/0038 WT2R1/TEST/0025 WT2R1/TEST/0016 WT2R1/TEST/0046
```

Preparation rejects a changed C359 exclusion list, a mismatch between that list
and the first 16 full-source TEST ranks, or an insufficient remaining frontier.
The manifest records all 60 ranked TEST source IDs, both interval endpoints,
the excluded IDs and selected IDs. Collection IDs begin `C360/`; every selected
record retains its original `WT2R1/<source-split>/<ordinal>` source ID.

## Exact source and bounded acquisition

Use **WikiText-2 raw v1**, retaining its original 600 TRAIN, 60 DEV and 60 TEST
articles. Source identity and attribution follow the immutable records in
[the C359 contract](c359-data-contract.md#source-identity-and-acquisition-limit).
The sole permitted download URL is:

```
https://huggingface.co/datasets/ggml-org/ci/resolve/927b3642933080f1b0e811e2f916e14c292992f9/wikitext-2-raw-v1.zip
```

| Artifact | Bytes | SHA256 |
| --- | ---: | --- |
| archive.zip | 4721645 | ef7edb566e3e2b2d31b29c1fdb0c89a4cc683597484c3dc2517919c615435a11 |
| wiki.train.raw | 10940747 | 6707892fa3788b5ab9ed78ab5ff37d9fe825f6011a2ad4fcd6a6d467f0e7da57 |
| wiki.valid.raw | 1146846 | 4cd0f6876d07a413aa911261ff6d363c72d757d47f0fdd6015702014c89cb9c7 |
| wiki.test.raw | 1290590 | 173c87a53759e0201f33e0ccf978e510c2042d7f2cb78229d9a50d79b9e7dd08 |

An explicit local archive is checked first. Without one, an absent C360 cache
uses `destination.parent/c359-wikitext-byte-v1/archive.zip` if that parent
cache exists. Its exact byte count and SHA256 are verified before reuse. The
C359 cache is read only and is never renamed, repaired or overwritten. A
partial, symlinked or corrupt discovered archive fails; it cannot trigger a
network fallback. The CLI also accepts `--reuse-c359-cache <directory>` to
identify a local C359 cache elsewhere. `--archive` and `--reuse-c359-cache`
are mutually exclusive.

Only when no local source exists and downloads are enabled may preparation use
the fixed URL. The inherited transport permits HTTPS redirects only to
`huggingface.co`, its subdomains or subdomains of `hf.co`, without URL
credentials. It permits at most five redirects and one repeat, uses a
30-second socket timeout and a 120-second checked total deadline, requests
identity encoding, reads chunks of at most 65,536 bytes, and rejects bytes
beyond the exact archive budget. HTTP status, any declared content length,
final actual size and SHA256 are checked. There is no alternate dataset, URL
fallback or automatic retry. `--no-download` disables network acquisition.

The upstream dataset card has conflicting license declarations, retained
unchanged in the manifest. This contract does not resolve that conflict.
Corpus texts, titles, token arrays and model predictions are not printed or
published. The archive and documents cache remain local-only.

## Article boundaries and duplicate audits

The first-level article-title pattern must be immediately preceded and followed
by a blank line. Exactly the expected original article count is required.
Remove only that first title line. Preserve all subsequent UTF-8/LF body bytes,
including case, whitespace and lower-level headings. Reject invalid UTF-8,
CRLF, a BOM, a nonblank preamble or empty article body. Select the first at most
the registered number of bytes, omitting only an incomplete final UTF-8 codepoint
after validating the entire source. All registered prefixes reach their limits.

Title equality is checked transiently over the complete source. The C360
manifest stores title SHA256 values instead of titles; full article/body hashes,
sizes, source IDs, ordinal and line boundaries remain. This metadata reduction
does not change model inputs, selection order or duplicate decisions.

All 720 complete source bodies, including unselected articles and the excluded
C359 TEST, undergo the same cross-split raw/normalized exact and near-duplicate
audits. Normalization is ASCII lowercasing and byte-whitespace collapse, for
audit only. Near-duplicate sets are contiguous five-token grams with ASCII
`[a-z0-9]+` tokens. Jaccard or smaller-document containment at least 4/5 rejects
a cross-split pair, using exact integer arithmetic at the boundary.

The same checks apply to selected TRAIN/DEV/TEST prefixes. TRAIN_PROBE is an
intentional TRAIN alias, with distinct collection IDs and preserved source IDs,
and is excluded from cross-split rejection.

| Mechanical audit | Full source bodies | Selected prefixes |
| --- | ---: | ---: |
| Cross-split pairs | 75600 | 4352 |
| Exact / normalized duplicate pairs | 0 / 0 | 0 / 0 |
| Near-duplicate pairs at the registered threshold | 0 | 0 |
| Maximum Jaccard | 198/1417 | 17/393 |
| Maximum containment | 198/630 | 17/81 |

These checks do not establish topic or semantic independence. Prefix selection
has position bias, and observing C359 results already informed the later C360
question. The fresh article frontier limits direct reuse of scored TEST articles;
it does not make C360 an independent replication of a pre-C359 research plan.
This subset is not the complete standard WikiText test set. Byte NLL must not
be presented as standard word-level perplexity.

## Causal windows and frozen hashes

Each document yields `[BOS=257] + UTF8 bytes + [EOS=258]`. PAD is 256 and the
ignore index is -100. Sequence length and stride are 128. Inputs at each offset
have the next positions as targets; the final window can be short. Windows do
not cross articles. Every byte and one EOS per document occurs as a target
exactly once per evaluation. BOS is input only. A length divisible by 128 has
an extra window with the sole target EOS. The collator handles padding and
masked targets; the data rows contain no padding. State resets at every window.
EOS marks the end of the registered excerpt, including a truncated prefix.

The same byte/window sequence is available to all arms and seeds. Training
schedule construction and the rule that all nine fits freeze before TEST belong
to the scientific runner. The data adapter performs no model construction,
optimization or forward pass.

| Collection | SHA256 of canonical ordered window rows |
| --- | --- |
| TRAIN | 8f7a27ac5a6ae6c5046b81c8ed5612f755b302430ca705a29d62d9e41732a625 |
| TRAIN_PROBE | fd99e60797bf216aaba875fcb1f3ba02e21f76d5964e3ec58f4c9291e4becd45 |
| DEV | 86c0370da86407eee8ba842d571191690e20008efe3e0ea6230d0c294c2e0e03 |
| TEST | cfdf630360594009423706aabcd485d22dbfe518d05ff7d31883bb2806994224 |

Canonical JSON is UTF-8, sorted keys, compact separators, finite numbers,
`ensure_ascii=False`, and one final LF. No timestamp, local path or download
observation enters the frozen manifest.

| Prepared artifact | Bytes | SHA256 |
| --- | ---: | --- |
| documents.json | 345022 | 082c6565c865da36d9cec68f1893b9cd7449eb17c9afd0d57091d1bd6be7046a |
| manifest.json | 302128 | 715268f2866d3e05183b160efb351e0edfcc375accdca2f02e249ed1d4770f21 |

`EXPECTED_MANIFEST_SHA256` is frozen to the manifest value above. Real-source
authoring validation reconstructed it mechanically, checked all source metadata
against C359, verified TRAIN/DEV/TRAIN_PROBE equality except collection IDs,
verified the new TEST interval/exclusion, and checked that the parent cache's
bytes and modification times did not change. These are data-processing findings,
not neural evaluation results.

## Cache, API and source protection

The default is `data/c360-wikitext-byte-v1/`, containing exactly `archive.zip`,
`documents.json` and `manifest.json`. Existing valid caches are verified without
rewriting. Partial caches, unexpected files, symlinks or changed hashes are
rejected and preserved. A new cache is hash-checked in a sibling staging
directory and published by directory rename. A failed staging directory is
retained for inspection. Data acquisition/validation must finish after native
source/environment preflight and before native scientific-attempt reservation.

| Public API | Result |
| --- | --- |
| `prepare_data(destination, archive=None, allow_download=True)` | `{"manifest": ..., "documents": {"TRAIN": ..., "DEV": ..., "TEST": ..., "TRAIN_PROBE": ...}}` |
| `load_prepared(destination, verify=True)` | Same structure; `verify=True` also reconstructs the full source, selection, audits and windows |
| `make_windows(documents, seq_len=128)` | Rows with `id`, `doc_id`, `offset`, `inputs`, `targets` |
| `training_windows(prepared)` | TRAIN window rows |
| `evaluation_windows(prepared)` | TRAIN_PROBE, DEV and TEST window rows |

Both load modes always verify archive, manifest and document hashes. The
lower-cost `verify=False` does not omit those checks. Each selected document
includes its C360 collection ID, source identity, full-body hash/size,
selected-prefix hash/size and text.

`tools/prepare_c360_data.py` reports only status, manifest digest and aggregate
counts. It neither reserves a scientific attempt nor grants permission for
scientific execution. It supports `--destination`, `--archive`,
`--reuse-c359-cache` and `--no-download`.

The immutable repository-local direct dependency is
`fold_lm/v05_benchmarks/c359_wikitext_data.py`. C360 reuses its canonical JSON,
hash/read helpers, article parser, duplicate audit, UTF-8 prefix helper, causal
window implementation, bounded redirect handler and exclusive write helper.
Both C360 and this accepted dependency must remain source-pinned/protected on
the deciding path. No accepted module globals are monkeypatched; synthetic
tests replace only C360 source/selection pins. The copied source-member mapping
has independent nested dictionaries.

## Synthetic authoring verification

The 44 new data tests use a complete artificial ZIP and artificial text. They
exercise exact source preservation, UTF-8 boundaries, causal byte/EOS alignment,
full-source rank/frontier coverage, exact parent TEST exclusions, original split
identity, probes, duplicate thresholds, unselected source audits, title hashes,
derived window counts/digests, tamper and partial-cache rejection, local archive
reuse/no fallback, parent-cache preservation, failed staging, transport limits
and explicit immutable helper dependencies. Symlink guard tests use synthetic
filesystem observations so native Windows does not need symlink privileges.
No test invokes a real download or registered-corpus neural computation.
