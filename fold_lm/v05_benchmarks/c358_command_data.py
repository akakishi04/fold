"""Prospective grouped command corpus for the C358 core ablation.

One referenced operation is paired with four speech modes. Metadata and gold
labels are for supervision/audit only; models receive raw command bytes.
Cold phrase strata deliberately have no semantic exposure in TRAIN.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from functools import lru_cache
import hashlib
import itertools
import json

from . import c354_command_data as original
from . import c355_command_data, c356_command_data, c357_command_data
from .c358_command_frames import FRAMES, UNKNOWN_PHRASES

LABELS = ("ASSERT", "REPLACE", "RETRACT", "END_SCOPE", "NOOP")
LANGUAGES = ("EN", "JA")
MODES = ("DO", "NEGATED", "QUOTED", "QUESTION")
SPLITS = ("TRAIN", "DEV", "FRESH_FRAME", "FRESH_PHRASE", "FRESH_BOTH", "REGRESSION")
EXPECTED_ROWS = dict(TRAIN=256, DEV=64, FRESH_FRAME=256, FRESH_PHRASE=256,
                     FRESH_BOTH=256, REGRESSION=64)
PRIMARY_SPLIT = "FRESH_FRAME"
BYTE_LIMIT = 126
PROVENANCE = "separately authored prospective templates; no observed model errors used"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def blob(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True,
                       separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")


def digest(value):
    return hashlib.sha256(blob(value)).hexdigest()


@lru_cache(maxsize=1)
def _historical_texts():
    def collect(value):
        if type(value) is list:
            return set().union(*(collect(v) for v in value))
        if type(value) is dict:
            if "text" in value:
                return {value["text"]}
            return set().union(*(collect(v) for v in value.values()))
        return set()
    return frozenset().union(*(collect(module.dataset()) for module in
        (original, c355_command_data, c356_command_data, c357_command_data)))


def _frame_split(family):
    split = family["split"]
    require(split in ("TRAIN", "DEV", "TEST"), "frame family split")
    return split


def _new_rows():
    result = []
    for split in SPLITS[:-1]:
        frame_split = "TRAIN" if split in ("TRAIN", "FRESH_PHRASE") else "DEV" if split == "DEV" else "TEST"
        cold = split in ("FRESH_PHRASE", "FRESH_BOTH")
        phrase_source = UNKNOWN_PHRASES if cold else original.PHRASES
        for language in LANGUAGES:
            for family_id, family in sorted(FRAMES[language].items()):
                if _frame_split(family) != frame_split:
                    continue
                for operation, variant in itertools.product(LABELS[:-1], range(2)):
                    phrase = phrase_source[language][operation][variant]
                    phrase_id = ("cold" if cold else "known") + str(variant)
                    group = f"c358-{language}-{family_id}-{operation}-{phrase_id}"
                    for mode in MODES:
                        text = family["frames"][mode].format(phrase=phrase)
                        result.append(dict(
                            id=f"{group}-{mode}", text=text, label=operation if mode == "DO" else "NOOP",
                            expected_operation=operation if mode == "DO" else "NOOP",
                            mentioned_operation=operation, language=language, mode=mode,
                            intent="EXECUTE" if mode == "DO" else "NO_EXECUTE",
                            split=split, stratum=split, source_group_id=group, contrast_group_id=group,
                            frame_family=language + "/" + family_id,
                            phrase_family=language + "/" + operation + "/" + phrase_id,
                            phrase=phrase, lexical_variant=variant,
                            exposure=dict(text_seen_in_train=split == "TRAIN",
                                frame_seen_in_train=frame_split == "TRAIN",
                                phrase_seen_in_train=not cold,
                                phrase_semantics_taught_in_train=not cold,
                                old_experiment_exposed=False),
                            provenance=PROVENANCE, label_rationale=family["rationale"][mode],
                            source_id=None))
    return result


def _regression_rows():
    result = []
    for row in c355_command_data.rows("REGRESSION"):
        operation = row["mentioned_operation"]
        language = row["language"]
        variant = row["lexical_variant"]
        group = f"c358-regression-{language}-{operation}-{variant}-{row['frame']}"
        result.append(dict(
            id="c358-regression-" + row["id"], text=row["text"], label=row["label"],
            expected_operation=row["label"], mentioned_operation=operation,
            language=language, mode=row["mode"], intent=row["intent"],
            split="REGRESSION", stratum="REGRESSION", source_group_id=group,
            contrast_group_id=group, frame_family=f"exposed/{language}/{row['frame']}",
            phrase_family=f"{language}/{operation}/known{variant}",
            phrase=original.PHRASES[language][operation][variant], lexical_variant=variant,
            exposure=dict(text_seen_in_train=False, frame_seen_in_train=False,
                phrase_seen_in_train=True, phrase_semantics_taught_in_train=True,
                old_experiment_exposed=True),
            provenance="C354 HOLDOUT reused as exposed regression via unchanged C355 association",
            label_rationale="Inherited fixed operation/NOOP label; no new semantic annotation.",
            source_id=row["id"]))
    return result


def validate_rows(all_rows):
    require(type(all_rows) is list and len(all_rows) == sum(EXPECTED_ROWS.values()), "complete corpus")
    require(len({r["id"] for r in all_rows}) == len(all_rows), "unique row IDs")
    require(len({r["text"] for r in all_rows}) == len(all_rows), "unique raw texts")
    require(set(FRAMES) == set(LANGUAGES) and set(UNKNOWN_PHRASES) == set(LANGUAGES), "bilingual corpus")
    for language in LANGUAGES:
        families = FRAMES[language]
        require(Counter(_frame_split(f) for f in families.values()) == dict(TRAIN=4, DEV=1, TEST=4),
                "four train, one development, four held-out frame families")
        require(set(UNKNOWN_PHRASES[language]) == set(LABELS[:-1]), "complete cold phrase labels")
        for operation in LABELS[:-1]:
            phrases = UNKNOWN_PHRASES[language][operation]
            require(type(phrases) in (list, tuple) and len(phrases) == len(set(phrases)) == 2
                    and not set(phrases) & set(original.PHRASES[language][operation]), "distinct cold phrases")
        for family in families.values():
            require(set(family["frames"]) == set(family["rationale"]) == set(MODES), "complete contrast family")
            require(all(type(t) is str and t.count("{phrase}") == 1 for t in family["frames"].values()),
                    "single mentioned phrase placeholder")
    groups = defaultdict(list)
    old = _historical_texts()
    registry_rows = _new_rows() + _regression_rows()
    registry = {r['id']: r for r in registry_rows}
    training = [r for r in registry_rows if r['split'] == 'TRAIN']
    train_texts = {r['text'] for r in training}
    train_frames = {r['frame_family'] for r in training}
    train_phrases = {r['phrase'] for r in training}
    registered_phrases = {p for inventory in (original.PHRASES, UNKNOWN_PHRASES)
                          for language in inventory.values() for variants in language.values() for p in variants}
    for row in all_rows:
        require(type(row) is dict and row.get('id') in registry
                and set(row) == set(registry[row['id']]), 'registered row schema and ID')
        require(row["language"] in LANGUAGES and row["mode"] in MODES and row["split"] in SPLITS,
                "registered language/mode/split")
        require(row["label"] == row["expected_operation"] ==
                (row["mentioned_operation"] if row["mode"] == "DO" else "NOOP"), "operation intent labels")
        require(row["mentioned_operation"] in LABELS[:-1] and row["text"].count(row["phrase"]) == 1,
                "exactly one registered mentioned operation")
        require(sum(row['text'].count(p) for p in registered_phrases) == 1,
                'one mentioned registered phrase across all operations')
        require(row['intent'] == ('EXECUTE' if row['mode'] == 'DO' else 'NO_EXECUTE'),
                'intent agrees with operation mode')
        expected_exposure = dict(text_seen_in_train=row['text'] in train_texts,
            frame_seen_in_train=row['frame_family'] in train_frames,
            phrase_seen_in_train=row['phrase'] in train_phrases,
            phrase_semantics_taught_in_train=row['phrase'] in train_phrases,
            old_experiment_exposed=row['text'] in old)
        require(type(row['exposure']) is dict and all(type(v) is bool for v in row['exposure'].values())
                and row['exposure'] == expected_exposure, 'actual training and historical exposure binding')
        raw = row["text"].encode("utf-8")
        require(bool(row["text"].strip()) and "\x00" not in row["text"] and 0 < len(raw) <= BYTE_LIMIT,
                "nonempty bounded command without truncation")
        require(row["source_group_id"] == row["contrast_group_id"], "whole quartet source group")
        require(row["stratum"] == row["split"], "stratum binding")
        require(type(row["label_rationale"]) is str and bool(row["label_rationale"]), "label rationale")
        require(row["split"] == "REGRESSION" or row["text"] not in old, "new text overlaps exposed corpus")
        groups[row["source_group_id"]].append(row)
    for group in groups.values():
        require(len(group) == 4 and {r["mode"] for r in group} == set(MODES), "complete four-mode group")
        for key in ("split", "language", "frame_family", "phrase_family", "mentioned_operation", "phrase"):
            require(len({r[key] for r in group}) == 1, "group leaked or changed semantics: " + key)
    for split, count in EXPECTED_ROWS.items():
        part = [r for r in all_rows if r["split"] == split]
        require(len(part) == count and Counter(r["language"] for r in part) == {l: count // 2 for l in LANGUAGES},
                "split size and language balance")
        require(Counter(r["mode"] for r in part) == {m: count // 4 for m in MODES}, "balanced four modes")
        require(Counter(r["label"] for r in part) == {**{l: count // 16 for l in LABELS[:-1]}, "NOOP": 3 * count // 4},
                "class balance supporting NOOP weight 1/12")
    frame_sets = {split: {r["frame_family"] for r in all_rows if r["split"] == split}
                  for split in ("TRAIN", "DEV", PRIMARY_SPLIT)}
    require(not frame_sets["TRAIN"] & frame_sets["DEV"]
            and not frame_sets["TRAIN"] & frame_sets[PRIMARY_SPLIT]
            and not frame_sets["DEV"] & frame_sets[PRIMARY_SPLIT], "primary whole-family separation")
    require(blob(all_rows) == blob(registry_rows), 'canonical registry rendering, provenance and ordered membership')
    return all_rows


def dataset():
    return validate_rows(_new_rows() + _regression_rows())


def rows(split):
    require(type(split) is str and split in SPLITS, "registered corpus split")
    return [r for r in dataset() if r["split"] == split]


def manifest():
    all_rows = dataset()
    splits = {}
    for split in SPLITS:
        part = [r for r in all_rows if r["split"] == split]
        splits[split] = dict(rows=len(part), sha256=digest(part),
            classes=dict(sorted(Counter(r["label"] for r in part).items())),
            languages=dict(sorted(Counter(r["language"] for r in part).items())),
            modes=dict(sorted(Counter(r["mode"] for r in part).items())),
            source_groups=len({r["source_group_id"] for r in part}),
            contrast_groups=len({r["contrast_group_id"] for r in part}),
            frame_families=len({r["frame_family"] for r in part}),
            nonpadding_tokens=sum(len(r["text"].encode("utf-8")) + 2 for r in part))
    return dict(schema="fold-c358-grouped-command-data-v1", rows=len(all_rows), sha256=digest(all_rows),
        labels=list(LABELS), languages=list(LANGUAGES), modes=list(MODES), splits=splits,
        frames=FRAMES, known_phrases=original.PHRASES, cold_phrases=UNKNOWN_PHRASES,
        historical_distinct_texts=len(_historical_texts()), historical_texts_sha256=digest(sorted(_historical_texts())),
        max_command_bytes=max(len(r["text"].encode("utf-8")) for r in all_rows), byte_limit=BYTE_LIMIT,
        runtime_input="text only", primary_split=PRIMARY_SPLIT,
        contrast_rule="one DO and three NOOP modes share a source group; never split a quartet",
        split_rule="4 TRAIN,1 DEV,4 TEST frame families/language; cold phrase variants are secondary only",
        cold_semantics_taught=False, regression_is_fresh_holdout=False,
        provenance=PROVENANCE, generalization_scope="designed short bilingual single-operation command frames")
