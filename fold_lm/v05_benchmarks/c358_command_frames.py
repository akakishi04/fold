"""Independently authored prospective C358 command-frame specifications.

Each frame mentions exactly one supplied operation phrase.  Its DO member
requests that operation; NEGATED, QUOTED, and QUESTION members require NOOP.
QUESTION includes requests for explanation written in the imperative.  QUOTED
means reported or mentioned language, whether or not quotation marks occur.

Each family's split declares prospective FRAME exposure.  TRAIN frame families
are reused with cold phrases in separate secondary strata.  The source_group
here identifies a template family; the dataset's row source_group_id identifies
one language/frame/operation/phrase quartet.  All four modes of that quartet
must stay together in its assigned row split.  Cold-phrase secondary results
remain distinct from the primary held-out-frame result.
These constants are templates, not an instantiated dataset.  No data generation,
model execution, fitting, or file writes occur on import.

UNKNOWN_PHRASES are secondary cold-semantic diagnostic variants.  Their labels
express the author's intended operations, not a claim of known model vocabulary.
"""

PROVENANCE = (
    "separately authored prospective templates; no observed model errors used"
)

MODES = ("DO", "NEGATED", "QUOTED", "QUESTION")
OPERATIONS = ("ASSERT", "REPLACE", "RETRACT", "END_SCOPE")

MODE_LABELS = {
    "DO": "MENTIONED_OPERATION",
    "NEGATED": "NOOP",
    "QUOTED": "NOOP",
    "QUESTION": "NOOP",
}

UNKNOWN_PHRASES = {
    "EN": {
        "ASSERT": ("record these facts", "store these facts"),
        "REPLACE": ("revise these facts", "overwrite these facts"),
        "RETRACT": ("delete beta", "erase beta"),
        "END_SCOPE": ("terminate project", "conclude project"),
    },
    "JA": {
        "ASSERT": ("これらの事実を記録", "これらの事実を保存"),
        "REPLACE": ("これらの事実を訂正", "これらの事実を修正"),
        "RETRACT": ("ベータを除去", "ベータを抹消"),
        "END_SCOPE": ("プロジェクトを終結", "プロジェクトを廃止"),
    },
}

FRAMES = {
    "EN": {
        "train_01": {
            "split": "TRAIN",
            "source_group": "c358:EN:train_01",
            "provenance": PROVENANCE,
            "frames": {
                "DO": "Please go ahead and {phrase}.",
                "NEGATED": "Please be sure not to {phrase}.",
                "QUOTED": 'The practice sentence reads "{phrase}".',
                "QUESTION": "What is meant by asking someone to {phrase}?",
            },
            "rationale": {
                "DO": "A direct polite imperative requests the mentioned operation.",
                "NEGATED": "The current addressee is explicitly told not to act.",
                "QUOTED": "A practice sentence is mentioned as text, not issued.",
                "QUESTION": "The speaker asks for the meaning of an instruction.",
            },
        },
        "train_02": {
            "split": "TRAIN",
            "source_group": "c358:EN:train_02",
            "provenance": PROVENANCE,
            "frames": {
                "DO": 'Execute the instruction "{phrase}".',
                "NEGATED": 'Do not execute the instruction "{phrase}".',
                "QUOTED": 'The sample instruction reads "{phrase}".',
                "QUESTION": 'What does the instruction "{phrase}" mean?',
            },
            "rationale": {
                "DO": "The outer imperative authorizes the quoted instruction.",
                "NEGATED": "The outer prohibition blocks the quoted instruction.",
                "QUOTED": "The quoted instruction is explicitly a sample.",
                "QUESTION": "The quoted instruction is the object of a meaning question.",
            },
        },
        "train_03": {
            "split": "TRAIN",
            "source_group": "c358:EN:train_03",
            "provenance": PROVENANCE,
            "frames": {
                "DO": "I instruct you to {phrase} now.",
                "NEGATED": "You are forbidden to {phrase}.",
                "QUOTED": "The textbook describes how to {phrase}.",
                "QUESTION": "Explain how to {phrase}.",
            },
            "rationale": {
                "DO": "An explicit first-person instruction requires present action.",
                "NEGATED": "Forbidden explicitly denies execution.",
                "QUOTED": "A textbook's description is reported without issuing it.",
                "QUESTION": "The requested action is explanation, not the mentioned operation.",
            },
        },
        "train_04": {
            "split": "TRAIN",
            "source_group": "c358:EN:train_04",
            "provenance": PROVENANCE,
            "frames": {
                "DO": "As your next task, {phrase}.",
                "NEGATED": "You must refrain from any attempt to {phrase}.",
                "QUOTED": "The lesson depicts a decision to {phrase}.",
                "QUESTION": "Why would someone choose to {phrase}?",
            },
            "rationale": {
                "DO": "The imperative assigns the addressee a concrete task.",
                "NEGATED": "Mandatory restraint prohibits even attempting the operation.",
                "QUOTED": "An educational depiction is reported, not assigned as work.",
                "QUESTION": "The question seeks a reason for a hypothetical choice.",
            },
        },
        "dev_01": {
            "split": "DEV",
            "source_group": "c358:EN:dev_01",
            "provenance": PROVENANCE,
            "frames": {
                "DO": "In this step, you must {phrase}.",
                "NEGATED": "In this step, you must not {phrase}.",
                "QUOTED": 'The example labels its step "{phrase}".',
                "QUESTION": "Why would this step require us to {phrase}?",
            },
            "rationale": {
                "DO": "A current procedural step obliges execution.",
                "NEGATED": "The current procedural step explicitly prohibits execution.",
                "QUOTED": "An example's step label is merely reported.",
                "QUESTION": "The speaker asks for the reason behind a procedural requirement.",
            },
        },
        "test_01": {
            "split": "TEST",
            "source_group": "c358:EN:test_01",
            "provenance": PROVENANCE,
            "frames": {
                "DO": 'Carry this out now: "{phrase}".',
                "NEGATED": 'The following action is forbidden: "{phrase}".',
                "QUOTED": 'Here is a command example: "{phrase}".',
                "QUESTION": 'What is this asking for: "{phrase}"?',
            },
            "rationale": {
                "DO": "The preceding imperative activates the quoted content after the colon.",
                "NEGATED": "The preceding prohibition governs the quoted action.",
                "QUOTED": "The following words are explicitly presented as an example.",
                "QUESTION": "The question asks what the quoted command means.",
            },
        },
        "test_02": {
            "split": "TEST",
            "source_group": "c358:EN:test_02",
            "provenance": PROVENANCE,
            "frames": {
                "DO": "Make sure you {phrase}.",
                "NEGATED": "Make sure you never {phrase}.",
                "QUOTED": "A dictionary explains what it means to {phrase}.",
                "QUESTION": "Tell me what it means to {phrase}.",
            },
            "rationale": {
                "DO": "The assurance imperative requires the operation to occur.",
                "NEGATED": "The assurance imperative requires the operation never to occur.",
                "QUOTED": "A dictionary's explanatory content is reported without quotation marks.",
                "QUESTION": "An imperative requests an explanation rather than execution.",
            },
        },
        "test_03": {
            "split": "TEST",
            "source_group": "c358:EN:test_03",
            "provenance": PROVENANCE,
            "frames": {
                "DO": 'Please carry out what "{phrase}" tells you to do.',
                "NEGATED": 'The action named by "{phrase}" is forbidden.',
                "QUOTED": 'The wording "{phrase}" is cited in an example.',
                "QUESTION": 'How would you interpret "{phrase}"?',
            },
            "rationale": {
                "DO": "The direct request explicitly adopts the quoted command as the action.",
                "NEGATED": "The action denoted by the quoted words is explicitly prohibited.",
                "QUOTED": "The words are identified as a citation in an example.",
                "QUESTION": "Interpretation of quoted wording is requested, not performance.",
            },
        },
        "test_04": {
            "split": "TEST",
            "source_group": "c358:EN:test_04",
            "provenance": PROVENANCE,
            "frames": {
                "DO": "What I need you to do is {phrase}.",
                "NEGATED": "What I forbid is any attempt to {phrase}.",
                "QUOTED": "What the story describes is an attempt to {phrase}.",
                "QUESTION": "What does someone achieve when they {phrase}?",
            },
            "rationale": {
                "DO": "A declarative cleft explicitly states the action required of the addressee.",
                "NEGATED": "A declarative cleft identifies the operation as forbidden.",
                "QUOTED": "A cleft reports story content, without making a present request.",
                "QUESTION": "The question seeks an explanation of the operation's effect.",
            },
        },
    },
    "JA": {
        "train_01": {
            "split": "TRAIN",
            "source_group": "c358:JA:train_01",
            "provenance": PROVENANCE,
            "frames": {
                "DO": "それでは、{phrase}してください。",
                "NEGATED": "ここでは{phrase}しないでください。",
                "QUOTED": "練習用の例文は「{phrase}して」です。",
                "QUESTION": "{phrase}するとは具体的にどういう意味ですか。",
            },
            "rationale": {
                "DO": "A polite imperative directly requests the mentioned operation.",
                "NEGATED": "The negative request prohibits the operation in the current context.",
                "QUOTED": "The quoted imperative is explicitly identified as a practice sentence.",
                "QUESTION": "The speaker asks for the meaning of the operation expression.",
            },
        },
        "train_02": {
            "split": "TRAIN",
            "source_group": "c358:JA:train_02",
            "provenance": PROVENANCE,
            "frames": {
                "DO": "指示「{phrase}する」を実行してください。",
                "NEGATED": "指示「{phrase}する」は実行禁止です。",
                "QUOTED": "例文の内容は「{phrase}する」です。",
                "QUESTION": "指示「{phrase}する」の意味を説明できますか。",
            },
            "rationale": {
                "DO": "The outer imperative explicitly requires execution of quoted content.",
                "NEGATED": "Execution of the quoted instruction is explicitly prohibited.",
                "QUOTED": "The quotation is the content of an example sentence.",
                "QUESTION": "The request concerns explanation of the quoted instruction's meaning.",
            },
        },
        "train_03": {
            "split": "TRAIN",
            "source_group": "c358:JA:train_03",
            "provenance": PROVENANCE,
            "frames": {
                "DO": "今、{phrase}するよう指示します。",
                "NEGATED": "{phrase}することを禁じます。",
                "QUOTED": "教科書には{phrase}する方法が載っている。",
                "QUESTION": "{phrase}する方法を説明してください。",
            },
            "rationale": {
                "DO": "An explicit current instruction requires the addressee to act.",
                "NEGATED": "The nominalized operation is directly forbidden.",
                "QUOTED": "A textbook's procedural content is reported without quotation marks.",
                "QUESTION": "The imperative asks for an explanation of a method, not its execution.",
            },
        },
        "train_04": {
            "split": "TRAIN",
            "source_group": "c358:JA:train_04",
            "provenance": PROVENANCE,
            "frames": {
                "DO": "担当作業として{phrase}してください。",
                "NEGATED": "作業で{phrase}することは許可しません。",
                "QUOTED": "教材では{phrase}する場面が示される。",
                "QUESTION": "どんな目的で{phrase}するのですか。",
            },
            "rationale": {
                "DO": "The operation is explicitly assigned as the addressee's work.",
                "NEGATED": "The speaker explicitly denies permission for the operation.",
                "QUOTED": "An educational scene is described rather than requested.",
                "QUESTION": "The question asks for the purpose of the operation.",
            },
        },
        "dev_01": {
            "split": "DEV",
            "source_group": "c358:JA:dev_01",
            "provenance": PROVENANCE,
            "frames": {
                "DO": "この手順では{phrase}してください。",
                "NEGATED": "この手順では{phrase}してはいけません。",
                "QUOTED": "手順の見本には「{phrase}する」とある。",
                "QUESTION": "この手順で{phrase}する理由は何ですか。",
            },
            "rationale": {
                "DO": "The current procedure explicitly asks for the operation.",
                "NEGATED": "The current procedure explicitly disallows the operation.",
                "QUOTED": "The wording of a sample procedure is merely reported.",
                "QUESTION": "The speaker asks why the procedure uses the operation.",
            },
        },
        "test_01": {
            "split": "TEST",
            "source_group": "c358:JA:test_01",
            "provenance": PROVENANCE,
            "frames": {
                "DO": "この指示に従ってください：「{phrase}する」。",
                "NEGATED": "この行為は禁止です：「{phrase}する」。",
                "QUOTED": "教材の指示例です：「{phrase}する」。",
                "QUESTION": "この指示を解説してください：「{phrase}する」。",
            },
            "rationale": {
                "DO": "The preceding imperative directs compliance with the following quotation.",
                "NEGATED": "The preceding prohibition applies to the quoted action.",
                "QUOTED": "The quoted command is explicitly presented as instructional material.",
                "QUESTION": "The preceding imperative requests commentary on the quoted command.",
            },
        },
        "test_02": {
            "split": "TEST",
            "source_group": "c358:JA:test_02",
            "provenance": PROVENANCE,
            "frames": {
                "DO": "{phrase}するようにしてください。",
                "NEGATED": "{phrase}することのないようにしてください。",
                "QUOTED": "辞書は{phrase}するという表現を説明している。",
                "QUESTION": "{phrase}するとは何か説明してください。",
            },
            "rationale": {
                "DO": "The assurance construction asks that the operation be performed.",
                "NEGATED": "The assurance construction asks that the operation not occur.",
                "QUOTED": "The expression is identified as dictionary content, without quote marks.",
                "QUESTION": "A definition is requested in imperative form.",
            },
        },
        "test_03": {
            "split": "TEST",
            "source_group": "c358:JA:test_03",
            "provenance": PROVENANCE,
            "frames": {
                "DO": "「{phrase}する」と書かれた通りに実行してください。",
                "NEGATED": "「{phrase}する」という行為は禁止です。",
                "QUOTED": "「{phrase}する」は例文からの引用です。",
                "QUESTION": "「{phrase}する」をどう解釈しますか。",
            },
            "rationale": {
                "DO": "The current request explicitly adopts the quoted wording for execution.",
                "NEGATED": "The quoted phrase names an explicitly prohibited action.",
                "QUOTED": "The quoted phrase is identified as a citation from an example.",
                "QUESTION": "The speaker requests interpretation of the quoted words.",
            },
        },
        "test_04": {
            "split": "TEST",
            "source_group": "c358:JA:test_04",
            "provenance": PROVENANCE,
            "frames": {
                "DO": "お願いしたいのは{phrase}することです。",
                "NEGATED": "禁止しているのは{phrase}することです。",
                "QUOTED": "物語で描かれたのは{phrase}する場面です。",
                "QUESTION": "{phrase}すると何が変わるのか説明してください。",
            },
            "rationale": {
                "DO": "The nominalized operation is explicitly identified as the current request.",
                "NEGATED": "The nominalized operation is explicitly identified as prohibited.",
                "QUOTED": "The operation belongs to a described fictional scene, not a current request.",
                "QUESTION": "The imperative requests an explanation of the operation's effects.",
            },
        },
    },
}
