"""C357 compares two repeated halves with their union at equal training cost.

A and B occupy identical semantic cells in the same order. B exchanges the
lexical variants assigned to old and imported frames within each operation,
language and mode. Each control repeats its half with unchanged row IDs.
Evaluation and supervision must preserve every occurrence in order.
"""
from __future__ import annotations

from collections import Counter
import hashlib
import itertools

from fold_lm.v05 import coverage_selector as selector
from . import c355_command_data as source
from . import c356_command_data as previous

ARMS = selector.ARMS
LANGUAGES, MODES, SPLITS, PHRASES = previous.LANGUAGES, previous.MODES, previous.SPLITS, previous.PHRASES
OPERATIONS = selector.MENTIONED_LABELS
CONFIRMATION_FRAMES = {
    "EN": {
        "DO": ('Act on this request: "{phrase}".', "I need you to {phrase} now."),
        "NEGATED": ('Ignore this request: "{phrase}".', "Please do not {phrase} now."),
        "QUOTED": ('A colleague wrote the words "{phrase}".', 'The example sentence is "{phrase}".'),
        "QUESTION": ('In plain English, what does "{phrase}" mean?', 'Tell me what is meant by "{phrase}".'),
    },
    "JA": {
        "DO": ("次の指示を実行してください。「{phrase}」", "今すぐ{phrase}してください。"),
        "NEGATED": ("次の指示を実行しないでください。「{phrase}」", "ここでは{phrase}してはいけません。"),
        "QUOTED": ("例文に「{phrase}」と書いてあります。", "「{phrase}」は手紙の一節です。"),
        "QUESTION": ("「{phrase}」とは何を指すのか教えてください。", "「{phrase}」を別の言葉で説明できますか。"),
    },
}


def _tokens(rows):
    return sum(len(row["text"].encode("utf-8")) + 2 for row in rows)


def _complement(original, exposed):
    candidates = {(r["mentioned_operation"], r["language"], r["lexical_variant"], r["mode"], r["frame"]): r
                  for r in exposed if r["split"] == "CONFIRMATION"}
    result = []
    for row in original:
        op, lang, mode = row["mentioned_operation"], row["language"], row["mode"]
        choice = OPERATIONS.index(op) ^ MODES.index(mode) ^ (3 if lang == "JA" else 0)
        # Reverse only the low (lexical) bit of C356. Preserve the imported frame.
        variant = 1 - (choice & 1)
        if row["lexical_variant"] == variant:
            row = candidates[op, lang, variant, mode, choice >> 1]
        result.append(dict(row, split="TRAIN"))
    return result


def dataset():
    parent = previous.dataset()
    exposed = source.dataset()
    a = parent["mixed"]
    b = _complement(parent["original"], exposed)
    regression = parent["REGRESSION"]
    fresh = []
    for op, language, lexical, mode, frame in itertools.product(OPERATIONS, LANGUAGES, range(2), MODES, range(2)):
        text = CONFIRMATION_FRAMES[language][mode][frame].format(phrase=PHRASES[language][op][lexical])
        selector.command_bytes(text)
        fresh.append(dict(id=f"c357-confirmation-{len(fresh):03d}", text=text,
            label=op if mode == "DO" else "NOOP", language=language, lexical_variant=lexical,
            mode=mode, frame=frame, split="CONFIRMATION", mentioned_operation=op,
            intent="EXECUTE" if mode == "DO" else "NO_EXECUTE"))
    selector.require(len(a) == len(b) == len(regression) == 64 and len(fresh) == 128,
                     "registered C357 cohort sizes")
    selector.require(_tokens(a) == _tokens(b) == 3064, "equal nonpadding token budgets for A and B")
    for field in ("id", "text"):
        selector.require(len({r[field] for r in exposed + parent["CONFIRMATION"] + fresh}) == 512,
                         "new confirmation must be disjoint from C354 through C356")
        selector.require(len({r[field] for r in a + b + regression + fresh}) == 320,
                         "disjoint halves and shared evaluation cohorts")
    # Make independent records even for repeated IDs.
    return dict(repeat_a=[dict(r) for r in a + a], repeat_b=[dict(r) for r in b + b],
                union=a + b, REGRESSION=regression, CONFIRMATION=fresh)


def rows(split, arm):
    selector.require(type(split) is str and split in SPLITS, "registered C357 command split")
    selector.require(type(arm) is str and arm in ARMS, "registered C357 arm")
    return dataset()[arm if split == "TRAIN" else split]


def _sha(value):
    return hashlib.sha256(selector.blob(value)).hexdigest()


def _describe(subset):
    def counts(field):
        return dict(sorted(Counter(row[field] for row in subset).items()))
    return dict(rows=len(subset), sha256=_sha(subset), classes=counts("label"),
        unique_texts=len(counts("text")), unique_ids=len(counts("id")),
        languages=counts("language"), modes=counts("mode"), mentioned_operations=counts("mentioned_operation"),
        intents=counts("intent"), nonpadding_tokens=_tokens(subset),
        padded_slots=len(subset) * selector.TOKEN_SLOTS)


def manifest():
    data = dataset()
    inherited = previous.manifest()
    return dict(schema="fold-c357-command-data-v1", sha256=_sha(data),
        arms=list(ARMS), labels=list(selector.LABELS), mentioned_labels=list(OPERATIONS),
        intent_labels=list(selector.INTENT_LABELS), languages=list(LANGUAGES), modes=list(MODES),
        splits={key: _describe(subset) for key, subset in data.items()},
        rows_per_arm=320, unique_texts_across_arms=len({r["text"] for subset in data.values() for r in subset}),
        c356_dataset_sha256=inherited["sha256"], c356_split_hashes={s: v["sha256"] for s, v in inherited["splits"].items()},
        c355_dataset_sha256=inherited["c355_dataset_sha256"],
        training_rule="repeat_a = A+A, repeat_b = B+B, union = A+B. Preserve ordered duplicate IDs in both controls.",
        placement_rule="A is C356 mixed. B swaps the imported lexical variant while preserving the imported C355 frame.",
        half_intersection=0, exposed_regression="C356 REGRESSION (C354 HOLDOUT), unchanged and never fitted",
        confirmation_frames={lang: {mode: list(frames) for mode, frames in values.items()}
                             for lang, values in CONFIRMATION_FRAMES.items()},
        confirmation_rule="two new frames per language and mode, known phrases, no C354 through C356 text overlap",
        max_command_bytes=max(len(row["text"].encode("utf-8")) for subset in data.values() for row in subset),
        byte_limit=selector.MAX_COMMAND_BYTES, runtime_input="text only",
        noop_scope="negation, quotation and requests to explain a phrase require no memory operation")
