# FOLD Experiment Conversation / Handoff Protocol

この文書は、FOLD の実験を ChatGPT / Codex / 別チャットへ継続して引き継ぐための **標準会話フォーマット** を定義する。

対象は主に `C###` 実験系列。個別実験の科学的仕様を置き換えるものではなく、`docs/experiment-ledger-and-handoff.md`、各 `experiment-ledger-addendum-*`、Gate decision、実験コードを人間と次のエージェントへ一貫して伝えるための運用規約である。

## 0. Current response format (v3)

この節が現在の会話フォーマットの authoritative rule。後続の A〜K は詳細チェックリストとして残すが、毎回その全項目を同じ長さで再掲する義務はない。

2026-12-09: ユーザーがC350後の方針見直しを承認したため、受理のたびに次Cを自動登録する規約を改める。過去の科学条件・判定・実行証拠は変更しない。根拠と今回の決定は `research-direction-after-c350.md` に記録する。

### 0.1 返答モード

1. **Formal result mode** — ACCEPTED PASS / ACCEPTED VALID NEGATIVE を正式判定し、継続・系列終了・統合・運用整備のどれへ進むか、判断理由と具体的な次の作業を記録する。継続を選ぶ場合は同じ返答内で次Cの設計・実装・preregistration・launcherまで準備する。
2. **Execution recovery mode** — precheck / regression / source / artifact / replay / schema / nonfinite等で科学的結果が成立していないとき。同じCだけを修復し、次Cへ進まない。
3. **Operational mode** — 実行中確認、Git認証、log push、短い技術質問。formal statusを変更しない。
4. **Operational transition mode** — 承認された研究方針変更や検証方式の移行。未実行Cの保留、ACTIVEの解除、運用検証の準備を明記する。科学的なPASS/FAILを作らず、実行中のブランチや証拠を変更しない。

### 0.2 Formal result mode の順序

以下は返答での表示順である。実作業では公開データの取得とレビューを先に行い、
その内容から判定を確定する。完了報告後の作業継続は0.2dに従う。

```text
1. Formal verdict
2. Execution validity
3. Deciding metrics
4. Scientific interpretation
5. Confound / non-claim
6. Repository update
7. Next decision — continue / close series / integrate / maintain verification
   以下8〜13は新Cを実行可能にする場合に適用する。
8. Changed / held constant
9. Workload / fixed gate / interpretation boundary
10. Registration HEAD
11. Short launcher command
12. Expected progress
13. Stop condition
```

accepted resultでは acceptance commit と next-C preregistration commit を分離する。次Cの登録は研究上の判断を伴い、実装済み・番号順という理由だけでは行わない。既に承認された作業は、ユーザーにもう一度「続けて」と言わせず具体的な準備まで進める。

### 0.2a 系列の継続と未実行Cの保留

- 新しい実験では、結果に応じて何の設計判断が変わるか、主評価に改善余地があるか、総作業量が知見に見合うかを確認する。
- 未実行と確認できたCは `DEFERRED UNEXECUTED / NOT JUDGED` として保存できる。これは科学的判定ではない。番号・登録条件・レビュー・古い実行履歴を残し、別目的へ番号を転用しない。
- 保留中はFormal stateにそのCの `ACTIVE / ...` tokenを残さない。ACTIVEなしの期間を許容し、既存dispatcherが実験を開始せずSKIPPEDすることを確認する。
- 再開には既存条件の再確認と新しい実行HEADの独立レビューが必要。保留を根拠に旧コマンドを再利用しない。
- 準備中の後続Cは `PREPARED / NOT ACTIVE` とし、未完了の実行基盤検証や親証拠を明示する。実行可能であるとは案内しない。

### 0.2b 検証方式の移行

新方式は `verification-boundary-v1.md` に従い、過去に実行したテスト証拠と、今回実行したテスト証拠を分けて記録する。C350/C351等の既存schemaの件数や成功IDを省略・偽装しない。

初回の `C350-VERIFICATION-BASELINE-1` は科学実験とは別の運用検証である。正式な状態は Operational state に置き、独立レビュー済みの専用launcherで実行する。歴史的7010テストは元のC350実行treeを隔離した環境で一度実行し、現在の検証基盤は現在のtreeで別に検証する。C350の科学的学習は再実行しない。

運用検証のconsole textと小さいpublication metadataは `docs/verification-run-logs/c350-baseline/latest.log` と `latest.json` へ公開できる。checkpoint、dataset、raw output、ローカル証明ファイルは引き続きGit管理外。公開は資格認定ではなく、remote証拠を独立確認してから認定する。運用検証の失敗・中断は同じ試行を保存し、自動再実行しない。

### 0.2c 実装から本実験までをまとめて引き継ぐ

2026-12-12のユーザー指示により、ソフトウェア検査だけを独立した進行単位として
繰り返し依頼する運用を廃止する。作成した小さなtest群を実機で実行してもらい、
その完了報告を次の実装開始条件にしない。

作者側は、必要な実装・作者環境で可能な検査・commit済みremote bytesの独立レビューを
完了させ、研究上の問いに答える測定と証拠保存までを準備してから引き継ぐ。
実機でしか確かめられないruntime確認や現在テストは、レビュー済みのlauncher内へ
組み込む。事前条件を満たした場合は、同じ呼び出し内で登録された本測定、
保存結果の照合、ログ公開まで進む。検査の正常終了ごとにユーザーへ追加実行を
依頼せず、通常の会話上の区切りは本実験と証拠公開の完了後とする。
自動継続は同じレビュー済みrunの登録済み後続phaseだけに限定し、自動retry、
閾値変更、次Cの実行には広げない。preflight skipでは科学ログを公開せず、
ログ輸送だけの失敗では科学実験を再実行しない。

これは検査削減や無条件続行の許可ではない。失敗・環境不一致・入力欠落時の停止、
科学条件の事前固定、source/input保護、独立レビュー、結果判定は保持する。
検査のみの過去PASSは準備の証拠として残し、科学的成果へ変更しない。
未実行のnative検査は未確認のまま次の一括実行へ登録する。
実際に発生した障害の診断・復旧は、その原因に必要な操作へ限定する。

### 0.2d 完了報告後はデータレビューから次の具体作業まで進める

2026-12-12のユーザー再確認。運用を軽くする見直しでも、次の一連の進行を維持する。

1. ユーザーの完了報告を受け、公開されたmetadata・log・実行データを取得する。
2. 実行の有効性、決定指標、証拠の整合性をレビューし、結果と解釈を確定する。
3. 判定を踏まえて次に作る成果物と完了条件を決め、同じ応答内で具体作業に着手する。
4. 承認範囲内の作者側の実装・必要な検査・レビュー・引き継ぎ準備を完了する。
   次に実機実行が必要なら、0.2cどおり本測定と証拠公開までをまとめて渡す。

レビュー結果、方針の提示、台帳更新だけで止まり、ユーザーにもう一度「進めて」と
言わせない。系列のclose/integrateやACTIVEなしも、主目的に向けた次の作業を
空欄にする理由にしない。成果物を単位にした進行、探索と正式比較の区別、共通処理の
再利用、短い引き継ぎという運用見直しにも、この継続原則を適用する。

新Cの登録は研究上の判断を伴い、番号順の自動登録や次Cの実機自動実行には広げない。
INVALIDでは同じCの原因修復と再実行準備を次の具体作業とする。ログ輸送だけの失敗では
輸送を修復する。既存の科学条件・証拠・判定と、実機での失敗時停止は維持する。

### 0.2e 本線を一度の実行と「おわった」で引き継ぐ（2026-12-30再確認）

ユーザーの実機が必要な本線では、実行単位を「貼り付けるPowerShellブロック1本 →
本測定・保存照合・ログ公開 → ユーザーの完了報告1回」とする。ダウンロードした
署名なしスクリプトや実行ポリシー変更は不要とし、リポジトリ内のレビュー済み入口を使う。
通常終了してログが公開されたら、添付や転記は不要。「おわった」「終わった」「owatta」
などを受けて0.5の公開記録を探し、実行HEADとログcommitを照合してから0.2dを進める。
公開成功だけで科学的判定を出さない。

本線に直接必要のない検証や追加仮説は作者側で別に扱う。実機の完了報告を増やさず、
本線の現在地・次の実行単位を見失わないようにする。実行中のブランチは動かさない。
結果から次の実機測定が必要と判断したら、同じ応答でその一括実行まで準備する。
実機測定が不要なときは、作者側で判断に必要な開発作業を完了し、その結論を伝える。
予定の列挙や再度の進行指示待ちで区切らない。次の実験を勝手に起動しない。

例外は、実機の停止やログ未到達など、既存の証拠で原因を判断できない場合。
まず公開記録と直近の実行状態を調べ、不足する停止箇所だけを確認する。
公開失敗時に本測定を再実行せず、未公開分の復旧を優先する。

### 0.3 Execution recovery mode の順序

```text
1. C{N} — INVALID EXECUTION / RETRY SAME C{N}
2. Failure phase — どこまで通ったか
3. Root cause — 最小の技術原因
4. Why not scientific evidence
5. Minimal recovery — 科学条件は固定
6. invalid log / recovery HEAD
7. Short retry command
8. Stop — C{N+1}へ進まない
```

INVALID時に新Cの設計・登録をしない。結果を見てthreshold / seed / cohort / comparator / gateを緩めてPASSへ変えない。

### 0.4 実行コマンドはlauncherを標準にする

以下はACTIVEな科学実験の経路である。Operational transitionではauthoritative handoffが指定する独立レビュー済みの専用運用launcherを使う。C350-VERIFICATION-BASELINE-1は`tools/invoke_verification_baseline.ps1`で実行し、科学実験をACTIVEにして代用しない。旧dispatcherのsourceは変更しない。

長いinline PowerShellを毎回貼らず、repo内の `tools/run_c###.ps1` と `tools/invoke_c###.ps1` に詳細を固定する。ユーザー向け標準は原則 **active experiment dispatcher** を使う。experiment番号付きlauncherをユーザーに直接選ばせない:

```powershell
Set-Location -LiteralPath "M:\\asobiba\\fold"

git pull --ff-only origin feat/sft-target-loss
if ($LASTEXITCODE -ne 0) {
    throw "Repository synchronization failed"
}

$entry = (Resolve-Path -LiteralPath ".\\tools\\invoke_active_v2.ps1").Path
$tokens = $null
$parseErrors = $null
[System.Management.Automation.Language.Parser]::ParseFile(
    $entry,
    [ref]$tokens,
    [ref]$parseErrors
) | Out-Null
if ($parseErrors.Count -gt 0) {
    $parseErrors | ForEach-Object { Write-Error $_.Message }
    throw "Active launcher syntax preflight failed"
}

.\\tools\\invoke_active_v2.ps1 `
    -ExpectedHead "<registered-head>"
```

`invoke_active_v2.ps1` は authoritative handoff の `## Formal state` セクションだけを切り出し、その中から唯一の `C### ACTIVE / ...` tokenを解決して、そのlauncherだけを呼ぶ。Markdown行全体やCRLFの行末には依存しない。古いC番号のコマンド取り違えを標準経路から除去する。

expected regression count / branch / ExpectedHead /主要workloadは返答本文に出す。詳細hash/pathはrunner/preregistrationへ固定する。


### 0.4.1 Launcher preflight skip rule

experiment execution/loggingより前に branch / tracked-tree / ExpectedHead / ACTIVE experiment を検証する。

以下は **operational skip** であり scientific execution ではない:
- wrong branch;
- dirty tracked tree;
- stale ExpectedHead;
- requested experiment != authoritative ACTIVE experiment;
- ACTIVE experimentを一意に解決できない。

この場合launcherは `invocation_skipped = <reason>`、`experiment_executed = False`、`execution_log_publish_attempted = False` を表示して終了する。**log publishを呼ばない。** INVALID scientific resultとして記録もしない。

experiment番号付き `invoke_c###.ps1` を直接呼んだ場合も、同じpreflightをlogging/publishの `try/finally` より前に置く。publisherのHEAD guard自体は弱めない。

### 0.5 Remote log first

通常はログ添付・clipboard・OSC52を要求しない。正式run後は `publish_experiment_log.ps1` が:

```text
docs/experiment-run-logs/c###/latest.log
docs/experiment-run-logs/c###/latest.json
```

を専用log commitとしてpushする。ユーザーは原則 **「終わった」だけ送ればよい**。assistantはremoteからmetadata/logを取得して判定する。

`latest.json.execution_head` が scientific execution HEAD。remote branch HEADはlog commitのため先へ進んでいてよい。`summary.commit_sha / metadata.execution_head / registered ExpectedHead` を区別して確認する。

log pushだけ失敗した場合は科学実験を再実行しない。既存local log commitのpushを直す。log transport failureをscientific INVALIDと呼ばない。

### 0.6 Active-run branch safety

ユーザーが正式runを実行中は、同じexperiment branchのremote HEADを無関係なdocumentation変更で進めない。log pushがnon-fast-forwardになるため。

作業中に基準文書等を更新する必要がある場合は別 `docs/...` branchへ保存し、formal run/log push完了後にexperiment branchへ取り込む。

### 0.7 Scientific HEAD と log commit

必ず別物として表記する:

```text
scientific execution HEAD = <実験コードを実行したcommit>
published log commit      = <latest.log/latest.jsonだけのcommit>
```

formal verdictのexecution identityは前者。後者は証拠輸送/引き継ぎ用。

### 0.8 数値の見せ方

summary全文をチャットへ再掲しない。gateを決める deciding metrics を先に出し、必要なconfoundだけ追加する。

- candidate error と control errorを分離する。
- raw logit drift と argmax/action flipを分離する。
- execution-validity replay と scientific correctnessを分離する。
- PASSでもGate E completionや一般化を自動的に主張しない。

### 0.9 Experiment authoring quality gate

新しいC番号をユーザーへ渡す前に、実装側で以下を必須チェックする。これを通していないCを「実行可能」と表現しない。

- UTF-8 / NULなし / import可能なsource構造
- manifest self-hash と固定SHAの一致
- new test定義数とexpected regression総数の一致
- runnerのmodule list件数とCLI引数index整合
- **parent artifact contract audit**: childが読むNPZ/JSON/checkpointのschemaを、実際にそれを生成したparent Cのoutput contractと照合する
- **parent artifact semantic audit**: schema/shapeだけでなく、parent writerが各fieldを**いつ・何を意味して保存するか**を生成コードから確認する。特に「predictionが保存された」ことと「そのpredictionが実際のactionとして採用された」ことを同一視しない。childのcount/depth/projectionはparentのaction gating条件（例: necessity==NEEDS）を再現する
- parent helper再利用時は「名前が似ている」だけで使わず、そのhelperがどのCのartifact schemaを読む関数か確認する
- child自身にloaderがある場合、run pathが実際にそのloaderを呼んでいることをsource-level testで固定する
- **parent summary record contract audit**: 子実験が親summaryのdict fieldを読む場合、field名を推測しない。accepted summary/logから実際のkey setを取得し、専用adapterでrequired keys・型・意味的invariantを検証する。run pathからの直接 `ref_rec["..."]` 参照を最小化し、存在しない旧名/類似名をsource-level testで拒否する
- synthetic unit testだけでなく、少なくとも1本は本番run pathのcall ordering / resource accounting / loader dispatchを検証する
- **historical regression immutability**: accepted済みCのtestは、その後変化するcurrent ACTIVE C番号 / branch tip / latest log commit / mutable handoff本文を固定値assertしない。operational current-state checkはactive launcher preflight/post-authoring reviewへ置く。既にacceptedされたhistorical testがこの規則に違反している場合、child experimentはexact test IDをpreregisterして1件だけ除外し、その意図したinvariantをsynthetic fixtureまたはchild-side immutable testで置換する。accepted parent file自体は編集しない
- preregistrationに書いた数字（cohort, blocks, expected reads, protected count, artifact count）とcode定数を相互照合する

このquality gateは科学的regressionとは別物で、**実験ハーネスの作者側の品質確認**である。
ここで見つかる問題をユーザー実行時のINVALIDで初めて発見する状態を減らす。

### 0.9.1 Post-authoring review pass — 実装後の必須見直し

新しいC番号の source / tests / runner / launcher / preregistration を**すべて書き終えた後**、
ユーザーへ実行コマンドを渡す前に、必ず1回の独立した post-authoring review を行う。

この review は「書きながら行った確認」とは別工程とし、**commit済みremote branchの実ファイルを
再取得して読み直す**。in-memoryの生成内容だけを根拠にPASSさせない。

最低限、以下を再確認する:

- new/modified Python の import/compile可能性と、test assertion がdocstring/comment文字列へ誤反応しないこと
- new/modified PowerShell (`.ps1`) は、ユーザー実行前に `System.Management.Automation.Language.Parser.ParseFile()` のAST parser preflightを通す実行経路を必須にする。dispatcher自身は標準実行blockでparseし、dispatcherが選ぶexperiment launcherはdispatcher内部でparseしてからinvokeする
- preregistration と code 定数 / manifest / workload / counts / thresholds の一致
- parent artifact schema / summary adapter / loader dispatch の一致
- runner の module数 / test数 / CLI引数 index / PowerShell引数順序
- launcher の parent artifact path / ExpectedHead / log publication path
- tracked tree / source pin / protected path 数の二重計上・欠落
- source-level call ordering と scientific changed-variable が preregistration と一致
- `inspect.getsource()` / source文字列assertionを使うauthoring testは、**assertionが参照する正確な関数sourceを機械的に再照合**する。caller/calleeをまたぐ場合は、どの文字列がどちらの関数に存在すべきかを分けて確認し、別関数のsourceへ誤ってassertしていないことを確認する
- **count contractはsemanticに検査**する。module数/test数/suite候補数/除外後件数など、authoringの途中で増減し得る数値を `inspect.getsource()` の文字列リテラルとしてassertしない。実際にloader/suiteを構築して `countTestCases()` やtest ID集合を数え、preregistration/runnerの期待値と照合する
- **Python free-name / import binding audit**: `py_compile` は関数本体の未定義名を検出しない。新規/変更test・benchmarkで導入したmodule alias / helper名は、import文または既にimport済み親module namespace（例: `c206.c205`）へ実際にbindingされていることをremote bytes上で確認する。特にreview時にbare `c###.` 参照を列挙し、未import aliasを0件にする
- placeholder、古いC番号、古いHEAD、古いrun directory、コピペ残骸がないこと

reviewで1件でも修正した場合、その修正後のremote bytesをもう一度確認してから
**post-authoring review PASS** とする。PASSするまでは「実行可能」「そのまま実行してよい」
とユーザーへ案内しない。

preregistrationまたはauthoritative handoffには、少なくとも
`post_authoring_review = PASS` と review対象HEADを残す。

### 0.10 Handoff更新

accepted result: `experiment-ledger-addendum-c{N}-c{N+1}.md` + authoritative handoff。
INVALID: 同じCの execution-recovery addendumへ追記。
Operational transition: 決定記録 + authoritative handoff + 元handoffのbyte-exact archive。保留理由、未実行確認、操作可能な次工程、資格未取得の後続実験を区別する。
handoffは最新accepted evidence / active C / current recovery / claim boundary / next stopを中心にし、古い詳細はaddendumへ退避する。

## 1. 基本原則

- 結果判定の返答は「前実験の正式判定」から始める。運用移行では最新の受理済み判定と、保留・準備・運用検証の状態から始める。科学判定と運用状態を混同しない。
- 数値結果と科学的解釈を分ける。PASSでも claim scope を明記し、測っていない一般化を主張しない。
- 次実験は、前実験で残った **1つの主要制約または交絡因子** を外す形で説明する。原則として one scientific question per C number を維持する。
- 「何を変えるか」と同じくらい「何を固定するか」を明示する。比較不能な複数変更を同じC番号へ混ぜない。
- production runtimeを変更したか、diagnostic-onlyかを明記する。
- 長い実験では progress output を事前に示す。ユーザーが実行中に停止・再開・異常判定できるよう seed / phase / case / remaining を出す。
- 実行前後に protected artifact、tracked tree、prerequisite identity 等の guard / postcheck を置く。
- 有効な negative result は失敗扱いで捨てず、正式な科学的結果として ledger に残す。
- accepted resultでは **remote log取得 → 判定 → ledger/handoff更新 → 次の研究判断と具体的な準備** の順序にする。新Cを選んだ場合はone-question設計・実装・preregistrationを行う。INVALIDではsame-C recoveryだけを行う。
- チャットが変わっても、この文書と `experiment-ledger-and-handoff.md` を読めば同じ応答形式を再開できる状態を保つ。

## 2. 標準返答フォーマット

新しい実験を提示する返答は、原則として次の順序を使う。

### A. 前実験の正式判定

```text
C{N} — {FORMAL STATUS}
```

含めるもの:

- focused regression件数
- fresh seed数とvalidation件数
- deciding metricの主要値
- protected artifact / fixture / tracked tree の状態
- production runtime変更有無
- Gate候補か否か

例:

```text
C136 — ACCEPTED PASS
84/84 regression
3 fresh seeds × 8 held-out queries
query-address / retrieval-key / provenance / commit-once / ANSWER / evidence = 1.0
protected artifacts preserved
```

### B. 科学的に何が成立したか

実験で実際に成立した経路を、小さなASCII図で示す。

```text
input
→ learned component
→ real runtime component
→ validated evidence/state
→ output
```

その後、**claim** と **non-claim** を文章で分ける。

- claim: この実験が直接支持するもの
- non-claim: 似ているがまだ測っていないもの

「自然言語理解できた」「汎化した」などの広い表現だけで済ませない。

### C. 次実験の名前と目的

```text
## C{N+1} — {short descriptive name}
```

最初に「前実験のどの制約を外すか」を1文で書く。

次に before / after をできるだけ図示する。

```text
C{N}:
query → fixed classes

C{N+1}:
query → shared/content-addressed mechanism → live candidate set
```

### D. 変数分離

最低限、以下を明記する。

```text
Scientific question:
Changed variable:
Held constant:
Training split:
Evaluation split:
Fresh seeds:
Production code change:
Prerequisite:
```

交絡因子診断では特に、変更変数を1つに限定する。

### E. 実験の具体構造

必要に応じて以下を短いコードブロックで示す。

```text
training candidates = {n}
evaluation candidates = {m}
unseen cases = {k}
queries/entity = {q}
validation cases/seed = {v}
total validation cases = {t}
```

未知entity / held-out combination / OOD条件などは、何が unseen なのかを明示する。

### F. 制限事項 / interpretation boundary

実行前に、そのC番号だけでは主張できないことを明示する。

PASS / FAIL の双方について、次の意味を事前に固定する。

```text
PASS -> ...
FAIL -> ...
INVALID -> same C number retry
```

閾値や解釈を結果を見た後で有利に変更しない。

### G. 現在HEADと期待HEAD

```text
Current/expected branch: feat/sft-target-loss
Expected HEAD: <full or short SHA>
```

リポジトリ同期を伴う場合、ユーザーのローカルHEADと remote HEAD の関係が分かるようにする。

### H. 実行コマンド

現在の標準は **`tools/invoke_active_v2.ps1` を短く呼ぶ** こと。runner/launcherが未整備な古いCだけ、下記の長いinline blockをfallbackとして使う。

標準構造:

```powershell
Set-Location M:\asobiba\fold

$log = "M:\asobiba\fold\runs\chatgpt-last.log"
$protected = "..."
$fixture = "..."

& {
    Write-Output "=== FOLD C{N} ... ==="
    Write-Output "=== syncing repository ==="

    git pull --rebase origin feat/sft-target-loss

    $branch = git branch --show-current
    $commit = git rev-parse HEAD

    Write-Output "branch = $branch"
    Write-Output "commit = $commit"
    Write-Output "stage = ..."
    Write-Output "fresh_seeds = ..."

    if ($branch -ne "feat/sft-target-loss") {
        throw "Unexpected branch: $branch"
    }

    $dirtyBefore = git status --porcelain --untracked-files=no
    if ($dirtyBefore) {
        throw "Tracked working tree is not clean before C{N}"
    }

    # protected hashes / prerequisite guards

    Write-Output "=== focused regression ==="
    # exact unittest list

    Write-Output "=== C{N} benchmark ==="
    # exact benchmark module

    # protected hashes / tracked-tree postcheck

    Write-Output "=== C{N} POSTCHECK ==="
    Write-Output "..."
    Write-Output "=== script error, if any ==="

} *>&1 | Tee-Object -FilePath $log
```

ルール:

- Python環境名は現在の authoritative environment を使う。推測で `.venv` と `.venv-py31315` を入れ替えない。
- focused regression は「想定件数」も併記する。
- benchmarkは `-u` 等、進捗が即時表示される形を優先する。
- production runtime modified の表示は実際の変更有無と一致させる。
- protected hash は handoff の authoritative value を使用する。

### I. 期待される進捗表示

長いbenchmarkでは例を出す。

```text
C{N} prerequisite_summary = ...
[C{N}] seed 1/3 ... start
[C{N}] seed 1/3 ... done
[C{N}] seed 1/3 case 1/12 ... remaining=11
...
```

これは厳密な全文一致ではなく、実行中に正常進行を判断するための目印。

### J. ログ公開 / 回収

標準運用は **ログをチャットへ貼らない**。正式C実験のouter PowerShellが完了したら、
`tools/publish_experiment_log.ps1` で `runs/chatgpt-last.log` を
`docs/experiment-run-logs/c{N}/latest.log` と `latest.json` へミラーし、
専用の `logs(fold): publish C{N} execution log` commitとして同じ実験branchへpushする。

対象はconsole text logと小さいmetadataだけ。dataset / NPZ / checkpoint / source fixture /
generated runtime directoryなどは従来どおりlocal-onlyで、ログ公開commitへ含めない。

launcher preflightを通過して科学実験を開始した後は、PASS/FAIL/INVALIDのどれで終了しても outer block の `finally` でlog publishを試みる。**preflight skip時はouter execution/logging blockへ入らず、log publishを試みない。**
publisherはbranch/origin、publish直前HEAD、tracked/staged state、source log path/size/UTF-8、
staged pathをguardしてからpushする。

ユーザーは実験終了後、原則として **「終わった」だけ送ればよい**。
assistantはGitHub上の `docs/experiment-run-logs/c{N}/latest.json` と `latest.log`
を取得し、metadataのexecution_head / SHA256 / bytesを照合して正式判定する。

pushが失敗した場合だけ従来のファイル添付またはclipboardをfallbackとして使う。
OSC 52は標準経路ではない。

### K. 停止条件

返答末尾で、現在実行可能な一工程と、結果確認または明示的な保留判断まで進めない工程を明記する。運用移行で未実行Cを保留する場合は0.2aを適用し、未実行の実験へ科学的判定を付けない。

```text
C{N}の結果を判定するまではC{N+1}へ進まない。
実行とlog pushが終わったらユーザーは「終わった」と送る。
assistantはremoteのpublished logを取得し、formal status / scientific interpretation /
ledger update / next research decision の順で続ける。
```

## 3. 結果ログを受け取ったときの標準返答

ユーザーが実験ログを貼った場合、または「終わった」と通知してremote published logを取得した場合は次の順序にする。

1. **Formal verdict** — PASS / VALID NEGATIVE / INVALID を最初に明示。
2. **Execution validity** — regression、seed、artifact hashes、tree cleanliness、prerequisite、runtime modificationを確認。
3. **Metric summary** — deciding metricsだけを表または短い箇条書きで整理。
4. **Scientific interpretation** — 何が支持され、何が否定・未確定か。
5. **Confound audit** — 異常なerror patternやfront-end/runtime confoundがないか確認。
6. **Repository update** — ledger addendum と authoritative handoff を更新。
7. **Next research decision** — 継続・系列終了・統合・運用整備を選び、その理由と具体的な準備を示す。
8. **Execution block** — レビュー済みで実行可能な次工程がある場合に、標準フォーマットH〜Jを付ける。未資格の実験コマンドは出さない。
9. **Stop condition** — 次に確認する証拠と、そこまで実行しない工程を明記する。

有効なFAILでは、すぐにモデル容量・hidden width・学習時間を増やさない。追加介入を選ぶ場合は、表現、データsplit、collision、OOV、leakage、metric、runtime path等の交絡を検討する。原因を識別できない場合は未確定と記録し、優先度の低い系列を終了・保留する判断を妨げない。

## 4. Handoff更新ルール

各C番号の判定後:

- 詳細履歴は `docs/experiment-ledger-addendum-c{N}-c{N+1}.md` 等へ残す。
- `docs/experiment-ledger-and-handoff.md` は長大な履歴ではなく、**最新のaccepted evidence、現在のactive experiment、次のinterpretation boundary** を保持する。
- handoffには branch、environment、protected hashes、Gate status、active architecture/path を残す。
- 古いC番号の詳細がhandoffを圧迫したらaddendumへ退避するが、accepted chainを追える参照は維持する。
- 新しいチャットはまず `AGENTS.md`、このprotocol、`experiment-ledger-and-handoff.md` を読み、active C番号から再開する。

## 5. 会話上の省略ルール

標準フォーマットは一貫性を優先するが、毎回同じ説明を冗長に繰り返さない。

- 単純な途中質問への回答ではフルテンプレート不要。
- **新C番号を提示するとき**、**実験結果を正式判定するとき**、**別チャットへ引き継ぐとき**はフルまたは準フル形式を使う。
- 既知の環境情報は再質問しない。
- 実験コードに既に埋め込まれている値でも、ユーザーが実行時に確認すべき seed / candidate count / expected regression count / branch / protected hashes は返答に出す。
- 実際のrepository stateと食い違うサンプルコマンドを出さない。必要なら先にremote branchを確認する。

このprotocolの目的は、個々の実験説明をきれいに見せることではなく、**どのチャット・どのエージェントからでも、科学的claim scopeと実行再現性を失わずに次の1実験へ継続できること**である。


## Direct deciding-path dependency source-pin audit

Before an experiment is executable, every repository-local Python/PowerShell file that is directly
used on the deciding scientific path must be covered by the experiment's immutable source identity
or protected-input set.

Review must inspect actual imports/calls, not only inherited source unions. In particular:

- enumerate repository-local modules directly imported or lazily imported by deciding-path functions;
- distinguish standard-library / external package dependencies from repository-local source;
- require every repository-local deciding dependency to be either already present in source_blobs or
  explicitly added with a Git blob pin;
- verify the current committed blob equals the registered blob before execution;
- ensure the protected-input accounting includes each newly added direct dependency;
- a discovered unpinned deciding dependency after execution is a protection failure and therefore an
  INVALID execution / RETRY SAME C, even if numeric results are otherwise complete.

An execution commit SHA is useful forensic evidence but does not replace the preregistered
source/protection coverage requirement.
