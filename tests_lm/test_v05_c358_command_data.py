"""Deterministic C358 corpus contracts; no models, fitting, or training."""

from collections import Counter, defaultdict
from copy import deepcopy
import hashlib
import json
from string import Formatter
import unittest
from unittest.mock import patch

from fold_lm.v05_benchmarks import c358_command_data as corpus
from fold_lm.v05_benchmarks.c358_command_frames import (
    FRAMES, MODE_LABELS, PROVENANCE, UNKNOWN_PHRASES,
)


COUNTS = {
    "TRAIN": 256, "DEV": 64, "FRESH_FRAME": 256,
    "FRESH_PHRASE": 256, "FRESH_BOTH": 256, "REGRESSION": 64,
}
OPERATIONS = ("ASSERT", "REPLACE", "RETRACT", "END_SCOPE")
MODES = ("DO", "NEGATED", "QUOTED", "QUESTION")
LANGUAGES = ("EN", "JA")
COLD_SPLITS = {"FRESH_PHRASE", "FRESH_BOTH"}


def canonical_digest(value):
    encoded = (json.dumps(value, ensure_ascii=False, sort_keys=True,
                          separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def historical_texts():
    """Collect historical source text independently of C358's overlap helper."""
    pending = [module.dataset() for module in (
        corpus.original, corpus.c355_command_data,
        corpus.c356_command_data, corpus.c357_command_data,
    )]
    result = set()
    while pending:
        value = pending.pop()
        if isinstance(value, dict):
            if isinstance(value.get("text"), str):
                result.add(value["text"])
            pending.extend(value.values())
        elif isinstance(value, (list, tuple)):
            pending.extend(value)
    return result


class C358CommandDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.all_rows = corpus.dataset()
        cls.parts = {split: [r for r in cls.all_rows if r["split"] == split]
                     for split in COUNTS}
        cls.old_texts = historical_texts()

    def assert_rejected(self, rows):
        with self.assertRaises(ValueError):
            corpus.validate_rows(rows)

    def select_group(self, rows, split="TRAIN", language="EN", operation="ASSERT"):
        first = next(r for r in rows if r["split"] == split
                     and r["language"] == language and r["mentioned_operation"] == operation)
        return [r for r in rows if r["source_group_id"] == first["source_group_id"]]

    def test_template_contract_keeps_frame_provenance_distinct_from_quartets(self):
        self.assertEqual(set(FRAMES), set(LANGUAGES))
        self.assertEqual(MODE_LABELS, {
            "DO": "MENTIONED_OPERATION", "NEGATED": "NOOP",
            "QUOTED": "NOOP", "QUESTION": "NOOP",
        })
        family_groups = set()
        for language, families in FRAMES.items():
            self.assertEqual(Counter(f["split"] for f in families.values()),
                             {"TRAIN": 4, "DEV": 1, "TEST": 4})
            known = {p for variants in corpus.original.PHRASES[language].values() for p in variants}
            cold = [p for variants in UNKNOWN_PHRASES[language].values() for p in variants]
            self.assertEqual(set(UNKNOWN_PHRASES[language]), set(OPERATIONS))
            self.assertEqual(len(cold), 8)
            self.assertEqual(len(set(cold)), 8)
            self.assertTrue(known.isdisjoint(cold))
            for operation in OPERATIONS:
                self.assertEqual(len(UNKNOWN_PHRASES[language][operation]), 2)
            for family_id, family in families.items():
                with self.subTest(language=language, family=family_id):
                    self.assertEqual(family["provenance"], PROVENANCE)
                    self.assertNotIn(family["source_group"], family_groups)
                    family_groups.add(family["source_group"])
                    self.assertEqual(set(family["frames"]), set(MODES))
                    self.assertEqual(set(family["rationale"]), set(MODES))
                    for mode, frame in family["frames"].items():
                        fields = [(name, spec, conversion) for _, name, spec, conversion
                                  in Formatter().parse(frame) if name is not None]
                        self.assertEqual(fields, [("phrase", "", None)])
                        self.assertTrue(family["rationale"][mode])
                    rendered = [r for r in self.all_rows
                                if r["frame_family"] == language + "/" + family_id]
                    expected_splits = {
                        "TRAIN": {"TRAIN", "FRESH_PHRASE"},
                        "DEV": {"DEV"}, "TEST": {"FRESH_FRAME", "FRESH_BOTH"},
                    }[family["split"]]
                    self.assertEqual({r["split"] for r in rendered}, expected_splits)
                    self.assertGreater(len({r["source_group_id"] for r in rendered}), 1)
            self.assertTrue(any('"' in f["frames"]["DO"] or "「" in f["frames"]["DO"]
                                for f in families.values()))
            for mode in MODES:
                self.assertTrue(any('"' not in f["frames"][mode] and "「" not in f["frames"][mode]
                                    for f in families.values()))
        self.assertEqual(len(family_groups), 18)

    def test_deterministic_counts_and_balanced_design(self):
        self.assertEqual(self.all_rows, corpus.dataset())
        self.assertIsNot(self.all_rows, corpus.dataset())
        self.assertEqual(Counter(r["split"] for r in self.all_rows), COUNTS)
        self.assertEqual(len(self.all_rows), 1152)
        for split, expected_count in COUNTS.items():
            with self.subTest(split=split):
                part = self.parts[split]
                expected_cells = {(language, operation, mode): expected_count // 32
                                  for language in LANGUAGES for operation in OPERATIONS for mode in MODES}
                self.assertEqual(Counter((r["language"], r["mentioned_operation"], r["mode"])
                                         for r in part), expected_cells)
                self.assertEqual(Counter(r["label"] for r in part), {
                    **{operation: expected_count // 16 for operation in OPERATIONS},
                    "NOOP": expected_count * 3 // 4,
                })
                self.assertEqual(corpus.rows(split), part)

    def test_quartets_preserve_operation_labels_and_row_split(self):
        groups = defaultdict(list)
        for row in self.all_rows:
            groups[row["source_group_id"]].append(row)
        self.assertEqual(len(groups), 288)
        self.assertEqual(Counter(group[0]["split"] for group in groups.values()),
                         {split: count // 4 for split, count in COUNTS.items()})
        for group_id, group in groups.items():
            with self.subTest(group=group_id):
                self.assertEqual(len(group), 4)
                self.assertEqual({r["mode"] for r in group}, set(MODES))
                for key in ("split", "stratum", "language", "frame_family", "phrase_family",
                            "phrase", "mentioned_operation", "lexical_variant", "contrast_group_id"):
                    self.assertEqual(len({r[key] for r in group}), 1, key)
                self.assertEqual(group[0]["contrast_group_id"], group_id)
                for row in group:
                    expected = row["mentioned_operation"] if row["mode"] == "DO" else "NOOP"
                    self.assertEqual(row["label"], expected)
                    self.assertEqual(row["expected_operation"], expected)
                    self.assertEqual(row["intent"], "EXECUTE" if row["mode"] == "DO" else "NO_EXECUTE")

    def test_frame_and_phrase_exposure_strata_are_independent(self):
        frames = {split: {r["frame_family"] for r in part} for split, part in self.parts.items()}
        phrases = {split: {r["phrase"] for r in part} for split, part in self.parts.items()}
        self.assertEqual(corpus.PRIMARY_SPLIT, "FRESH_FRAME")
        for left, right in (("TRAIN", "DEV"), ("TRAIN", "FRESH_FRAME"), ("DEV", "FRESH_FRAME")):
            self.assertTrue(frames[left].isdisjoint(frames[right]))
        self.assertEqual(frames["TRAIN"], frames["FRESH_PHRASE"])
        self.assertEqual(frames["FRESH_FRAME"], frames["FRESH_BOTH"])
        self.assertEqual(len(frames["TRAIN"]), 8)
        self.assertEqual(len(frames["DEV"]), 2)
        self.assertEqual(len(frames["FRESH_FRAME"]), 8)
        for split in ("DEV", "FRESH_FRAME", "REGRESSION"):
            self.assertEqual(phrases[split], phrases["TRAIN"])
        self.assertEqual(phrases["FRESH_PHRASE"], phrases["FRESH_BOTH"])
        self.assertTrue(phrases["TRAIN"].isdisjoint(phrases["FRESH_PHRASE"]))
        self.assertEqual(len(phrases["TRAIN"]), 16)
        self.assertEqual(len(phrases["FRESH_PHRASE"]), 16)

    def test_exposure_metadata_matches_actual_training_and_history(self):
        train_texts = {r["text"] for r in self.parts["TRAIN"]}
        train_frames = {r["frame_family"] for r in self.parts["TRAIN"]}
        train_phrases = {r["phrase"] for r in self.parts["TRAIN"]}
        for row in self.all_rows:
            expected = {
                "text_seen_in_train": row["text"] in train_texts,
                "frame_seen_in_train": row["frame_family"] in train_frames,
                "phrase_seen_in_train": row["phrase"] in train_phrases,
                "phrase_semantics_taught_in_train": row["phrase"] in train_phrases,
                "old_experiment_exposed": row["text"] in self.old_texts,
            }
            self.assertEqual(row["exposure"], expected, row["id"])
            self.assertTrue(all(type(value) is bool for value in row["exposure"].values()))

    def test_new_rows_bind_to_complete_untruncated_source_templates(self):
        for row in self.all_rows:
            if row["split"] == "REGRESSION":
                continue
            language, family_id = row["frame_family"].split("/")
            self.assertEqual(language, row["language"])
            family = FRAMES[language][family_id]
            lexicon = UNKNOWN_PHRASES if row["split"] in COLD_SPLITS else corpus.original.PHRASES
            self.assertIs(type(row["lexical_variant"]), int)
            self.assertIn(row["lexical_variant"], (0, 1))
            phrase = lexicon[language][row["mentioned_operation"]][row["lexical_variant"]]
            self.assertEqual(row["phrase"], phrase)
            self.assertEqual(row["text"], family["frames"][row["mode"]].format(phrase=phrase))
            self.assertEqual(row["label_rationale"], family["rationale"][row["mode"]])
            self.assertEqual(row["provenance"], PROVENANCE)
            self.assertIsNone(row["source_id"])

    def test_every_text_has_one_operation_and_fits_utf8_budget(self):
        all_phrases = {phrase for inventory in (corpus.original.PHRASES, UNKNOWN_PHRASES)
                       for language in inventory.values() for variants in language.values() for phrase in variants}
        self.assertEqual(corpus.BYTE_LIMIT, 126)
        for row in self.all_rows:
            self.assertEqual(sum(row["text"].count(phrase) for phrase in all_phrases), 1, row["id"])
            self.assertEqual(row["text"].count(row["phrase"]), 1)
            self.assertTrue(row["text"].strip())
            self.assertNotIn("\x00", row["text"])
            self.assertLessEqual(len(row["text"].encode("utf-8")), 126)

    def test_no_exact_new_text_leakage_and_regression_associations_are_inherited(self):
        texts = [row["text"] for row in self.all_rows]
        self.assertEqual(len(texts), len(set(texts)))
        self.assertEqual(len({row["id"] for row in self.all_rows}), len(self.all_rows))
        fresh = {row["text"] for row in self.all_rows if row["split"] != "REGRESSION"}
        self.assertTrue(fresh.isdisjoint(self.old_texts))
        prior = {row["id"]: row for row in corpus.c355_command_data.rows("REGRESSION")}
        self.assertEqual({row["source_id"] for row in self.parts["REGRESSION"]}, set(prior))
        for row in self.parts["REGRESSION"]:
            self.assertIn(row["text"], self.old_texts)
            inherited = prior[row["source_id"]]
            for key in ("text", "label", "mentioned_operation", "mode", "intent", "language", "lexical_variant"):
                self.assertEqual(row[key], inherited[key], key)

    def test_manifest_hashes_counts_and_scope_describe_actual_rows(self):
        manifest = corpus.manifest()
        self.assertEqual(manifest, corpus.manifest())
        self.assertEqual(manifest["rows"], len(self.all_rows))
        self.assertEqual(manifest["sha256"], canonical_digest(self.all_rows))
        self.assertEqual(manifest["historical_distinct_texts"], len(self.old_texts))
        self.assertEqual(manifest["historical_texts_sha256"], canonical_digest(sorted(self.old_texts)))
        self.assertEqual(manifest["max_command_bytes"], max(len(r["text"].encode("utf-8")) for r in self.all_rows))
        self.assertEqual(manifest["primary_split"], "FRESH_FRAME")
        self.assertEqual(manifest["runtime_input"], "text only")
        self.assertIs(manifest["cold_semantics_taught"], False)
        self.assertIs(manifest["regression_is_fresh_holdout"], False)
        for split, part in self.parts.items():
            entry = manifest["splits"][split]
            self.assertEqual(entry["rows"], len(part))
            self.assertEqual(entry["sha256"], canonical_digest(part))
            for field, key in (("classes", "label"), ("languages", "language"), ("modes", "mode")):
                self.assertEqual(entry[field], dict(Counter(r[key] for r in part)))
            for field, key in (("source_groups", "source_group_id"),
                               ("contrast_groups", "contrast_group_id"), ("frame_families", "frame_family")):
                self.assertEqual(entry[field], len({r[key] for r in part}))
            self.assertEqual(entry["nonpadding_tokens"], sum(len(r["text"].encode("utf-8")) + 2 for r in part))

    def test_rejects_wrong_operation_labels_and_intents(self):
        for mode, field, replacement in (
            ("DO", "label", "NOOP"), ("DO", "expected_operation", "NOOP"),
            ("NEGATED", "label", "ASSERT"), ("QUOTED", "expected_operation", "ASSERT"),
            ("DO", "intent", "NO_EXECUTE"), ("QUESTION", "intent", "EXECUTE"),
        ):
            with self.subTest(mode=mode, field=field):
                rows = deepcopy(self.all_rows)
                row = next(r for r in self.select_group(rows) if r["mode"] == mode)
                row[field] = replacement
                self.assert_rejected(rows)

    def test_rejects_incomplete_or_split_quartets(self):
        self.assert_rejected(deepcopy(self.all_rows[:-1]))
        for mutation in ("mode", "split", "group"):
            with self.subTest(mutation=mutation):
                rows = deepcopy(self.all_rows)
                row = self.select_group(rows)[0]
                if mutation == "mode":
                    row["mode"] = "NEGATED"
                    row["label"] = row["expected_operation"] = "NOOP"
                    row["intent"] = "NO_EXECUTE"
                elif mutation == "split":
                    row["split"] = row["stratum"] = "DEV"
                else:
                    row["source_group_id"] = row["contrast_group_id"] = "orphan-quartet"
                self.assert_rejected(rows)

    def test_rejects_duplicate_ids_or_texts(self):
        for field in ("id", "text"):
            with self.subTest(field=field):
                rows = deepcopy(self.all_rows)
                rows[0][field] = rows[1][field]
                self.assert_rejected(rows)

    def test_rejects_false_or_nonboolean_exposure_metadata(self):
        for split, field in (
            ("TRAIN", "text_seen_in_train"), ("FRESH_FRAME", "frame_seen_in_train"),
            ("FRESH_PHRASE", "phrase_seen_in_train"),
            ("FRESH_BOTH", "phrase_semantics_taught_in_train"),
            ("REGRESSION", "old_experiment_exposed"),
        ):
            with self.subTest(split=split, field=field):
                rows = deepcopy(self.all_rows)
                row = self.select_group(rows, split=split)[0]
                row["exposure"][field] = not row["exposure"][field]
                self.assert_rejected(rows)
        rows = deepcopy(self.all_rows)
        rows[0]["exposure"]["text_seen_in_train"] = 1
        self.assert_rejected(rows)

    def test_rejects_a_second_registered_operation_phrase(self):
        for language in LANGUAGES:
            for operation in ("ASSERT", "RETRACT"):
                with self.subTest(language=language, second_operation=operation):
                    rows = deepcopy(self.all_rows)
                    row = self.select_group(rows, language=language)[0]
                    second = corpus.original.PHRASES[language][operation][1]
                    row["text"] += " " + second
                    row["exposure"]["text_seen_in_train"] = False
                    self.assertLessEqual(len(row["text"].encode("utf-8")), 126)
                    self.assert_rejected(rows)

    def test_rejects_unregistered_phrases_and_balanced_operation_reassignment(self):
        rows = deepcopy(self.all_rows)
        for row in self.select_group(rows):
            row["text"] = row["text"].replace(row["phrase"], "invented-operation")
            row["phrase"] = "invented-operation"
        self.assert_rejected(rows)
        rows = deepcopy(self.all_rows)
        first = self.select_group(rows, operation="ASSERT")
        second = self.select_group(rows, operation="REPLACE")
        for group, changed_operation in ((first, "REPLACE"), (second, "ASSERT")):
            for row in group:
                row["mentioned_operation"] = changed_operation
                if row["mode"] == "DO":
                    row["label"] = row["expected_operation"] = changed_operation
        self.assertEqual(Counter(r["label"] for r in rows), Counter(r["label"] for r in self.all_rows))
        self.assert_rejected(rows)

    def test_rejects_unregistered_source_metadata_and_row_schema(self):
        for field, replacement in (
            ("frame_family", "EN/unregistered_frame"), ("phrase_family", "EN/ASSERT/unregistered_phrase"),
            ("lexical_variant", 2), ("source_id", "invented-parent-row"),
            ("provenance", "unverified source"), ("label_rationale", "An unreviewed replacement rationale."),
        ):
            with self.subTest(field=field):
                rows = deepcopy(self.all_rows)
                for row in self.select_group(rows):
                    row[field] = replacement
                self.assert_rejected(rows)
        rows = deepcopy(self.all_rows)
        rows[0]["extra_field"] = "unregistered"
        self.assert_rejected(rows)
        rows = deepcopy(self.all_rows)
        del rows[0]["label_rationale"]
        self.assert_rejected(rows)

    def test_rejects_empty_nul_and_utf8_overbudget_text(self):
        for mutation in ("empty", "nul", "utf8"):
            with self.subTest(mutation=mutation):
                rows = deepcopy(self.all_rows)
                row = self.select_group(rows)[0]
                if mutation == "empty":
                    row["text"] = ""
                elif mutation == "nul":
                    row["text"] += "\x00"
                else:
                    additions = (126 - len(row["text"].encode("utf-8"))) // 3 + 1
                    row["text"] += "界" * additions
                    self.assertLessEqual(len(row["text"]), 126)
                    self.assertGreater(len(row["text"].encode("utf-8")), 126)
                row["exposure"]["text_seen_in_train"] = False
                self.assert_rejected(rows)

    def test_rejects_a_fresh_text_found_in_the_historical_inventory(self):
        rows = deepcopy(self.all_rows)
        selected = self.select_group(rows, split="FRESH_FRAME")[0]
        expanded_history = frozenset(self.old_texts | {selected["text"]})
        selected["exposure"]["old_experiment_exposed"] = True
        with patch.object(corpus, "_historical_texts", return_value=expanded_history):
            self.assert_rejected(rows)


if __name__ == "__main__":
    unittest.main()
