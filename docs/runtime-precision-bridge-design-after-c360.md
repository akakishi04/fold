# C360後の凍結モデル精度・実行経路比較設計

2026-12-12（日本時間）

状態: **DESIGN PREPARED / NOT REGISTERED / NOT EXECUTABLE**。
これは[受理後の研究判断](research-direction-after-c360.md)に付随する設計成果物である。
科学的結果、GPU資格、次Cのpreregistrationではない。対象はV5-Fの言語比較基盤を
支える実行経路であり、Gate F/Gや他段階の合格を意味しない。

## 1. 問いと判定の用途

> 同じ保存済みモデルと同じ入力を使うとき、CPU float64の参照を、
> float32とGPUの経路へどの程度の数値差・時間・メモリ費用で移せるか。

この結果は、後の構造比較に使える実行経路の選択に使う。固定コアの品質を
再び合否判定するためには使わない。学習済みの3seed × 3armを保持し、
optimizer作成、backward、更新、新規fitはすべて0とする。

| 比較 | 固定するもの | 変えるもの | 分かること |
| --- | --- | --- | --- |
| 元のCPU float64参照 ↔ 新adapter CPU float64 | 重み、演算順、入力、dtype、device | 接続と実装 | 移植が参照の意味を保持するか |
| 新adapter CPU float64 ↔ CPU float32 | model構造、state由来、入力、device | 演算精度 | 低精度化による数値差と費用 |
| 新adapter CPU float32 ↔ GPU float32 | model構造、cast済みstate、入力、数学上の精度方針 | device/backend | GPU経路の追加差と費用 |

CPU/GPUで内部kernelや計算順序が同一とは主張しない。PyTorch 2.10の
[数値精度文書](https://docs.pytorch.org/docs/2.10/notes/numerical_accuracy.html)は、
同じ入力でもdeviceや演算形態でbitwise一致が保証されないと説明している。
参照一致、許容誤差内の数値互換、予測クラス一致を別々に報告する。

## 2. 親artifactを読む契約

親はC360の次の実行と公開証拠に固定する。

| 対象 | 固定するidentity |
| --- | --- |
| 科学的execution HEAD | `5b8c7dc9f8aa53e3dabfd86b0c2e53d53e892e1a` |
| 公開commit | `93d333981392096de44eab7ae79cdcc75dcf5535` |
| 受理commit | `0aaa39e65e267ba0f3a46e04cd8b5423f6077cf3` |
| 完全science receipt SHA256 | `71f82d5cedab4f915c83b100d4ea1fdc3d7164f65e2103aaa253e14f096a9d63` |
| `models.json` | 29765470 bytes、SHA256 `f8ffc3d581dff816ea237a7ba49603b827d1ffeb0ab9d96d1153092254870a94` |
| prepared data manifest SHA256 | `715268f2866d3e05183b160efb351e0edfcc375accdca2f02e249ed1d4770f21` |

nativeの親folderは
`runs/c360-causal-byte-core-comparison-82cbf729ed194a38b4ae467d5e647aec/`。
モデルファイルの完全な相対pathは
`runs/c360-causal-byte-core-comparison-82cbf729ed194a38b4ae467d5e647aec/science/models.json`。
`models.json`にはINITIALとFINALが存在する。新loaderは親writerの実際のschema、
各seed/arm、FINAL保存時点、tensor名・shape・dtype・値を照合し、FINALだけを選ぶ。
フィールド名を推測した旧helperの流用をしない。

必要な保存logits、evaluation記録、prepared inputsは親receipt/contextの実際の
descriptor集合から選び、全て新consumerの直接入力として封印する。
公開hashだけを見てnativeの実ファイルを再読済みとはしない。無いartifactを
新しい学習で再生成せず、そのconsumerの入力不足として止める。

元のfloat64 stateを不変の親として保持し、float32 stateを別所有で派生させる。
両方のfingerprintとcast方法を保存する。親重みを読む9owner、各経路の構築・復元・
forward、検証用の追加pass、warmupと計時passをすべて計上する。
同じ重みを別processで読み直す場合は追加読込を隠さない。

## 3. 入力、因果性、保存状態

最初の候補は既観測のC360 TEST 16記事・8192 bytesを、数値互換性用の固定入力として
再利用する方式とする。これは新しい未見品質評価ではない。独立の構造品質比較では
別途露出と分割を登録する。新しい文章を選び直してprecision比較の結果を調整しない。

参照のBOS/EOS、PAD=256、BOS=257、EOS=258、259 classes、window128、batch8、
右padding、lossを数える位置、最終有効位置のhiddenを保持する。
受理済みC360評価は各windowを`hidden=None`で処理する。比較でも各windowでGRU
hiddenをリセットし、window間・文書間のcarryを行わない。モデルAPIが継続hiddenを
受け取れることと、登録評価が継続stateを使ったことを同一視しない。
core64は各位置でゼロworking stateから2回のroute0更新を行い、コアのstateを
位置や文書の間へ持ち越さない。GRUのcausal stateとこの局所stateを混同しない。

既存C360はCPU入力とfloat64 hiddenを明示的に要求するため、単に`.to("cuda")`を
加えただけでは対応しない。受理済みguardを緩めず、別のadapterとそのvalidatorを
作る。精度別のparameter、hidden、index tensorのdeviceとdtypeを照合する。
forward後の重み不変、未来suffixを変えてもprefix logitsが変わらないこと、
padding末尾をhiddenへcommitしないこと、保存復元後の同一入力をsoftware checkする。
作者側の検証には発明したbyte列とfixture重みだけを使用する。

## 4. 数値判定の設計

数値許容差は、実機の登録コーパス出力を見る前に固定する。
既存C360の1%品質閾値や1e-12の同経路replay閾値を、理由なくfloat32へ流用しない。
新しい登録には少なくとも以下を数値で定める。

- 全position・classのlogit絶対差と、絶対/相対混合許容差。
- 各seed/arm/splitのbyte NLL差。EOSは別計測。
- argmaxの全flip数、位置、参照top-two margin。小さいlogit差とクラス一致を同一視しない。
- 同じbackend内での保存復元・反復実行の許容差と、非有限値0件。
- model/optimizer/bufferの不変条件。optimizerは作成しない。

実装不整合、入力hash不一致、計数欠落は実行の無効要因である。
契約どおり実行できたうえで数値誤差が許容値を超えた場合は、登録に従った互換性の
有効なnegativeとして残す。数値閾値を緩めた自動再実行を行わない。
速度差だけで数値不一致を合格へ変更しない。

## 5. 実行費用の設計

first-use初期化・state変換・転送を含むend-to-end時間と、deviceに入力が載った後の
warm実行時間を分ける。入力bytesを同じにし、batchとwindowを固定する。
モデルごとにfresh processを使うなど、先行モデルの高水位が混ざらないRAM/VRAM
測定方法を決める。CPU threadsは登録値を保持する。

GPU計時では処理完了との同期を含める。PyTorch 2.10の
[CUDA実行・計時の説明](https://docs.pytorch.org/docs/2.10/notes/cuda.html#asynchronous-execution)
では、非同期queueへの投入時間だけでは正確な実行時間にならないとされている。
CUDA eventによる区間時間と同期済みwall-clockを併記する場合、それぞれの開始・終了を
明示する。warmup、反復数、実行順の回転、集約方法、timeout、総forward上限を固定する。

転送bytes、cast/復号時間、checkpoint/verification I/O、出力保存時間、モデル本体と
allocatorのメモリを分ける。PyTorchのallocated/reservedとprocess/device全体の
使用量は別項目として記録する。full logitsを全timing反復で保存する必要があるかは
証明範囲と総bytesから決め、捨てた出力を完全な保存証拠と呼ばない。

この小さいモデルでGPUが速いことを前提にしない。結果が遅ければ、その入力量・
batch・経路の結果として残す。大きいbatchや長い文章へ条件を変える研究は分離する。
推論だけの比較を学習速度・学習メモリの優位性へ拡張しない。

## 6. GPU runtimeと資格の境界

現在のQ1はCPUの登録経路を支える証拠である。TorchにCUDA版が入っていることと、
このGRU/core経路を対象GPUで検証済みであることは同じではない。
既存のWindows/Python3.13.15/Torch2.10.0+cu130/NumPy2.3.5環境を保存し、
今回の設計作業ではinstall・upgrade・driver変更を行わない。

新しい実行契約はdevice identity、driver、CUDA/cuDNN、実際に使用するruntime bytes、
precision flags、determinism flags、環境変数を明示する。PyTorch 2.10の
[再現性文書](https://docs.pytorch.org/docs/2.10/notes/randomness.html)に従い、
seed一致だけではdevice間の一致を保証しない。決定的algorithmが利用できないときの
終了を隠さず、非決定的fallbackへ無言で移らない。

float32最初の比較はIEEE演算方針を明示し、TF32、AMP、FP16/BF16、compile、
CUDA Graphs、custom kernelを同時に導入しない。
[2.10のTF32設定](https://docs.pytorch.org/docs/2.10/notes/cuda.html#tensorfloat-32-tf32-on-ampere-and-later-devices)
ではbackend/operatorごとの新しいprecision設定が案内されている。
新旧設定を混在させず、GRUを含め、実際に指定・読み戻した値を記録する。
具体的APIと対象環境での利用可能性は新consumerの実装レビューで確認する。

runtimeの移行確認とコーパスを使う数値比較の順序、資格判定、公開証拠の保存先は、
独立した実行契約にする。Q1をGPU合格として書き換えず、過去7010+80件を
GPUで新規に実行した検査として数えない。

## 7. 実行可能にするための残りの成果物

| 成果物 | 完成時に確定するもの |
| --- | --- |
| Parent adapterとsource保護 | 実際のwriter schema、FINAL選択、全直接/lazy dependency、全入力descriptor |
| 別precision/device adapter | CPU参照一致、因果性、padding、hidden、重み不変を発明fixtureで確認 |
| 固定数値契約 | logit/NLL/flip/反復許容差、valid negativeとinvalidの区分 |
| Workloadと資源契約 | 9owner、全構築/forward/warmup/replay数、保存bytes、RAM/VRAM、timeout上限 |
| GPUの運用境界 | runtime/device seal、決定性・precision方針、資格の取得・独立受理手順 |
| 実装後レビュー | commit済みremote bytesの再取得、独立レビュー、選定tests、PowerShell AST検査 |

これらの数値と実装が揃うまでは設計状態を維持する。実行HEADとlauncherを推測して
案内しない。この文書は既存C360の再実行や、登録コーパスを使った作者側の
予備評価を許可するものではない。
