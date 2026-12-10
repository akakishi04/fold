"""C357 coverage and exposure tests. No neural calls or learned state."""
from __future__ import annotations

from collections import Counter
import hashlib
import itertools
import json
import unittest
from unittest.mock import patch

from fold_lm.v05_benchmarks import c354_command_data as original
from fold_lm.v05_benchmarks import c355_command_data as source
from fold_lm.v05_benchmarks import c356_command_data as previous
from fold_lm.v05_benchmarks import c357_command_data as data


def sha(value):
    encoded = (json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                          allow_nan=False) + "\n").encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def key(row):
    return tuple(row[k] for k in ("mentioned_operation", "language", "lexical_variant", "mode"))


class C357CommandDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = data.dataset()
        cls.fresh = cls.d["CONFIRMATION"]
        cls.a, cls.b = cls.d["union"][:64], cls.d["union"][64:]
        cls.c356 = previous.dataset()
        cls.c355 = source.dataset()
        cls.ancestors = {r["id"]: r for r in cls.c355}

    def test_exposed_regression_exact_inherited_rows(self):
        self.assertEqual(self.d["REGRESSION"], self.c356["REGRESSION"])
        self.assertEqual(self.d["REGRESSION"], source.rows("REGRESSION"))
        self.assertEqual([r["text"] for r in self.d["REGRESSION"]],
                         [r["text"] for r in original.dataset() if r["split"] == "HOLDOUT"])

    def test_half_a_and_repeated_batches_exact_order(self):
        self.assertEqual(self.a, self.c356["mixed"])
        self.assertEqual(self.d["repeat_a"], self.a * 2)
        self.assertEqual(self.d["repeat_b"], self.b * 2)
        for arm in data.ARMS:
            self.assertEqual(data.rows("TRAIN", arm), self.d[arm])

    def test_complement_swaps_imported_lexical_but_keeps_imported_frame(self):
        expected = list(itertools.product(data.OPERATIONS, data.LANGUAGES, range(2), data.MODES))
        for half in (self.a, self.b):
            self.assertEqual(list(map(key, half)), expected)
            origins = Counter()
            for r in half:
                parent = self.ancestors[r["id"]]
                self.assertEqual(r, dict(parent, split="TRAIN"))
                origins[parent["split"]] += 1
            self.assertEqual(origins, {"TRAIN": 32, "CONFIRMATION": 32})
        for op, lang, mode in itertools.product(data.OPERATIONS, data.LANGUAGES, data.MODES):
            def imported(half):
                rows = [r for r in half if (r["mentioned_operation"], r["language"], r["mode"]) == (op, lang, mode)
                        and self.ancestors[r["id"]]["split"] == "CONFIRMATION"]
                self.assertEqual(len(rows), 1)
                return rows[0]
            a, b = imported(self.a), imported(self.b)
            self.assertNotEqual(a["lexical_variant"], b["lexical_variant"])
            self.assertEqual(a["frame"], b["frame"])

    def test_union_preserves_every_original_and_covers_each_cell_twice(self):
        retained = [r for r in self.d["union"] if self.ancestors[r["id"]]["split"] == "TRAIN"]
        self.assertCountEqual(retained, self.c356["original"])
        for a, b in zip(self.a, self.b, strict=True):
            self.assertEqual(key(a), key(b))
            self.assertEqual({self.ancestors[r["id"]]["split"] for r in (a, b)}, {"TRAIN", "CONFIRMATION"})
            self.assertNotEqual(a["text"], b["text"])

    def test_all_training_batches_match_semantic_order_and_frame_marginals(self):
        for arm in data.ARMS:
            self.assertEqual(list(map(key, self.d[arm])), list(map(key, self.a)) * 2)
            for lang, mode in itertools.product(data.LANGUAGES, data.MODES):
                rows = [r for r in self.d[arm] if (r["language"], r["mode"]) == (lang, mode)]
                freq = Counter((self.ancestors[r["id"]]["split"], r["frame"]) for r in rows)
                self.assertEqual(freq, dict.fromkeys(itertools.product(("TRAIN", "CONFIRMATION"), range(2)), 4))

    def test_train_duplicates_intentional_and_eval_disjoint(self):
        for arm in data.ARMS:
            for field in ("id", "text"):
                freq = Counter(r[field] for r in self.d[arm])
                self.assertEqual(set(freq.values()), {1} if arm == "union" else {2})
                self.assertEqual(len(freq), 128 if arm == "union" else 64)
                holdout = {r[field] for r in self.d["REGRESSION"] + self.fresh}
                self.assertEqual(len(holdout), 192)
                self.assertFalse(set(freq) & holdout)
            for split in ("REGRESSION", "CONFIRMATION"):
                self.assertEqual(data.rows(split, arm), self.d[split])

    def test_fresh_cartesian_membership_and_unexposed_text(self):
        expected = list(itertools.product(data.OPERATIONS, data.LANGUAGES, range(2), data.MODES, range(2)))
        self.assertEqual([(*key(r), r["frame"]) for r in self.fresh], expected)
        for field in ("text", "id"):
            self.assertEqual(len({r[field] for r in self.c355 + self.c356["CONFIRMATION"] + self.fresh}), 512)
        for r in self.fresh:
            op, lang, lex, mode = key(r)
            self.assertEqual(r["split"], "CONFIRMATION")
            self.assertEqual(r["text"], data.CONFIRMATION_FRAMES[lang][mode][r["frame"]].format(
                phrase=original.PHRASES[lang][op][lex]))

    def test_all_new_frames_are_distinct_even_before_phrase_substitution(self):
        for lang in data.LANGUAGES:
            frames = [template for library in (original.FRAMES, source.CONFIRMATION_FRAMES,
                      previous.CONFIRMATION_FRAMES, data.CONFIRMATION_FRAMES)
                      for mode in data.MODES for template in library[lang][mode]]
            self.assertEqual(len(set(frames)), 32)
            self.assertTrue(all(t.count("{phrase}") == 1 for t in frames))

    def test_quoted_material_occurs_in_all_modes_for_both_languages(self):
        for lang, quote in (("EN", '"'), ("JA", "「")):
            self.assertEqual({r["mode"] for r in self.fresh if r["language"] == lang and quote in r["text"]},
                             set(data.MODES))

    def test_target_relation_and_fields(self):
        for block in self.d.values():
            for row in block:
                self.assertEqual(set(row), set(self.c355[0]))
                self.assertEqual(row["intent"], "EXECUTE" if row["mode"] == "DO" else "NO_EXECUTE")
                self.assertEqual(row["label"], row["mentioned_operation"] if row["mode"] == "DO" else "NOOP")
                self.assertIn(row["mentioned_operation"], data.OPERATIONS)

    def test_balanced_marginals_and_macro_denominators(self):
        for split, subset in self.d.items():
            unit = 4 if split == "REGRESSION" else 8
            self.assertEqual(Counter(r["label"] for r in subset), {**dict.fromkeys(data.OPERATIONS, unit), "NOOP": unit * 12})
            self.assertEqual(Counter(r["mode"] for r in subset), dict.fromkeys(data.MODES, unit * 4))
            self.assertEqual(Counter(r["language"] for r in subset), dict.fromkeys(data.LANGUAGES, unit * 8))
            self.assertEqual(sum(1 if r["label"] == "NOOP" else 12 for r in subset), unit * 60)

    def test_canonical_dataset_and_split_digests(self):
        m = data.manifest()
        self.assertEqual(set(self.d), {"repeat_a", "repeat_b", "union", "REGRESSION", "CONFIRMATION"})
        self.assertEqual(m["sha256"], sha(self.d))
        self.assertEqual(m["sha256"], "952926831c89ae0f406ea51ac4c88b05015edfde3397cf39ced41c1c48161e78")
        self.assertEqual(m["c355_dataset_sha256"], sha(self.c355))
        self.assertEqual(m["c356_dataset_sha256"], sha(self.c356))
        self.assertEqual(m["unique_texts_across_arms"], 320)
        for split, rows in self.d.items():
            self.assertEqual(m["splits"][split]["sha256"], sha(rows))
            self.assertEqual(m["splits"][split]["unique_ids"], len({r["id"] for r in rows}))
            self.assertEqual(m["splits"][split]["unique_texts"], len({r["text"] for r in rows}))

    def test_equal_nonpadding_work_and_equal_padded_slots(self):
        manifest = data.manifest()
        for split, total in {"repeat_a": 6128, "repeat_b": 6128, "union": 6128,
                             "REGRESSION": 2844, "CONFIRMATION": 7248}.items():
            lengths = [len(r["text"].encode("utf-8")) for r in self.d[split]]
            self.assertTrue(all(0 < n <= 126 for n in lengths))
            self.assertEqual(sum(lengths) + 2 * len(lengths), total)
            self.assertEqual(manifest["splits"][split]["nonpadding_tokens"], total)
            self.assertEqual(manifest["splits"][split]["padded_slots"], 128 * len(lengths))
        self.assertEqual(manifest["max_command_bytes"], 81)

    def test_duplicate_records_are_independent_objects(self):
        trial = data.dataset()
        for arm in ("repeat_a", "repeat_b"):
            trial[arm][0]["text"] = "changed"
            self.assertEqual(trial[arm][64], self.d[arm][0])
        self.assertEqual(trial["union"], self.d["union"])
        self.assertEqual(data.dataset(), self.d)

    def test_reject_nonregistered_splits_and_arms(self):
        for split, arm in (("HOLDOUT", "union"), ("TRAIN", "mixed"), ("CONFIRMATION", None), (True, "repeat_a")):
            with self.assertRaises(ValueError):
                data.rows(split, arm)

    def test_reject_provenance_collision_with_prior_confirmation(self):
        for lang in data.LANGUAGES:
            with patch.dict(data.CONFIRMATION_FRAMES[lang], {"DO": previous.CONFIRMATION_FRAMES[lang]["DO"]}):
                with self.assertRaises(ValueError):
                    data.dataset()

    def test_reject_overlong_confirmation_without_truncation(self):
        with patch.dict(data.CONFIRMATION_FRAMES["JA"], {"QUOTED": ("あ" * 43 + "{phrase}", "「{phrase}」")}):
            with self.assertRaises(ValueError):
                data.dataset()
