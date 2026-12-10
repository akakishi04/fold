"""Prospective C356 comparison of two training-frame allocations.

Use C355 identities verbatim for inherited rows, including the former fresh
frames deliberately exposed to mixed training. Only the new C356 confirmation
frames are unexposed. Source identities and split labels never enter the model.
"""
from __future__ import annotations

from collections import Counter
import hashlib
import itertools

from fold_lm.v05 import frame_transfer_selector as selector
from . import c355_command_data as previous

ARMS = selector.ARMS
LANGUAGES, MODES, SPLITS, PHRASES = previous.LANGUAGES, previous.MODES, previous.SPLITS, previous.PHRASES
OPERATIONS = selector.MENTIONED_LABELS
CONFIRMATION_FRAMES = {
    "EN": {
        "DO": ('Please carry out the instruction "{phrase}".', "Go ahead and {phrase}, please."),
        "NEGATED": ('Do not carry out the instruction "{phrase}".', "Do not {phrase}, please."),
        "QUOTED": ('She read out the words "{phrase}".', 'The note contained the phrase "{phrase}".'),
        "QUESTION": ('Please explain the expression "{phrase}".', 'What does "{phrase}" mean, please?'),
    },
    "JA": {
        "DO": ("次の処理をお願いします。{phrase}してください。", "では、{phrase}してください。"),
        "NEGATED": ("今回は{phrase}しないでください。", "{phrase}するのは控えてください。"),
        "QUOTED": ("メモには「{phrase}」とあります。", "「{phrase}」は資料からの引用です。"),
        "QUESTION": ("「{phrase}」が何を意味するか説明してください。", "「{phrase}」とは、どんな意味でしょうか。"),
    },
}


def _placement(operation, language, mode):
    """Return the lexical variant to replace and its C355 frame index.

    XOR permutes 0..3 both across operations within a mode and across modes
    within an operation. The low and high bits therefore visit each of the four
    lexical-variant/new-frame pairs once in either direction. JA complements
    both bits. Each remaining old row retains its original frame (= lexical).
    """
    value = OPERATIONS.index(operation) ^ MODES.index(mode) ^ (3 if language == "JA" else 0)
    return value & 1, value >> 1


def dataset():
    prior = previous.dataset()
    original = [row for row in prior if row["split"] == "TRAIN"]
    regression = [row for row in prior if row["split"] == "REGRESSION"]
    candidates = {(row["mentioned_operation"], row["language"], row["lexical_variant"], row["mode"], row["frame"]): row
                  for row in prior if row["split"] == "CONFIRMATION"}
    mixed = []
    for row in original:
        operation, language, mode = row["mentioned_operation"], row["language"], row["mode"]
        lexical, frame = _placement(operation, language, mode)
        if lexical == row["lexical_variant"]:
            mixed.append(dict(candidates[operation, language, lexical, mode, frame], split="TRAIN"))
        else:
            mixed.append(dict(row))
    fresh = []
    for op, language, lexical, mode, frame in itertools.product(OPERATIONS, LANGUAGES, range(2), MODES, range(2)):
        text = CONFIRMATION_FRAMES[language][mode][frame].format(phrase=PHRASES[language][op][lexical])
        selector.command_bytes(text)
        fresh.append(dict(id=f"c356-confirmation-{len(fresh):03d}", text=text,
            label=op if mode == "DO" else "NOOP", language=language, lexical_variant=lexical,
            mode=mode, frame=frame, split="CONFIRMATION", mentioned_operation=op,
            intent="EXECUTE" if mode == "DO" else "NO_EXECUTE"))
    selector.require(len(original) == len(mixed) == len(regression) == 64 and len(fresh) == len(candidates) == 128,
                     "registered C356 split sizes")
    selector.require(sum(a["text"] != b["text"] for a, b in zip(original, mixed, strict=True)) == 32,
                     "exactly half the training commands change frame")
    for field in ("id", "text"):
        selector.require(len({row[field] for row in prior + fresh}) == 384,
                         "confirmation must be unique and disjoint from every C355 row")
        for train in (original, mixed):
            selector.require(len({row[field] for row in train + regression + fresh}) == 256,
                             "unique C356 rows within each arm")
    return dict(original=original, mixed=mixed, REGRESSION=regression, CONFIRMATION=fresh)


def rows(split, arm):
    selector.require(type(split) is str and split in SPLITS, "registered C356 split")
    selector.require(type(arm) is str and arm in ARMS, "registered C356 arm")
    return dataset()[arm if split == "TRAIN" else split]


def _sha(value):
    return hashlib.sha256(selector.blob(value)).hexdigest()


def _describe(subset):
    def counts(field):
        return dict(sorted(Counter(row[field] for row in subset).items()))
    return dict(rows=len(subset), sha256=_sha(subset), classes=counts("label"),
        languages=counts("language"), modes=counts("mode"), mentioned_operations=counts("mentioned_operation"),
        intents=counts("intent"), nonpadding_tokens=sum(len(r["text"].encode("utf-8")) + 2 for r in subset),
        padded_slots=len(subset) * selector.TOKEN_SLOTS)


def manifest():
    data = dataset()
    inherited = previous.manifest()
    return dict(schema="fold-c356-command-data-v1", sha256=_sha(data),
        arms=list(ARMS), labels=list(selector.LABELS), mentioned_labels=list(OPERATIONS),
        intent_labels=list(selector.INTENT_LABELS), languages=list(LANGUAGES), modes=list(MODES),
        splits={key: _describe(subset) for key, subset in data.items()},
        rows_per_arm=256, unique_texts_across_arms=len({r["text"] for subset in data.values() for r in subset}),
        c355_dataset_sha256=inherited["sha256"], c355_split_hashes={s: v["sha256"] for s, v in inherited["splits"].items()},
        training_rule="original = C355 TRAIN, mixed = 32 retained rows plus 32 C355 CONFIRMATION rows relabelled TRAIN",
        placement_rule="operation index XOR mode index XOR (3 for JA else 0), low bit selects replaced lexical variant, high bit selects imported frame",
        training_intersection=32, exposed_regression="C355 REGRESSION (C354 HOLDOUT), unchanged and never fitted",
        confirmation_frames={lang: {mode: list(frames) for mode, frames in values.items()}
                             for lang, values in CONFIRMATION_FRAMES.items()},
        confirmation_rule="two new frames per language and mode, known phrases, no C354 or C355 text overlap",
        max_command_bytes=max(len(row["text"].encode("utf-8")) for subset in data.values() for row in subset),
        byte_limit=selector.MAX_COMMAND_BYTES, runtime_input="text only",
        noop_scope="negation, quotation and requests to explain a phrase require no memory operation")
