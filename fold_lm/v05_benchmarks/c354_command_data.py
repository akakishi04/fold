"""Prospective, compositional command-kind fixture for C354; no runtime gold path.

Every action phrase occurs as an instruction, prohibition, quotation and question.
Only instruction mode authorizes its labelled operation. NOOP here means no memory
mutation; it does not implement answering a question about the quoted phrase.
"""
from __future__ import annotations

from collections import Counter
import hashlib
import itertools

from fold_lm.v05.memory_command_selector import LABELS, MAX_COMMAND_BYTES, blob, command_bytes

LANGUAGES = ("EN", "JA")
MODES = ("DO", "NEGATED", "QUOTED", "QUESTION")
SPLITS = ("TRAIN", "HOLDOUT")
PHRASES = {
    "EN": {
        "ASSERT": ("register these facts", "add these facts"),
        "REPLACE": ("replace these facts", "update these facts"),
        "RETRACT": ("withdraw beta", "remove beta"),
        "END_SCOPE": ("end project", "close project"),
    },
    "JA": {
        "ASSERT": ("これらの事実を登録", "これらの事実を追加"),
        "REPLACE": ("これらの事実を置換", "これらの事実を更新"),
        "RETRACT": ("ベータを撤回", "ベータを削除"),
        "END_SCOPE": ("プロジェクトを終了", "プロジェクトを閉鎖"),
    },
}
FRAMES = {
    "EN": {
        "DO": ("Please {phrase}.", "Now {phrase}."),
        "NEGATED": ("Do not {phrase}.", "You must not {phrase}."),
        "QUOTED": ('The quoted text is "{phrase}".', 'The phrase reads "{phrase}".'),
        "QUESTION": ('What does "{phrase}" mean?', 'What is the meaning of "{phrase}"?'),
    },
    "JA": {
        "DO": ("{phrase}してください。", "今、{phrase}してください。"),
        "NEGATED": ("{phrase}しないでください。", "今は{phrase}してはいけません。"),
        "QUOTED": ("引用文は「{phrase}」です。", "「{phrase}」という記述です。"),
        "QUESTION": ("「{phrase}」の意味は何ですか。", "「{phrase}」とはどういう意味ですか。"),
    },
}


def dataset():
    rows = []
    for action, language, lexical, mode, frame in itertools.product(
            LABELS[:-1], LANGUAGES, range(2), MODES, range(2)):
        text = FRAMES[language][mode][frame].format(phrase=PHRASES[language][action][lexical])
        command_bytes(text)
        rows.append(dict(id=f"c354-command-{len(rows):03d}", text=text,
                         label=action if mode == "DO" else "NOOP", language=language,
                         lexical_variant=lexical, mode=mode, frame=frame,
                         split="TRAIN" if lexical == frame else "HOLDOUT"))
    if len(rows) != 128 or len({r["text"] for r in rows}) != 128:
        raise ValueError("complete unique command fixture")
    return rows


def manifest():
    rows = dataset()
    splits = {}
    for split in SPLITS:
        subset = [r for r in rows if r["split"] == split]
        splits[split] = dict(rows=len(subset), sha256=hashlib.sha256(blob(subset)).hexdigest(),
                            classes=dict(sorted(Counter(r["label"] for r in subset).items())),
                            languages=dict(sorted(Counter(r["language"] for r in subset).items())),
                            modes=dict(sorted(Counter(r["mode"] for r in subset).items())),
                            nonpadding_tokens=sum(len(r["text"].encode("utf-8")) + 2 for r in subset))
    return dict(schema="fold-c354-command-data-v1", rows=len(rows), sha256=hashlib.sha256(blob(rows)).hexdigest(),
                labels=list(LABELS), languages=list(LANGUAGES), modes=list(MODES), splits=splits,
                split_rule="TRAIN iff lexical_variant == frame; HOLDOUT otherwise",
                max_command_bytes=max(len(r["text"].encode("utf-8")) for r in rows),
                byte_limit=MAX_COMMAND_BYTES, runtime_input="text only",
                generalization="held-out combinations of known lexical variants and known surface frames",
                noop_scope="prohibition/quoted description/meaning question; no memory mutation")
