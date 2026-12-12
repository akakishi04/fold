# C361凍結推論の参照契約

2026-12-12（日本時間）。**V5-F / experimental reference**。

この文書は、C361 R2の[受理済み実測](experiment-ledger-addendum-c361-acceptance.md)を
次のconsumerから参照するための入口である。[研究判断](research-direction-after-c361.md)
に従い、CPU64のoracleを保持し、今回の小規模処理の初回全評価にはCPU32、
modelとinputsを保持した反復評価にはGPU32を選択可能な参照とする。

参照sourceは実行HEAD `10e520f75809e8247fe29eeaf43a483dfae1fbff`、
受理commitは `142524a07e1b39009f0b3600069a079bcf51a407`。
受理されたsource・test・科学的条件は変更しない。

## 1. 実測した経路と保持するAPI

| 経路 | 実装 | 役割 |
| --- | --- | --- |
| `original_cpu64` | [元実装](../fold_lm/v05/causal_byte_core_ablation.py)の `CausalByteCoreComparison` | C360の保存出力に結び付くCPU64 oracle。元validatorのparameter flagを保ったままeval/inference modeで測定 |
| `adapter_cpu64` | [C361 adapter](../fold_lm/v05/c361_precision_adapter.py)の `FrozenC361Adapter(owner, dtype=torch.float64, device="cpu")` | 精度を変えずに移植の意味を確かめた経路 |
| `adapter_cpu32` | 同class、`dtype=torch.float32, device="cpu"` | GPU32より初回全評価完了のarm中央値が短かった経路 |
| `adapter_cuda32` | 同class、`dtype=torch.float32, device="cuda:0"` | modelとpacked batchesを転送済みの反復評価で速かった経路 |

経路名は実行登録とreceiptの識別子に従う。本文中のGPU32は`adapter_cuda32`を指す。
GPU要求からCPUへの自動fallbackはない。

既存の `FrozenC360CPUReference` も保持するCPU64参照APIであるが、C361の四つの
native計測経路として直接時間を測ったclassではない。そのテスト結果と
`FrozenC361Adapter` の計測結果を混同しない。

| Module / source | Entry point | 契約 |
| --- | --- | --- |
| [c360_final_parent.py](../fold_lm/v05_benchmarks/c360_final_parent.py) | `load_c360_final_states(root)` | 固定した親models.jsonのsize/SHA256をJSON解析前に認証し、順序固定の9 FINAL ownersをtupleで返す |
| 同上 | `FinalOwner` / `owner.state_record()` | immutable state bytesとdigestを保持。`state_record()`は新しいrecordを返す。任意に作ったowner自体は親の由来を証明しない |
| [c360_cpu_reference.py](../fold_lm/v05/c360_cpu_reference.py) | `FrozenC360CPUReference(owner)` | 元ownerと独立したCPU float64 storageへ復元 |
| 同上 | `evaluate_windows(model, windows, *, batch_size=8)` | windowを独立に評価しvalid-target logits/targets/window IDsを順にyield。最終state検査のためgeneratorを最後まで消費するかcloseする |
| 同上 | `validate_reference` / `frozen_state_record` / `assert_parent_state` | topologyと凍結storageの検査、全state取得、親digestとの照合 |
| [c361_precision_adapter.py](../fold_lm/v05/c361_precision_adapter.py) | `configure_runtime(device)` | adapter使用前の明示的設定。deviceは`"cpu"`または`"cuda:0"` |
| 同上 | `FrozenC361Adapter(owner, *, dtype, device)` | CPU64 / CPU32 / GPU32の独立した凍結ownerを構築 |
| 同上 | `model(tokens, hidden=None)` | `(logits, next_hidden)`を返す。C361ではwindow間にhiddenを持ち越さない |
| 同上 | `prepare_batches(windows, device)` | CPUでpackして明示的に転送した`(tokens, targets, window_ids)`のlistを返す。推論は行わない |
| 同上 | `validate_adapter` / `state_fingerprint` | 前者はtopology/storage/runtime検査。後者は全stateのfingerprintを取得し、GPUからの読み戻しを含む |

モデルAPI自体は、source/runtime/inputの排他保護や科学的な実行登録を所有しない。
`tools/invoke_c361.ps1` と `tools/c361_execution.py` はC361の親証拠と復旧履歴に固定された
実験専用経路であり、将来の任意入力を走らせる汎用APIにはしない。

## 2. State・入力・精度の境界

**同じ親stateから独立に派生する。** 認証したownerをCPU float64でdecodeし、
float32を使うfresh jobではCPUで一度castする。CPU32とGPU32が一つの物理的なcast結果を
共有するのではなく、別jobで作ったcast-state fingerprintが一致した。
`copy=True`と`load_state_dict(..., strict=True)`で独立storageへ復元し、GPU経路は
dtypeを保って転送する。source-state digestとcast-state digestを別々に記録する。

**凍結と全stateの照合を維持する。** C361 adapterはeval、`requires_grad=False`、
inference modeで動く。forward内の構造検査は全state hashの代わりにはならない。
consumerは処理前後のfull fingerprintを照合し、GPUからの読み戻し費用も計上する。
元のCPU64 oracleは既存validatorのtrainable flagsを保持するが、測定ではoptimizer、
backward、updateを呼んでいない。

**実測範囲はbatch8 / window128である。** adapterのforwardはint64 tokens、
`1 <= batch <= 8`、`1 <= sequence <= 128`、実行device上の入力、右paddingを要求する。
既存CPU referenceの低水準forward自体はbatch上限8を強制しないので、consumer側でも
同じbatch/window条件を維持する。長さ、batch、ownerを変えた性能は新しい測定対象となる。

**各windowをresetする。** consumerは各batchで`model(tokens, hidden=None)`を呼び、
`targets != IGNORE`（`-100`）だけを採点し、window/row順序を保持する。
continuation hiddenを渡せるAPIがあっても、今回のnative結果はその持越しを測っていない。
core64のworking stateはforwardごとにゼロから始め、`route_index=0`を正確に2回適用する。

**Runtimeを明示する。** CPU intra-op threads=2、default dtype=float32、
五つのIEEE設定、strict deterministic algorithms、cuDNN benchmark無効、autocast無効を
保持する。TF32、AMP、compile、CUDA graphsへの置換をこの結果に含めない。
CUDAはsupervisorがchild起動前に`CUBLAS_WORKSPACE_CONFIG=:4096:8`を設定し、
CUDA初期化前に`configure_runtime("cuda:0")`を呼ぶ。
CPU設定はCUDA availability/cuDNN versionを照会せず、`cudnn_version=None`は未照会を表す。
GPUのversionは明示的な初期化後に取得する。

## 3. 数値・workloadの参照範囲

固定条件は[科学的preregistration](c361-frozen-precision-runtime-preregistration.md)と
[R2 execution registration](c361-r2-execution-registration.json)を正とする。
R2は実行復旧のrevisionであり、科学的specificationはC361-R0のままである。

- 対象は3seed × gru64/core64/gru88の9 FINAL owners。4経路で36 jobs。
- 16文書、8192 byte targetsと16 EOS、80 windows、batch8、1 passあたり10 forwards。
- 各jobはcold、replay、2 warmups、5 timed passesの順で9 passes。学習更新は0。
- float64一致は`1e-12`、float32比較はmax absolute `1e-3`と全要素の
  `1e-4 + 1e-4 * abs(reference)`を共に満たす。byte NLL差`1e-4`、EOS NLL差`1e-3`。
- same-backend float32 replayは`1e-6`とargmax完全一致が条件。観測されたdriftは全経路0。
- cross-precisionのargmax変化0は観測結果であり、結果を見て追加したgateではない。

81比較は同じ固定cohortの別経路照合であり、81個の独立な未見datasetではない。
C360のTESTは既観測である。C361を新しいheld-out品質評価として数えない。

## 4. 費用を読むときの境界

参照hardware/runtimeはWindows 11、Python 3.13.15、Torch 2.10.0+cu130、
NumPy 2.3.5、RTX 4070 Ti SUPER、CUDA 13.0、cuDNN 91200である。
CPU intra-opは2、観測interopは24。汎用hardware順位ではない。

warmは同期した全passのwall timeで、modelの検査・finite checks・valid-target選別を
含む。保存logitsのCPU転送、encoding、file I/Oは別集計。
初回全評価はjob内部のsetup/認証/読込/復元/cast/転送を含み、process launch/importを
含まない。fresh processでも先行probe/jobsがdriverやfilesystemに触れている。
全実験時間を通常の推論throughputへ換算しない。

float32 parameter payloadはfloat64の正確に半分で、gru64/core64/gru88の順に
233996 / 367884 / 372044 bytes。GPU peak allocatedは55.4902 / 55.6196 /
57.9058 MiB、reservedは74 / 74 / 78 MiBだった。これらはPyTorch allocator countersで、
GPU context/driverを含む総VRAMではない。RSSもimports、JSON decode、owner、保存用logitsを
含むprocess peakであり、モデル単体や学習中のpeakを示す値ではない。

## 5. 将来のconsumerが引き継ぐもの

新しいconsumerは、再利用するdirect/lazy dependencyのsource pins、親artifactと入力の
descriptor、実行runtime、予算、数値判定を自身の実行登録へ結び付ける。
親artifactの読込回数と復元したowner数、cast/transfer、forward/core calls、保存量、全費用を記録する。
前の実験の`parent_models_loaded=0`のような計数をそのまま流用しない。

GPU実行では、そのrunのdiscovery、loaded-image保護、protected qualification、
parent/saved-verifierの保護と最終再読込の境界を準備する。未知imageを観測後に保護集合へ
追加することで過去の測定を有効に読み替えない。過去のQ1 7010/80件は再利用した証拠で
あり、全経路をGPUで再実行した資格にはならない。

資格範囲は凍結推論である。GPU backward/optimizer/学習軌跡、別の精度、長文session、
新owner、新workloadを使う場合は、その変更によって何を判断するかを定める。
必要な新測定は実装・作者検査・独立レビューを終えてから、本測定と証拠公開までを
一つの実機実行にまとめる。今回の受理だけを根拠に新実験を自動実行しない。

原source、R0/R1/R2のnative記録、C360親証拠は保持する。
現在の状態と操作可能な次工程は[authoritative handoff](experiment-ledger-and-handoff.md)を参照する。
