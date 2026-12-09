"""C355 prospective split contracts; no model fitting or cohort inference."""
from __future__ import annotations

from collections import Counter
import hashlib
import itertools
import json
import unittest

from fold_lm.v05 import factored_command_selector as selector
from fold_lm.v05_benchmarks import c354_command_data as original
from fold_lm.v05_benchmarks import c355_command_data as data


class C355CommandDataTests(unittest.TestCase):
    def test_01_complete_unique_rows_and_schema(self):
        rows = data.dataset()
        self.assertEqual(len(rows), 256)
        self.assertEqual(len({row["id"] for row in rows}), 256)
        self.assertEqual(len({row["text"] for row in rows}), 256)
        keys = {"id", "text", "label", "language", "lexical_variant", "mode", "frame", "split",
                "mentioned_operation", "intent"}
        self.assertTrue(all(set(row) == keys for row in rows))

    def test_02_original_membership_text_labels_and_metadata_are_preserved(self):
        inherited = data.dataset()[:128]
        for old, new in zip(original.dataset(), inherited, strict=True):
            projection = {key: new[key] for key in old}
            projection["split"] = "HOLDOUT" if new["split"] == "REGRESSION" else new["split"]
            self.assertEqual(projection, old)

    def test_03_training_projection_is_exactly_the_original_training_set(self):
        old = [row for row in original.dataset() if row["split"] == "TRAIN"]
        new = [{key: row[key] for key in old[0]} for row in data.rows("TRAIN")]
        self.assertEqual(new, old)
        self.assertEqual(hashlib.sha256(selector.blob(new)).hexdigest(), original.manifest()["splits"]["TRAIN"]["sha256"])

    def test_04_regression_is_exactly_the_exposed_original_holdout(self):
        old = [row for row in original.dataset() if row["split"] == "HOLDOUT"]
        new = [{key: row[key] for key in old[0]} for row in data.rows("REGRESSION")]
        for row in new:
            row["split"] = "HOLDOUT"
        self.assertEqual(new, old)
        self.assertFalse(data.manifest()["regression_is_fresh_holdout"])

    def test_05_inherited_operation_association_follows_product_order(self):
        coordinates = itertools.product(selector.MENTIONED_LABELS, data.LANGUAGES, range(2), data.MODES, range(2))
        for row, (action, language, lexical, mode, frame) in zip(data.dataset()[:128], coordinates, strict=True):
            self.assertEqual((row["mentioned_operation"], row["language"], row["lexical_variant"], row["mode"], row["frame"]),
                             (action, language, lexical, mode, frame))
            self.assertEqual(row["split"], "TRAIN" if lexical == frame else "REGRESSION")

    def test_06_confirmation_covers_full_cross_product(self):
        coordinates = list(itertools.product(selector.MENTIONED_LABELS, data.LANGUAGES, range(2), data.MODES, range(2)))
        actual = [(row["mentioned_operation"], row["language"], row["lexical_variant"], row["mode"], row["frame"])
                  for row in data.rows("CONFIRMATION")]
        self.assertEqual(actual, coordinates)
        self.assertEqual(len(actual), len(set(actual)))

    def test_07_split_memberships_are_disjoint_in_both_text_and_id(self):
        sets = [{row[key] for row in data.rows(split)} for key in ("text", "id") for split in data.SPLITS]
        for offset in (0, 3):
            for left, right in itertools.combinations(sets[offset:offset + 3], 2):
                self.assertFalse(left & right)
        self.assertEqual([len(data.rows(split)) for split in data.SPLITS], [64, 64, 128])

    def test_08_mode_is_supervision_and_only_do_executes(self):
        for row in data.dataset():
            self.assertEqual(row["intent"], "EXECUTE" if row["mode"] == "DO" else "NO_EXECUTE")
            self.assertEqual(row["label"], row["mentioned_operation"] if row["mode"] == "DO" else "NOOP")
            self.assertIn(row["mentioned_operation"], selector.MENTIONED_LABELS)

    def test_09_class_language_mode_and_intent_counts_are_derived(self):
        for split, scale in (("TRAIN", 1), ("REGRESSION", 1), ("CONFIRMATION", 2)):
            rows = data.rows(split)
            self.assertEqual(Counter(row["label"] for row in rows),
                             {"ASSERT": 4 * scale, "REPLACE": 4 * scale, "RETRACT": 4 * scale,
                              "END_SCOPE": 4 * scale, "NOOP": 48 * scale})
            self.assertEqual(Counter(row["language"] for row in rows), {"EN": 32 * scale, "JA": 32 * scale})
            self.assertEqual(Counter(row["mode"] for row in rows), dict.fromkeys(data.MODES, 16 * scale))
            self.assertEqual(Counter(row["mentioned_operation"] for row in rows),
                             dict.fromkeys(selector.MENTIONED_LABELS, 16 * scale))
            self.assertEqual(Counter(row["intent"] for row in rows), {"EXECUTE": 16 * scale, "NO_EXECUTE": 48 * scale})

    def test_10_shared_weights_balance_executed_classes_without_rebalancing_intent(self):
        rows = data.rows("TRAIN")
        mass = {field: Counter() for field in ("label", "mentioned_operation", "intent")}
        for row in rows:
            weight = 1.0 / 12.0 if row["label"] == "NOOP" else 1.0
            for field in mass:
                mass[field][row[field]] += weight
        for value in mass["label"].values():
            self.assertAlmostEqual(value, 4.0)
        for value in mass["mentioned_operation"].values():
            self.assertAlmostEqual(value, 5.0)
        self.assertAlmostEqual(mass["intent"]["EXECUTE"], 16.0)
        self.assertAlmostEqual(mass["intent"]["NO_EXECUTE"], 4.0)

    def test_11_confirmation_uses_only_original_known_verbs(self):
        self.assertEqual(data.PHRASES, original.PHRASES)
        for row in data.rows("CONFIRMATION"):
            phrase = original.PHRASES[row["language"]][row["mentioned_operation"]][row["lexical_variant"]]
            self.assertEqual(row["text"], data.CONFIRMATION_FRAMES[row["language"]][row["mode"]][row["frame"]].format(phrase=phrase))
        for language, action, lexical in itertools.product(data.LANGUAGES, selector.MENTIONED_LABELS, range(2)):
            subset = [row for row in data.rows("CONFIRMATION") if row["language"] == language
                      and row["mentioned_operation"] == action and row["lexical_variant"] == lexical]
            self.assertEqual(Counter(row["mode"] for row in subset), dict.fromkeys(data.MODES, 2))

    def test_12_new_frames_are_distinct_and_keep_literal_nonexecution_context(self):
        for language in data.LANGUAGES:
            for mode in data.MODES:
                frames = data.CONFIRMATION_FRAMES[language][mode]
                self.assertEqual(len(frames), 2)
                self.assertEqual(len(set(frames)), 2)
                self.assertFalse(set(frames) & set(original.FRAMES[language][mode]))
                self.assertTrue(all(frame.count("{phrase}") == 1 for frame in frames))
        self.assertEqual(data.CONFIRMATION_FRAMES["EN"]["NEGATED"],
                         ("Do not attempt to {phrase}.", "There is no instruction to {phrase}."))
        self.assertEqual(data.CONFIRMATION_FRAMES["JA"]["NEGATED"],
                         ("{phrase}することは禁止です。", "{phrase}しないようにしてください。"))
        self.assertEqual(data.CONFIRMATION_FRAMES["EN"]["QUESTION"],
                         ('Can you explain "{phrase}"?', 'How would you define "{phrase}"?'))
        self.assertEqual(data.CONFIRMATION_FRAMES["JA"]["QUESTION"],
                         ("「{phrase}」という表現を説明してください。", "「{phrase}」の意味を教えてください。"))

    def test_13_every_text_fits_exact_utf8_limit_without_truncation(self):
        rows = data.dataset()
        lengths = [len(selector.command_bytes(row["text"])) for row in rows]
        self.assertEqual(max(lengths), 78)
        self.assertLessEqual(max(lengths), 126)
        tokens = selector.encode_commands([row["text"] for row in rows])
        selector.validate_tokens(tokens)
        for row, encoded, length in zip(rows, tokens.tolist(), lengths, strict=True):
            self.assertEqual(bytes(encoded[1:length + 1]).decode("utf-8"), row["text"])
            self.assertEqual(encoded[length + 1], selector.EOS)

    def test_14_manifest_hashes_the_exact_actual_rows(self):
        manifest, rows = data.manifest(), data.dataset()
        self.assertEqual(manifest["sha256"], hashlib.sha256(selector.blob(rows)).hexdigest())
        for split in data.SPLITS:
            subset = data.rows(split)
            self.assertEqual(manifest["splits"][split]["sha256"], hashlib.sha256(selector.blob(subset)).hexdigest())
            self.assertEqual(manifest["splits"][split]["rows"], len(subset))
        self.assertEqual(manifest["sha256"], "81a445bea4d98374cd92056acf86b97e06fc10e2fa0c7948f6b2f0b6638727f9")

    def test_15_manifest_records_canonical_parent_bindings(self):
        manifest, parent = data.manifest(), original.manifest()
        self.assertEqual(manifest["inherited_c354_dataset_sha256"], parent["sha256"])
        self.assertEqual(manifest["inherited_c354_train_sha256"], parent["splits"]["TRAIN"]["sha256"])
        self.assertEqual(manifest["inherited_c354_holdout_sha256"], parent["splits"]["HOLDOUT"]["sha256"])
        self.assertEqual(parent["sha256"], "fdf7a974c6d9b09b67c783dc79cd42a252a6fa099047047c803776436030a838")

    def test_16_manifest_counts_and_token_work_are_recomputed(self):
        manifest = data.manifest()
        fields = {"classes": "label", "mentioned_operations": "mentioned_operation", "intents": "intent",
                  "languages": "language", "modes": "mode"}
        for split, expected_tokens in (("TRAIN", 2844), ("REGRESSION", 2844), ("CONFIRMATION", 6568)):
            rows = data.rows(split)
            for output, field in fields.items():
                self.assertEqual(manifest["splits"][split][output], dict(sorted(Counter(row[field] for row in rows).items())))
            actual_tokens = sum(len(row["text"].encode("utf-8")) + 2 for row in rows)
            self.assertEqual(manifest["splits"][split]["nonpadding_tokens"], actual_tokens)
            self.assertEqual(actual_tokens, expected_tokens)
        self.assertEqual(manifest["rows"], 256)
        self.assertEqual(manifest["runtime_input"], "text only")
        json.dumps(manifest, allow_nan=False)

    def test_17_dataset_and_manifest_return_independent_mutable_containers(self):
        first, second = data.dataset(), data.dataset()
        first[0]["label"] = "NOOP"
        first.pop()
        self.assertEqual(second, data.dataset())
        manifest = data.manifest()
        manifest["confirmation_frames"]["EN"]["DO"][0] = "changed"
        manifest["splits"]["TRAIN"]["classes"]["NOOP"] = 0
        self.assertEqual(data.manifest()["confirmation_frames"]["EN"]["DO"][0], "I ask you to {phrase}.")
        self.assertEqual(data.manifest()["splits"]["TRAIN"]["classes"]["NOOP"], 48)

    def test_18_split_selection_rejects_noncanonical_names(self):
        for split in (None, True, False, 0, "HOLDOUT", "train", "", ["TRAIN"]):
            with self.subTest(split=split), self.assertRaises(ValueError):
                data.rows(split)

    def test_19_metadata_indices_are_exact_integers_and_labels_are_strings(self):
        for row in data.dataset():
            for key in ("frame", "lexical_variant"):
                self.assertIs(type(row[key]), int)
                self.assertIn(row[key], (0, 1))
            for key in ("id", "text", "label", "language", "mode", "split", "mentioned_operation", "intent"):
                self.assertIs(type(row[key]), str)
        self.assertEqual([row["id"] for row in data.rows("CONFIRMATION")],
                         [f"c355-confirmation-{index:03d}" for index in range(128)])

    def test_20_original_source_data_are_unchanged_by_new_generation(self):
        before = selector.blob(dict(rows=original.dataset(), manifest=original.manifest(),
                                    phrases=original.PHRASES, frames=original.FRAMES))
        data.dataset()
        data.manifest()
        after = selector.blob(dict(rows=original.dataset(), manifest=original.manifest(),
                                   phrases=original.PHRASES, frames=original.FRAMES))
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
