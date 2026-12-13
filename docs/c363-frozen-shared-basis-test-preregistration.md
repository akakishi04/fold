# C363 — 保存済みShared Basisの未評価28記事比較

2026-12-13（日本時間）。Revision **C363-R0**。
Stage **V5-F-FROZEN-SHARED-BASIS-TEST**。
Experiment **C363-v5f-frozen-shared-basis-unscored-test**。

本書の状態は **PREPARED / 未実行 / NOT JUDGED**。実行許可と独立レビューの
最新状態は `experiment-ledger-and-handoff.md` の Formal state に記録する。
作者環境の発明fixture検査は、登録コーパスに対する観測結果ではない。
機械可読の科学契約は
[`c363_frozen_contract.py`](../fold_lm/v05_benchmarks/c363_frozen_contract.py)
の `specification()` とし、実行登録は
[`c363-execution-registration.json`](c363-execution-registration.json) とする。

## 1. 一つの問い

**C362で保存した最終6モデルを変更せず、まだneural評価していないTEST28記事で
比較したとき、Shared Basis側の平均byte損失増加はdense側の1%以内に収まるか。**

C362は既知DEV上で、parameter容量10.83598%減、pooled byte NLL0.3659247%増という
固定pilotを満たした。全seedでbyte損失は増え、EOSも悪化し、速度改善は示していない。
したがって次の判断材料は、重みを固定したまま別記事へ移した品質差である。
学習条件・rank・seedを変更する実験を同時に加えない。

比較対象はC362のdense/shared、seed **362001 / 362002 / 362003**。
全6モデルを採用し、DEV成績から選別しない。C362の容量条件・学習成立は親の
受け入れ済み結果として参照し、C363の新しいgate成果へ加算しない。

## 2. 親モデルと読み込みの意味

C362 acceptance: `6c308c1a339c86028aec97a2543109b250b02f9d`。
Execution: `084e25ccf46c39ec4bec99316f7d835a34e78e52`。
Publication: `1a3427aa60d3db633cc3fbeff96db53a76200374`。
Reviewed source: `46afb3d9958dbf41299978845b19293867b081ca`。

親artifactは次のdirectoryに保存された `models.json` と `receipt.json`。

```text
runs/c362-shared-basis-byte-pilot-28b27c44fccd4fc28ee92c11bc856714/science/
```

| Artifact | Bytes | SHA256 |
| --- | ---: | --- |
| models.json | 25255880 | eb9ae2073011c41f40f5f1d95197359b0698053a67f9b26260dd9982f1e1daac |
| receipt.json | 162903 | 709c9b988f6e9917b9eba931325eef020a75ca1bef3c143b317a1cb69900a1bd |

Raw bytesを認証してから、重複JSON keyを拒否してdecodeする。
`fold-c362-models-v1`の全12レコード、native configuration、shape、float64、有限値、
PAD embeddingゼロ、state SHAを検査し、**512更新後のFINAL6 stateだけ**を使う。
`checkpoints/`のstep256状態は使用しない。

C362のwriter順はINITIALがseed×dense/shared、FINALがseed×`fit_order`。
362002のFINALはshared→denseなので、配列位置からarmを推測しない。
検証後のC363評価順をseed×dense/sharedへ固定する。
必要な親ファイルが欠落・変更していたら停止し、再学習や中間重みで代用しない。

モデルは既存C362の因果byteモデルをそのまま使う。width64、GRU64、window128、
batch8、modules2、internal steps2、hidden multiplier2、Shared rank8。
構成中のsteps512/mid_step256/learning_rate0.003は親の識別情報であり、C363では
optimizer、TrainingSession、backward、更新を一度も作動させない。
CPU float64、Sharedはmaterialized arithmeticのみ。GPU・GEMM追加比較は行わない。

## 3. データ選択と露出範囲

既存 `data/c360-wikitext-byte-v1/archive.zip` を使用する。
4721645 bytes、SHA256
`ef7edb566e3e2b2d31b29c1fdb0c89a4cc683597484c3dc2517919c615435a11`。
新しいdownload、変更した記事選別、別のデータ版へのfallbackはない。

元TEST60記事を `(full body SHA256, source ID)` で昇順に並べ、**rank[32:60)**
の残り28記事をすべて選ぶ。C359は[0:16)、C360は[16:32)、C361はC360と同じ記事、
C362はTEST neural評価0だった。今回の28記事に対するneural損失を作者側で計算しない。
選択ID・本文・prefix・window・labelのhashをpure contractへ事前固定する。

「未評価」は登録済みワークフローでneural評価していない意味である。
元TEST全文の機械的パース・記事一覧化・重複監査は既に行われている。
完全に未露出の文章、独立した新corpus、未知domainとは呼ばない。

全記事から同じ512 UTF-8 bytesのprefixを使用し、C359/C360の既存prefix/window
意味論を維持する。全sourceのcross-split重複監査と、今回のTRAIN/DEV/TEST prefix間
重複監査を行う。本文をneuralモデルへ入れるのは選択したTEST windowsだけ。

| 項目 | 値 |
| --- | ---: |
| TEST記事 | 28 |
| Byte targets / EOS targets | 14336 / 28 |
| 全targets | 14364 |
| Windows / owner | 140 |
| Forwards / owner | 18 |

Selected documents SHA256:
`73b7d9b0c4bdd121d5d8702894913c27800b1de4305def409f735a9ce68b86fa`。
Windows SHA256:
`09af45f8e8d9a95b5fe6891f33b48df9f7eb05ee5606e7b4a597427402b9aede`。
Flattened labels SHA256:
`cd2616eaee8b37babe08b5c2541bdc2c83a9aa20885b72223aa20564fee28847`。

出力259 classesはbyte0–255、PAD256、BOS257、EOS258。各windowでhiddenをリセットし、
右paddingを有効targetから除く。EOSは512-byte excerptの終端であり、自然な記事終端を
評価するものではない。各記事を複数windowへ分けても、記事を独立window数へ水増ししない。

## 4. 評価・再現性・唯一の科学gate

最初にPRIMARY6 ownerをそれぞれ構築し、親FINALを復元してTESTを評価する。
その後、別storageのfresh REPLAY6 ownerを構築し、同じ親FINALを独立に復元して
同じTESTを再評価する。全12 ownerの復元直後・評価直後のstate SHAは親と一致させる。
PRIMARYとREPLAYの全logit差は絶対値 **1e-12以下**、argmax flip **0**とする。
再評価を二つ目の品質サンプルへ加算しない。

保存した全259-class raw logitsから、別のsaved verifierがbyte/EOS NLLを再構成する。
主指標はPRIMARYのbyte NLL。3seedのbyte損失合計をbyte数合計で割り、次を判定する。

**pooled Shared TEST byte NLL ≤ 1.01 × pooled dense TEST byte NLL**

これが唯一の科学gate。1%は事前固定したengineering marginであり、統計的な
非劣性、母集団保証、有意差判定ではない。分母43008は同じ14336 bytesを3seedで
評価した計数であり、独立43008 bytesや3つの別データセットではない。
全seed・全記事のbyte/EOS指標を報告する。EOS、時間、記事別差で事後的にgateを変更しない。

実行が妥当で条件を満たせばこの固定比較のPASS、満たさなければVALID NEGATIVE。
有効な品質条件未達は例外を投げず、結果を保存・公開して終了する。
source・入力・state・raw・順序・有限値・計数・replayの不整合はINVALIDとして同Cを修復する。
追加seed、更新、良い記事の選択、閾値変更、自動retryを行わない。

## 5. 実作業・保存量・費用

| 項目 | 固定science work |
| --- | ---: |
| モデル構築 / 親FINAL restore | 12 / 12 |
| Unique parent models | 6 |
| Optimizer構築 / backward / 更新 / training forwards | 0 / 0 / 0 / 0 |
| TEST evaluation forwards / core calls | 216 / 432 |
| Memory session / GPU / GEMM比較 | 0 / 0 / 0 |
| Raw logit files | 12 |
| Raw logit bytes | 357146496 |

各rawは14364×259のlittle-endian float64、29762208 bytes。
parents/dataset/owners/evaluations/workの5 JSONと12 rawをmanifestの17 payloadとする。
manifest・summary・receiptを加えてscience20 files、全体上限768 MiB。
公開summary/receipt上限は各1 MiB。実データ、親重み、raw logitsはGit管理外。
console textとmetadataだけを既存publisherで公開する。

構築・復元・forward・出力・最初のsaved verificationを含むproducer総時間と、
検査・最終再読を含むcoordinator時間を分ける。構築時のShared変換用一時dense coreと
SVD費用もconstructionに含むが、追加の評価ownerとしては数えない。
RSSは全owner・読み込み・raw出力後、最初のsaved verifierを始める前のwork snapshotまでの
process high-water。arm単独RAM、GPU VRAM、最終verifier全体のpeakとは呼ばない。
時間は一回の保護付き評価の記述値で、精密なthroughput優劣を判定しない。

## 6. 判定後の扱い

PASSなら、C362の容量削減と今回の固定親・同corpus記事上の品質維持を組み合わせた
限定的な証拠として整理する。品質条件未達なら差を全件残し、この固定比較を閉じる。
いずれも共有だけの寄与、通常GRUへの優位、長文・推論能力、GPU学習、Gate F、
production採用の証拠へ拡張しない。独立low-rank対照は含まない。

今回終了後、元TEST60記事の登録上の未評価範囲は残らない。別モデル・rank・学習予算を
結果を見て選ぶ場合、このTESTを未見評価と再表示しない。新しい評価資料を準備するか、
既出データ分析と明示する。C351はDEFERRED UNEXECUTED / NOT JUDGEDのまま。
次の実験はC363完了データのレビュー後に決める。
