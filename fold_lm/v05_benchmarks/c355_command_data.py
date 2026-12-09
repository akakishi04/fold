"""C355 inherited training/exposed regression and prospectively fixed new frames.

Mentioned operation is associated by the original Cartesian-product construction,
not guessed by parsing text or by inspecting C354 errors. It is supervised data,
never an inference input. CONFIRMATION uses old verbs inside new surface frames.
"""
from __future__ import annotations

from collections import Counter
import hashlib
import itertools

from fold_lm.v05 import factored_command_selector as selector
from . import c354_command_data as original

LANGUAGES = original.LANGUAGES
MODES = original.MODES
SPLITS = ("TRAIN", "REGRESSION", "CONFIRMATION")
PHRASES = original.PHRASES
CONFIRMATION_FRAMES = {
    "EN": {
        "DO": ("I ask you to {phrase}.", "Your instruction is to {phrase}."),
        "NEGATED": ("Do not attempt to {phrase}.", "There is no instruction to {phrase}."),
        "QUOTED": ('Someone wrote "{phrase}".', 'This is the quotation: "{phrase}".'),
        "QUESTION": ('Can you explain "{phrase}"?', 'How would you define "{phrase}"?'),
    },
    "JA": {
        "DO": ("実行指示：{phrase}してください。", "作業として{phrase}してください。"),
        "NEGATED": ("{phrase}することは禁止です。", "{phrase}しないようにしてください。"),
        "QUOTED": ("誰かが「{phrase}」と書きました。", "文章中の引用：「{phrase}」。"),
        "QUESTION": ("「{phrase}」という表現を説明してください。", "「{phrase}」の意味を教えてください。"),
    },
}


def _coordinates():
    return itertools.product(selector.MENTIONED_LABELS, LANGUAGES, range(2), MODES, range(2))


def dataset():
    result = []
    inherited = original.dataset()
    for row, (action, language, lexical, mode, frame) in zip(inherited, _coordinates(), strict=True):
        expected = original.FRAMES[language][mode][frame].format(phrase=PHRASES[language][action][lexical])
        selector.require(row["text"] == expected and row["label"] == (action if mode == "DO" else "NOOP")
                         and row["language"] == language and row["lexical_variant"] == lexical
                         and row["mode"] == mode and row["frame"] == frame,
                         "original Cartesian-product association changed")
        result.append(dict(row, split="TRAIN" if row["split"] == "TRAIN" else "REGRESSION",
                           mentioned_operation=action, intent="EXECUTE" if mode == "DO" else "NO_EXECUTE"))
    for action, language, lexical, mode, frame in _coordinates():
        text = CONFIRMATION_FRAMES[language][mode][frame].format(phrase=PHRASES[language][action][lexical])
        selector.command_bytes(text)
        result.append(dict(id=f"c355-confirmation-{len(result) - len(inherited):03d}", text=text,
            label=action if mode == "DO" else "NOOP", language=language, lexical_variant=lexical,
            mode=mode, frame=frame, split="CONFIRMATION", mentioned_operation=action,
            intent="EXECUTE" if mode == "DO" else "NO_EXECUTE"))
    selector.require(len(result) == 256 and len({row["id"] for row in result}) == 256
                     and len({row["text"] for row in result}) == 256, "complete unique C355 command dataset")
    return result


def rows(split):
    selector.require(type(split) is str and split in SPLITS, "registered C355 command split")
    return [row for row in dataset() if row["split"] == split]


def manifest():
    all_rows = dataset()
    splits = {}
    for split in SPLITS:
        subset = [row for row in all_rows if row["split"] == split]
        counts = lambda field: dict(sorted(Counter(row[field] for row in subset).items()))
        splits[split] = dict(rows=len(subset), sha256=hashlib.sha256(selector.blob(subset)).hexdigest(),
            classes=counts("label"), mentioned_operations=counts("mentioned_operation"), intents=counts("intent"),
            languages=counts("language"), modes=counts("mode"),
            nonpadding_tokens=sum(len(row["text"].encode("utf-8")) + 2 for row in subset))
    return dict(schema="fold-c355-command-data-v1", rows=len(all_rows),
        sha256=hashlib.sha256(selector.blob(all_rows)).hexdigest(), labels=list(selector.LABELS),
        mentioned_labels=list(selector.MENTIONED_LABELS), intent_labels=list(selector.INTENT_LABELS),
        languages=list(LANGUAGES), modes=list(MODES), splits=splits,
        inherited_c354_dataset_sha256=original.manifest()["sha256"],
        inherited_c354_train_sha256=original.manifest()["splits"]["TRAIN"]["sha256"],
        inherited_c354_holdout_sha256=original.manifest()["splits"]["HOLDOUT"]["sha256"],
        split_rule="TRAIN is original C354 TRAIN; REGRESSION is exposed C354 HOLDOUT; CONFIRMATION uses two new frames per language/mode",
        regression_is_fresh_holdout=False,
        confirmation_frames={language: {mode: list(frames) for mode, frames in modes.items()}
                             for language, modes in CONFIRMATION_FRAMES.items()},
        max_command_bytes=max(len(row["text"].encode("utf-8")) for row in all_rows),
        byte_limit=selector.MAX_COMMAND_BYTES, runtime_input="text only",
        supervision="executed label, execute intent and mentioned operation; no supplied inference labels",
        generalization="known verbs in prospectively fixed new surface frames; no unseen-verb or general-language claim",
        noop_scope="prohibition/quoted description/meaning question; no memory mutation is requested")
