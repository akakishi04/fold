# FOLD-R 作業指針

この指針は`fold/`以下だけに適用する。

## 完了報告から次の作業まで（2026-12-12再確認）

- ユーザーの完了報告を受けたら、公開された実行データ・metadata・logを取得して内容をレビューし、結果を判定する。その判定を踏まえ、同じ応答内で次の具体作業へ着手し、承認範囲内の実装・必要な検査・レビュー・引き継ぎ準備まで進める。レビュー結果の報告だけで止まり、再度の「進めて」を待たない。
- 系列終了、参照統合、ACTIVEなしはプロジェクトの作業停止を意味しない。次に作る成果物と完了条件を決め、主目的につながる具体作業を行う。新Cは研究判断に基づいて登録し、番号順の自動登録・次Cの実機自動実行はしない。
- INVALIDの場合の次の作業は同じCの原因修復と、必要な再実行準備である。ログ輸送だけの失敗では輸送を直す。過去の判定や条件を変更せず、次Cへ進むことで未解決の失敗を飛ばさない。

## 実行をユーザーへ渡す単位（2026-12-12）

- 本線はレビュー済みのPowerShellブロックを1回実行し、公開後に「おわった」だけで次のデータレビューへ進める。添付、手動のログ転記、個別の開発検証を通常の区切りにしない。別件の探索は作者側で切り分ける。詳細は会話引き継ぎ規約0.2eと0.5に従う。
- ソフトウェア検査だけの実行を小分けに依頼し、毎回ユーザーの完了報告を待って次の実装へ進む運用をしない。作者側で実装・実行可能な検査・独立レビューをまとめて完了させ、研究上の問いに答える一連の実験まで準備してから実行を渡す。
- 実機固有の事前確認や現在テストは、レビュー済みの本実験launcherへ必要分を組み込む。正常終了したら同じ呼び出しの中で登録済み測定・保存検証・ログ公開まで進み、検査成功のたびに会話へ戻して追加指示を待たせない。
- 必要な検証や失敗時の停止は維持する。未実行のnative検査をPASSへ書き換えず、作者側の検査成功を科学的成果として扱わない。実際の障害からの復旧が必要なら、その原因に直結する診断に限定する。

- 入口はREADME。最終構想は`docs/architecture-v0.5.md`、v0.5の数理・学習境界は`docs/theory-v0.5.md`、長文session/prefix reuse/bounded memory readは`docs/long-context-runtime-v0.5.md`、Vision/visual evidence/re-observationは`docs/vision-runtime-v0.5.md`、実装順序と各Gateは`docs/development-roadmap-v0.5.md`、不足情報の判断・取得は`docs/information-acquisition.md`。v0.4はGate 1の層別共有比較候補、v0.3は構造推論の詳細、記憶の数値意味論はv0.2と`theory.md`。所在は`docs/distribution-status.md`と対象refの実ファイルで確認する。
- v0.5関連を実装するときは、開始時に対象の`V5-A`〜`V5-I`段階を明記し、その段階のGateと比較対象を確認する。後段の機構を「ついでに」混ぜず、高精度reference pathを最適化版との一致確認前に削除しない。
- 最終構想と直近ゲート、v0.2のP系列とv0.3のR系列を分け、段階の合格を捏造しない。現在のFOLD-R Gate 1ではmemory capabilityの正しさを優先して進め、Visionやv0.5本体を実装済み・Gate 1必須と扱わない。ゼロからの共同学習・既存重みとの内部互換性を最終形の必須条件にしない。蒸留・変換・部分学習も比較できるが、設計文書だけを根拠にスコープ外の大規模学習・課金API・外部データ大量取得・CI追加を開始しない。
- v0.5の内部反復ではevidence timeとinternal stepを分離する。内部仮説を新しい観測事実として`X`や長期記憶へcommitしない。外部取得結果には出典・対象・時点を保持し、検索0件・取得失敗・`OUT_OF_SCOPE`を不存在へ変換しない。
- 長文の正規stateful runtimeでは、commit済みraw historyを毎turn再tokenize・再prefillしない。`SessionState + new DeltaX`を処理し、full replayはdebug/rebuild/stateless baselineとして別計測する。過去turn編集時はrevision/fingerprintを検証し、古いstateをsilent reuseしない。
- H2/原文参照が増えても毎decodeの全件scanを許可しない。memory queryは`R_max / S_max / Q_max`等の明示予算を持たせ、上限到達時のmissを認める代わりにsilent exact fallbackを禁止する。index構築・更新・state serializationも総コストに含める。
- 長文性能を報告するときはcold prefillとwarm continuationを分離し、history長ごとの`cold TTFT / incremental TTFT / decode latency / raw reread bytes / candidate-scan count / H0-H1-H2-index bytes / peak RAM-VRAM / quality`を記録する。warm continuationのraw reread量がhistory長に比例する場合、stateful長文目標は未達とする。
- Vision実装はV5-Hまで待ち、最初はfrozen Vision Encoder + Projector/Resamplerを正規候補にする。Encoderをゼロから同時学習して接続失敗の原因を混ぜない。Visual Slotsはboundedにし、元画像/regionはRaw Visual Evidenceとして別保持する。
- visual evidenceには`image_id/content_hash/region/resolution/revision/encoder-projector-resampler version/provenance`を結び付ける。同じ画像を再参照するときはversioned cacheを利用し、画像や前処理・Encoder版が変わったcacheをsilent reuseしない。crop観測を画像全体の観測と混同しない。
- Visionの追加観測は`OBSERVE(region,resolution)`としてinformation acquisitionへ統合し、回数・総pixel・解像度・visual slot数にbudgetを持たせる。OCR/Vision推定を無条件にFOLD-Rへ事実commitしない。
- Vision性能では`raw patch count / visual slot count / vision encode-resample-read time / visual cache bytes / cache hit rate / observe count / pixels processed / peak VRAM delta / task quality / exact text accuracy`を分けて記録する。画像全体を毎回最高解像度で再encodeして高品質を得る方式は、bounded Vision目標を満たしたと扱わない。
- 圧縮部品では、共有重みの反復回数を独立パラメータ数へ加算しない。辞書・code・scale・補正・metadata・復号bufferを含めて容量を報告する。decoded要素数、独立continuous scalar、discrete code bits、serialized bytesを分離する。
- codebook/direct kernelを実装するときは、materialized referenceとのforward一致を先に固定し、固定code条件でautogradとfloat64 finite differenceを比較する。圧縮品質は1-stepだけでなく複数反復後のtask loss、routing/stop/acquisitionの行動flipも測る。
- 関係の応答だけを保存する記憶と、転用可能な仕組みを保存する構造記憶は別。新しい概念を既存Q/Uへ無言で押し込まない。`OUT_OF_SCOPE`を不存在や0として扱わない。
- 仮説はscope別にし、共有baseと兄弟枝を変更しない。推論結果を無検証で確定事実へ昇格しない。追加観測と撤回・置換を区別する。
- 検索のscan上限、候補数、frontier幅、深さ、検証候補数、cache容量を明示する。検証予算はbatch数でなく候補数。cacheのreplay・再検証も含める。予算切れを不可能証明にしない。
- 近似検索は見逃しを持つ。exact fallbackを無言で使わず、索引構築・全件走査・候補評価の費用を計上する。意味の遠さだけを高評価にしない。
- 成功プログラムの再利用は、適用条件と現目標を毎回再検証する。scope、revision、入力・ポート、演算子・索引の版を区別する。未登録の任意コードを実行しない。
- Router/署名が手製なら手製と記載する。操作列cacheをニューラル蒸留や推論プログラムの自動抽象化と呼ばない。latent/batch/GPUという名称だけで高速化を主張しない。
- 数値カーネルはsolveを使用する。無言のjitter、保証外の近似、非有限値の黙殺をしない。数値計算の正しさと自然言語・因果・事実の正しさを分ける。
- データ、出力、重み、索引、cacheは`.gitignore`で除外する。元グラフ、Q/U、index/provenance、padding、候補、学習中間状態も総コストに含める。小さいnumeric payloadだけで省メモリとしない。
- 例外として、正式な`C###`実験の**console text logだけ**は会話引き継ぎ用documentationとして`docs/experiment-run-logs/c###/latest.log` + `latest.json`へミラーし、専用log commitでpushしてよい。`runs/`本体、dataset、NPZ、checkpoint、fixture、generated artifactは引き続きgitignore/local-onlyとし、log commitへ含めない。
- 部品変更は`python -m unittest discover -s tests_reasoning -p test_components.py -v`と`python -m fold_reasoning.components_demo`で検証する。ローカルZIPを含む環境では`tests_reasoning`全体と`tests_lm`も実行する。
- v0.1変更時は`python -m unittest discover -s tests -v`と`python demo.py --seed 20260909 --trials 100`も実行する。未実行の検証は明記する。
- 未来のquery・正解操作・正解グラフは教師信号に限る。正解を検索対象やモデル入力に漏らさない。評価では候補数・計算予算・データ分割をそろえる。
- 学習・生成・外部通信をimport時に開始しない。既存のデータ・成果物を一括削除しない。ツールが拒否した書き込みは反映済みと扱わない。
- 不足情報の判断も推定である。情報不足と推論未完了を混同せず、分かる部分は答える。既知情報の聞き直し・無限取得を避け、情報取得後の品質改善と不要質問率を測る。モデルの取得提案と実行基盤の権限・予算を分離する。
- 異なるTokenizer/入力単位でtokens/sだけを比較しない。同じ元文章・課題のwall-clock、byte当たりloss、state/KV量を併記する。
- v0.5実験は`experiment_id / commit_sha / data split hashes / seed / precision / serialized bytes / peak RAM-VRAM / active modules / internal steps / wall-clock / quality / coverage / acquisition metrics / known deviations`をmanifestに残す。Gate未達は未達として記録し、後からbaselineや閾値を有利に動かさない。
- `C###`実験の会話・実行指示・結果判定・別チャットへの引き継ぎは`docs/experiment-conversation-handoff-protocol.md`の**Current response format (v3)**を標準とする。 新C登録前には同文書の**Experiment authoring quality gate**を必ず通し、parent artifact schema/loader dispatch/runner index/call orderingをsource-levelで確認する。parent artifactはschema/shapeだけでなくwriter-side semantics（保存されたpredictionと実際にactionへ採用されたpredictionの区別、action gating条件）まで生成側sourceから確認する。PowerShell launcherは標準実行blockでdispatcher自身を`System.Management.Automation.Language.Parser.ParseFile()`に通し、dispatcher内部でも選択したexperiment launcherをparseしてから実行する。さらにsource/tests/runner/launcher/preregistrationを書き終えた後、**commit済みremote bytesを再取得して独立したpost-authoring reviewを1回通し、PASSするまで実行コマンドをユーザーへ渡さない**。reviewではdocstring/commentへの誤反応、古いHEAD/C番号/path、module/test count、CLI index、manifest、parent artifact、call orderingを再確認する。historical regression immutabilityを守り、accepted済みtestはcurrent ACTIVE番号・branch tip・latest log commit等の可変control stateを固定値assertしない。既存accepted testが違反している場合はparent fileを変更せず、childでexact test IDをpreregisterして除外しimmutable replacement testを追加する。`inspect.getsource()`等のsource-string assertionを使うtestは、assert対象の正確な関数sourceに期待文字列が存在するかを機械的に再照合し、caller/calleeの取り違えも確認する。count contractはsemanticに検査し、module/test/suite件数を`inspect.getsource()`内の数値リテラルで固定しない。実loader/suiteを構築して件数とtest ID集合を検査する。Python free-name / import bindingも監査し、`py_compile`では検出できない関数本体の未定義module aliasをremote bytes上で列挙して0件にする。accepted resultはformal verdict→validity→deciding metrics→interpretation→confound→repository update→継続・系列終了・統合・運用整備の判断と具体的な準備まで進める。継続を選ぶ場合は同じ返答内で次Cのone-question設計/preregistration/launcherまで準備する。未実行Cの保留はDEFERRED UNEXECUTED / NOT JUDGEDとして記録し、科学的判定や次Cの実行許可と混同しない。INVALIDはsame-C execution recoveryだけを行い次Cへ進まない。ユーザー向け科学実行はレビュー済みのversioned dispatcherでauthoritative handoffからACTIVE Cを自動解決する形式。過去にsource-pinされたdispatcherは変更しない。ACTIVEなしの運用移行期間を許容し、専用の運用launcherと科学実験のlauncherを区別する。launcherはbranch/tracked-tree/ExpectedHead/ACTIVE experimentのpreflightをlogging/publishより前に行い、stale experimentやstale HEADはscientific executionを開始せず`SKIPPED`で終了しlog publishを呼ばない、ログはremoteの`docs/experiment-run-logs/c###/latest.*`を取得して判定する。scientific execution HEADとpublished log commitを混同しない。


- Experiment authoring/review must audit deciding-path direct dependency coverage. Every
  repository-local module actually called by the scientific path must be source-pinned/protected,
  including lazy helper imports. A missing direct dependency pin is a protection failure: INVALID /
  RETRY SAME C. Do not accept a run merely because the execution HEAD can reconstruct the omitted
  source after the fact.

- C350後の検証方式移行は`docs/verification-boundary-v1.md`に従う。過去の受理済み実行証拠と現在実行した検証を別に記録し、既存Cの件数を省略して通過扱いにしない。運用検証C350-VERIFICATION-BASELINE-1のconsole textとpublication metadataに限り`docs/verification-run-logs/c350-baseline/latest.log` + `latest.json`へ公開できる。運用資格の認定は独立remote review後に行い、科学的能力やGate Fの通過を意味しない。
