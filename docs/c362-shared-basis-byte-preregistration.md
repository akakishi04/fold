# C362 — 共有基底を因果byte学習へ接続するpilotの事前登録

2026-12-13（日本時間）。Revision **C362-R0**。
Stage **V5-F-SHARED-BASIS-BYTE-PILOT**。
Experiment **C362-v5f-shared-basis-byte-pilot**。

状態: **未実行 / NOT JUDGED**。作者側の発明fixtureによる検査を、登録コーパスの
学習・品質結果として扱わない。実行source、入力、現在検査ID、独立レビュー、
実行HEADは別の実行登録で固定する。本書だけでは実機実行を開始しない。
数値・形状・sampler・予算の共通契約は
[`c362_shared_basis_contract.py`](../fold_lm/v05_benchmarks/c362_shared_basis_contract.py)
の`specification()`とする。

## 1. 一つの問いと比較範囲

**二つの固定部品を使う同じ因果byteモデルで、dense routed重みを共有基底表現へ
変更すると、同じ初期関数と更新予算の下で、既知DEVのlossと総保存量・実行費用は
どう変わるか。**

これはTRAIN／露出済みDEVでの実現可能性pilotである。C360の固定コア比較、
C361の凍結推論比較、既存Gateの判定を変更しない。未見言語品質、GPU学習、
production採用、Gate F通過を主張しない。

両armともembedding → causal GRU64 → 2回のcore更新 → LayerNorm → 259-class
byte decoderとする。coreはwidth64、slot1、modules2、hidden multiplier2。
各位置でworking stateをゼロにし、同じ位置のGRU表現をcontextとしてroute **0→1**
を一回ずつ使う。二つのrouteはどちらも実際に計算・学習へ参加する。
working stateを位置・文書間で持ち越さず、各学習・評価windowでGRU hiddenをリセットする。
PADはloss・出力集計から除き、継続APIでもPAD遷移を確定hiddenへ含めない。

| Arm | routed重みの表現 | 全parameters | parameter tensor数 | 論理parameter bytes | 論理Adam bytes |
| --- | --- | ---: | ---: | ---: | ---: |
| dense | 既存`HighPrecisionFixedRoutingCore`の独立dense重み | 108675 | 28 | 869400 | 1738912 |
| shared | 既存`SharedBasisFixedRoutingCore`、rank8 | 96899 | 26 | 775192 | 1550488 |

全parameterには共通GRU・入出力層・shared MLP・gate・norm・bias・基底・係数を含む。
Adam bytesは全parameterのfloat64 moment二つと、tensorごとのfloat32 step scalarを含む。
これらは論理tensor容量であり、JSON保存量やprocess RAMではない。
設計上のparameter比は**0.8916402116402117**、削減率は約**10.836%**。
この値は形状から分かる設計確認であり、品質が保たれることの証拠ではない。

## 2. 初期化・精度・固定学習

seedは **362001 / 362002 / 362003**。保存済みC360/C361モデルを読み込まず、
各seedで二つの独立ownerを新しく構築する。

既存Shared Basis constructorは、dense sourceを部品平均と低rank残差へ変換する際に
CPU float32でSVDを計算する。その後のfactorはCPU float64で保持する。
**Sharedの実効routed重みをfloat64でmaterializeしてdense対照へcopy**し、全共通層、
shared MLP、gate、各routeのnorm・biasもcopyする。同じ初期関数と独立storageを確認し、
初期化だけでforwardは行わない。dense乱数とその近似を別々の初期関数として比べない。
この初期化は、任意のdense初期化で得られる最良性能を代表するものではない。

全6 ownerをCPU float64で各**512更新**する。batch8、window128、Adam learning rate0.003、
betas(0.9, 0.999)、eps1e-8、weight_decay0、foreach=False、amsgrad=False、
gradient norm clipping1.0を固定する。global default dtypeはAdam scalar用にfloat32を保つ。
Sharedの学習は明示的な**materialized arithmetic**とし、GPU・mixed precision・別optimizerへ
切り替えない。scheduler、early stopping、checkpoint選択、追加seed・更新・rank探索は行わない。

sample順は`c362-window-v1|seed|step|slot`のSHA256先頭8 bytesをunsigned big-endian整数とし、
TRAIN window数で剰余を取る。同じseedの両armは全更新で同じwindowを使う。
fit順は362001がdense→shared、362002がshared→dense、362003がdense→shared。
更新数・入力量は対応させるが、parameter数、FLOPs、optimizerの幾何、実時間は同一ではない。

**step256**でmodel、Adam moments・step、RNG、history、次batch ID、入力・source identity、
実workをJSON保存し、同じmodel／optimizerへreloadする。state・optimizer・RNGは保存前後で
一致させる。このreloadによる追加学習やowner作り直しは行わない。
発明fixtureではfresh-object復元後の次更新と、途切れない更新の一致も検査する。

## 3. データと露出

既存の`data/c360-wikitext-byte-v1/{archive.zip,documents.json,manifest.json}`を
認証して利用する。選択・BOS/EOS・padding・window分割は
[C360データ契約](c360-data-contract.md)とsource-pinしたloaderを継承する。
新しい記事取得、例の選別、元の分割の変更は行わない。

| 用途 | 文書数 | byte targets | windows | EOS込みtargets |
| --- | ---: | ---: | ---: | ---: |
| TRAIN | 128 | 262144 | 2176 | 262272 |
| TRAIN_PROBE | 16 | 8192 | 80 | 8208 |
| DEV | 16 | 8192 | 80 | 8208 |

TRAINは2048-byte prefix、probe／DEVは512-byte prefix。TRAIN_PROBEは選択したTRAINの
先頭16記事に重なる診断であり、独立評価ではない。DEVはC359/C360ですでに観測済みで、
今回のpilot判断に使う既知資料である。同じDEVを後の未見TESTと呼ばない。

**TESTは入力bundle全体の認証時に読み込まれる。TESTのneural評価・学習・指標計算は0回。**
「TEST bytesを一切読まない」とは報告しない。新しい未見品質の検証は今回に含めない。
259出力はbyte0–255、PAD256、BOS257、EOS258。EOSは固定excerptの末尾を表し、
自然な文書終端の学習とは区別する。

## 4. 保存評価と3つの固定条件

INITIALとFINALをTRAIN_PROBE／DEVで評価する。FINALは6個のfresh replay ownerへ
保存JSONから復元して両splitを再評価する。Sharedの同じFINAL stateだけを
**gemm_native**へ明示切替し、追加更新なしで両splitを評価する。
主品質比較はmaterialized出力を用い、GEMM出力で良い方を選ばない。

保存した初期routed実効重みと両armの初期logitsは絶対差**1e-12以内**、FINALと
保存state replayのlogitsは**1e-12以内**、Shared FINALとGEMM出力は**1e-10以内**とする。
targetとwindow順を固定し、評価・replay・arithmetic切替でmodel stateを変更しない。
これらは実行・保存整合の条件であり、以下の品質・容量条件と区別する。

byte NLLはnatural log、EOSを除く有効byteだけで計算し、小さい方を良いとする。
pooled DEV NLLは各armの3seedのbyte損失合計をbyte数合計で割る。
分母24576は同じ8192 bytesの3回評価であり、独立24576 bytesや独立3データセットではない。

| 固定gate | 条件 |
| --- | --- |
| 学習の成立 | 全6 ownerでINITIAL − FINAL TRAIN_PROBE byte NLL **≥0.05** |
| parameter容量 | Sharedの全論理parameter bytes ÷ dense **≤0.90** |
| 既知DEVの品質 | pooled Shared DEV byte NLL ÷ pooled dense DEV byte NLL **≤1.01** |

3条件すべて成立すれば、この露出済みデータ・固定レシピのpilotとしてPASS。
妥当な実行で一つでも未達なら**VALID NEGATIVE**として保存する。1%はprospectiveな
engineering marginであり、統計的有意差や母集団の非劣性を示すものではない。
seed別の初期／最終byte NLL、EOS NLL、両arm差も全件報告し、pooled値だけで隠さない。
source・入力・計数・保存・有限値・一致契約の不整合は実行無効として同Cを修復する。

## 5. 実行量・証拠・費用

| 項目 | 固定science work |
| --- | ---: |
| 学習owner／optimizer | 6 / 6 |
| fresh replay ownerを含むwrapper構築 | 12 |
| backward／optimizer更新／training forwards | 各3072 |
| INITIAL・FINAL・REPLAY forwards | 360 |
| FINAL Shared GEMM forwards | 60 |
| 全neural forwards／core calls | 3492 / 6984 |
| 親モデル読込／TEST neural評価／memory session | 0 / 0 / 0 |

上表は本測定のworkであり、現在ソフトウェア検査の発明fixtureとは別に数える。
Shared初期化用の一時dense coreは追加の学習ownerではない。変換・初期化の時間と
一時割当は実際のconstruction time／process peakの範囲に含め、無料として扱わない。

各raw logitはlittle-endian float64、8208×259、**17006976 bytes**。
INITIAL／FINAL／REPLAYの36ファイルとGEMMの6ファイル、計**42ファイル**で
**714292992 bytes**を保存する。INITIAL/FINALの12 state、pairing、6 fits、全42評価、
dataset binding、実work、6 midpoint checkpointsも保存する。
artifact manifestは6 JSON＋6 checkpoints＋42 rawの**54 payloads**を認証する。
manifest・summary・receiptを含むscience全出力は**1536 MiB**以内、公開summaryは**1 MiB**以内。
コーパス、checkpoint、重み、raw logitsはGitへ入れず、公開は既存のconsole log／metadata経路を使う。

独立saved verifierの数値再構成moduleは保存state、sampling履歴、計数、descriptor、raw logitsから
初期一致・NLL・replay・GEMM差・3 gateを再構成し、このmoduleはTorchをimportしない。
別プロセスのworker全体はruntime認証とneural API拒否guardのためにTorchを使用するが、
model構築・学習・forwardは0回。保存summaryを計算の入力にせず、再構成値とのcanonical一致を確かめる。

parameter／Adamの論理bytes、実保存bytes、construction／update／checkpoint／評価／出力時間、
science総時間とprocess-lifetime peak RSSを区別して報告する。
RSSは学習・評価・model/logit/checkpoint保存の終了後、最初の保存結果再構成を始める前に
`work.json`へ記録するsnapshot時点までのprocess-lifetime high-waterである。
materialized処理の一時重み、checkpoint reloadやmodels JSON replayのdecodeを含む。
独立verifier全体のpeakやproducer終了時の最終peakを測った値ではなく、
arm単独のRAMやGPU VRAMとも呼ばない。
時間には検査や同期等の測定範囲があるため、parameter削減だけから高速化を推定しない。

## 6. 結果から変える判断

本pilotは、共有基底を使った実言語学習の次の比較に進む価値を判断する。
学習不成立・容量未達・許容DEV差超過を分けて報告し、seedや更新数を足して今回のPASSを作らない。
PASSでも標準採用せず、未見品質や総費用の追加比較が判断を変えるかを検討する。

独立基底のlowrank対照は含まないため、得られた差を**共有だけの効果**へ帰属させない。
通常GRUとの比較も行わず、二つのcoreを加えること自体の有用性は判定しない。
動的routing、階層、量子化、自己形成の式は追加しない。C360の陰性、C361の限定PASS、
Gate F未通過、C351保留を維持する。
