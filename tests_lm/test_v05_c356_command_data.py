"""C356 data contracts. No learned weights, model calls, or training."""
from __future__ import annotations

from collections import Counter
import hashlib
import itertools
import json
import unittest

from fold_lm.v05_benchmarks import c354_command_data as original
from fold_lm.v05_benchmarks import c355_command_data as prior
from fold_lm.v05_benchmarks import c356_command_data as data


def sha(value):
    encoded = (json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                          allow_nan=False) + "\n").encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def key(row):
    return tuple(row[k] for k in ("mentioned_operation", "language", "lexical_variant", "mode"))


class C356CommandDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = data.dataset()
        cls.fresh = cls.d["CONFIRMATION"]
        cls.previous = prior.dataset()
        cls.previous_by_id = {r["id"]: r for r in cls.previous}

    def test_original_and_regression_equal_inherited_complete_rows(self):
        self.assertEqual(self.d["original"], prior.rows("TRAIN"))
        self.assertEqual(self.d["REGRESSION"], prior.rows("REGRESSION"))
        self.assertEqual([r["text"] for r in self.d["REGRESSION"]],
                         [r["text"] for r in original.dataset() if r["split"] == "HOLDOUT"])

    def test_original_and_mixed_have_same_ordered_semantic_targets(self):
        coords = set(itertools.product(data.OPERATIONS, data.LANGUAGES, range(2), data.MODES))
        self.assertEqual(list(map(key, self.d["original"])), list(map(key, self.d["mixed"])))
        for arm in data.ARMS:
            self.assertEqual(Counter(map(key, self.d[arm])), Counter(coords))
            for r in self.d[arm]:
                self.assertEqual(r["split"], "TRAIN")

    def test_mixed_reuses_exactly_half_old_and_half_previous_confirmation(self):
        counts = Counter()
        for r in self.d["mixed"]:
            ancestor = self.previous_by_id[r["id"]]
            self.assertEqual(r, dict(ancestor, split="TRAIN"))
            counts[ancestor["split"]] += 1
        self.assertEqual(counts, {"TRAIN": 32, "CONFIRMATION": 32})
        self.assertEqual(len({r["text"] for r in self.d["mixed"]} & {r["text"] for r in self.d["original"]}), 32)

    def test_mixed_retains_one_lexical_per_operation_language_mode(self):
        for op, lang, mode in itertools.product(data.OPERATIONS, data.LANGUAGES, data.MODES):
            group = [r for r in self.d["mixed"] if (r["mentioned_operation"], r["language"], r["mode"]) == (op, lang, mode)]
            self.assertEqual(sorted(r["lexical_variant"] for r in group), [0, 1])
            self.assertEqual(sorted(self.previous_by_id[r["id"]]["split"] for r in group), ["CONFIRMATION", "TRAIN"])

    def test_mixed_balances_new_frame_and_variant_across_operations_and_modes(self):
        for field in ("mode", "mentioned_operation"):
            for lang, value in itertools.product(data.LANGUAGES, {r[field] for r in self.d["mixed"]}):
                group = [r for r in self.d["mixed"] if r["language"] == lang and r[field] == value]
                origins = Counter((self.previous_by_id[r["id"]]["split"], r["frame"]) for r in group)
                self.assertEqual(origins, {(source, frame): 2 for source in ("TRAIN", "CONFIRMATION") for frame in range(2)})
                imported = [r for r in group if self.previous_by_id[r["id"]]["split"] == "CONFIRMATION"]
                self.assertEqual(Counter((r["lexical_variant"], r["frame"]) for r in imported),
                                 Counter(itertools.product(range(2), repeat=2)))

    def test_language_pair_complements_replaced_variant_and_new_frame(self):
        for op, mode in itertools.product(data.OPERATIONS, data.MODES):
            imported = [r for r in self.d["mixed"] if r["mentioned_operation"] == op and r["mode"] == mode
                        and self.previous_by_id[r["id"]]["split"] == "CONFIRMATION"]
            self.assertEqual(sorted(r["language"] for r in imported), ["EN", "JA"])
            self.assertEqual(sorted(r["frame"] for r in imported), [0, 1])
            self.assertEqual(sorted(r["lexical_variant"] for r in imported), [0, 1])

    def test_no_text_or_id_overlap_inside_either_arm(self):
        for arm in data.ARMS:
            cohort = [r for split in data.SPLITS for r in data.rows(split, arm)]
            self.assertEqual(len(cohort), 256)
            for field in ("id", "text"):
                self.assertEqual(len({r[field] for r in cohort}), 256)
        for key_ in ("REGRESSION", "CONFIRMATION"):
            self.assertEqual(data.rows(key_, "mixed"), data.rows(key_, "original"))

    def test_fresh_cartesian_membership_and_unexposed_text(self):
        expected = set(itertools.product(data.OPERATIONS, data.LANGUAGES, range(2), data.MODES, range(2)))
        self.assertEqual(Counter((*key(r), r["frame"]) for r in self.fresh), Counter(expected))
        self.assertEqual(len({r["text"] for r in self.previous + self.fresh}), 384)
        for r in self.fresh:
            op, lang, lex, mode = key(r)
            self.assertEqual(r["split"], "CONFIRMATION")
            self.assertEqual(r["text"], data.CONFIRMATION_FRAMES[lang][mode][r["frame"]].format(
                phrase=original.PHRASES[lang][op][lex]))

    def test_fresh_deliberate_cue_overlap_across_speech_modes(self):
        english = [r for r in self.fresh if r["language"] == "EN"]
        japanese = [r for r in self.fresh if r["language"] == "JA"]
        self.assertTrue({"DO", "NEGATED", "QUESTION"} <= {r["mode"] for r in english if "please" in r["text"].lower()})
        self.assertEqual({r["mode"] for r in english if '"' in r["text"]}, set(data.MODES))
        self.assertEqual({r["mode"] for r in japanese if r["text"].endswith("してください。")}, {"DO", "QUESTION"})

    def test_target_relation_and_fields(self):
        for block in self.d.values():
            for row in block:
                self.assertEqual(set(row), set(self.previous[0]))
                self.assertEqual(row["intent"], "EXECUTE" if row["mode"] == "DO" else "NO_EXECUTE")
                self.assertEqual(row["label"], row["mentioned_operation"] if row["mode"] == "DO" else "NOOP")
                self.assertIn(row["mentioned_operation"], data.OPERATIONS)

    def test_balanced_marginals_and_noop_weight_denominator(self):
        for split, subset in self.d.items():
            unit = 8 if split == "CONFIRMATION" else 4
            self.assertEqual(Counter(r["label"] for r in subset), {**dict.fromkeys(data.OPERATIONS, unit), "NOOP": unit * 12})
            self.assertEqual(Counter(r["mode"] for r in subset), dict.fromkeys(data.MODES, unit * 4))
            self.assertEqual(Counter(r["language"] for r in subset), dict.fromkeys(data.LANGUAGES, unit * 8))

    def test_canonical_dataset_and_split_digests(self):
        manifest = data.manifest()
        self.assertEqual(set(self.d), {"original", "mixed", "REGRESSION", "CONFIRMATION"})
        self.assertEqual(manifest["sha256"], sha(self.d))
        self.assertEqual(manifest["sha256"], "c8da3fee0ab0c734cf5ce4b711cb05a44f6f2299517432bb421c6d9cf8a7d5cc")
        self.assertEqual(manifest["c355_dataset_sha256"], sha(self.previous))
        self.assertEqual(manifest["unique_texts_across_arms"], 288)
        for split, rows in self.d.items():
            self.assertEqual(manifest["splits"][split]["sha256"], sha(rows))

    def test_nonpadding_work_separately_from_equal_padded_slots(self):
        manifest = data.manifest()
        for split, total in (("original", 2844), ("mixed", 3064), ("REGRESSION", 2844), ("CONFIRMATION", 7336)):
            lengths = [len(r["text"].encode("utf-8")) for r in self.d[split]]
            self.assertTrue(all(0 < n <= 126 for n in lengths))
            self.assertEqual(sum(lengths) + 2 * len(lengths), total)
            self.assertEqual(manifest["splits"][split]["nonpadding_tokens"], total)
            self.assertEqual(manifest["splits"][split]["padded_slots"], 128 * len(lengths))
        self.assertEqual(manifest["max_command_bytes"], 84)

    def test_repeated_reads_are_isolated_and_validate_both_selectors(self):
        trial = data.dataset()
        kept = next(r for r in trial["mixed"] if r["id"].startswith("c354-"))
        kept["text"] = "changed"
        self.assertEqual(trial["original"], self.d["original"])
        self.assertEqual(data.dataset(), self.d)
        for split, arm in (("HOLDOUT", "mixed"), ("TRAIN", "flat_aux"), ("CONFIRMATION", None), (True, "mixed")):
            with self.assertRaises(ValueError):
                data.rows(split, arm)
