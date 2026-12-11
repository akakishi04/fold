# FOLD 保存仮説の横断レビュー — 2026-12-11

- レビュー日: 2026-12-11（日本時間）
- 状態: **RESEARCH REVIEW / NOT AN EXPERIMENT RESULT**
- 対象 snapshot: main = 5eca41e1c69d19323c29b39f4c317924d1094132
- 実行中の比較: C358。登録された scientific execution HEAD = 65a72fea7afe257ddf3b48bb88da86f5f2ae6743
- 保存ブランチ: docs/hypothesis-review-2026-12-11。実行ブランチの更新を避けるため、会話・引き継ぎ規約 §0.6 に従う。
- 本文は原典確認・数理レビュー・検証案の整理。新C登録、学習、性能測定、採用決定、Gate判定を行っていない。

## 1. 判断

**階層的な共有、記憶の書き込み領域の分離、必要な相互作用を持つ演算の研究は残す。構造を自動変更する診断指標は先に修正する。PC-ALMの本格統合は優先度を下げる。**

大きな構想を一つに統合するより、各機構が何を改善したかを識別できる比較を先に置く。とくに、共有重みの圧縮、実行状態の圧縮、演算の省略は異なる成果である。どれか一つの成功を他の証拠へ繰り上げない。

保存文書はすでに、限定された根拠、同じ容量での比較、実時間の測定、oracle入力の区別、未検証の仮説を明記している。これらを今回初めて発見した欠落として扱わない。今回の追加価値は、具体的な反例、最新版の外部結果、より強い対照条件、実装へ進む条件を示すことである。

### 仮説ごとの評価

| 仮説・方向 | 現在の根拠 | レビュー判断 | 次に識別すべき問い |
| --- | --- | --- | --- |
| 現行Shared Basis | Gate Cの限定された品質・容量・VRAM・実時間の受理証拠 | 比較基準として維持 | 実言語・別構成でも有益か |
| 階層型Shared Basis | 共通性と固有性を分ける設計仮説 | 優先して具体化。ただし最初は固定構造 | 同予算のflat共有や単純なrank増加より有益か |
| Auto-Partition / 成長・分化・縮約 | センサーと介入の提案。自動判断は未実証 | 診断指標の修正を先行 | 表し方や最適化の問題を構造不足と誤認しないか |
| Multi-Axis Shared Basis | 多軸因子化の設計案。関連する先行研究あり | 2軸の限定比較を残す | 未学習の組合せへの利益が適切な対照にも残るか |
| 基底空間内の直接計算 | 方針・概念段階 | 数理条件を先に確定 | 非線形操作を含めても表現が閉じるか、近似なら品質を保てるか |
| 異種演算・FFN相当の再設計 | 方針として合意。個別式は未採用 | 小さい静的比較を優先 | gated MLP等より同じ総資源で良いか |
| Context-as-Weights / Operator Bank | 表現・更新則の仮説 | 方式名より容量と更新特性で整理 | 同じ情報を保持する実状態量と訂正費用はどうか |
| 複数チャンク型MES-KV | 原著の限定実験＋FOLDの拡張仮説 | 書き込み・淘汰の分離を有望な候補として保持 | 減衰期間・予約容量を揃えたflat管理にも勝つか |
| Shared Basisの出力への影響 | 正負の予測と評価案 | 評価項目として維持 | 一貫して間違うことを一貫性改善と数えないか |
| PC-ALM × FOLD | 局所学習の原著。FOLDへの移行は未実証 | 主経路から分離し優先度を下げる | 有限反復で言語損失と実学習費用を両立できるか |

これは研究上の推奨順位である。方向性を記録した2026-12-10文書や、既存Cの正式判定を変更するものではない。

## 2. 既存成果を適切な範囲で残す

### 2.1 Shared Basisは「まだ何も確認していない」状態ではない

[Gate C decision](../gate-c-decision-2026-09-14.md) は、登録されたsynthetic課題・rank・実行条件に限ってGate CをPASSEDとしている。採用形は共通baseとmodule固有係数、共有basisによる更新で、trainingはmaterialized、inferenceはGEMM-nativeという運用が受理されている。

同文書のwidth5120比較では、ready VRAMがDense比で約16–26%減った一方、latencyは約1.057–1.142倍だった。これは**省メモリと実行時間の交換条件が確認された**という結果である。float32、RTX 4070 Ti SUPER、現行の2-module形状等の限定がある。

本レビューでは受理文書を参照した。C69–C83を再実行したわけではなく、過去raw artifactを全面再監査したわけでもない。古いC69時点のレポートに残る「C70 pending」「Condition rank4」を現状の最終判断として使わない。

### 2.2 C358が答える範囲

[現行handoff](../experiment-ledger-and-handoff.md) と [C358 preregistration](../c358-command-core-ablation-preregistration.md) の比較は、現行のcommand selectorについて、iterative coreを含む構成とGRU-onlyを比べるもの。能力・計算量を揃えた一般的なアーキテクチャ比較ではない。

C358の結果がどちらでも、次期の階層共有、多軸因子化、局所学習、汎用言語能力がまとめて証明・否定されるわけではない。今回のレビューはC358の閾値・解釈・登録内容を変更しない。

## 3. Auto-Partitionで先に直すべき二つの測り方

対象: [Auto-Partition report](../shared-basis-auto-module-partition-report.md) §5.1–5.3、§11、[C73–C76 addendum](../shared-basis-auto-module-partition-addendum-c73-c76.md)。

### 3.1 射影残差は、学習可能なbasis全体の不足を測っていない

文書は有効重み勾配Gに対して、

$$
P_B=B^\top(BB^\top)^+B,\qquad
R=\frac{\|G-GP_B\|_F^2}{\max(\|G\|_F^2,\epsilon)}
$$

を候補指標としている。

これは、Bを固定してAだけを変えるときに届かない勾配方向を測る。AとBの双方を更新する場合の一次変化は、

$$
\delta W=\delta A\,B+A\,\delta B
$$

となる。共有baseも動かすなら、その変化も加わる。従って、Rが大きいことをそのまま「rank不足」「共有できない」と読むことはできない。

具体的な反例として、

$$
A=\begin{pmatrix}1\\0\end{pmatrix},\quad
B=\begin{pmatrix}1&0\end{pmatrix},\quad
G=\begin{pmatrix}0&1\\0&0\end{pmatrix}
$$

を取る。Rは1だが、Bを負の第2成分方向へ動かすだけで負の勾配方向に進める。rankは1のままでよい。

**修正:** 指標を「basis固定時の勾配残差」と呼び、どの変数を更新可能とした診断か明示する。構造変更の候補を作るなら、全更新可能変数の接空間、optimizer状態、basis回転で回復できるかを含めて比較する。接空間への一致も局所一次の性質であり、学習成功の保証ではない。

### 3.2 同じモデルでも、basisの表し方で勾配cosineが反転する

可逆なQに対して、

$$
A'=AQ,\qquad B'=Q^{-1}B
$$

は同じ有効重みABを表す。しかしbasis勾配は、

$$
g'_B=Q^\top g_B
$$

へ変換されるので、一般のQでは角度が保存されない。

例えば二つの勾配の非ゼロ列が(1,2)と(1,-2)ならcosineは−0.6。Q=diag(10,1)で同じ有効モデルを表し直すと(10,2)と(10,-2)になり、cosineは約+0.923となる。モデルの関数を変えずに「衝突」から「協調」へ分類が変わる。

これは勾配cosineの利用を全否定するものではない。固定したパラメータ化とoptimizerのもとで、更新の競合を観測する用途はある。しかし、その値を座標に依存しない構造的不適合の証拠とすることには問題がある。

**修正:** 固定・正準化した座標で測るか、optimizerと実際の関数変化を基準にする。行直交化はfull-row-rankの場合の可逆な自由度を直交変換へ制限する助けになるが、rank欠損、異なるrank、Adam等の状態変換まで自動解決しない。basisを変換したら、同じoptimizer軌道が保たれるとも仮定しない。

文書§11は重みクラスタリングに対するgauge問題を認識している。この注意を§5の勾配センサーへも適用する必要がある。

### 3.3 rank増加とsplitは、予算の中で比較する

独立したB1、B2は、行方向に連結した共有B=[B1;B2]と、対応するAのゼロpaddingでも表現できる。したがって、予算を指定しない「本質的に共有不可能」という分類は強すぎる。

同じcheckpointから、継続学習、optimizer調整、rank増加、group分割を分岐させ、同じ品質へ達する総費用で比べる。zero paddingを一般のdense kernelで計算すれば、独立方式より無駄が増える可能性もある。検索・試行費用、optimizer state、materialization、再コンパイル、構造移行後の回復学習も数える。

また、basisをcloneしてsplit直後のforwardを保存することと、以後の学習軌道を保存することは違う。共有時の合計勾配と、分割後の個別勾配は異なるため、Adam状態のcloneだけでは同じ軌道にならない。固定rankへのmergeも一般には近似になる。構造変更の直前・直後の一致と、その後の回復学習を別に評価する。

文書が既に定める「内部センサーは候補生成だけ、最終採否はfunctional validation」は維持する。そのうえで、センサーが候補を無作為に出す方式や損失だけを見る方式より有益かを確かめる。

**最初の検証候補:** 同一関数のgauge変換、basis回転だけで回復可能な例、真に予算が足りない例を混ぜた小さい診断集合。誤分割率と不要なrank増加を測る。これは数理診断案であり、新Cの登録ではない。

## 4. 階層型共有・直接計算・異種演算

対象: [次期設計方針](next-generation-fold-design-direction-2026-12-10.md)。

### 4.1 階層構造は残すが、最初から動かさない

共通部分とgroup固有部分、module固有部分を分けることには、全共有と全独立の中間を探れる利点がある。最初の比較は固定した階層で十分であり、学習中の生成・分裂・統合を同時に入れる必要はない。

必要な対照はflat共有、同じ総bytesのrank増加、group割当のshuffle、予算を明示した独立方式。階層だけに都合のよい教師モデルから作った課題は、回復できるかの検査にはなるが、一般的優位性の根拠には弱い。似た課題と似ていない課題、group内の例外を含める。

成長・縮約は、静的構造では実際に困ることが確認されてから追加する。まず定期的な構造探索と固定した配備形を比較すれば、構造適応の価値と常時変更の費用を分けやすい。

### 4.2 「圧縮したまま計算できる」には別の条件が要る

説明用にstateをh=Dzとする。線形演算Wを低次元のTで厳密に置き換えるには、対象範囲で、

$$
WD=DT
$$

が必要となる。これはDの張る部分空間がWの作用で閉じるという条件であり、重みが圧縮できるだけでは導けない。

非線形操作ではさらに強い問題がある。D=(1,-1)の列ベクトル、z=1なら、

$$
\operatorname{ReLU}(Dz)=(1,0)^\top,\qquad
D\operatorname{ReLU}(z)=(1,-1)^\top .
$$

前者はDの張る1次元空間の外へ出る。この反例は「全非線形演算をlatentで行えない」という証明ではない。特定のdecoder・演算を学習する方式や近似には可能性がある。ただし、任意の既存演算を同値なまま移せるとはいえない。

**検証条件:** 同じ入力からの1-step出力だけでなく、複数反復後のtask loss、状態の誤差、routing/stopの判断変化を測る。仮に1-step近似誤差がε、状態更新の局所増幅率がLなら、誤差は概念的に e_next ≤ L e + ε で累積し得る。小さい再構成誤差だけを能力保存の代替にしない。

### 4.3 FFNの代替は、名前でなく実演算を比較する

線形項・非線形項・積による相互作用を組み合わせる方向は比較に値する。ただし、GLU/SwiGLU系列にも二つの投影の要素積が含まれる。[E5] 新名称や「相互作用があること」だけで新規性を主張しない。

最小比較は通常MLP、gated MLP、提案する静的演算の三者でよい。まずroutingを固定し、幅・rank・パラメータ数・実bytes・実時間の交換条件を見る。異種演算の選択を学習するrouterは、静的な混合との差が必要になってから足す。

同じ共有basisが使えても、入力activation、実行点、state revisionが違えば、そのprojection結果まで再利用できるとは限らない。重み共有の利益と計算cacheの利益を別に計上する。

## 5. Multi-Axisの価値と過大評価を避ける比較

対象: [Multi-Axis report](../multi-axis-shared-basis-hypothesis-report.md)。

Task×Stage×Role等の軸ごとに係数を持ち、組合せ固有の大きな行列を減らす発想は明確である。一方、低いcomponent数で表現できる組合せに偏る。必要なcomponentやinteraction residualが組合せ数に比例して増えれば、圧縮上の価値は薄くなる。

component数Kとbasis rank rも分ける。候補形 ΔW=(Σ_k γ_k A_k)B では、Kを増やしても各行列のrank上限はrのままである。Kは組合せ係数の表現力を増やす量で、basisの表現方向を増やす量とは違う。

文書は既に2軸から始め、未学習組合せを保留し、低rankのbiasと撤回条件を明記している。この方針を維持し、以下を追加する。

1. **未学習組合せと未学習の軸値を分ける。** 各Task/Stageの値はTRAINに存在し、組合せだけをhold outする。完全に新しい軸値への汎化は別問題。Stageが内部layerなら通常の学習で全stageを通るため、どの処理点への学習を除外するのかも定義する。データ分割だけを未学習Task×Stageの証拠としない。
2. **oracleの意味を限定する。** §13.3のoracle Task/Stageは表現力の診断として使えるが、通常入力から適切な処理を選べる証拠ではない。stage index等の内部で既知の情報と、正解taskを教える情報を区別する。
3. **弱い対照への勝利を避ける。** held-out組合せ用の独立adapterが未訓練なら、それに勝つだけでは十分でない。加算型・低rank二軸型・共有hypernetwork等の組合せを利用できる対照も置く。
4. **分離しにくい相互作用を含める。** 提案する乗算因子化と同じ形式の教師だけでは、仮定を満たすデータを回復した確認に留まる。例外的な組合せや相互作用の強さを変える。
5. **圧縮と組合せ汎化を別判定にする。** 品質を保ちbytesだけ減れば圧縮として有用だが、組合せ能力の向上とは呼ばない。

有効adapterを全組合せについてcacheすれば、保存時の圧縮利益をresident memoryで失う可能性もある。たとえばFP32、256組合せ、幅4096、rank64では、各A_effだけで合計256 MiBとなる。cacheの上限、miss時の合成時間、optimizer stateまで含めて比較する。これは寸法からの例示計算であり、FOLD実測値ではない。

先行研究ではHyperFormer++がtask、layer、adapter positionを条件に共有hypernetworkでadapterを生成する。[E1] Tensorによるmulti-task共有とLoTRの層間共有因子も近い。[E2,E3] FOLDの差分候補は単なる「多軸」ではなく、反復stateとの契約、構造変更費用、未学習組合せでの実効的な品質・資源改善となる。

## 6. 記憶仮説: 表現方式と忘却方策を分ける

対象: [Context Memory report](../context-memory-kv-replacement-hypothesis-report.md)、[追補](../context-memory-kv-replacement-hypothesis-addendum-2026-09-14.md)、[複数チャンク型MES-KV](multi-chunk-mes-kv-hypothesis-2026-12-11.md)。

### 6.1 現行coreへの「KV置換」は直接の軽量化策ではない

追補§1.1は、対象としていた小型FOLD coreがTransformer型の層別KVを持たないことを訂正している。従ってそのcoreから存在しないKVをdumpする計画には戻さない。Shared KV Basisは比較用Transformer/GQAやKVを持つhybridの研究である。repository内の別LM経路を含め、すべてのFOLD実装がKV-freeだと一般化する意図はない。

weight共有が成功してもactivation/KV共有は別問題となる。offlineに集めたKVの低rank性だけでは、生成時に因果的かつ安価に同じbasisを用意できると示せない。

Context-as-Weights、Operator Bank、Fast-weight Memoryは、同じ状態を異なる座標で表している場合がある。動的に変わる係数を「重み」と呼んでも、sessionごとの実状態量は消えない。表現、更新則、読み出し演算、訂正可能性で比較する。履歴をmemory weightsへ学習する発想にはTitans等の先行例もある。[E9]

### 6.2 複数bank案は、書き込み・淘汰領域の分離として評価する

単一tensorを複数bankへ並べ替えただけで、全slotへ同じglobal softmaxを適用し、同じ更新をするなら、機能は添字の違いに留まる。利益の候補はwrite先、merge対象、evict対象、減衰clock、予約容量の変更にある。

12月11日の提案は既に、同bytes、全bank読出しからの開始、oracleの区別、検索と保存の分離、増設と固定容量の区別を明記する。追加すべき対照は次の三つである。

| 交絡 | 比較条件 | 判別するもの |
| --- | --- | --- |
| 休眠中に減衰しなくなる | flat側にも同じ実効保持期間・選択的保護を与える | bank構造の価値と寿命延長の価値 |
| topicごとに容量を予約する | flat＋予約quota、random partition | 内容に応じた分離の価値 |
| データが均等なときだけ有利 | 均等、90/10偏在、burst、旧topic復帰、新topic大量流入 | 保護の利益と空き容量・新規dropの交換 |

また、readがutilityを増やす実装なら、質問の回数を両方式で揃える。入力に存在するファイル名や文書IDは条件を揃えれば使えるが、データ生成器しか知らない正解topicや未来queryからの割当はoracle診断に限る。

原資料ではRavenにも選択slotだけを更新・減衰する仕組みがあり、休眠保護という直観自体は既存研究と重なる。[E7] Sparse Delta Memoryも疎なread/writeを扱う。[E8] これらの存在は案の棄却理由ではない。何が同じで、何をFOLDで改善したいかを狭く定義する材料である。

### 6.3 MES-KVの数値を条件ごとに読む

一次資料は著者repositoryのcommit bbe9a26c30c46f459f5c7c52c91b59814c5b0caa に固定して確認した。[E10,E11] 以下は著者報告であり、こちらで学習・速度・メモリを独立再現したものではない。

| 原著の値 | 条件・意味 | 避ける解釈 |
| --- | --- | --- |
| 128KでFull 3,072 MBに対して5 MBまたは8 MB | 38M byte-levelモデルの構成別・解析的KV/state容量 | 全peak VRAMが同率で減った |
| 32K prefill 2.62× | 4/12層構成の著者実測 | 全系列長・decode・FOLDでも同倍率 |
| 1Kで16.0 ms対Full 9.7 ms、8Kで143.7 ms対133.3 ms | 同じprefill表では短い系列で逆転 | 常に高速 |
| MQAR-64: 512で100%、2048で94.8%、4096で25% | normalized utility条件の長さ別recall | 任意128K情報を保持 |
| same-key overwriteで低い正答率 | 原著の更新課題で未解決の混合・上書き問題 | slotを分ければ正確な訂正も解決 |

128Kの容量削減は計算上約99.84%/99.74%。これとrecallの94.8%、別条件のLM loss-gap回復率94.8%は異なる指標である。原著ではutility設定やstatic utility floorによってrecallの条件も違う。最良recall、最良LM、最良速度を一つの同条件の成果に束ねない。

KVMもlocal windowと圧縮stateを一つのsoftmaxで読む方式を持つ。[E6] 固定容量、可変容量、block化だけでは新規性の主張にならない。

### 6.4 訂正と撤回は、休眠より優先される

二つのValueを不可逆にmergeした後で、一方だけを撤回するには寄与履歴や原文等の追加情報が必要になる場合がある。bank分割だけでは元の情報を取り戻せない。

同じkeyでもscope/entity/field/revisionが違えば別情報であり、同じ事実の更新が別bankへ入れば旧Valueが残る。休眠中のbankも、明示された訂正・撤回から保護してはいけない。version、tombstone、索引更新、再構築の費用を含める。

生成済み出力を会話履歴へ保存することと、その内容を検証済み事実として保存することを分ける。rollbackはKV本体だけでなくutility、代表key、index、decay clock等にも及び得る。raw archiveを残しても、bounded retrievalが必要箇所を選べなければ回答の正確性は回復しない。

### 6.5 次の最小比較

問いは「同bytes、同じglobal reader、同じ入力・質問列で、因果的なbank割当は、保持期間と保護quotaを揃えたflat管理より干渉を減らすか」とする。

最初はflatと一つの固定分割、flat保護対照、random partitionで十分。learned router、Top-k read、dynamic split、Shared Basisを同時に追加しない。旧情報recallだけでなく新情報drop、誤scope、旧Value、混合Value、撤回後の誤答、占有の偏りを見る。

利益がmatched-TTL flatで説明できれば、より簡単な忘却方策を残す。oracleだけで勝つならroutingは未解決。同bytesで利益が消えるなら、記憶配分の改善は未支持となる。

保持が有望な場合だけ、同じ凍結stateでall-readとTop-k-readを比較する。all-readでも誤る例はTop-kの候補省略以外の問題（保持・表現・reader等）、all-read正解・Top-k誤答は検索省略による問題として分離する。原情報が失われたと断定するには、別途state/provenanceの監査が必要である。内積数の削減を実時間短縮へ読み替えない。

## 7. PC-ALM: 数学的関係は残し、本格統合の優先度を下げる

対象: [PC-ALM × FOLD report](../pcalm-layer-local-credit-hypothesis-report.md)。

### 7.1 保存レポート後の更新

原論文v2は2026-11-11。Appendix G.1に、ResNet-18、MSE、50 epochs、T=96の比較がある。[E12]

| 課題 | BP | PC-ALM |
| --- | ---: | ---: |
| CIFAR-10 accuracy | 90.44 ± 0.28% | 74.18 ± 0.71% |
| Tiny ImageNet Top-1 | 44.93 ± 0.19% | 19.72 ± 0.33% |

深く細いMLPの有望な結果と両立するが、「難しい課題は未検証なので期待できる」だけでは評価できなくなった。FOLDでの失敗を証明する数字ではないものの、実用統合の優先度を下げる根拠となる。

公式ページの1000層という結果も、残差MLPと特定画像課題の範囲であり、言語学習・時間方向creditの実証ではない。[E13] 保存レポートはMSE/CEの差、T=2L、非線形収束、temporal credit、GPU費用を既に留保している。今回の修正はその留保の再掲だけではなく、最新結果と識別不能な診断の扱いである。

### 7.2 一致する点の存在と、そこへ到達することは別

制約を r_m=h_m−f_m(h_prev;θ)=0 と置く。重みを固定した推論問題の可行な停留点では、Lagrange multiplierがBPのadjointに対応するという関係を導ける。微分可能な非線形の場合にも、この停留点での恒等関係と、反復法の収束保証は別である。

有限Tでは、推定activityとdualを使った更新が元のtask lossの正しいgradientになるとは限らない。moduleごとの向き・大きさ、共有先へ集約した勾配、実際のtask lossの改善を測る必要がある。

共有係数の勾配を各使用箇所の寄与から足し合わせられることはchain ruleであり、PC-ALM独自の成果ではない。真の寄与同士が相殺する場合、小さい近似誤差が最終更新を支配し得る。各moduleのcosineだけでは十分でない。

### 7.3 dual/residualを容量不足の検出器と呼ぶには根拠が足りない

feed-forwardモデルでは、rankが不足していても順伝播したactivityは制約を満たす。従って、taskを解けないモデルでも収束したconstraint residualはゼロになり得る。逆に十分な容量でもsolverが不安定ならresidualは残る。

dualは収束時には損失感度を表す。これ自体にBPでは見えない独立した容量情報があるとはいえない。また同じ制約をr'=Srと書けば対応するdualはλ'=S^(-T)λとなるため、normを次元の平方根で割っても尺度不変にはならない。

元文書が「原因判定には使わずshadow ablationする」とした点は正しい。さらに、BPの感度やvalidation lossだけを見る診断を上回る予測力があるかを要求する。残差・dualは当面、最適化とsolverの診断として扱うのが妥当である。

### 7.4 局所性と家庭用GPUでの費用を分ける

M個すべてのmoduleのactivity推論をT回行うなら、総module計算は概ねO(TM)。T=2MならO(M²)となり、同じ形状を通常BPで一巡するO(M)に対して有利とは限らない。専用の並列ハードウェアを想定した通信構造と、単一GPUの実時間は別の評価となる。

activityとdual、残差、局所微分workspace、時間方向の履歴、共有gradientの集約を含めて測る。basisの重みが小さくても、dual/activityの次元は自動的に小さくならない。

再開するなら、小さな線形系の正しさ、限定した公式再現、next-token CEへの移行を順に確かめる。比較相手は通常BPに加えcheckpointed BP。固定品質までの時間、peak VRAM、全RAM、探索予算を含め、実用上のPareto改善が残るときだけ統合を進める。

FOLDの階層共有・演算設計は、PC-ALMが成功しなくても進められる構成にする。

## 8. 出力への影響: 一貫性・多様性・相関を正確に読む

対象: [出力影響レポート](../shared-basis-runtime-output-impact-report.md)。

同じ知識を共有していれば言い換えに安定する可能性がある一方、複数taskが同じ誤りを共有する可能性もある。文書は両方を認識しており、評価軸として残す価値がある。

追加すべき点は、**一貫性と正確性を同時に測ること**。言い換えに同じ誤答を返すモデルは、一致率だけなら高い。正解付きの一致率、否定・条件反転で答えを変えるべき対、calibrationを併記する。

出力多様性は自由記述での適切な多様性と、正解が一つの課題での不要な揺れを分ける。lexical diversityの減少だけで共有過多と判断しない。

失敗相関は共通の難易度や訓練データでも生じる。単なる P(B fails | A fails) の大きさからbasis原因を同定せず、難易度を揃えたpaired比較、basis更新前後、basis凍結でmodule係数だけを更新する対照を見る。

basisを更新すれば全使用先に影響し得るため、version互換性と他taskへの影響確認は維持する。ただし「basis凍結＋一部係数更新」でも、ほかの共通重みやrouterを同時更新していれば影響が局所化されたとはいえない。

## 9. 先行研究との差分を狭く置く

| 方向 | 確認した近接研究 | FOLDで別途示すべきもの |
| --- | --- | --- |
| 複数軸からadapter生成 | HyperFormer++ [E1] | state/反復との統合、未学習組合せ、総資源の改善 |
| 多層・多taskの因子共有 | Tensor multi-task learning、LoTR [E2,E3] | FOLDの制約下での学習・実行の利益 |
| gradient conflictから共有を分割 | Recon [E4] | gauge・optimizerを跨ぐ診断の妥当性、探索費用込みの利益 |
| 積を含むFFN | GLU variants [E5] | gated MLPに対する具体的な演算上の差 |
| 圧縮state＋local window | KVM [E6] | 訂正・撤回・scopeを含む同予算での機能 |
| 非選択記憶を保護する疎な更新 | Raven、Sparse Delta Memory [E7,E8] | 複数bank独自の寄与、検索費用、更新意味論 |
| 履歴をmemory weightsへ学習 | Titans [E9] | 容量・衝突・訂正・実行費用の優位性 |
| 深さ方向の局所credit | PC-ALM [E12,E13] | 有限Tの言語学習と総学習費用 |

これは網羅的な新規性・特許調査ではない。既存研究に似ることは利用価値を否定しない。FOLDの目的は新しい名称を増やすことではなく、対象品質を低い総費用で達成することにある。

## 10. 次に使える検証の順序と中止条件

以下は**未登録の提案**。閾値・seed・data・実行時間は、採用する問いを決めた後に事前登録する。現在のC358へ追加しない。

| 順序 | 独立した問い | 主な対照 | 継続条件 | その案を縮小する条件 |
| --- | --- | --- | --- | --- |
| 1 | 構造診断は表し方に頑健か | 同一関数のgauge変換、basis回転、optimizer調整 | 有益な介入を安価に予測 | 同一関数で誤分割、無作為候補との差なし |
| 2A | 固定階層共有に価値があるか | flat、同予算rank増加、group shuffle | 同品質の総資源改善または同資源の品質改善 | 特定の都合のよい教師にしか利益なし |
| 2B | bank分離は保持に寄与するか | flat＋matched TTL/保護quota、random partition | 干渉減少と訂正・新規保持の両立 | 寿命調整だけで説明、oracleだけ、同bytesで消失 |
| 2C | 提案演算に独立した価値があるか | MLP、gated MLP、静的混合 | 同品質までの費用改善 | 名称以外に差なし、gate/router費用で相殺 |
| 3 | 2軸因子化は組合せへ一般化するか | 加算・低rank・共有hypernetwork対照 | 強い対照にも利益 | 未訓練専用adapterへの勝利だけ |
| 4 | 成長・分化・縮約は固定構造を上回るか | 静的構造、定期探索、固定予算 | 移行と探索を含む利益 | 構造変更の回復費用で相殺 |
| 別枠 | PC-ALMが実用学習費用を改善するか | BP、checkpointed BP | CE品質と資源のPareto改善 | 有限T・探索上限内で利益なし |

2A–2Cは同時に学習へ投入するという意味ではなく、独立に選べる候補である。主経路の一本化に必要な実言語の基準も先に定める。

[Standalone LM milestone proposal](standalone-language-model-milestone-proposal.md) は、実言語のheld-out loss、生成、保存・再開、FOLD固有機構のablationを接続する案を既に持つ。ただしこれはDRAFTであり、古い実験状態も含む。今回のレビューを根拠に正式採用へ変更しない。研究の出口を考える材料として、細かなsynthetic改善だけで終わらせない基準を用意する価値がある。

## 11. 反例の確認・レビュー範囲・引き継ぎ

今回確認した数理反例の値:

- basis固定射影残差 R=1 でも、rank1のままbasis更新で負の勾配方向へ進める。
- 同じ有効重みを保つ変換により、共有勾配cosineが−0.6から約+0.923076923へ変わる。
- ReLU(Dz)=(1,0)、D ReLU(z)=(1,−1)となる直接計算の反例。

小さい算術確認を行った。これらはFOLDの学習実験・性能測定・C系列の結果ではない。

共有基底・記憶・局所学習の三領域を分担してレビューし、統合時に一次資料と保存文書を照合した。既存source、accepted log、preregistration、launcher、正式handoffは変更していない。本書だけを追加する。C358の結果取得・正式判定は別工程として残る。

### 内部資料

レビューsnapshotの固定参照は [main 5eca41e](https://github.com/akakishi04/fold/tree/5eca41e1c69d19323c29b39f4c317924d1094132)。個別資料は本文中の相対リンクを参照。原レポートを遡って修正せず、今回の評価を独立した追補として保存した。

### 外部一次資料

- **E1** Karimi Mahabadi et al., Parameter-efficient Multi-task Fine-tuning for Transformers via Shared Hypernetworks, ACL 2021. [本文・書誌](https://aclanthology.org/2021.acl-long.47/)。
- **E2** Yang and Hospedales, Deep Multi-task Representation Learning: A Tensor Factorisation Approach. [arXiv:1605.06391](https://arxiv.org/abs/1605.06391)。
- **E3** Bershatsky et al., LoTR: Low Tensor Rank Weight Adaptation. [arXiv:2402.01376](https://arxiv.org/abs/2402.01376)。
- **E4** Shi et al., Recon: Reducing Conflicting Gradients from the Root for Multi-Task Learning. [arXiv:2302.11289](https://arxiv.org/abs/2302.11289)。
- **E5** Shazeer, GLU Variants Improve Transformer. [arXiv:2002.05202](https://arxiv.org/abs/2002.05202)。
- **E6** Goldstein, Singhal and Cheah, Key-Value Means, v5. [本文 §3.1–3.2](https://arxiv.org/html/2605.09877v5)。
- **E7** Raven authors, official implementation/README. [goombalab/raven](https://github.com/goombalab/raven)。選択slotだけのupdate/decayについて確認。性能の独立再現はしていない。
- **E8** Cabannes et al., Sparse Delta Memory, v2. [arXiv:2607.07386](https://arxiv.org/abs/2607.07386v2)。
- **E9** Behrouz et al., Titans: Learning to Memorize at Test Time. [arXiv:2501.00663](https://arxiv.org/abs/2501.00663)。
- **E10** mikan-919, MES-KV official README, commit bbe9a26c30c46f459f5c7c52c91b59814c5b0caa. [固定README](https://github.com/mikan-919/galois/blob/bbe9a26c30c46f459f5c7c52c91b59814c5b0caa/README.md)。blob 0832bacff7109d0390ba8d8b48d7c9b059208561。
- **E11** 同原著TeX、同commit. [固定本文](https://github.com/mikan-919/galois/blob/bbe9a26c30c46f459f5c7c52c91b59814c5b0caa/paper/mes_kv.tex)。blob 1b795522e5b09c07a3a64170565d2b0bd9a7e08c。Table 1–4とutilityの限界を照合。
- **E12** Seely and Gould, Augmented Lagrangian Predictive Coding, v2, 2026-11-11. [本文 Appendix G.1 / I](https://arxiv.org/html/2605.31022v2)。
- **E13** Sakana AI, PC-ALM official explanation. [公式解説](https://pub.sakana.ai/pc-alm/)、[公式実装](https://github.com/SakanaAI/pc-alm)。

取得日は2026-12-11。MES-KVはweb readerで取得できなかったためGitHub connectorから固定revisionのREADME/TeXを確認した。取得経路の失敗を原資料の不存在とは扱っていない。

