# FOLD — 独自の計算原理による汎用推論アーキテクチャの研究

**最終構想の第一候補はv0.5です。設計仮説、既存の参照コード、学習済み能力、実測結果を分けて扱います。今回の文書更新は完成モデルや性能の実証を意味しません。**

現在の研究・実行状態は [実験台帳](docs/experiment-ledger-and-handoff.md) を参照してください。

[確認履歴を使った転用の停止と再開](docs/stream-transfer-after-c371.md)を5件の開発評価で調べました。
急な変化には履歴が役立ちました。部分的な変化では、学習したFOLDは同じ位置を確認して転用を
続ける対照を3初期値とも下回りました。同じ表の対角に訂正を伝えると、32操作の全段正解は
46,080系列中210系列増えましたが、対角の連動を崩すと45系列減りました。標準設定は維持し、
C372は未登録です。

[追加確認の価値を学ぶ比較](docs/check-value-after-c371.md)を完了しました。
確認回数をそろえると、どの問題で確認するかを学ぶ効果がありました。問題内の確認先を
学ぶ効果は安定しませんでした。[1表につき1回判断する比較用実装](fold_lm/v05_benchmarks/check_compact.py)
では、例外が同じ記号に共通する条件を除くと、確認の間接的な利益は6初期値とも負でした。
標準設定は維持し、C372は未登録です。

[観測からの共有状態形成と、仮の修正を撤回する条件](docs/formation-transfer-after-c371.md)を調べました。
新しい学習表と初期値6通りでの追試は、固定77.62%、配置付きFOLD 81.74%、Dense 81.77%、
手製特徴FOLD 82.65%でした。観測間の対応を使う効果があり、FOLD固有の優位は確認できません。
別の手製規則の評価では、[修正先を1件確認して矛盾時に撤回](fold_lm/v05_benchmarks/formation_recheck.py)すると、
無作為確認より14,358問で12問増えました。比較用に残し、標準設定は維持します。C372は未登録です。

[未観測の組への転移と連続計算](docs/unseen-transfer-after-c371.md)を評価しました。
初期予測と手製の関係特徴を用いた変換合成96表の追試で、未観測42,240マスの正解率は
固定予測76.96%、FOLD 82.19%、Dense 82.24%でした。FOLD固有の優位は再現しませんでした。
表共通の計算を1回にまとめる[参照実装](fold_lm/v05_benchmarks/unseen_reuse.py)を追加しました。
関係の集計を事前に与えない比較は上記で評価しました。

[反例を受けた計算の修正と観測の再利用](docs/revision-after-c371.md)を評価しました。
誤りの範囲が不明なまま1区画だけを直すと、別区画の例外で6,144系列中504系列を誤りました。
別の実験で、[直接観測を版別に保持](fold_lm/v05_benchmarks/scoped_evidence.py)すると
9,216系列が全段一致し、毎回確認し直す場合より確認数が77.7%減りました。
正しい版情報を外部から与えた合成課題です。未観測の組への転移は上記で評価しました。
C372は未登録で、実機操作はありません。

[2つの記憶の選択更新と未知の組の評価](docs/selective-update-after-c371.md)を完了しました。
64操作の混合列で、自分の予測を再符号化するとFOLDの完全一致は47/1,536から1,536/1,536になりました。
DenseとSharedも全件一致しました。一方で、学習時に伏せた値の組はFOLDで22/288正解でした。
別の手製の等式探索は変換合成の72表で71正解・1保留。見えない例外の検出に限界があり、
その後の修正を上記の開発評価で調べました。

[C371後の保持・更新の開発評価](docs/carry-response-after-c371.md)を終えました。
3操作で学習したFOLDコアの64操作での完全一致は、元方式で194/3,072系列でした。
保持中は状態を変えず、全面上書き時は旧状態を切り離すと、同じ重みで3,072/3,072系列に改善しました。
命令は外部から指定しており、DenseとSharedも同じ変更で全件一致しました。
この結果を受けて、旧状態の一部を利用する更新を上記で評価しました。

[C371後の計算方向の開発評価](docs/decision-direction-after-c371.md)を終え、
[判断専用の参照実装](fold_lm/v05_benchmarks/positive_decision_reference.py)を追加しました。
最後から答えが確定するまで計算する方式は8,640問で全段厳密計算の1位と3ビットに全件一致し、
同じ4判断を返す順方向より総時間が61.3%短くなりました。先頭の情報が必要な中継条件では17.1%遅くなりました。
方向を選ぶ学習の優位は未確認です。C372は未登録で、実機での操作はありません。

[先行する学習型再計算の開発評価](docs/replay-value-development-after-c371.md)で、解き直す価値を学習し、未知の配線で442,368問を評価しました。
同じ入力でのC371方式に比べ、平均判断損失は52.58%低下し、再計算は24.70%減りました。
1位の不一致が5問から9問に増え、判定込みでの高速化も確認できませんでした。
この方式の実機試行は見送ります。C372は未登録です。

[前段の判断損失による比較](docs/formation-decision-after-c371.md)で、5項の補正式の探索を終了しました。

[C371後の開発評価](docs/formation-development-after-c371.md)で、補正式を訓練例から組み立てて別の配線に適用しました。
主対象864件の平均誤差は補正前から65.48%減りました。固定5項を上回ったのは3 seed中1つで、
厳密計算より時間もかかりました。この方式での実機試行は見送ります。

[C371の結果と系列総括](docs/experiment-ledger-addendum-c371-acceptance.md)を **ACCEPTED VALID DIAGNOSTIC COMPLETE** として受理しました。
主比較4,752件で追加154件を解き直し、個別判断の不一致が20件から0件になりました。
11条件中9条件で改善と反復費用の優位が両立しました。手製の分岐の比較を終了しました。

[C370の選択的再計算の結果](docs/experiment-ledger-addendum-c370-acceptance.md)を **ACCEPTED VALID DIAGNOSTIC COMPLETE** として受理しました。
主比較4,752件のうち213件を解き直し、厳密計算と1位が異なる課題は12件から0件に減りました。
個別ビットの不一致は26件中24件が残りました。計画を繰り返し使用する場合は12条件で時間の優位を確認しました。

[C369の結果と選択・費用の集計](docs/experiment-ledger-addendum-c369-acceptance.md)を **ACCEPTED VALID DIAGNOSTIC COMPLETE** として受理しました。
主比較4,752課題で補正により1位の不一致が56件から5件へ減少し、3 seedとも確率損失が減りました。
僅差の210課題に5件が含まれました。ビット別判断では見落としが残るため、両者を分けて検証します。

[C368の結果と費用・誤差表](docs/experiment-ledger-addendum-c368-acceptance.md)を **ACCEPTED VALID DIAGNOSTIC COMPLETE** として受理しました。
補正の積形式は従来の対数版と許容差内で一致し、反復利用時に12条件中11条件で従来版と最安厳密方式の両方を下回りました。
n=16のring_chordは候補外です。次は選択の食い違いとその損失を測ります。

[C367の結果と費用・誤差表](docs/experiment-ledger-addendum-c367-acceptance.md)を **ACCEPTED VALID DIAGNOSTIC COMPLETE** として受理しました。
同じ計画を64回・1,024回使う想定では、調べたn=8・12・16・24の全構造で孤立辺近似が最安の厳密方式を下回りました。
隣接辺と閉路の補正は全45区分で誤差を減らしましたが、全seedで費用も下回る条件はありませんでした。方式採用と学習は保留です。

C350は有効なnegativeとして受理済みです。2026-12-09の方針見直しで未実行C351を保留し、
[初回の検証基盤資格確認を受理](docs/verification-baseline-readiness.md)しました。
C352の凍結モデルによる文字列→訂正可能な記憶の接続は、限定した登録範囲で **ACCEPTED PASS** として受理しました。主評価1,440/1,440経路、original6ストレス評価360/360経路が完全一致です。
[受理記録と参照契約](docs/experiment-ledger-addendum-c352-acceptance.md)を残して、このpilotを終了しました。
[C353：記憶sessionの保存・別プロセス復元](docs/experiment-ledger-addendum-c353-acceptance.md)も、Windows native実行と独立した結果照合を終え、限定した保存・復元の一致性について **ACCEPTED PASS** として受理しました。9,000/9,000復元ケースで現在状態と残りの操作が一致し、復元時のモデル推論は全5系統で0回でした。実装は実験用の参照APIとして保持し、この検証を終了します。[127件の現在テストと受理証拠](docs/verification-baseline-readiness.md#c353-accepted-consumer)を記録しています。Gate Fは未通過のままです。
[C354：文章から記憶操作を選ぶ学習器](docs/experiment-ledger-addendum-c354-acceptance.md)は **ACCEPTED VALID NEGATIVE** として受理しました。学習用は全seedで64/64ですが、未学習の組合せは合計314/320、記憶操作の全経路一致は1,350/1,800でした。NOOPであるべき指示への誤った更新提案も30回あり、この5分類器を操作決定に採用せず、明示的な型付き操作を参照経路として保持します。この検証の終了は開発全体の停止を意味しません。
[C355：実行意図と操作種類を分ける比較](docs/experiment-ledger-addendum-c355-acceptance.md)は **ACCEPTED VALID NEGATIVE** です。分離方式は既知の文型を組み替えた評価で318/320件、新しい文型で409/640件正答でした。新しい文型での5クラス平均は61.500%で、同じ追加教師情報を与えた対照の63.625%を下回り、記憶操作が不要な480件中168件で誤った操作を提案しました。[承認付きの記憶操作](docs/confirmed-memory-commands.md)を実験用APIに追加しました。モデルの提案と、記憶を変更する権限を分けて扱います。
[C356：学習文の入れ替え](docs/experiment-ledger-addendum-c356-acceptance.md)は **ACCEPTED VALID NEGATIVE** です。未知の文型での誤提案は106件から68件に減りましたが、必要な操作の正答も93件から87件に減りました。既知の組み合わせの正答は312件から291件に低下しました。記憶変更には引き続き独立した承認が必要です。
[C357：同じ学習量で語句と文型の組み合わせを増やす比較](docs/experiment-ledger-addendum-c357-acceptance.md)は、R1の正常完了と独立した結果確認を経て **ACCEPTED VALID NEGATIVE** として受理しました。両方の学習文を残すと既知の組み合わせは318/320正答まで改善しましたが、新しい文型での正しい操作は58/160で、対照の61件・64件を下回りました。合格条件は5つ中2つです。事前登録どおり、この学習文の割り当て比較を終了し、[次の言語理解評価の設計](docs/command-understanding-evaluation-after-c357.md)をまとめました。初回R0は無効な実行として履歴に保持します。
[C358：未知の指示文で反復コアの効果を調べる比較](docs/experiment-ledger-addendum-c358-acceptance.md)を **ACCEPTED VALID NEGATIVE** として受理しました。実行は正常に完了し、221件の検査と独立した公開証拠の監査が通りました。主指標はコア付き47.04%、GRUのみ52.19%で、固定した6条件はすべて未達でした。コア付きの1試行は訓練条件も未達のため、一般的なアーキテクチャの優劣やShared Basisの成否には広げません。この登録比較を終了し、[実言語を学ぶ土台と固定構造比較の設計](docs/research-direction-after-c358.md)に基づくC359へ進みます。型付き・独立承認付きの記憶操作を保持し、Gate Fは未通過です。[受理の監査記録](docs/verification-baseline-readiness.md#c358-accepted-consumer)を参照してください。

[C359：実言語の次byte予測を学ぶ基準モデル](docs/experiment-ledger-addendum-c359-acceptance.md)を **ACCEPTED PASS** として受理しました。3試行すべてが学習条件を満たし、TESTの平均byte損失は1.974752、学習用文章だけの出現頻度基準3.239801から39.05%改善しました。115件の現在テスト、7つの実行プロセス、独立した公開証拠の監査3件が通りました。短い英語記事抜粋での基準モデル成立を示す結果で、FOLDコアやShared Basisの優位性を示すものではありません。C359を終了し、[次の固定コア比較と容量対照の設計](docs/research-direction-after-c359.md)を進めます。C360の比較結果は以下に記録しています。
[C360：次byte予測で固定FOLDコアを比較](docs/experiment-ledger-addendum-c360-acceptance.md)を **ACCEPTED VALID NEGATIVE** として受理しました。実行は正常で、156件の現在テストと7つの子プロセスが通りました。平均byte損失は通常GRU64が2.088841、コア付きが2.021052、容量対照GRU88が2.025639です。コア付きは通常GRUより3.2453%良いものの、容量対照への改善は0.2265%で、事前の1%条件には届きません。4条件のうち3条件を満たし、この固定比較を終了します。平均の学習更新時間はコア付き46.55秒、容量対照36.20秒で、今回のCPU計測では28.61%長くなりました。GRUの基準モデルと完全な実験証拠を保持し、このコア構成を標準経路に採用しません。[受理監査](docs/verification-baseline-readiness.md#c360-accepted-consumer--2026-12-12)を記録しています。

[C361：保存済みモデルのCPU64／CPU32／GPU32比較](docs/experiment-ledger-addendum-c361-acceptance.md)は、R2の実測と独立した公開証拠の監査を終え、限定した数値互換性について **ACCEPTED PASS** として受理しました。113件の現在テスト、36測定job、81数値比較が完了しました。元のCPU64実装と新CPU64実装の差、同一経路内の再評価差は0で、float32経路間を含む最大logit絶対差は8.4758e-5、最大値を取る出力IDが変わった位置は0です。GPU32の反復評価はCPU32に対してarm別のpaired中央値で約3.79〜4.49倍速い一方、準備を含む最初の全評価完了までの中央値はCPU32の方が短い結果でした。R0/R1の無効試行を履歴に残し、この精度・実行費用の比較を終了します。[受理監査](docs/verification-baseline-readiness.md#c361-accepted-consumer--2026-12-12)を記録しています。GPU学習、FOLDコアの品質優位性、Gate Fは認定していません。

[C360後の研究判断](docs/research-direction-after-c360.md)で準備した[CPU float64→CPU float32→GPU float32の比較設計](docs/runtime-precision-bridge-design-after-c360.md)は、C361として実測を完了しました。[C361後の研究判断](docs/research-direction-after-c361.md)として、この比較を終了し、[凍結推論の参照契約](docs/c361-frozen-runtime-reference.md)を統合しました。CPU64参照を保持し、測った小規模処理の初回全評価にはCPU32、同じ形状でモデルと入力を保持する反復評価にはGPU32を明示的に選ぶ方針です。API・入力/stateの意味・費用計測の範囲を固定し、次のconsumerが参照できます。[自己形成型可変多次元構想](https://github.com/akakishi04/fold/blob/8d18d1877a54baef6797b5bdb27f8819b6381ec3/docs/proposals/self-forming-variable-dimensional-architecture-2026-12-12.md)は将来の研究方向として保持し、具体的な機構や性能を確定しません。

[C362：共有基底を因果byte学習へ接続するpilot](docs/experiment-ledger-addendum-c362-acceptance.md)を **ACCEPTED PASS** として受理しました。新規6モデルの各512更新、56件の現在検査、保存結果の独立検証と公開証拠の監査が完了しました。全parameterは108675から96899へ10.84%減り、既知DEVの平均byte損失はdense1.887491に対しShared1.894397、悪化0.366%で事前の1%以内条件を満たしました。全seedで損失は小さく増えており、学習速度改善も示していません。これは既知データ上の容量と品質の交換条件で、未見品質やGate Fの認定ではありません。この固定pilotを閉じ、同じ保存済みFINALモデルの未評価記事での結果をC363で確認しました。

[C363：同じFINAL6モデルの未評価TEST28記事での比較](docs/experiment-ledger-addendum-c363-acceptance.md)を **ACCEPTED PASS** として受理しました。54件の現在検査、保存結果の検証、独立した公開証拠の監査が通りました。平均byte損失はdense1.940110、Shared1.955538で、増加0.795%は事前の1%以内条件を満たします。ただし全seedで損失は増え、3つ目は単独で1.050%増、seed平均では28記事中26記事でSharedの損失が高くなりました。約10.84%のparameter削減との交換条件を確認した限定的な結果です。C362–C363の固定比較を終了し、[保存済みモデルを再利用する型付き読込・文章評価API](docs/c362-c363-learned-byte-reference.md)を実装しました。作者側の人工データ検査26件と、修正版の公開sourceを再取得した独立レビュー2件が通り、参照APIとして統合済みです。新APIでのnative品質・性能は未測定です。Sharedの標準採用やGate Fの認定は行いません。この参照統合による追加native実行はありません。[最新の状態](docs/experiment-ledger-and-handoff.md)を参照してください。

[C364の局所演算子比較](docs/experiment-ledger-addendum-c364-acceptance.md)は **ACCEPTED VALID NEGATIVE**、続く[C365の保存データ診断](docs/experiment-ledger-addendum-c365-acceptance.md)は **ACCEPTED VALID DIAGNOSTIC COMPLETE** として受理しました。C365では3,840軌跡・8,448局所計算を解析し、単独変数の誤差を補正すると両系統の全30区分で周辺確率の条件を満たしました。一方、最後の局所計算を完全に補正しても深い計算にはlogZの誤差が残り、全区分を通る補正はありません。診断を閉じ、各段の全体スケールを扱う構造化演算の比較へ進みました。厳密計算を参照として保持し、Gate Fは未通過です。現在の実行状態は[台帳](docs/experiment-ledger-and-handoff.md)を参照してください。

[C366の固定演算比較](docs/experiment-ledger-addendum-c366-acceptance.md)を **ACCEPTED PASS** として受理しました。新しい5,760課題で両候補が精度30区分、費用3シードをすべて通過しました。[事前順位](docs/c366-positive-transfer-preregistration.md)に従い、ring_chords の比較対象に `cluster1` を選びます。ほかの2構造は厳密計算です。3構造を含む課題全体で、登録した厳密計算に対する100万件換算の推定時間は17.92～26.04%減りました。学習と自己形成は今回の評価範囲外です。[台帳](docs/experiment-ledger-and-handoff.md)を参照してください。

[C366後の比較用実装と検証](docs/positive-transfer-reference-after-c366.md)では、選択した近似を明示的に呼べるようにし、同じ構造を利用する厳密計算を追加しました。開発用432課題で、厳密計算も構造に合わせると近似による時間短縮は確認できませんでした。今後の学習方式の評価にこの厳密計算も使います。実機でのC366の判定と、開発用の予備測定を分けて記録しています。

[接続の異なる20構造への転用を開発用データで調べました](docs/topology-transfer-development.md)。補正の重みを2個学習すると、全体の重みの総和を表すlogZの誤差は減り、各変数の確率誤差は増えました。追加診断では全状態に共通するずれだけを補正し、固定方式の周辺確率を維持できました。ただし、接続と内部構造を同時に変えた条件では最大logZ誤差が増えています。この開発用入力の再実行は不要です。

[Windowsでの再現と、新しい20構造での開発比較](docs/topology-windows-and-split-scale.md)をまとめました。Windowsでは従来の2係数学習に、構造を利用する厳密計算の1.76倍の時間がかかりました。作者側で総量と状態間の比率を別々に学習すると、比率の学習で三角形の新構造の周辺確率誤差が平均13.01%減りました。既知の四角形へ同じ係数を移すと悪化しました。この規模では厳密計算を維持し、次に規模と結合の複雑さによる費用の変化を調べます。

判断の根拠は [C350後の研究方針](docs/research-direction-after-c350.md) にまとめています。

**第一目的は、独自の計算原理を備えた汎用推論アーキテクチャの開発です。** 最終的な実用規模の参照として一般的な12B（約120億パラメータ）級モデルを想定します。ただしFOLD自体の厳密なパラメータ数、12B級との能力同等性、総容量の固定上限は未決定です。現行の単一16GB VRAM・64GB RAMのPCで実用的な推論を行えることを重視し、研究・学習は段階的に規模を上げます。圧縮とShared Basisは重要な手段ですが、主目的そのものではありません。既存モデルは教材・材料・比較対象に使えますが、その内部構造を完成形の制約にはしません。詳細は[研究目的・12B級の規模基準](docs/research-objective-and-12b-scale-2026-12-13.md)を参照してください。

現在の本命は、**共有状態更新コア＋圧縮した処理部品群＋制御器＋訂正可能な記憶**です。処理の多様性は低ビットの部品、深さは再利用で確保し、会話で増える情報は重みとは別に扱います。

制御器は部品や反復を選ぶだけでなく、「答える・追加計算する・調べる・観測する・質問する」を選ぶ設計です。分かる範囲を答え、不明点と有用な追加情報を具体化し、不要な聞き返しを抑える能力を目指します。

長文実行では、**初回入力は新規部分を一度処理し、継続turnではcommit済みhistoryをraw promptとして再prefillしない**persistent sessionを正規形にします。decode時は固定local contextとbounded memory readsだけをactive working setにし、履歴総長に比例するfull replay/full scanを標準経路から外します。

Visionでは、画像全体を巨大なpatch列のまま重いCoreへ渡さず、**Vision Encoder → bounded Visual Slots → Working State**を正規候補にします。元画像はRaw Visual Evidenceとして別保持し、細部が必要な場合は`OBSERVE(region, resolution)`で選択的に再観測します。同じ画像はpersistent visual cacheで再利用し、Visionをinformation acquisitionの一部として扱います。

## 設計を読む

| 文書 | 役割 |
|---|---|
| [architecture-v0.5.md](docs/architecture-v0.5.md) | 最終構想。状態更新コア、圧縮部品、可変長入出力、記憶、柔軟な学習方法、総費用での評価 |
| [theory-v0.5.md](docs/theory-v0.5.md) | v0.5を実装へ落とす理論仕様。二重時間軸、状態更新式、圧縮表現、反復誤差、行動価値、学習対象 |
| [long-context-runtime-v0.5.md](docs/long-context-runtime-v0.5.md) | 長文速度の正規契約。persistent session、prefix再処理禁止、bounded memory read、TTFT/decode scaling |
| [vision-runtime-v0.5.md](docs/vision-runtime-v0.5.md) | Vision正規設計。Frozen Encoder導入、Visual Resampler、raw evidence、region再観測、visual cache、Gate H |
| [development-roadmap-v0.5.md](docs/development-roadmap-v0.5.md) | V5-A〜Iの実装順序、各Gate、比較対象、manifest、Codex作業規約 |
| [information-acquisition.md](docs/information-acquisition.md) | 不確実性、不足情報、部分回答、検索・観測・質問、権限境界、学習と評価 |
| [architecture-v0.4.md](docs/architecture-v0.4.md) | Gate 1の層別共有比較候補。最終形そのものではない |
| [architecture-v0.3.md](docs/architecture-v0.3.md) | 構造推論、検索、仮説、予算、再利用の詳細 |
| [architecture-v0.2.md](docs/architecture-v0.2.md) | FOLD-R記憶、H0/H1/H2、Capability Contract |
| [theory.md](docs/theory.md) | v0.1のSchur補完の数学背景 |
| [distribution-status.md](docs/distribution-status.md) | ファイルの所在と過去の配布記録。所在確認と実行検証は別 |
| [local-training.md](docs/local-training.md) | 既存の小型LM学習手順。v0.5の学習実装ではない |
| [reasoning-guide.md](docs/reasoning-guide.md) | 既存の部品/全体デモの手順 |
| [reasoning-plan.md](docs/reasoning-plan.md) / [research-plan.md](docs/research-plan.md) | 推論系R系列と記憶系P系列。最終構想の一括完了を示さない |
| [reasoning-validation.md](results/reasoning-validation.md) | 過去の検証範囲。今回の再実行結果ではない |
| [c361-frozen-runtime-reference.md](docs/c361-frozen-runtime-reference.md) | 実測済みCPU64/CPU32/GPU32のAPI、凍結state、入力、精度・資源計測の範囲 |
| [research-direction-after-c361.md](docs/research-direction-after-c361.md) | 精度比較の終了、初回と反復推論の使い分け、次の研究を選ぶ条件 |
| [tokenizer-research-scope-2026-12-13.md](docs/tokenizer-research-scope-2026-12-13.md) | 初期構想からの独自トークナイザー研究：分割・語彙・Embedding・出力層・可変長I/Oと設計未確定事項 |
| [計算構造の形成と演算への定着（検討案）](docs/proposals/computation-formation-and-consolidation-2026-12-13.md) | 状態・演算・形成・定着の暫定定義と、未見の周辺構造で局所演算を検証する最小課題。方式の採用・実証は未了 |
| [c362-c363-learned-byte-reference.md](docs/c362-c363-learned-byte-reference.md) | 受理済みFINALモデルの型付き読込、同じownerを再利用する文章評価API、入力と計測の契約 |
| [research-direction-after-c363.md](docs/research-direction-after-c363.md) | 固定圧縮比較の終了、今回の実装、共有と独立低rankを区別する次の研究課題 |

最終方針はv0.5を優先します。v0.5を実装する場合は、`theory-v0.5.md`で数理境界、`long-context-runtime-v0.5.md`で長文sessionの実行境界、Vision作業では`vision-runtime-v0.5.md`で視覚証拠と再観測の境界を確認し、`development-roadmap-v0.5.md`で対象段階とGateを決めてから作業します。v0.4の比較条件を、全方式をゼロから共同学習する義務や、最終構造を固定する規則として再適用しません。FOLD-Rの数値保証・scope・訂正の意味論は維持します。

## 設計とコードの区別

更新前のコミット`2db60499bce1ee65834c5d798543e76d6f4f6f9d`のGit treeを確認すると、以前「ローカルZIPのみ」と記載していたLM・探索系のファイルもリポジトリ内にあります。古い配布表を現在状態として扱わないでください。

| 対象 | 所在と今回の確認範囲 |
|---|---|
| v0.1参照カーネル | `fold_memory.py`, `demo.py`, `tests/`。コード変更なし |
| 応答capsule | `fold_lm/capsule.py`。既存ファイル |
| 既存LM関連 | `fold_lm/model.py`, `data.py`, `runner.py`, `cli.py`。所在確認のみ |
| 既存構造推論関連 | `fold_reasoning/index.py`, `core.py`, `demo.py`。所在確認のみ |
| v0.4の共有比較 | 設計文書。今回の更新で比較実装は追加していない |
| v0.5 / 理論 / 長文runtime / Vision / ロードマップ / 不足情報取得 | 設計文書。モデル本体の実装・学習・性能検証とは別 |

ファイルがあることだけで、完成・正常動作・学習済みとは扱いません。設計文書の更新だけではコード・データ・重み・過去の実験結果は変更されません。

## 既存の部品を実行する例

Windows PowerShell、`asobiba/fold`から。以下は既存手順であり、今回の文書更新時の実行ログではありません。

```powershell
py -m venv .venv
$python = ".\.venv\Scripts\python.exe"
& $python -m pip install torch==2.10.0 --index-url https://download.pytorch.org/whl/cpu
& $python -m pip install -r requirements-reasoning.txt
& $python -m fold_reasoning.components_demo
& $python -m unittest discover -s tests_reasoning -p test_components.py -v
```

CPU用の例です。既に同じ仮想環境がある場合は再作成不要です。CUDA環境へ適用する際は、既存環境と[学習手順](docs/local-training.md)を確認してください。過去の環境・検証記録を、現在の実機で再検証済みとは読み替えません。

## データはGit管理しない

`data/`, `datasets/`, `runs/`, `indices/`, `program_cache/`, `checkpoints/`, `outputs/`, `.cache/`, モデル重みを除外します。空ディレクトリはGitが保持しないため、必要なコマンドが作成します。

```powershell
git check-ignore -v data/raw/private.jsonl runs/reasoning/report.json indices/local.bin program_cache/local.json
```

`.gitignore`は既に追跡済みのファイルを追跡解除するものではありません。設計文書の更新へユーザーコーパスや学習重みは追加しません。

## v0.1カーネル

既存の実行方法を維持します。

```powershell
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python demo.py --seed 20260909 --trials 100
```

既存テストとbaselineは変更していません。数値カーネルや限定課題の結果を、一般的な言語・推論・自己認識能力や既存LLMへの優位性の証明とは扱いません。
