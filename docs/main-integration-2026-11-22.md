# 2026-12-09 C350受理・C351診断登録・main統合

## 現在の状態

**C350 ACCEPTED VALID NEGATIVE。** ユーザーが完了した実行の公開ログを取得し、
実行成立と科学的な不合格を区別して正式に受理しました。過去のC350検証再開枠は
完了・消費済みです。C350を再実行せず、その保存結果を次の診断へ引き継ぎます。

**C351 ACTIVE / NOT YET JUDGED。** 保存済みquery-swap結果の失敗条件と正誤遷移を
調べる診断を実装・事前登録し、作者検証とcommit済みremoteの独立レビューを通しました。
C351のnative検証・診断を実行済みとは扱いません。Gate Fは引き続きNOT PASSEDです。

| 役割 | Commit |
| --- | --- |
| 旧main・第1親 | fa1c75d5e82652fe7ed33232f2a861b03857d2e3 |
| C350 scientific execution | 5ace50aa451bca94f37e4b6438285b66c8b591a6 |
| C350 log publication | 7b0aaea30269e3e08f89b59adda948e5ab2944c6 |
| C350 acceptance only | 8367f1da57962fa61a64d05ec6cfcf1f68669e93 |
| C351 reviewed source / preregistration | de988c6f1025c0180cedfa522820a5b1d3aec6ac |
| C351 execution ExpectedHead / readiness / 第2親 | 44dc0bee1f55cdb6ff83d76290649d6eba6665cf |

実行ブランチはfeat/sft-target-loss、入口はtools/invoke_active_v2.ps1です。
main mergeやsource commitを実行ExpectedHeadに使いません。以下に残す以前のACTIVE、
HOLD、検証再開コマンドは履歴です。ユーザー実行とログ公開中はfeatureを進めません。

## C350の完了と受理根拠

公開は2026-12-09T02:09:04+09:00。execution HEADを唯一の親に持つログcommitが
latest.log/latest.jsonだけを追加しています。Git LFログ545968 bytes /3933 LF、SHA256
a9d109ec2361f94ca2fcc15c80b19d3d4f60764d085d5e795253d4c176808901。
CRLFを復元するとWindows元ログ549901 bytes /SHA256
4f65c15b01867cbe161ce86f4fd5c206fca366ee9014beac34e0734a17c105ddと一致します。

全7010 tests /251 modulesが3967.401秒でPASS、failure/error/skipは0。
修正済みmodule249の70件と、以前にAVが出たC341 module231の32件も通っています。
254 supervised exitsは全0、scienceと別process verifierが完了し、EOFは
run_execution_valid=trueです。972 sources、11219 inputs、507 validation files、
515 retained outputsの保護と最終再読がsource-enforced attestationで確認できます。
これで古いWindows数値差や過去AVの原因まで特定できたとは述べません。

科学条件は不合格です。

| 判定指標 | 結果 |
| --- | --- |
| Candidate complete gates | 3/5（必要5/5） |
| Ordinary CE complete gates | 2/5 |
| Non-regression comparisons | 114/120（必要120/120） |
| Four strict interior gains | 全0 |
| Four control interior headrooms | 全0、ceiling=true |

normal errorsとlocal/order failuresはoriginal6だけです。original2..5とinterior4の
normal回答は両armとも完全正答でした。original6のTRAINはanswers2865/2880→2871/2880、
pairs1425/1440→1431/1440、HOLDOUTはanswers1427/1440→1434/1440、pairs707/720→714/720。
一方でseed350001のTRAIN/HOLDOUT、350004のTRAINに悪化が残り、合計の改善では
固定gateを満たしません。original6のTRAIN表示は値のpartitionで、promptの学習曝露は0です。

独立した公開値の算術復元は194188 canonical bytes /SHA256
ac91e84d02f88d9d711e968a04f77bdffc0a0b582720618c481b9e7f13ef1aecで一致しました。
raw native primary/envelope/maps/proof JSON/tensorsを別途ダウンロードしたとは扱いません。
受理の詳細はdocs/experiment-ledger-addendum-c350-c351.mdへ固定しています。

## C351が答える一問と変更範囲

C350の残るoriginal6失敗は、どのlocal/both-order条件で起き、query_swapによって
同じ回答・ペアがどのように救済または悪化したのかを調べます。10 saved states、5 seeds、
2 arms、6 domains、2 splits、3 profiles、両言語の成功例も失敗例もすべて保持します。

4320 local /2160 order cells、2160/1080 matched gate transitions、51840 normal answers /
25920 pairsを復元し、25920/12960 matched answer/pair transitionsを照合します。
120 parent normal summaries、120 terminal recordsの全4 objectives、60 terminal contrasts
をそのまま保持します。support4x4とcollapse2x2は別の周辺集計で、同時条件は保存する
per-pair recordsから確認します。新しいjoint loss matrixや科学gateは導入しません。

新たな学習、neural forward/backward、optimizer update、model state installation、
checkpoint書き出し、network callは0。既存のdata、prompt、seed、full256 argmax、
閾値とC350の判定は不変です。診断PASSは証拠と再構成の成立であり、能力の合格や
optimizer/gradient/capacityの原因特定ではありません。

## 検証とレビュー

source commitは新規7 OWN filesだけ、計204392 bytes。受理済みsource/testは無変更です。
最終版の合同author testsは通常72/72 PASS（54.160709秒）、CP932 default-open
模擬72/72 PASS（48.818016秒）。failure/error/skip/xfail/unexpected-successは全0、
requested=started=successful IDsです。作者環境はLinux Python3.12.16/Torch2.10.0+cpu/
NumPy2.3.5であり、Windows本番検証の代わりとはしません。

全4 Python sourcesのcompile/import/pyflakes、364 code objects /2648 LOAD_GLOBALの
未定義0、実PowerShell7.5.4でdispatcher/invoke/runのparse error0を確認しました。
実loaderの7083 raw IDsから唯一のC204除外を引いた7082 IDs /253 modulesは、C350の
7010 IDs /251 modulesを完全なordered prefixとして保持します。

独立非作者がsource commitの全7ファイルをremoteからEOFまで取り直し、payload、Git、
worktree、final QAのbytes/blob/SHA256一致を確認しました。親writer schema、4/5引数ABI、
loader、source assertions、call order、guard、source mapと証跡件数もPASSです。
972 inherited source mapの再構成fingerprintは公開C350 preflight attestationと一致。
直接・間接の依存159 records /68 pathsを含め、全972 blobsを受理済みtreeへ照合しました。

readinessはreview、handoff、exact acceptance handoff archiveの3文書だけです。
全7 OWN blobsはsource commitと完全一致し、archive8145 bytesのSHA256は
a8c6c88fc6c1d36c00fa7551f4ad06b85696987b21bb9eb60d089684b04d9eeeです。
この最終commitで歴史handoff consumersが通常11/11・CP93211/11 PASSし、actual C351
guardを前後で通しました。正確なユーザーコマンドはPowerShellでparse error0、実行はしていません。
最終readiness文書についても独立したremote EOF照合を完了しています。

| 証拠 | SHA256 |
| --- | --- |
| C350 acceptance documents independent review | c24557780dd5f15a1adfeb705a62609c732f9dfb8e939065848d32882bb2852a |
| C351 source independent remote review | 5ff68da647ab44abc0e64df22bc34e720b234fe8c075655ea38c4a17ade3364e |
| C351 final normal72 | e4ff7b1481e6c54cd503deeed97fae972a9d224e370c35f587b9f3198fe40c15 |
| C351 final CP93272 | 1bf53e9bd78399fd801bb6a89f57566f831480381b37b47b7ed1f001122bb1a5 |
| C351 static/global/actual loader inventory | 988f8a1b391e55cbcdd29b0a7da6e9ed32596796ee50068ac2dd52937c9eadf0 |
| C351 inherited source registration proof | cbda51a12104ca59de2d8f7f8d7e9a0536c366a3525dfc13f52fd9e17b325cd0 |
| C351 console volume audit | 687c8cfb118851a39ebde1ed1e5cf9828bcbb401699a5c558efd534c604efb2d |
| C351 final committed handoff/guard/source checks | 2c03a2dd843fbc1ad4398fbc4fdd13d42ac8da534e49f504f46f6ece271540d4 |
| C351 final readiness independent remote review | f5a0815d9975ebddc88fdfbcc75d738b53dff8f21559af5c524ac63f21b621fd |
| Exact C351 user command PowerShell parse | a2652c009ee1a0fcc2be414650d6966cd0596a08e84cf4500f237da6f366bf7b |

## ユーザー側の実行契約と停止条件

Windows .venv-py31315/Python3.13.15/Torch2.10.0+cu130/NumPy2.3.5、CPU float64、
2 threads、PowerShell Core>=7.3を維持します。新UUIDの
runs/c351-saved-query-swap-localization-<id>/でcleanup/locks/runtime/parent証跡を確認し、
全7082 tests /253 modulesをValidateで1回実行します。C350 native preflightは保存された
attestationを検証し、neural preflightを新規実行しません。Validate失敗はlocal SKIPPEDです。

閉じたvalidation.logとexclusive receiptを含む511-file closureをExecuteが再利用し、
追加のfull suiteは0回。saved診断・再構成と別process verifierへ進み、両経路で11741 input /
511 validation filesを最終uncached再読します。Sources979、proofs509、retained outputs517。
すべてのC350515 outputsと祖先artifactを保持し、削除・再生成しません。

主要進行はregression_progress（7082件）、validated_regression_reused、
saved_query_swap_gate_support_localization、saved_diagnostic_reconstruction、
final_uncached_input_recheck、execution_envelope_verified、run_execution_valid=true、
execution_log_publishです。saved-onlyでも回帰テストは相応の時間がかかります。

error/SKIPPED/中断/終了不明では止めて既存証拠を確認します。自動retryも、未レビューの
手動繰り返しも行いません。公開だけ失敗した場合は既存ログを回収し、科学処理を繰り返しません。
正式なC351判定までC352を登録しません。C272 manifest sealを恒久保持します。

## 既存mainの保持

統合treeはfeature全2431 pathsのmode/blobを一致させ、mainだけの6ファイルを
旧mode/blobのまま保持します。統合noteを含めmainは2438 pathsです。
commit parentsの順序は[旧main fa1c75d5e82652fe7ed33232f2a861b03857d2e3,readiness 44dc0bee1f55cdb6ff83d76290649d6eba6665cf]。
non-force CASで公開し、remoteのparents/tree/path mapと双方のclean worktreeを再確認します。

旧note86196 bytes /SHA256 b0037a97c4f31d606e88840ee8919dbe0dcbcbda2acf330a3e5a3cdc15d5909f
を以下にbyte単位で完全なsuffixとして保持します。

---

# 2026-12-08 C350検証再開登録・readiness・main統合

## 現在の結論

添付module-249.logで、Windowsの失敗箇所が修正済みの
test_11_query_swap_updates_match_independent_reference内のmodel-state SHA完全一致
assertionであることを確認しました。独立した証拠照合と、commit済みremote文書の
再開登録レビューを通過し、同じC350の新しい完全Validateを1回登録しました。
以下に保持する旧HOLD記録は過去の状態です。現在はレビュー済みreadinessです。

C350 ACTIVE / NOT YET JUDGED、C349 ACCEPTED PASS (DIAGNOSTIC INTEGRITY ONLY)、
C348 ACCEPTED VALID NEGATIVE、Gate F NOT PASSED、C351 NOT REGISTEREDを維持します。
この作業でnative検証や正式学習を実行したとは扱いません。

| 役割 | Commit |
| --- | --- |
| 旧main・第1親 | afe8702476b2ce60fca7cf5dc96024deaa07ed6e |
| レビュー済み比較テスト修正 | 99c205b73a57527c90e33785790f7c907de685eb |
| 1回の検証再開登録・独立レビュー対象 | 7d560565401efaf8bc4ab335ad91750a22719ab8 |
| 実行ExpectedHead・readiness・第2親 | 5ace50aa451bca94f37e4b6438285b66c8b591a6 |

実行ブランチはfeat/sft-target-loss、入口はtools/invoke_active_v2.ps1です。
main merge、登録commit、旧85e89127コマンドをExpectedHeadとして使いません。
ユーザー実行・ログ公開中はfeature HEADを進めません。

## 証拠、修正との対応、残る限界

module-249.logは3664bytes、SHA256
faff6b23aab3ec42e4546844fa7101d7b4dcabe36ddca562ee942959719121b7。
70tests/90.050s/1failure、FAIL名とold test lines274→269→263、production312、
3261ff62...と8008f0e5...のSHA比較をEOFまで確認しました。独立レビューも一致しています。
後続のcheck_module例外は、その1件の失敗を拒否した結果です。
この対応付けによって旧HOLDで不足していたassertionの特定は完了しました。

元のValidateはscience開始前のoperational SKIPPEDです。正式なC350結果や
latest.log/jsonを作った扱いにせず、失敗folderの証拠はローカルに保持します。
添付だけでは元processの完全なHEAD/plan/UUID/runtime/kernelや数値差を確定できません。
以前のLinux再現のupdate4/32ULP差をWindows実測値へ置き換えません。

レビュー済み修正はC350の未受理testだけです。候補FP64の独立数値比較を
atol1e-15/rtol1e-13にし、各更新のloss、clip前後のgradient、norm、weights、AdamW全状態を
比較します。構造・型・shape・device・有限性、CE/非FP64/counter/設定のexact比較を維持。
今回の登録/readinessは文書だけで、OWN7計275084bytesは修正sourceと完全一致します。
学習実装、manifest、data/seed/rate/回数、ゲート、test IDs/除外、保存SHA/replayは不変です。
旧105通常+105CP932等の作者検証はcommit済みレビュー記録に基づき、今回再実行したとは
記載しません。新しいnative成功はユーザー側の完全Validateで確認します。

## 独立レビューと最終readiness確認

再開登録の3remote文書51617bytesを独立非作者がEOFまで取得し、API/Git/blob/SHA256/
payload/worktree一致、親/tree/3path diff、attachment/契約を確認してPASSしました。
旧HOLD handoff19928bytesは完全保存、8共有sectionとC272 sealを維持しています。
最終readiness2文書についても独立したremote照合を行いました。

| 確認記録 | SHA256 |
| --- | --- |
| 添付assertion独立照合 | 8407fe1b372025f6993accd5a9b762d5a64ada36cd6caa42f6c3226b501ddb6c |
| 再開登録remoteレビュー | da4c4e2869ed65a1caf97fcc5375d83559d2e31ff25a5f03faba86006cb654c7 |
| 最終readiness独立レビュー | 777a19c57c932f4b1788ffb3da2cd4a9350e4ccb05a064e9b620ea5da4302c09 |
| 最終handoff/guard/source確認 | 07d1a10f2988f2b36ff742b9521f37b7731167e3391b5579858c76dc6bf83120 |
| 正確なユーザーコマンドのPowerShell parse | 079ae8f070e848c6691a0529b06a7c8ea4f32016c9e58f397c52b581a616884f |

最終commit上の11歴史handoff consumersは通常11/11、CP932条件11/11で成功。
requested/started/success IDs一致、failure/error/skip/xfail/unexpected-success全0。
actual C350 guardを前後で通し、7OWN/source99c205一致、clean tracked treeを確認しました。
提示コマンド642bytes/SHA256bfdd1885e016499a35aaa53d2518404bb235059bbbdeb3ce9b2169c32158bf8bは
実PowerShell7.5.4でparse error0です。コマンド自体は作者環境で実行していません。
これらは作者側の限定確認で、Windows全7010件の代替ではありません。

## 1回の実行契約と停止条件

新UUIDのruns/c350-query-swap-aux-<id>/で、登録native runtime・cleanup・locks・親証拠を
確認し、native objective preflightを1回、7010tests/251modules全件を1回実行します。
以前のmodule成功prefix/receiptは流用しません。完了した同一attemptの507-file closureを
Executeが再利用し、追加full regression/native preflightは0回です。
その後は5paired seeds×2arms=10models、各2400updates（計24000）、保存/replay/別process
検証と既存log publisherへ進みます。科学条件・判定は元preregistrationのままです。

この1回制限は運用登録であり、launcherの永続per-HEAD lockではありません。
error/SKIPPED/中断/終了不明なら再び止めて証拠を確認します。無断の手動反復や自動retryを
認めず、公開だけ失敗した場合は既存ログを回収し、scienceをやり直しません。
正式判定までC351へ進まず、受理済みC344..C349も再実行しません。

## 既存mainの保持

統合treeはfeature全2418pathsのmode/blobを一致させ、mainだけの6ファイルを旧mode/blobの
まま保持します。新しい統合noteを加えたmainは2425pathsです。
親順序は[旧main afe870247...,readiness 5ace50aa...]、non-force CASで公開します。
旧note79929bytes/SHA2569e203a1e6e329d1b8277fadb7ae70cffd3d8a1b83f05ca042904b7321cb05236
を以下にbyte単位でそのまま残します。以前のHOLD記述・古い実行HEADは履歴です。

---

# 2026-12-08 C350比較テスト修正・main統合（実行は保留）

## 現在の結論

C350はACTIVE / NOT YET JUDGED、運用上の再実行はHOLDです。
C350の独立数値参照テストの不具合を再現・修正し、作者検証と独立remoteレビューを
完了しました。一方、ユーザーのWindows失敗ログのFAIL行・assertion呼び出し元は
未取得であり、今回の停止がこの不具合によるものだったとの対応付けは未確定です。
修正済みコードの公開・統合と、native実行の再開登録を混同しません。
このmerge/status/source commitに対する実行ExpectedHeadや再実行コマンドはありません。

C349 ACCEPTED PASS (DIAGNOSTIC INTEGRITY ONLY)、C348 ACCEPTED VALID NEGATIVE、
Gate F NOT PASSEDを維持し、C351は未登録です。
以下に保存した2026-12-07以前のreadiness記録は履歴であり、現在のHOLDが優先します。

| 役割 | Commit |
| --- | --- |
| 旧main・第1親 | 748e6347e273a931088464b18926496b1c6db630 |
| 原C350実行コマンドのExpectedHead（履歴） | 85e89127c2d983a7422b6aef36173a8306fb929d |
| 比較テスト修正・復旧記録 | 99c205b73a57527c90e33785790f7c907de685eb |
| レビュー記録・HOLD状況の文書checkpoint・第2親 | 6eddfdd255e203e436fd1e93e0d98d5d5b622944 |

## 失敗の証拠と再現の境界

ユーザーの断片は、Validateの回帰試験中に70tests/90.050sで1failure、
experiment_executed=False、execution_log_publish_attempted=Falseと示しています。
比較された値は3261ff6219f79fee23805b5c5cfe4f2efcaae564094e6f5ea1096ba977b11a69と
8008f0e581805dd0cd5e8f79c5f607ba3527bc6147699c57e35c39caab921f5cです。
完全な元ログ・run directory・実際のHEAD/planとの対応は未取得です。
正式実験ログを捏造せず、元の失敗フォルダとlog/json/planを保持します。

独立に、原test_11_query_swap_updates_match_independent_referenceがAVX2/DEFAULTで
4更新目に失敗し、AVX512では通ることを確認しました。scalar logaddexpとvector softplus
の勾配に最大2.7755575615628914e-17の差があり、AVX2の重み1要素は
0.00012781700252407872と0.00012781700252407786、差8.673617379884035e-19です。
数値的に同等な独立計算へmodel-state SHA完全一致を要求したテストの誤検出です。
この再現のSHAはユーザーの2つとは異なるため、Windows原因を断定しません。

## 修正範囲と検証

OWN7のうちC350 science testだけを修正しました。候補のFP64独立数値比較は
atol1e-15/rtol1e-13とし、損失、clip前後の勾配、norm、重み、AdamW全状態を各4更新で
比較します。型・shape・device・key・有限性、CEのゼロ許容差、非FP64・counter・設定値の
一致も確認します。1ULP差の許容と、実質的変更/符号/NaN/Inf/dtype/shape/key欠落の拒否を
同じtest ID内で検証しました。保存source/input/checkpointのSHA検査は元のままです。

学習実装・係数/温度・seed・データ・更新数・科学ゲート・replay閾値・manifest・test ID/
件数・継承pinsは不変。修正したOWN testの新blobはsource commitへ結び付けています。
受理済みC349と祖先のcode/testsは一切変更していません。

- 通常105/105 PASS、83.115171秒。
- CP932 default-open条件105/105 PASS、82.452675秒。
- 3カーネルの実test_10/11は各2/2 PASS。これは作者環境での対象試験で、Windows再現ではありません。
- 470codeobjects/3606global loadsで未定義0、compile/import/pyflakes成功。
- 実loader7010/251、OWN70+35、親6905/249の順序付きprefixを確認。追加除外なし。
- 実PowerShell7.5.4でdispatcher/invoke/runnerの構文エラー0。
- 独立非作者がsourceの8remoteファイルをEOFまで取得し全284444bytes照合。
  OWN7は275084bytes、うち修正test74022bytes。他6OWN完全保持。
- 最終HOLD文書checkpointで11handoff consumersを通常/CP932とも通過。
  実guardの前後確認とsource99c205に対する全7OWNの完全一致を確認。
  これは互換性確認で、HOLD解除や新しい実行登録ではありません。

独立sourceレビューreceipt SHA256:
a8a38daccfa61028975196cc5dd16b76a3b99884a193c7caaeeafa84d089f328。
独立status文書レビューreceipt SHA256:621ac1b0ad2adb24d0a6456f3ea13f1ca535e0d2a0c96bd8873857aff03d6c32。
最終HOLD互換性receipt SHA256:
a4afc7eac3036a554b79374d45527902db3ebfa0d92c57a3576e632b2d763ff4。

詳細はdocs/c350-test-oracle-recovery-r1.mdとdocs/c350-test-oracle-review-r1.md。
元handoff15883bytes/SHA256c43e4d28ce4d41460319345da7d4a4c9f99f9aa24e8e31f6c964f257c5c388a6
はdocs/handoff-history/c350-pre-oracle-recovery.mdへ完全保存しました。

## 次の作業と保存条件

元module-249.logのFAILヘッダーとassertion traceback、可能ならvalidation/plan identityを
確認します。修正した検査との対応が取れた後、別途レビュー済みの1回の再開機会と
新しいreadinessHEADを登録します。新UUIDの完全Validateを行い、成功prefixやreceiptを
別attemptから継ぎ合わせません。再びError/SKIPPEDなら停止し、そのattemptも残します。
現在は既存ログを読む段階であり、実験を再実行する指示ではありません。

このmainはfeatureの全2416pathをmode/blobまで一致させ、mainだけの6ファイルを
旧mode/blobのまま保持します。統合記録を加えたmain全体は2423pathsです。
親順序は[旧main748e634...,HOLD status6eddfdd...]とし、non-force CASで公開します。
旧統合記録74071bytes/SHA256d586aa85b1c4c5841fbfb878e222b7566ecc535289f3c59c91539eab7ace99e7
は以下にbyte単位でそのまま残します。

---

# 2026-12-07 C349受理・C350登録とmain統合

この追記は、C349の正式受理とC350の実行準備を既存mainへ統合した記録です。
旧mainの履歴、mainだけに存在する6ファイル、従来の統合記録を保持します。

## 統合対象と正式状態

- C349: ACCEPTED PASS (DIAGNOSTIC INTEGRITY ONLY)。
- C348: ACCEPTED VALID NEGATIVE、candidate_gate=false / eligible_seed_count=1を維持。
- Gate A/B PASSED、C/Dは計測範囲でPASSED、E PASSED、F NOT PASSED。
- C350: ACTIVE / NOT YET JUDGED。C351は未登録。
- production採用・汎用能力向上を主張しません。

| 役割 | Commit |
| --- | --- |
| 旧main（第1親） | 798feaba041cc3d60749a52dc91fb9b9abb89c60 |
| C349科学実行HEAD | 83399cf3643c2ba9c69daf2e81934162066f0c79 |
| C349ログ公開 | 1aa4982969f88342b58bf819744f7d48c1c5baba |
| C349受理のみ | 91db3b0019aff5c132bad915f89b327729baf06b |
| C350 source/preregistrationのみ | 2c6514c4d768c215da5bad41f5ef03c9c253595c |
| C350 readiness・実行ExpectedHead（第2親） | 85e89127c2d983a7422b6aef36173a8306fb929d |

mainのmerge commitは科学実行ExpectedHeadではありません。正式実行は既存の
feat/sft-target-lossでreadiness HEADを固定し、invoke_active_v2.ps1を使います。
ユーザー実行中はfeatureのremote HEADを進めません。

## C349の受理根拠

公開ログは4,079,267 LF bytes、元Windows改行へ復元すると4,084,256 bytes。
元SHA256439bdc7c332691e0941638accef84249555f5c1f004c16ecce3fcc0cceb4bb2aが
latest.jsonと完全一致します。公開commitは実行HEADの子で、latest.log/jsonの2ファイルのみ。
全6,905 tests /249 modulesが成功、failure/error/skipは0、所要3,968.009秒。
252子プロセス終了が全て0、6cleanupチェックとnative lockも成功しました。

実際のtest loaderでID集合・順序・件数を再構成し、C348の6,825 IDs/247 modulesを
完全なprefixとして確認しました。OWN80=48+32、既存のC204除外1件のみです。
閉じたvalidation.log242,071 bytesも公開ログから完全再構成しSHAを照合しました。
入力10,703件と検証成果物503件の最終読み直しを科学workerと別process verifierが
それぞれ完了し、最終行run_execution_valid=trueまで到達しています。

C349の公開validation-summaryをrootと独立担当が再構成し、固定check_summaryを通過。
2,994,667 bytes、SHA256b2fad4924843ba5562f6bf9d834e53a4db03330ee439a16f73805acfbf1bf421。
親C348summary287,644 bytes/SHA c2ae79199d0ca6929390b63671e47b2089431703c84f9b193ee168c26a293242も一致。
全1,920joint cells、216strata、60gate transitions、845公開失敗座標の整合を確認しました。

これは公開数値・座標・集計の独立検証です。native raw tensors、primary/envelope全体、
全source/input map、各module証明ファイルは別途取得して再実行していません。
それらの保護・再生検証は固定native verifierの完了記録に基づくことを明記します。
個別の成功gate座標はnative gate-localization.jsonに保持されますが、公開ログは
normal-support座標と失敗gate座標を列挙するため、全成功座標を公開したとは扱いません。

独立実行監査SHA ce6c47b86d34d92932d4f09e90bc13803347f454c14cc1b8f399b5427325c007。
独立科学監査SHA 5cca870f9da9da5d262d3e9083ceb06cba908b80351099f66cdd388b493f8194。
C349保持509、C348保持507、C347保持501と祖先入力を削除しません。
後日のPC停止原因やローカル全成果物の現状は調査していません。添付validation.logは
既に受理済みのC347成功ログと完全一致しており、新しいC349失敗ではありません。

## 科学的に得られた整理

C348のsmoothmaxを通常CEと比較したinterior HOLDOUTでは、両問正解から崩れた84組の
うち76組が異なる回答から同じ回答へ変わりました。76組では99個の正答が失われています。
個別回答の退行126件は、他方の提示値60件と提示されていない数字66件に分かれます。
救済は11回答/5組で、純減は115回答/79組。TRAINは171回答退行/20救済、153組退行/6救済で、
148組の退行が新たな同一回答です。

対hardmaxのHOLDOUTでは143組救済のうち141組が同一回答から異なる回答へ回復しますが、
50組退行のうち46組は逆方向です。正の集計は依然seed348004の寄与が中心で、他の4seedは
合計で悪化しています。全5seedを残した記述的分解であり、seed選別やゲート変更ではありません。
この共同分布は誤りの重なりを確定しますが、optimizer不安定性・勾配枯渇・容量などの原因を
特定しません。異なる回答でも誤答はあり、同一回答も全datasetで一つの定数とは限りません。

## C350の固定比較

問いは「通常の全256クラスCEに、質問の入れ替えに対応する補助損失を加えると、通常CEを
維持・改善しながら両問の結び付けが安定するか」の1点です。

TRAIN pairの異なる正解a,bについて、gap=(z0[a]-z0[b])+(z1[b]-z1[a])。
候補loss=mean48(full256CE)+mean24(softplus(-gap))、係数・温度は1固定。
対照は通常meanCE。2方式とも全4損失列を計算し、追加forwardは行いません。
一方のqueryの正方向が他方の誤りを相殺し得るため、positive gapだけで
両問正解やsupport正しさを認めません。通常CE・全256argmaxを保ち、出力filterは使いません。
補助lossはgradientの規模・方向・曲率も変えるので、固有の内部機構を証明したとは扱いません。

固定5seed350001..350005、order350101..350105、2方式=10モデル。各seedで初期値は一致し、
storageは独立。14256parameters/3328core/64slots/max64、native_before、mixed45、
2400更新/モデル、rates.005/.0005、AdamW/clip1を固定します。
各モデル115200 TRAINrows/3168000 nonpaddingtokens、合計24000updates/1152000TRAINrows。
全10fit後、stateごとに評価→reload→replay。27,420forwards/1,480,320allrows、
109,680corecalls/54,840querycalls、20stateloads、checkpointload/write各1、network0。
raw logit payload672,399,360 bytesは総RAMやdiskの見積りではありません。

候補5seedすべての全gate通過、seed×6domain×2splitごとの回答・pair非悪化120条件、
interior TRAIN/HOLDOUTの回答・pair計4endpointの厳密改善をすべて要求します。
対照のheadroom0や同点でもvalid negativeとし、seed追加・係数探索・gate緩和は行いません。

## 作者検証・独立レビューと最終activation

105 OWN=科学70+実行35。通常105/105 PASS82.841927秒、CP932既定text-open条件
105/105 PASS83.246878秒、failure/error/skip/xfail/unexpected successすべて0。
6つの実行code/test/launcherは両complete QA時とbyte同一です。QA後にpreregの
logit検証タイミングとstateごとのevaluation/replayの2文章のみ明確化しました。
旧文章と元receiptを残し、別finalization証拠と最終static/remoteレビューで最終文書を
照合しています。最終7ファイルすべてが初回QA時と同じだったとは記載しません。

Normalreceipt382f70ed5cfdf6df7ac9c401e17583ad7ef4135ad65050d8c4411904224792d2。
CP932receipt72000dc39a10e58806d733687289c64bb51cc8ea85ad34286e8918a7b6d49263。
Preregfinalization c7ff8ff0e865cdc6e1134acff4c66514a3eb33b4590241af4aed97e7835d4b5f。
全4Python compile/import/pyflakes、465codeobjects/3558global loadsで未定義0。
実PowerShell7.5.4 parserでdispatcher/invoke/runnerに構文エラー0。
全7010/251のloader・ID・親6905/249prefixは一致し、fullID SHAは
c3610cee07be9d4a7d654b29a0b5e5cef6e812f547f37d203ad3e0046eebc6b6。
登録manifest47bcdee0a517733761b98f981b596ead5dc46aa729d67fa03ac41c5930c1229a。

独立非作者がsourcecommit2c6514...の全7ファイル270568bytesをremoteからEOFまで取得。
内容・Gitblob・SHA・manifest・親writer/ABI・canonicalpair・source pin・call order・
receipt/lifecycle・source-string assertion・test inventoryをレビュー済みです。
独立source reviewreceipt: afe6a0d4e195e418cb4b984212fd350e752ef928547e91b1b44f97b4659cdef5。
独立readiness reviewreceipt: 7bf457570f4817262449f57d5a8a10b2afa1d28500c91177bc32ce26f3a64055。

登録Windows環境Python3.13.15/Torch2.10.0+cu130での正式ValidateとC350scienceは未実行。
作者環境はPython3.12.16/Torch2.10.0+cpu/NumPy2.3.5であり、CP932条件も完全なWindows再現ではありません。
C350 Validateでnative preflight1回(16forwards/64rows/8backwards/0updates)と全7010suite1回を実施。
Executeは保存receiptを検証・再利用し、追加のnative preflight/fullsuiteは0回です。
Source972、input11219、validation507、retained515。科学workerとfreshverifierが
入力11219/検証507の最終uncached読み直しを行います。

最終readinessHEAD上で11historicalhandoff consumersと実C350guardがPASS。
Activationreceipt: fc61aea3b4174430f8358cf28c0e26439183232e914cf32b890db75e813ea21f。
Usercommandの実PowerShellParseFile: PASS; command642 bytes/SHA256 a59d9f8770f51874258354bc4ea9f5820a9a77b5e15def43f81b8a2b45d766c3; parse receipt SHA256 90d2b462f39b9a0d64cbaaed3c80e8ab3d1d7189d44426533b3966bee2eb2eb6。

## mainの保存条件

第1親は既存main798feaba...、第2親はレビュー済みC350readinessHEAD。
featureの全2413パスはmode/blobとも一致させます。
次のmain固有6ファイルは既存のmode/blobを維持します。

- benchmarks/hf_baseline_bench.py
- docs/context-memory-kv-replacement-hypothesis-addendum-2026-09-14.md
- docs/context-memory-kv-replacement-hypothesis-report.md
- docs/multi-axis-shared-basis-hypothesis-report.md
- docs/pcalm-layer-local-credit-hypothesis-report.md
- docs/shared-basis-runtime-output-impact-report.md

旧統合記録63,702 bytes/SHA2567afef40bc15132d85cb3e2cc2991c44064bffef6edbc3cf98f3cbb4fb4e2cfe4
は以下にbyte単位でそのまま残しています。main側だけに追記し、実行featureのHEADを動かしません。
main全体は2420パス。source/preregとreadiness/acceptanceは別commitです。

---

# main統合更新：C348の正式受理とC349の登録・実行準備

更新日：2026-12-06（日本時間）。

## 今回の結論

C348を **ACCEPTED VALID NEGATIVE** として正式に受理した。
実行・保存・検証は有効に完了したが、固定tau1のpair-smoothmaxは
事前登録した全seedの保持・比較条件を満たさなかった。
C349は保存済み出力の診断として実装・事前登録し、独立したremote-byte
レビューを経て **ACTIVE / NOT YET JUDGED** にした。
Gate Fは未達、productionへの採用は行っていない。

## コミットの区別

| 役割 | Commit |
| --- | --- |
| C348の科学実行HEAD | 4743cb7ff4a40b0266043aaabbbbed205b7403b8 |
| C348ログ公開 | 325b023fd4e7aa3a23f928e8878b04d03fdd442b |
| C348受理専用 | 8978ac70ca95ad7c04699de6064caf2cfbb22c58 |
| C349 source-only登録・独立レビュー対象 | 92a8d237f1d95d13bcceee616672018e7c9392d3 |
| C349実行用readiness HEAD | 83399cf3643c2ba9c69daf2e81934162066f0c79 |
| 統合前main | 05fd201a8e6b7fb9109003352dd5684090fabdfa |

この統合コミットの第1parentは上記の旧main、第2parentはC349readiness。
main mergeのSHAをC349のExpectedHeadとして使用しない。
科学実行と証拠公開、受理、新規登録、readinessはそれぞれ別コミットである。

## C348の証拠と判定

ログ公開は登録された実行HEADを唯一のparentに持ち、latest.log/latest.json
だけを追加している。Git上のLF657524bytesをCRLFに戻した661650bytesが、
metadataのSHA25682a41cf966672b7848a1bc78113f2d83ca190b6e97bc2a35937ca401cf79ad0a
と一致した。元の実験コード7ファイルはレビュー済みsourceと同一である。

回帰6825tests/247modulesは3634.299秒、failure/error/skip0でPASS。
実loaderで全IDと6724件の親prefixを照合し、247moduleの順序・件数・完了と
250processのexit0を確認した。PIDの数値は完了した別invocation間で再利用される。
C341の32testsも成功したが、以前のWindows access violationの原因は未確定のまま。

Validateではnative preflightと全回帰をそれぞれ1回実施し、Executeでは証拠を
再利用して追加実行0回。958sources/10189inputsと499validation filesを保護し、
科学workerと独立fresh verifierの最終uncached rereadが完了した。
15models×2400updates=36000updates。run_execution_valid=true。
ScientificstatusFAILは性能条件の未達であり、実行整合性の失敗ではない。

| 判定項目 | 結果 |
| --- | --- |
| candidate complete gate | 1/5、未達 |
| hardmaxに対する非悪化条件 | 102/120、未達 |
| ordinary CEに対する非悪化条件 | 98/120、未達 |
| hardmaxに対するinterior集計4項目の厳密改善 | 全項目で成立 |
| 最終candidate_gate / eligible_seed_count | false / 1 |

| Interior結果 | Mean CE | Hard pair-max | Pair-smoothmax |
| --- | ---: | ---: | ---: |
| TRAIN正答 /2880 | 2812 | 2471 | 2661 |
| TRAIN両query正答pair /1440 | 1373 | 1034 | 1226 |
| HOLDOUT正答 /1440 | 1405 | 1155 | 1290 |
| HOLDOUT両query正答pair /720 | 685 | 513 | 606 |

hardmaxに対するsmoothmaxの集計gainはTRAIN+190answers/+192pairs、
HOLDOUT+135/+93。ただしseed348004だけで+243/+241と+180/+120を占め、
他の4seedの合計は-53/-49と-45/-27になる。全5seedは正式結果に残す。
ordinary CEに対しては4seedでinterior正答が減り、348003のみ同数である。

HOLDOUTの同一回答pairはmeanCE33/hardmax205/smoothmax103。
提示されていないcatalog digitの回答は2/158/76。
これらの集計値だけでは、回復・悪化したpairとの重なりは分からない。
固定tau1の候補を採用する証拠にはならず、学習率・温度・seedを結果に合わせて
変更して合格にしない。optimizerやgradient starvationの原因を確定していない。

Rootと独立reviewerが公開記録から287644bytesのvalidation-summaryを再構築し、
実際のpinned check_summaryを通した。SHA256：
c2ae79199d0ca6929390b63671e47b2089431703c84f9b193ee168c26a293242。
これは公開集計の再構築であり、ユーザーPCのraw tensor replayではない。
未取得のraw artifacts、個別module proof、完全source/input maps、primary/envelope
の検証は、pinned native verifierによる成功証拠として区別する。

## C349の変更と固定条件

一つの問い：保存済みC348の正誤・query間同一回答・回答supportを同時に分類すると、
hardmaxからの回復とordinary CEに対する残存悪化はどのケースで起きているか。

既存15states、5seeds、6domains、2splits、3profiles、日本語・英語をすべて使う。
77760answers/38880pairs、両controlとの51840answer/25920pair transitionsを対象とする。
120comparisonsそれぞれに、pair正誤4区分×collapse4区分の16cellsを明示する。
1920joint cellsには空の区分も含め、各cellに4×4の回答種別transition matrixを保存する。
全区分の合計が元の正答数、救済・悪化、collapse、support、3種類のlossに戻ることを検査する。

数値scorerは変更せず、6480local/3240both-order cellsも再構成する。
4320local/2160order transitionsを保持し、568local+277orderの失敗座標を公開する。
C348の混合長4/5 exposureを正しく記載し、original6 TRAINを学習済みpromptと扱わない。
Gate-cellの回復と個々の回答の回復を混同しない。

C349の科学処理ではtraining/forward/backward/optimizer/model-state-load/
new-checkpoint/networkは0。保存済みevaluation tensorを読むが、新規学習はしない。
親の保存済み再構築、過去のsoftware test fixtures、別検証passは別に計上する。
PASSは診断の完全性・算術・来歴の合格であり、C348のnegative verdictを変更しない。

## 作者検証・独立レビュー・最終起動確認

OWN80=48science+32executionを通常条件で63.100844秒、CP932-default-text-open
simulationで66.491001秒実行し、いずれも80/80PASS。requested/started/successの
全IDが一致し、failure/error/skip/expected-failure/unexpected-successはすべて0。
実際の作者環境はPython3.12.16/Torch2.10.0+cpu/NumPy2.3.5。
Windowsでの正式Validate・科学実行はこれからユーザーが実行する。

4Pythonfilesのcompile/import/pyflakes、380codeobjects/2691global loadsの監査はPASS、
undefined0。PowerShell7.5.4の実AST parserでdispatcher/launcher/runnerのerrors0。
Validate失敗時にrunner/publisherを呼ばない実PowerShellfixtureも確認した。

独立reviewerが公開済みOWN7をEOFまで再取得し、合計209495bytesのGit blob/SHA256と
作者QA時のbytesが一致することを確認した。58existing helperのaccepted blobsと
実際のparent writer/ABI/protection/receipt/reportingを確認し、blockerなし。
実loaderの6905uniqueIDs/249modules、6825件の親prefix、唯一の既存C204 exclusionも一致。

Manifest：7abbb846a4882a74433010a3583b1812dcfef3da641fcf82f207b710047cc186。
Independent source review SHA：
a39fd24613da13a6b20ab7a801ccb4ef9a84ccc2f7184c676fd0784d270e8431。
Normal receipt SHA：3563e36f1236b1e7175b03adabd62928ce2f5968a5e68ae568bf7755e47606fe。
CP932 receipt SHA：69486b0e5c89a4f8bdf64067a0ffb925a57c0606eb70ecada911bbe6f72891e5。

最終readiness83399cf...に対してhistorical handoff consumers11/11PASS（0.217068秒）。
実C349guardはOWN7の同一性確認の前後ともPASS、tracked treeはclean。
Activation receipt SHA：06c4fd2a4ecfff14a8423139ebf9a49ada0b52631fe957b4a3ca5cd53178aed7。
そのlog SHA：58488a552baa9d4a930c2662208a2da2f406d7cce40a285ec7e6f8bd9fff4735。
提示用PowerShell commandは642bytes、実ParseFileでPASS。
Command SHA：94b031b45fa71dde8dbf1eeb088f90f9bc3924eba0f9cb98409cf2844b19c111。

最終readinessの3docs計34391bytesも独立にremoteからEOFまで再取得し、PASS。
唯一のACTIVE C349、archiveの完全一致、OWN7の同一性、実guardの前後PASS、
rootの11件の証拠と提示commandを照合した。
Independent readiness review SHA：
a3bf995b490fa84c678c480d756e31c905d53c1ff2e3285538ca978420af2e3f。

公開範囲の明確化：consoleには180normal-support coordinates、216gate strataと
845failed gate coordinatesを出力する。成功したgate cellの全個別座標は
保存済みgate-localization.jsonに残り、consoleに全件を個別表示する契約ではない。

## 保存・実行の境界

C349source965、inputs10703。全回帰6905tests/249modulesはValidateで1回だけ実行し、
Executeは検証済み503-file closureを再利用する。親C348の507出力をすべて保持し、
実C348verify_validationによって499-file closureとnative-preflight receiptを検証する。
新しいnative training preflightや、受理済みC348の再実行は行わない。

C349の4science outputsはdiagnostic-plan.json、gate-localization.json、
normal-joint-transitions.json、validation-summary.json。後続に必要な総出力は509files。
入力10703filesとvalidation503filesの最終uncached rereadを科学workerとfresh verifierが実施する。
既存runsを削除しない。SKIPPED/例外は自動再実行せず停止する。
publicationだけの失敗は既存ログの輸送を直す。C350は未登録。

ユーザーはfeat/sft-target-lossの83399cf3643c2ba9c69daf2e81934162066f0c79で
invoke_active_v2.ps1を使用する。環境は既存.venv-py31315、WindowsPython3.13.15、
Torch2.10.0+cu130、NumPy2.3.5、CPUfloat64/two threads、PowerShellCore7.3+。
この実行が終わるまでfeatureを進めない。

## main固有ファイルと以前の履歴

featureの全2400pathsはmode/blobをそのままmainへ統合する。
次のmain固有6filesは旧mainと完全に同一のmode/blobで保持する。

- benchmarks/hf_baseline_bench.py
- docs/context-memory-kv-replacement-hypothesis-addendum-2026-09-14.md
- docs/context-memory-kv-replacement-hypothesis-report.md
- docs/multi-axis-shared-basis-hypothesis-report.md
- docs/pcalm-layer-local-credit-hypothesis-report.md
- docs/shared-basis-runtime-output-impact-report.md

このmain-integration noteは今回の記録を先頭に追加し、以前の52998bytesを
以下のsuffixとして一切変更せず保持する。旧本文SHA256：
ca2cc94616121cb6816037ce5807a49dd5de4a86d7e2c7ff536ad72f338bcaa3。
本noteを含むmain固有7pathsを合わせ、統合後mainは2407paths。
production code、accepted scientific source、過去の失敗記録・Gate判定は書き換えない。

---

# main統合と進行状況 — 2026-12-06（C347受理・C348登録）

正式状態は[最新handoff](experiment-ledger-and-handoff.md)を参照する。
**C347 ACCEPTED PASS（DIAGNOSTIC INTEGRITY ONLY）**、
**C348 ACTIVE / NOT YET JUDGED**。C346はACCEPTED VALID NEGATIVEのまま。
Gate F NOT PASSED。C347の完全な実行証拠を受理し、独立レビュー済みC348を統合した。
C348の正式Windows回帰と新規15モデルの科学実験は、これから実行して判定する。

## C347で確認したこと

- scientific execution HEAD:1adf3afc65e17496492fce28ed251c55e7b3490a。
- log publication:275fef68c150e1e407c170792bf5ce009208638e。親は上記executionのみ、latest.log/jsonの追加だけ。
- acceptance-only commit:0331f737e34951496eaff8290b48b0d438071374。
- 全6724tests/245modules PASS、2527.110秒、failure/error/skip0。
- 以前停止したC341 moduleも32/32 PASS。全248 supervised exitsは0。
- Validateの全回帰を一度だけ実行し、閉じたvalidation.logとreceiptを含む495ファイルの証拠をExecuteで再利用した。
- 保存分析、保存再構成、全9681入力/495検証出力の最終再読込、別プロセス検証が成功し、run_execution_valid=true。
- 元Windowsログ1186680bytes/SHA25694c3fe7128eea54e9a0778962d6082542d453bc1684af922de8fd2de0f80ca50をGit LFから正確に再構成した。
- 公開集計を独立再構成して実check_summaryへ通し、完全なcoverageと加算整合を確認した。

詳しい証拠、数値、限界は[C347受理記録](experiment-ledger-addendum-c347-c348.md)に固定した。
user-nativeのraw tensors、全module receipts、完全source/input maps、primary/envelopeの全bytesを
独立取得したとの主張はしない。これらの完全検証は、固定ソースのnative verifierによるattestationである。
元のC347 Validate失敗はoperational SKIPPED、R1はUNRESOLVED、R2はoperational NON_REPRODUCEDを保持する。
今回の成功は元のアクセス違反の原因特定や恒久修復の証明ではない。

## 損失改善と正答減少の内訳

C346の保存済みinterior HOLDOUTについて、default pair-maxからhalf-rate pair-maxへの比較：

| 指標 | default pair-max | half-rate pair-max | 差 |
| --- | ---: | ---: | ---: |
| 正答 |1188/1440|1018/1440|-170|
| 両query正解ペア |516/720|396/720|-120|
| 平均CE |0.993879073|0.786599756|-0.207279317|
| pair-max |1.774960732|1.224536909|-0.550423823|

正答は281件悪化・111件改善。両方で不正解の141件でも大きなCE減少があり、
改善群と合わせた損失低下が他群の増加を上回る一方、正答数は減少した。
seed346002の大きな回復が集計損失に強く寄与するが、seed346001だけでも同方向の
不一致がある。全5seedを維持し、都合のよいseed除外やgate変更は行わない。
通常CEはHOLDOUT正答1395/1440・両query正解683/720で、強い比較基準として残す。
C347はこの加算内訳を説明し、optimizer機構や勾配不足の因果を証明するものではない。

## C348の一問と固定条件

同じrates/budgetで、固定の滑らかなwithin-pair最大損失が、hard pair-maxと通常CEに対して
interior正答/両query正解を改善し、全domainの性能を保持するか。

- arms:mean_ce、pair_max、pair_smoothmax。候補はtau=1nat固定の正規化logsumexp。
- 全armsのnoncore/core ratesは0.005/0.0005、同一seed内の初期状態と入力順序を一致させる。
- fresh348001..348005/order348101..348105、15モデル、各2400更新、合計36000更新。
- mixed45データ、pair metadata、architecture、clip1、AdamW条件、評価を固定し、温度/rate探索はしない。
- 候補5seedすべてのcomplete gate、各controlに対する120本ずつの非負条件、
  hard pair-maxに対するinterior TRAIN/HOLDOUT answer/pairの4endpoint厳密改善を要求する。
- terminal meanCE/hardmax/smoothmaxを全armで報告するが、lossの符号で不合格を救済しない。
- 全6825tests/247modulesをValidateで一度実行。native objective/model/backward preflightもその前に一度だけ行う。
- Executeは同じ検証receiptと499ファイルの証拠を再利用し、追加のfullregression/nativepreflightは0回。
- 親C347の501保存物を保持。source958/input10189、最終保持507files。新しい科学結果はまだ未判定。

詳細は[C348事前登録](experiment-ledger-addendum-c348-preregistration.md)と
[独立レビュー](c348-post-authoring-review.md)を参照する。

## 独立レビューと最終readiness確認

- Source review対象:c31c304b9d24a90bc6db6c9f4bb7416bbc9cd0d4、全OWN7/263468bytesをremoteからEOFまで再取得し、blob/SHA256完全一致でPASS。
- 独立review receipt SHA256:f3cccbf1e256f42f4bc005f5fb196bd28e05ae554fefb77b94aef11a7acd2a22。
- Source seal:305b1c3d486d012c0ac5647c39f9af1dc478b74a43170349faa69327826c2b4b。
- Author101/101 normal PASS157.210523s、CP932 simulation PASS164.028784s、全失敗/skip等0。
- 実際のauthor runtimeはPython3.12.16/Torch2.10.0+cpu/NumPy2.3.5。
  登録済みWindows環境Python3.13.15/Torch2.10.0+cu130/NumPy2.3.5の正式検証を代替しない。
- EOF余分LF2bytesの除去はAST位置情報/compiled code完全一致を確認し、最終static検証を再実行した。
  author transport中断から回収した完全な2本の記録を使用し、取消した重複実行はPASS根拠にしていない。
- 実loaderは6826raw候補から継承済みC204のexact1件だけを除いた6825IDs/247modules。
  完全6724-ID親prefixは不変。full-ID SHA256c4491483c64ab4289549bedc30fcd69169f3fd65772c951921205123e53edd7f。
- 最終readiness:4743cb7ff4a40b0266043aaabbbbed205b7403b8。変更はhandoff、exact pre-activation archive、review文書だけ。OWN7全blob不変。
- readiness3文書の独立remote再取得・全bytes/EOF確認もPASS。独立記録SHA256:2b97a6112639f31aaf88fe216cabf0f8462802354e8eed27808b9d7ac3474cb5。
- このreadinessでC272..C282の11consumers PASS0.201002s、全requested/started/success IDs一致、failure/error/skip等0。
- actual C348guardは検証前後でPASS。handoff15932bytes/SHA256399224f3470bfd54751f9e59e825436589612235ca7b364beddde2f76dbc439c。
- 最終activation receipt SHA256:eca97e0aea9055aaf92df90168689fefb573a452490ecea1ff2664f76b0a1bcc。
- 実PowerShell7.5.4でv2dispatcher、launcher/runnerと正確なuser commandをAST解析し、構文エラー0。
  user command642bytes/SHA2566795d7ab6f86bb384dd3e226738815bcd9fcbb044b5dcf962206855d1065e7d0。

## 統合履歴と保護範囲

- 第1parent:da3460f7b3f19099f0e28d2da419730cfc226aff。
- 第2parent・実行用ExpectedHead:4743cb7ff4a40b0266043aaabbbbed205b7403b8。
- featureの2387tracked pathsをすべてmode/blob完全一致で統合し、main独自6ファイルのmode/blobを維持する。
- mainのmerge HEADをExpectedHeadに使わない。実行ブランチは引き続きfeat/sft-target-loss。
- 前の統合記録45261bytes/SHA256292cc95592f1b43c40a1ee27d64c4e4a9b1e36e93c9f4c21c54d3852f45c6aa6を、以下に原文のまま保持する。
- ユーザー実行中はfeatureを進めず、終了後にremote最新ログを取得する。
  Validate失敗はlocal-only SKIPPED。後段の整合性失敗はC348のまま修復し、自動再試行はしない。
  publicationだけの失敗では既存ログを回収する。C349は未登録、Gate Fは未通過。

以下は以前の調査・統合履歴である。当時のC347未判定/再開指示は現在の状態ではない。
現在の状態は上記と最新handoffを参照する。

# main統合と進行状況 — 2026-11-30（R2結果の受理とC347全体検証の再開）

正式状態は[最新handoff](experiment-ledger-and-handoff.md)を参照する。
C347 ACTIVE / NOT YET JUDGED、C346 ACCEPTED VALID NEGATIVE、C348 NOT REGISTERED。
Gate F NOT PASSED。R2診断のoperational NON_REPRODUCEDを受理し、
独立レビュー済みの「新しいC347全体検証を一度だけ行い、成功後に分析へ進む」登録を統合した。
元のアクセス違反の原因は未特定で、C347の科学的結果はまだ出ていない。

## R2で確認したこと

- report(2).jsonは35808bytes、SHA256
  6b7dfe29692af1ca3b3d2069ba9c66dc7660adb00aac096d49651afcec563566。
- probe HEADは4e4dc642e59e84a208da17eabddd85897732a919。
- 対象32件はすべて成功、17.365秒。元のtest28も成功し、failure/error/skip等はすべて0。
- worker34876、redirector32948、ProcDump34780はいずれも終了コード0。
- raw exit 0が先に確定し、その時点ではHANDLEが未通知、続いて同じHANDLEが正常終了を通知する順序を直接記録した。
- 修正後のobserverは自然終了を待ち、終了値0を後始末前後で保持した。強制介入、dump、後始末エラーはない。
- 埋込3ログのbytes/hash、元と派生plan、全32成功ID、ソース6件、最終保持チェックが整合する。
- R1はUNRESOLVEDのまま。元のValidate失敗はoperational SKIPPEDで、修復済みや科学的PASSへ書き換えない。

詳しい証拠と限界は[R2結果記録](c347-native-probe-r2.md)に固定した。
この32件の診断は、新しい全体検証の成功receiptを代替しない。

## 次の一回と変更範囲

[C347検証再開登録](c347-validation-resumption.md)に従い、新規UUIDフォルダで
全6724テスト・245モジュールのValidateを一度実行する。前の6258件や診断32件の
結果を継ぎ足したり、途中から再開したりしない。全検証が成功して閉じたログと
完全なproofに結び付いたreceiptができた場合だけ、既存launcherがExecuteへ進む。
Executeは検証済み回帰を再利用し、追加の回帰実行は0回。保存済みC346データの
loss/correctness-transition分析、再構成、最終再読込、別プロセス検証を行う。

今回変更したfeatureファイルは文書3件だけである。科学的OWN7、C347-R0、accepted C341、
manifest、環境、テスト件数・除外、seed/arm/閾値/ゲート、正式logsは不変。
この経路はProcDump付きの全回帰ではなく、元AVの再発を否定する保証もない。
新しい失敗・中断・不明状態では停止する。手動連打を含む再試行は別途レビューする。
Validate失敗ではpublisherへ入らず、GitHubに新しいlatest.log/jsonは出ない。
新しいvalidation.log/regression.log/失敗moduleログを保持する。publicationだけの
失敗は既存ログを回収し、科学実験の再実行で直さない。

## レビューと最終readiness検証

- source独立review: b8c86329bc5d84034d75ac912d9c7057ebf5a0e7、変更3文書をremoteからEOFまで取得してPASS。
- readiness独立確認: 1adf3afc65e17496492fce28ed251c55e7b3490a、レビュー記録を加えた2文書をremoteから再取得してPASS。
- 最終readiness上のC272..C282 handoff consumersは11/11 PASS、0.149257秒。
  requested/started/success IDs一致、failure/error/skip/expected failure/unexpected successすべて0。
- actual C347 guardは検証前後でPASS。OWN7は元のreview済み3f34750492c065ca9185517bd2e9e8f8b8865464と全blob一致。
- 最終handoffは23696bytes、SHA256
  d612098d5765eee7bf1954943822ff612aabbba5e9b5bd350adfa9c58a88407a。
- author receipt SHA256:
  6c7aaec2613280f13eb1bb88bef74225168e72d1cd2e23334c10e22f10f71710。
- 実PowerShell7.5.4で正確なユーザーコマンド、v2 dispatcher、C347 launcher/runnerのASTを確認し、構文エラー0。
  user command SHA256:cb48e6645941e7a5e85764a7dd02246d28901b1f6481e2e2ff009c7daa8cc9ca。
- 作者側の限定確認であり、Windows全6724件や科学実験を実行した記録ではない。

## 統合履歴と保護範囲

- 第1parent: 64e5c86ea763abadb9a2004d6f9140101697febf。
- 第2parent・新しい実行用ExpectedHead: 1adf3afc65e17496492fce28ed251c55e7b3490a。
- featureの2374 tracked pathsをmode/blob完全一致で統合し、main独自6ファイルも全blobを保持する。
- 以前の統合記録40197bytes/SHA256
  052ad218db2085180cf15978b46e76dfc7fff08f304d4f86da94548234018f8dを、以下に原文のまま保持する。
- mainのmerge HEADをExpectedHeadに使わない。実行ブランチは引き続きfeat/sft-target-loss。
- ユーザー実行中はfeatureを進めず、完了後の正式ログはremoteから取得して判定する。

以下は以前の調査・統合履歴であり、当時の「R2未実行」や停止指示を含む。
現在の再開範囲は上記登録と最新handoffを参照する。

# main統合と進行状況 — 2026-11-30（診断ツールの終了処理を修正）

正式状態は[最新handoff](experiment-ledger-and-handoff.md)を参照する。
C347 ACTIVE / NOT YET JUDGED、C346 ACCEPTED VALID NEGATIVE、C348 NOT REGISTERED。
Gate F NOT PASSED。今回のR1診断の監査と、独立レビュー済みC347-NATIVE-PROBE-R2を統合した。
元のアクセス違反の根本原因は未特定で、正式C347 Validate/Executeは完了していない。

## 今回確認できた実行結果

- report(1).jsonは35256bytes、SHA256
  a6ef0a96983f993ea9810ad594a6b799f2bac72f7e7e271f861b7bb70d499eb3。
- 元の32個のtest ID、成功receipt、begin/complete、ソース6件と保存ログ3件のhashが整合する。
- 以前停止したtest28を含め32/32 PASS、21.971秒、failure/error/skip0。
- ProcDumpはruntime PID104440の終了コード0を記録した。dump0で、元のAV再発は記録されていない。
- 診断側が終了途中の監視状態を異常扱いし、worker HANDLEの最終終了値を保存できなかった。
- 後始末のerror5とredirectorの0xE0000347が残る。後者は診断ツール自身の停止コードである。
- R1はUNRESOLVEDのまま保持する。正常終了の競合が最も整合的だが、元のAV原因の特定ではない。

詳しい証拠境界、元bytes/hash、Windows仕様との対応は
[C347-NATIVE-PROBE-R2記録](c347-native-probe-r2.md)に固定した。
元の失敗とR1の診断結果を足して全6724件の合格と扱わず、科学実験へ進めない。

## 統合した修正と検証

- GetExitCodeProcessの終了状態と、保持したHANDLEの終了通知を分けて確認する。
- 最初の監視喪失時点を記録し、終了状態が確定した場合だけ最大5秒の終了待機を許す。
- STILL_ACTIVEでdumpもない監視切れは引き続き停止する。後の終了でこの失敗を消さない。
- 自然終了を待ってから後始末を行い、強制停止・取消しと前後の終了値を区別して保存する。
- error5は同じHANDLEの終了通知を確認できた場合だけ終了競合として扱う。
- 例外時にもソース保持・元plan再読込を試み、失敗を成功結果に昇格させない。

最終author検証は85/85 PASS、8.352秒、failure/error/skip0。
controller41、既存parser32、既存PowerShell12。Python3.12.14と実PowerShell7.5.4を使用した。
実際の終了順序を模した複数pollのfixtureと、本物の監視切れ・終了値矛盾・後始末失敗を含む。
変更2PythonのAST/compile/pyflakes/global binding確認は指摘0。
独立reviewは公開済み6filesをEOF取得して全blob/hashを照合し、実suiteの85unique IDsと
PowerShellASTを確認してPASS。readinessの2文書も別途remote再取得してPASS。
実WindowsのR2実行とC341/科学実験の実行は作者環境では行っていない。

## 統合履歴と保護範囲

- 統合第1parent: 68bbc1d59da496ce60b019e810f1bd2b440bbc79。
- 統合第2parent・R2実行用readiness: 4e4dc642e59e84a208da17eabddd85897732a919。
- 実装・独立review対象: 062b23155cf5266f6cd5e51fd2f3deb7e49df97e。
- readinessはhandoffとR2記録だけを変更し、review済みcontroller/test blobsを保持する。
- featureの2373 tracked pathsをmode/blob完全一致で統合し、main独自6ファイルを保持する。
- この統合記録の以前の全文もそのまま後段へ保持する。
- C347 OWN7、accepted C341、科学的registry/manifest/条件、正式logsは不変。
- handoffのFormal stateと恒久的な互換性sealも保持する。

次の操作はR2の単発診断だけである。新しく出力されたreport.jsonを確認してから、同じC347の
復旧方針を決める。自動反復、全Validate/科学実験の実行、新しいC348への移行は行わない。
以下は以前の調査・統合履歴である。

# main統合と進行状況 — 2026-11-29（単発ネイティブ診断の準備）

正式状態は[最新handoff](experiment-ledger-and-handoff.md)を参照する。
新しいreport.jsonの監査結果と、独立レビュー済みC347-NATIVE-PROBE-R1を統合した。
C347 ACTIVE / NOT YET JUDGED、C346 ACCEPTED VALID NEGATIVE、C348 NOT REGISTERED。
Gate F NOT PASSED。元のアクセス違反の根本原因と修復は未確定。

## 新たに確認できた証拠

- report.jsonは427737bytes、SHA256
  1d1fd4f8f048e683529c428c1b3e09ff403ce443fab9a71ed2aaf3a88d0c95cf。
- 元のmodule/plan添付と一致し、regression.logとvalidation.logも原bytes/hashへ復元できた。
- indices0..230の231modules/6258testsはログ上で完了。その後C341のtest28で停止。
- module終了値は3221225477/0xC0000005。runtimePID100756とredirector96372を区別した。
- Windowsイベント照会は正常完了してNO_MATCHING_EVENTS。障害DLLやoffsetの記録はない。
- 収集COMPLETEは診断完了ではない。正式Validateの完了receiptも科学実験結果もない。

詳細と境界は[調査記録](c347-preflight-native-crash-investigation.md)に固定した。

## 統合した診断ツール

[C347-NATIVE-PROBE-R1](c347-native-probe-r1.md)は、元の32件とmodule実行経路を固定し、
実runtime PIDへProcDumpを接続した後に一度だけ診断を試みる。全6724件の再実行ではない。
元attemptを保持し、別folder内のplanコピーのcommit_shaだけを診断HEADへ結び直す。
公式Microsoft配布の固定SHAとWindows署名を確認し、EULA同意は明示switchを要求する。
捕捉できたdumpはPIDと例外を照合し、命令位置・該当module・不正アクセス先を分けて記録する。
native stackのunwindや、最初にメモリを破壊した原因の特定は実装していない。

author69fixturesは9.657秒で全件PASS、failure/error/skip0。
内訳はcontroller25、parser32、PowerShell12。実PowerShell7.5.4とGitのguard確認を含む。
独立reviewはremote9filesをEOF取得し全blob照合、5PythonのAST/compile/pyflakes/global
binding指摘0、PowerShellASTerrors0、実行境界と保護対象保持を確認してPASS。
実Windowsのdebugger接続やユーザー環境の32件は未実行で、次のユーザー操作となる。
NON_REPRODUCEDもNATIVE_CRASH_CAPTUREDも、修復済みや正式C347 PASSを意味しない。

## 今回の統合履歴と保護範囲

- 統合第1parent:669d3fa5a77564646efc931e46c7a0e7521e394f。
- 統合第2parent・診断readiness:02c51229f77bc3f4d962bdca4ff3c5393010d3fe。
- 実装・独立review対象:10082830b55184c30b8d8997b6afce0b295dc0a5。
- readinessはcontractとhandoffの2文書だけを更新し、review済み6tool/test blobsを保持。
- C347 OWN7、accepted C341、既存regression registry、manifest、科学条件、正式logsは不変。
- handoffのFormal stateと恒久的C272 seal、main独自6ファイルを保持する。

ユーザー向けには診断用launcherとreadiness ExpectedHeadだけを渡す。
次に添付するのは新しい診断report.json。raw dumpはローカル保持し、自動再試行しない。
以下は以前の調査・統合履歴である。

# main統合と進行状況 — 2026-11-29（添付証拠の照合）

正式状態は[最新handoff](experiment-ledger-and-handoff.md)を参照する。
添付されたmodule-231.log全文とregression-plan.jsonを独立照合し、
[調査記録](c347-preflight-native-crash-investigation.md)とhandoffを更新した。
C347 ACTIVE / NOT YET JUDGED。Validate中断後の科学実験は開始していない。
C346 ACCEPTED VALID NEGATIVE、C348 NOT REGISTERED、Gate F NOT PASSEDを維持する。

## 今回確定した事項と残る証拠

- module-231.logは1706bytes。停止中のテストはC341の
  test_28_reporting_emits_every_failure_in_both_armsとスタックから確定した。
- planは697688bytes。記録HEADは当初の登録add330b861020cb903d63208e4c1f444e82328f1。
- strict JSON、245modules/6724unique IDs、全順序IDのhash、親6652IDsのprefix hash、
  当該HEADのmodule231の全32IDsが整合する。予定一覧は完了実績ではない。
- 両添付の原bytesのSHA256は調査記録に固定した。原Windows時刻や実行時の
  全source byteを添付だけで証明したとは扱わない。
- 未取得は同じattemptのregression.log、子process終了記録、原ログ時刻と
  Windowsの障害イベント。既存の独立レビュー済みcollectorでreport.jsonへ集める。

## 今回の統合範囲

- 第1parent:0662a56a6a5f8e7973dd719345757fa5fe2391cc。
- 第2parent:11de3c5bea4ff1cac8dd9828ea9e9f7f21c6c505。
- 独立reviewは第2parentのremote 2文書をEOFまで再取得し、blobと内容の照合にPASS。
- feature変更は調査記録とhandoffの2文書。本統合記録だけをmainで追加更新する。
- handoffのFormal state、Inherited regression compatibility seals、その他の節は不変。
- C347 OWN7、C341を含む既存コード・テスト、collector、manifest、科学条件は不変。
  main独自6ファイルも保持する。回帰・科学処理の再実行は行っていない。

根本原因や修復完了は未確定。この文書commitを科学再実行のExpectedHeadに流用しない。
正式C347 latest.log/jsonは作成・置換しない。以下は以前の調査・統合履歴である。

# main統合と進行状況 — 2026-11-29（証拠収集ツール）

正式状態は[最新handoff](experiment-ledger-and-handoff.md)を参照する。
C347の既存失敗ログを1ファイルへ集める、独立レビュー済みの補助ツールをmainへ統合した。
C347 ACTIVE / NOT YET JUDGED、C346 ACCEPTED VALID NEGATIVE、C348 NOT REGISTERED。
元のアクセス違反の根本原因は未特定で、科学実験の再実行は行っていない。

## 追加した機能

`tools/collect_c347_preflight_failure.py` が、指定された既存attemptのログ・plan上のHEAD・
子processの終了記録と、既存Windowsイベントを、新しいruns/内のreport.jsonにまとめる。
入力の原bytes/hash/時刻を保持し、現在の収集HEADと過去の実行HEADを区別する。
Windowsの照会失敗や情報欠落はPARTIALとして保存する。元ログは変更しない。
ユーザーは短い収集コマンドを実行し、表示されたreport.jsonを1つ添付する。

[収集契約・検証と独立レビュー](c347-preflight-evidence-collection.md)に詳細を固定した。
PowerShellはApplicationイベントの読み取りだけで、レジストリや環境を変更しない。
正式publisher、C347 latest.log/json、学習・推論・回帰の実行は呼ばない。

## 検証と統合履歴

- 作成者の23件は4.180秒で全件PASS。実PowerShell7.5.4のASTとイベントfixtureを含む。
- 実際のPowerShell -File出力がPython adapterに受理されることも確認した。
- ソースcommit:8c669fe73adfeefe1e3cec1d38b677b247eb1cef。
- 独立reviewはremoteの全6変更ファイルをEOFまで取得し、blobを再計算してPASS。
- review記録・統合第2parent:6c3a158536ef6e5d583d6a66bad7940815fde8de。
- 統合第1parent:c0dea819884b231bcf879a299a625c206f7f7478。

C347 OWN7と既存regression registryは不変。科学条件、manifest、6724tests/245modules、
951sources/9681inputsを変更しない。main独自6ファイルも保持する。
これは収集ツールの検証であり、ユーザーのWindowsイベントや実際のログ取得の成功を
主張するものではない。収集COMPLETEも科学的PASSや修復完了を意味しない。

## 以下は今回の収集ツール追加より前の履歴

以下のExpectedHeadは当時の記録。現在の科学実験の再実行には流用しない。

# main統合と進行状況 — 2026-11-29

正式状態は[最新handoff](experiment-ledger-and-handoff.md)を参照する。
C347の事前検証中のアクセス違反と、追加証拠を待つ調査状況をmainへ反映した。

## 今回の状態

C347は **ACTIVE / NOT YET JUDGED**。Validateの回帰テストmodule231で
Windowsアクセス違反が報告され、Executeは開始していない。
正式ログの自動公開も呼ばれていない。科学的な否定結果としては扱わない。
C346 ACCEPTED VALID NEGATIVE、C348 NOT REGISTERED、Gate F NOT PASSEDを維持する。

[調査記録](c347-preflight-native-crash-investigation.md)は、ユーザーが貼付した
不完全なログと、取得したリポジトリのコード・過去の公開ログを区別している。
根本原因、完全なnative traceback、module終了コード、当該attemptのplan上のHEADは
確認待ち。元のmodule-231.logとregression.logを取得して切り分けを続ける。

## 今回の統合範囲

- 第1parent:17655365eae7f091c2a13f5b8828abe766b1ae7a（統合前main）。
- 第2parent:7b63e5a6911b870513e31fee3d927cab2b2055a7（調査記録のfeature commit）。
- featureの変更はhandoffと新規調査記録の2文書のみ。本統合記録をmainで更新する。
- C347のOWN7、C341を含む既存コード・テスト、manifest、6724tests/245modules、
  科学条件、正式latest.log/jsonは変更しない。main独自6ファイルも保持する。
- rootは文書を利用する既存11testsを実行し、0.234秒で全件PASS。
  全回帰や科学処理の再実行ではなく、今回のhandoff更新の互換性確認である。

この記録は修復完了や再実行の登録ではない。完全な原因証拠と、必要な修復・独立reviewが
そろうまで再実行コマンドは発行しない。以下に残す過去のExpectedHeadを流用しない。

## 以下は2026-11-26以前の履歴

以下は当時の統合・登録・検証の記録であり、現在の実行許可を意味しない。

# main統合と進行状況 — 2026-11-26

正式状態は[最新handoff](experiment-ledger-and-handoff.md)を参照する。
C346の完了・否定結果の受理と、独立レビュー済みC347の登録をmainへ統合した。

## 現在の判定

|対象|正式状態|意味|
|---|---|---|
|C346|ACCEPTED VALID NEGATIVE|実行は成立。固定した半学習率pair-max候補はeligible0/5で不採用。|
|C347|ACTIVE / NOT YET JUDGED|保存済み損失と正誤の変化を分解する診断。実装・登録・ソースレビュー完了、native実行待ち。|
|C348|NOT REGISTERED|C347完了後に判断する。|

C346 attempt01のINVALID記録、文書修復、C345診断PASS、C344 VALID NEGATIVEを保持する。
Gate A/BはPASSED、C/Dは測定範囲内でPASSED、EはPASSED、FはNOT PASSED。
production採用はない。

## C346で成立した結果

6,652tests/243modulesがPASSし、failure/error/skipは0、全246process終了コード0。
15fitsが各2,400updatesを完了し、全15statesの評価・保存・再検証が成立した。
944sources/9,177inputs、全入力の最終再読込、別process verifierが完了し、
run_execution_valid=trueを確認した。公開625科学レコードは固定判定関数と整合する。
生checkpointや完全なnative primary/envelopeを独立取得したとは主張しない。
詳細は[C346受理記録](experiment-ledger-addendum-c346-c347.md)に保存した。

|主要指標|通常CE|通常学習率pair-max|半学習率pair-max|
|---|---:|---:|---:|
|full gate合格seed /5|2|1|0|
|interior HOLDOUT正答 /1,440|1,395|1,188|1,018|
|interior HOLDOUT両query正解pair /720|683|516|396|

半学習率は通常pair-maxに対してinterior正答がTRAINで217件、HOLDOUTで170件減少。
一方、HOLDOUT平均CE損失は0.993879→0.786600、pair-max損失は1.774961→1.224537へ低下した。
seed346001単独でも両損失が下がりながら正答237→190、両query正解pair104→68となった。
学習率半減をこの固定条件の解決策として採用しない。損失の改善と正答維持の食い違いは
確認できたが、収束不足・clipping・内部binding等の原因までは確定していない。

## 統合した履歴

|項目|commit|
|---|---|
|merge第1parent・統合前main|9cbe6393cab234b8fa56be6e33259be33b2cb401|
|merge第2parent・C347 activation|add330b861020cb903d63208e4c1f444e82328f1|
|C347 source/preregistration・独立review対象|3f34750492c065ca9185517bd2e9e8f8b8865464|
|C346受理|c0597bbc24ca3db2761763b65cfe8521af7d1b2e|
|C346ログ公開|426c52f9f33f2465e8b1cd1879182558b443f660|
|C346科学実行|622e623faa0c3c698a18033eb8b4bca554088918|

両parentの履歴を保持する通常の2-parent merge。競合なし。
featureの全tracked pathのmode/blob、レビュー済みOWN7、main独自6ファイルを保持する。
mainとfeatureの差分は従来の独自6ファイルと本統合記録だけ。
本記録の旧本文も以下にそのまま保持し、featureの実行用HEADを進めない。

## C347の目的と検証済み範囲

C347は、損失低下が「正解維持・誤答化・救済・誤答継続」のどこから生じるかを調べる。
全15保存states・5seeds・6domains・2splits・両controlの120比較を固定し、
77,760answers/38,880pairsと51,840matched answers/25,920matched pairsを扱う。
各partitionの寄与は元の損失差へ戻ることを要求し、空群も残す。
各partitionは同じ観測の別の分類なので、互いに加算しない。
新たな学習・forward・gradient・optimizer update・モデルへのstate読込・checkpoint作成は0。
PASSは診断の整合性だけを意味し、C346候補false/eligible0とGate F未達を維持する。

作成者72testsは通常43.184146秒、CP932既定text-open模擬43.333929秒で全件PASS。
独立担当は公開済み7ファイルをEOFまで取得し、Git blobとの一致、親schema/loader/
call ordering、数式、保護依存、CLI、manifestを確認し、72testsを41.480588秒で全件PASS。
実loaderは6,725候補から既存C204の1件を除外し6,724件/245modules。
親6,652IDsは同順序prefixで保持され、accepted test変更・追加除外はない。
4Pythonのcompile/import/pyflakesと324code objects/2,271global loadsの監査もPASS。

[ソースレビュー記録](c347-post-authoring-review.md)の判定は
committed-byte/static review PASS; runtime gate pending。
Windowsの正式native Validate/full regressionとC347診断は未実行。

## 最終activationの確認

最終handoffは12,248bytes、SHA256:
`a3449744333a641285dbaf7d0c72ee5bbe55fb1a8e4f2fc498995a3b38bc6535`。
旧handoffをbyte一致でarchiveし、恒久的なC272 compatibility sectionを正確に保持した。
最終公開activationに対するrootの実際の11consumerは0.157454秒で全件PASS。
featureはclean、実executor guardは確認前後ともPASS、ACTIVEはC347だけ。
OWN7は独立レビュー済みsource commitとすべて同じblob。
Root activation receipt SHA:
`8b7d41565d8d0de706c21f372b8a6b8f0c1d13778cfe459a8b6ddf703524b941`。

独立担当も最終公開3文書をEOFまで再取得し、source7不変・archive・runtime pendingの表記を確認した。
実際の11consumerは0.154137秒で全件PASS、前後の実guardもPASS。
最終独立activation review receipt SHA:
`81c61bccc98bbc06c56614502f2d4bb3ee9c4b98c8932d176e40231ff6349174`。

実PowerShell7.5.4でdispatcher/invoke/runのASTを検証し0errors。
さらに最終ExpectedHeadを入れた短縮blockも0errors、91tokens、SHA256:
`94ff488b5f068d67893347d69e0710d617c8cf64d89e80a059316d4e1e81edf9`。

## Native実行の境界

```text
branch       = feat/sft-target-loss
ExpectedHead = add330b861020cb903d63208e4c1f444e82328f1
dispatcher   = tools/invoke_active_v2.ps1
```

既存の.venv-py31315（Python3.13.15/Torch2.10.0+cu130/NumPy2.3.5）を使う。
C347は事前のValidateで全6,724testsを一度だけ実行し、成功してから正式ログと診断へ進む。
失敗したValidateはSKIPPEDとなり、runner/publisherを呼ばない。実PowerShell fixtureで確認済み。
Executeは9681inputsと別枠の495validation/proof filesをleaseし、完全な検証証跡を再照合する。
診断・保存再構成・最終再読込・fresh verifierを通し、501個の契約出力を保持する。
正式実行後の失敗は同じC347だけを修復し、自動再試行・C348への先送りを行わない。
実行中はfeature HEADを凍結し、完了後に公開latest.log/latest.jsonで判定する。

## 以下は2026-11-25以前の履歴

以下の状態・ExpectedHeadは当時の記録。今回のC347実行には上記activationだけを使用する。

# main統合と進行状況 — 2026-11-25

正式状態は[最新handoff](experiment-ledger-and-handoff.md)を参照する。
C346 attempt-01のINVALID記録、保持必須だったC272の歴史的sealの復元、
独立レビュー済みの同じC346の再実行登録をmainへ統合した。

## 現在の判定

C346は **INVALID EXECUTION / RETRY SAME C346**。
正式状態はC346 ACTIVE / INVALID ATTEMPT RECOVERYで、科学的な結果は未成立。
C345の診断PASS、C344のVALID NEGATIVE、Gate F NOT PASSEDを維持する。
C347は未登録。今回は文書だけの修復で、実行コードのrevisionは **C346-R0** のまま。

6件のnative cleanup、lock、親の保存結果検証、目的関数preflightは通過した。
回帰のC272 test24で保持必須の歴史的sealがhandoffに存在せず停止した。
157modules開始、156完了、3,693tests実行、3,692成功、1failure、0errors/skips。
15モデルの正式学習・評価は開始していない。ログ公開は成功している。

C345受理時のhandoff更新f5fc8e8でsealが最初に欠落した。
C273の既存修復記録とauthoring-runtime gateが定めたappend-only契約を復元し、
受理済みのテスト・C346 OWN7ファイル・manifest・テスト選択・科学条件は変更していない。
詳しい原因、進行範囲、保持条件は[C346修復記録](c346-recovery-r1.md)に保存した。

## 統合したcommit

|項目|commit|
|---|---|
|merge第1parent・統合前main|cdf7e37ce52d8ab96ef73f92b47706924dd52859|
|merge第2parent・再実行用feature activation|622e623faa0c3c698a18033eb8b4bca554088918|
|修復文書・独立review対象|728fdf12e436cb5ba7373400b247dfd6e54425bc|
|失敗した実行HEAD|e19e872577d7f574920e83b568499666f2cd41e4|
|失敗ログの公開commit|3b70c50464ac60ff202c8c8fad4d01c200ed9d06|
|変更していないC346 source/preregistration|be76c4c53c36105638e59e059af241078758b628|

両parentの履歴を保持する通常の2-parent merge。競合なし。
featureの全tracked pathのmode/blobを保持し、main独自6ファイルも元のまま保持する。
mainとfeatureの差分は従来の独自6ファイルと本統合記録のみ。
この統合は実験の追加実行ではなく、正式実行用feature HEADも進めない。

## 独立レビューと最終文書の確認

[修復後レビュー](c346-r1-post-authoring-review.md)はcommit728fdf1の5変更文書・証拠と
7つのOWNファイルをremoteからEOFまで再取得してPASS。
実loaderは6,653候補/6,652選択/243modules、OWN74、親6,578IDsの同順序prefixと
登録済み両IDhashを確認した。sole exclusionは既存C204の1件のみ。
作成者の関連11件は0.262327秒、独立担当の11件は0.233961秒で全件成功した。

さらに、最終activation622e623のremote handoffとreview文書を独立再取得し、
review metadata以外の修復内容とOWN7ファイルの不変性を確認した。
**その最終handoff実bytesに対するC272..C282の11件は0.173536秒で全件PASS**。
failure/error/skip/expected-failure/unexpected-successは全て0。
実際のexecutor guardは検証の前後ともPASSし、featureはclean、ACTIVEはC346一つ。
この最終確認では、不変なsourceの全loader構築を重ねて実行してはいない。

最終handoffは14,062bytes、SHA256:
`a37c119f54d003347c6639d276f0caf6c39060be51949aa31fcc587e4f1b8d48`。
最終独立review receipt SHA256:
`5179ee1924e457b01724b97e1a71b24cfca53bbde65bd8710a149007e6723346`。

実PowerShell7.5.4でdispatcher/invoke/run/最終ExpectedHead入りblockをAST検証し、
全て0errors。最終blockは91tokens、SHA256:
`daff6709d7fb48028dfb544877b6b27983eaa34c1c73965910dda9b96da3adb0`。
Linux上の文書・作成者確認であり、Windowsの正式6,652tests/15モデル完走は未実施。

## 再実行の境界

```text
branch       = feat/sft-target-loss
ExpectedHead = 622e623faa0c3c698a18033eb8b4bca554088918
dispatcher   = tools/invoke_active_v2.ps1
```

6,652tests/243modulesと15models/36,000updates、944sources/9,177inputs、
固定した全gate、最終再読、保存結果の再構成、fresh verifierを維持する。
一部成功済みテストの使い回しや自動再試行は行わない。
失敗attempt-01のログ/metadataはexact Git copyとして保存済みで、native folderも保持する。
C346が再びINVALIDなら同じC346だけを修復する。C347へは進まない。
実行中はfeatureを凍結し、完了後に新しいremote latest.log/latest.jsonを判定する。

## 以下は2026-11-22時点の履歴

以下の古い状態・ExpectedHeadは当時の記録であり、今回の再実行には使用しない。

# main統合と進行状況 — 2026-11-22

正式な実験状態は[experiment-ledger-and-handoff.md](experiment-ledger-and-handoff.md)を参照する。
今回、C345の受理、C344までの横断整理、独立レビュー済みC346の登録をmainへ統合した。

## 現在の進行

|対象|正式状態|到達点|
|---|---|---|
|C344|ACCEPTED VALID NEGATIVE|pair-max候補はfull gate 2/5seed、固定した優越・保持条件は未達。|
|C345|ACCEPTED PASS (DIAGNOSTIC INTEGRITY ONLY)|保存済み損失・履歴の診断は成立。interiorの全10seed/split比較で両損失が対照より高かった。|
|C346|ACTIVE / NOT YET JUDGED|両AdamW学習率を初期化時から半分にする3arm比較。実装・作成者検証・独立remote reviewを完了し、正式実行待ち。|

Gate A/BはPASSED、C/Dは測定範囲内でPASSED、EはPASSED、FはNOT PASSED。
production採用はない。C344 attempt-01のINVALID記録とR1受理を保持する。
C345のPASSは診断の整合性に限定し、C344の能力判定を変更しない。

## C345受理と原因について判明したこと

科学実行HEADはc81ffe102c3a9280f28a68e572403549ce77fa1d、ログ公開は
25ff2f93ce63c9668f3111672caf75db095d2f45。受理はf5fc8e89b5bb3d2749df91aa3b503596a6be1fc2。
6,578tests / 241modules、244process終了コード0、937sources / 8,679inputs、
全最終再読とfresh verifierが成立。公開された630診断レコードを照合した。
consoleにないsource_trace_sha256やユーザー環境の生artifactを独立取得したとは主張しない。

interior TRAINのpair-max損失は0.020316586→0.192509275、正答は2864→2728/2880。
HOLDOUT損失は0.045815971→0.499002482、正答は1430→1331/1440。
平均CEも悪化し、全10seed/splitで両終端損失が高い。
一方、original6は集計上改善し、seed344002はinterior正答が各splitで2件増えている。
目的関数と正答率が常に同方向になるという一般化はしない。

norm>1は1975→5830/12000。ただし正確なclipping回数や原因の証明ではない。
固定評価対象の終端状態が対照より悪かったことは確認できたが、学習率・clipping・
勾配配分・収束不足のどれが機序かは未確定。詳細は[C345受理記録](experiment-ledger-addendum-c345-c346.md)。

## 統合した履歴

|項目|commit|
|---|---|
|統合前main|3986aaa1678ddf28e2f4611ddf131d09a6511acb|
|merge第1parent・横断整理文書branch|45c18e39399a6f5ec073257d860377ecb624bd51|
|merge第2parent・C346 activation|e19e872577d7f574920e83b568499666f2cd41e4|
|C346 source/preregistration・独立レビュー対象|be76c4c53c36105638e59e059af241078758b628|
|C345受理|f5fc8e89b5bb3d2749df91aa3b503596a6be1fc2|

第1parentは旧mainを直接親に持つ文書commitであり、main、文書branch、featureの
全履歴を保持する通常の2-parent merge。競合なし。
横断整理のMarkdownとJSON indexは文書branchと同一blobでfeature受理にも保存済み。
これらはC344までの固定snapshotであり、文中の「C345 pending」は作成時点の記録。
C345の解決は受理文書と最新handoffに記録した。

feature全tracked pathのmode/blob、レビューしたC346七つのOWN blob、
main独自6ファイルを保持する。mainのfeatureとの差分は独自6ファイルと本統合記録だけ。
C345受理、C346 source、文書だけのactivationは別commitである。

## C346で変えることと検証済み範囲

同じpair-max目的のまま非core/core学習率を0.005/0.0005から0.0025/0.00025へ変更。
通常CE、通常学習率pair-max、半学習率pair-maxの3armをfresh5seedで比較する。
同一初期値・入力列・2,400updates・mixed45配分・architecture・clipping・scorerを固定し、
15fitsの終了後に評価する。通常CEの半学習率armはないためfactorial相互作用は主張しない。

固定gateは候補全5seedの完全gate、二つの対照に対する240の非悪化条件、
default pair-maxに対するinteriorのTRAIN/HOLDOUT×answer/pairの4集計strict gain。
損失値は記述指標。headroomがない場合も登録条件を変更せず、subgateを分けて報告する。

作成者検証74testsは通常105.273秒、CP932既定text-open模擬101.910秒でPASS。
failure/error/skip/expected-failure/unexpected-successは全て0。
実loaderは6,653候補から既存C204の1件除外のみで6,652tests / 243modules。
親6,578IDsを同順序で保持し、新規は48science+26infrastructure。
4Pythonのpyflakes、333code objects / 2,327global loadsの未定義名監査、
実PowerShell7.5.4のdispatcher/invoke/run/標準block ASTは全てPASS。
独立担当はcommit済み七つのremote実ファイルをEOFまで取得し、固定済みSHAと照合した。
この確認はソフトウェア作成者検証であり、Windows正式実験の結果はまだ存在しない。

## 次の正式実行

```text
branch       = feat/sft-target-loss
ExpectedHead = e19e872577d7f574920e83b568499666f2cd41e4
dispatcher   = tools/invoke_active_v2.ps1
```

6,652tests / 243modulesの後、15models / 36,000updates / 41,130forwardsを実行する。
944source pins / 9,177protected inputs、C345の全491outputsを保護し、
全最終再読・saved reconstruction・fresh verifierを要求する。
C346-R0は明示的なC345helper経由でC344-R1のcleanup境界を再利用する。
親diagnosticの5引数とC346学習・再構成の6/4引数を区別する。

mainは統合内容の参照branch。正式実行はfeatureの一意ACTIVEとExpectedHeadを検査する。
受理済みC344/C345の再実行は不要。次はC346のremote latest.log/latest.jsonを判定する。
INVALIDなら同じC346の実行修復だけを行い、C347へ進まない。

## 根拠文書

- [C345受理記録](experiment-ledger-addendum-c345-c346.md)
- [C346事前登録](experiment-ledger-addendum-c346-preregistration.md)
- [C346独立レビュー](c346-post-authoring-review.md)
- [横断整理](cross-experiment-evidence-synthesis-2026-11-22.md)
- [横断evidence index](cross-experiment-evidence-index-2026-11-22.json)
- [正式handoff](experiment-ledger-and-handoff.md)

## 旧記録：C344受理とC345登録

以下は今回の統合前に保存されていた運用記録。現在の状態は上記を参照する。

この文書は運用上の統合記録。正式な実験状態は
[experiment-ledger-and-handoff.md](experiment-ledger-and-handoff.md)を参照する。
C344-R1の結果受理と、独立レビュー済みC345の登録をmainへ統合した。

## 現在の進行

| 対象 | 正式状態 | 到達点 |
|---|---|---|
| C342 | ACCEPTED VALID NEGATIVE | mixed45候補のfull gateは2/5 seed。 |
| C343 | ACCEPTED PASS (DIAGNOSTIC INTEGRITY) | 保存結果の整合性と誤答の所在を確認。 |
| C344 | ACCEPTED VALID NEGATIVE | R1実行は成立。pair-max候補は2/5 seed、事前条件は未達。 |
| C345 | ACTIVE / NOT YET JUDGED | 保存済み損失・予測の診断。実装・作成者テスト・独立remote reviewが完了し、正式実行待ち。 |

Gate A/BはPASSED、C/Dは測定範囲内でPASSED、EはPASSED、FはNOT PASSED。
production採用はない。C344初回失敗はattempt-01として保持する。

C344-R1は6件のnative cleanup確認、6514 tests / 239 modules、242 subprocessの
終了コード0、930 source pins / 8183 protected inputs、全8183件の最終再読、
10モデル学習・評価・replay、fresh verifierを完了し、run_execution_valid=true。
科学実行HEADは8d1e1170cd614503deab1e09474fe82de4bba561、ログ公開は
9d163289775373aaf62028a7b8aeacbfb41593a6で、両者を区別する。

interior4正答はTRAIN2864->2728/2880、HOLDOUT1430->1331/1440。
original6には集計上の改善があるが、固定gate全体は不合格。
詳細と解釈範囲は[C344受理記録](experiment-ledger-addendum-c344-c345.md)に保存した。

## C345登録の追加統合

| 項目 | commit |
|---|---|
| merge第1parent・C344結果統合済みmain | 3c69058523ee4e691b2ebd9371f2a7416a1107fd |
| merge第2parent・C345 activation | c81ffe102c3a9280f28a68e572403549ce77fa1d |
| C345 source/preregistration・独立review対象 | 588586870562a8f930b7e2053dcf669ee8d0b650 |
| C344 acceptance base | a7174ae51f71f001901793603ab9f7ddb26ed923 |

通常の2-parent mergeで追加統合した。競合なし。C344受理とC345登録は別commit。
C345のsource commitは七つのOWN追加のみで、後続activationは三文書だけを変更する。
独立reviewで公開済み七ファイルを末尾まで再取得し、テスト済み内容と一致した。
C345のレビュー済み七つのblob、feature全tracked pathのmode/blob、main独自6ファイルを
そのまま保持した。mainのfeatureとの差分は独自6ファイルと本運用記録だけである。

新規64テストは通常111.006秒、CP932 text-open条件112.490秒でPASSし、
failure/error/skip/expected-failure/unexpected-successは全て0。
実loaderは6579候補から既存の一件除外のみで6578 tests / 241 modulesとなり、
元C344の6514 IDs / 239 groupsを同じ順序で保持する。未束縛global0、pyflakes0、
実PowerShell ASTもdispatcher/invoke/run/最終実行blockで0 errors。
これらはLinux上の作成者検証で、C345のnative正式実行結果はまだ存在しない。

## C344結果の統合

| 項目 | commit |
|---|---|
| merge第1parent・直前main | 5581e42049caa8cd236bcdb8e0e3747f0980620f |
| merge第2parent・C344受理 | a7174ae51f71f001901793603ab9f7ddb26ed923 |
| C344実行 | 8d1e1170cd614503deab1e09474fe82de4bba561 |
| C344ログ公開 | 9d163289775373aaf62028a7b8aeacbfb41593a6 |

両方の履歴を保持する通常の2-parent merge。今回の結果統合に競合はない。
受理featureの全tracked pathを同一mode/blobで保持し、main独自6ファイルも保持する。
差分はその6ファイルと本運用記録だけ。accepted source/test/launcherは変更しない。
受理commitはC345のsource/preregistrationと分離している。

## 次の実行と検証範囲

C344は再実行しない。runs/c344-pair-max-training-76ae8eb6e3bf4d08ac577c5fde9e0caa/
以下の489出力と親入力をそのまま保持する。
C345はV5-Bの保存済み目的関数診断として独立review PASS・activation済み。
全120state/domain/splitのterminal損失と24000preupdate履歴を照合し、
C345科学処理では新たなモデル学習・forwardは行わない。
既存回帰には各historical test自身のfixture計算が含まれる。

```text
branch       = feat/sft-target-loss
ExpectedHead = c81ffe102c3a9280f28a68e572403549ce77fa1d
dispatcher   = tools/invoke_active_v2.ps1
```

937 source pins / 8679 protected inputs。C344の489出力を全て保持し、
C345の四つの診断成果物と主記録・実行記録・回帰proofを検証する。
次回はC345のremote latest.log/latest.jsonを取得して正式判定する。
診断PASSはC344候補の能力PASSやGate F合格へ読み替えない。

mainは統合内容を参照するbranch。正式実験launcherは引き続き
feat/sft-target-lossの一意なACTIVE experimentとExpectedHeadを検査する。
完了したC344の古いExpectedHeadやmain merge HEADで次実験を起動しない。

統合時は両parent、未解消indexの不存在、全feature blob/mode、main独自6ファイル、
文書参照を確認した。native成果物の検証根拠は今回取得した実行ログと固定verifierであり、
統合作業のためにC344学習を再実行したわけではない。

## 過去の統合記録

以下は同日の初回統合とR1登録時点の記録。現在の正式状態は上記を参照する。

## 初回統合の対象と履歴

| 項目 | commit |
|---|---|
| 統合前のmain・merge第1parent | `72670d83e6fe0da88e4d0d65118cf3452c7b9599` |
| 統合対象のfeat/sft-target-loss・merge第2parent | `94fca46cfb31fcbb842997809012a1a692f7c45d` |
| 共通ancestor | `ff7e662a42dae12e2d392557080058b7eda2e343` |

統合前はmain側に7件、feature側に2,180件の固有commitがあり、履歴が分岐していた。
両方の履歴を保持する通常の2-parent mergeで統合する。

唯一の競合は`docs/shared-basis-auto-module-partition-report.md`のadd/add。
canonical pathには、C69までの結果と解釈を反映した2026-09-14のfeature版を採用する。
採用blobは`d09cf5c69de7650460bf535b8cb4f41c6a5a44f7`。
mainの2026-09-13初版は第1parentの履歴に保持される。
新しい版は初版の中核仮説を引き継ぐが、例示や条件表現が完全に同一という意味ではない。
この設計文書にある当時の「C70 pending」を現在の実験状態として扱わない。

以下のmain独自6ファイルも、それぞれmainのblobをそのまま保持する。

- `benchmarks/hf_baseline_bench.py`
- `docs/context-memory-kv-replacement-hypothesis-addendum-2026-09-14.md`
- `docs/context-memory-kv-replacement-hypothesis-report.md`
- `docs/multi-axis-shared-basis-hypothesis-report.md`
- `docs/pcalm-layer-local-credit-hypothesis-report.md`
- `docs/shared-basis-runtime-output-impact-report.md`

初回統合では当時のfeatureに存在した全tracked pathのmodeとblobを保持した。
その統合結果のfeatureに対する差分は上記6ファイルと、この運用記録の追加だけだった。

## R1修復の追加統合

修復source/review対象commitは`ca6df52fb72ed0020df7e3d027d738d28870464f`。
文書のみのactivationは`8d1e1170cd614503deab1e09474fe82de4bba561`。
[独立レビュー](c344-r1-post-authoring-review.md)のPASSを確認して登録した。

mainには既存main `a036468b0ff76f219a84c32b78b27b69297eab0a` を第1parent、
R1 activationを第2parentとする通常mergeで取り込む。
R1 featureの全tracked pathsを同一mode/blobで保持し、main独自6ファイルも保持する。
このmain統合記録だけは、現在のC344状態と新しい登録HEADに更新する。
featureのactivation HEADは維持する。

## 根拠文書

- [正式handoff](experiment-ledger-and-handoff.md)
- [C344受理記録](experiment-ledger-addendum-c344-c345.md)
- [C344事前登録](experiment-ledger-addendum-c344-preregistration.md)
- [C344 R1独立レビュー](c344-r1-post-authoring-review.md)
- [C345事前登録](experiment-ledger-addendum-c345-preregistration.md)
- [C345独立レビュー](c345-post-authoring-review.md)
- [会話・引き継ぎ規約](experiment-conversation-handoff-protocol.md)
