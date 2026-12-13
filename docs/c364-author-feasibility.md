# C364 作者側の有限な TRAIN/DEV 校正記録

- 日付: **2026-12-14 JST**。
- 対象: **V5-B / 次期原理の局所演算定着 pilot**。
- 状態: **AUTHOR TRAIN/DEV FEASIBILITY ONLY。正式 native 母集団は未生成・未参照、native は NOT RUN / NOT JUDGED。**
- 目的: 固定容量の二つの学習器について、学習が定数的な出力へ留まるかを作者側の独立した TRAIN/DEV で確認し、有限の recipe を一つ固定する。

三つの recipe、各二つの arm、各三つの checkpoint、合計 **18 行**を確認した。plain tanh と residual tanh は、この予算では平均的な出力からの十分な改善を示さなかった。SiLU + residual 0.2 は DEV loss を改善したが、4,096 更新時にも局所 log-factor 誤差は正式な品質限界を超えている。**正式な閾値を緩めず、SiLU + residual 0.2 / 4,096 更新で校正を打ち切る。正式測定の有効な否定結果を許容する。**

本記録は実機での品質・速度・費用回収の判定ではない。正式な TEST / RETENTION、自己出力を渡す複数呼出し、外側構造への転用、最適化した厳密計算との費用比較は、事前登録された native 実行で判断する。仕様は [C364 contract](../fold_lm/v05_benchmarks/c364_local_operator_contract.py)、数値入力は [factor core](../fold_lm/v05_benchmarks/c364_factor_graph.py)、固定した学習器は [model implementation](../fold_lm/v05/local_operator_consolidation.py) に対応する。

## 1. 校正の入力・実行条件

| 項目 | 固定した条件 |
|---|---|
| 作者 TRAIN domain | `author-c364-calibration-TRAIN-v1` |
| 作者 TRAIN seed / count | `910001` / `4096` |
| 作者 DEV domain | `author-c364-calibration-DEV-v1` |
| 作者 DEV seed / count | `910002` / `256` |
| 外側因子の乱数 | `np.random.default_rng(910003)` |
| 外側因子の生成順 | TRAIN の 4,096 × 3 fields を先に生成し、同じ RNG から DEV の 256 × 3 fields を生成 |
| 外側因子の型 | 残存三変数の unary fields。それぞれ一様分布 `[-0.8, 0.8]` |
| model / minibatch seed | 両 arm とも `910004` |
| 局所 shape | 内部二値変数 8、境界変数 3、入力 34 scalars、境界の全 8 log weights を出力 |
| 教師 | 完全な局所因子を用いる厳密な変数消去 |
| 算術 | CPU float64、2 threads |
| 実行環境 | Python `3.12.16`、PyTorch `2.10.0+cpu`、NumPy `2.3.5` |
| optimizer | Adam、learning rate `0.001`、`foreach=False` |
| minibatch | 64 |
| B: tied | 幅 82。一つの中間変換を五回共有 |
| C: dedicated | 幅 41。五つの別々の中間変換 |
| parameter 数 | **各 arm 10,423**。共有変換の反復使用を独立 parameter として重複計上しない |
| 学習目的 | 境界 log-factor の mean squared error + `0.25` × 外側因子を掛けた分布の KL |
| 保存する scale | incoming factor の log-sum-exp を取り出して最後に戻す。絶対 scale を捨てない |

作者側の domain と seed は、正式な `c364-native-v1` population から分離されている。以下の数値を選択に用いた範囲は作者 TRAIN/DEV に限る。正式 native の TRAIN/DEV/TEST/RETENTION population を、この校正のために生成・採点していない。

### 原記録に保存された入力 hash

次の値は `calibration.json` の `input_hashes` をそのまま保持する。作者校正の配列 hash であり、正式 dataset binding ではない。

| 配列 | SHA256 |
|---|---|
| `train_x` | `4bfedd11e66fadd2027ab11f82b2bc8fc9b3864aa0d46177cfb077d2a80b1056` |
| `train_y` | `02fc474b756712631149837681a569b4ce0d6c5bdf4d9b028b1fa2ccea420cc8` |
| `dev_x` | `90f97039ae8009cd9c73a238e184846588ac916c50878126dfd54969257d489b` |
| `dev_y` | `c38946368f435d9275fe91e1f1934d3603b0d3dbd36a4869700b0c8a58b2ad66` |

## 2. 調べた全 checkpoint

以下は三つの raw JSON に記録された全 18 行である。`initial_dev_loss`、`dev_loss`、`local_error_p95`、`local_error_max`、`seconds` の値を省略・丸めずに転載する。秒数列は各 arm 内の checkpoint 累積値であり、三つの checkpoint の秒数を足して実行費用としない。各 recipe 全体の実測秒数は別記する。これらの時刻は作者環境の校正記録であり、正式な費用比較には使わない。

### Recipe 1: plain tanh、最大 1,024 更新

中間更新は `h = tanh(W h + b)`。checkpoint は 256 / 512 / 1,024 更新。raw report: `calibration.json`。

| arm | 更新数 | initial DEV loss | DEV loss | local error p95 | local error max | 累積 seconds |
|---|---:|---:|---:|---:|---:|---:|
| B: tied | 256 | 1.3962980335647774 | 0.11928911073400729 | 0.949608443780938 | 1.6537086269208077 | 1.1040176459999884 |
| B: tied | 512 | 1.3962980335647774 | 0.11991489309996588 | 0.9174954438261018 | 1.6560920151913496 | 2.0674714720000793 |
| B: tied | 1024 | 1.3962980335647774 | 0.12247613157181371 | 0.8598858589092873 | 1.6642571647005937 | 4.059211460000029 |
| C: dedicated | 256 | 1.0838114839108506 | 0.11911246749275747 | 0.9588620917733524 | 1.6787893748405986 | 0.9611617829999659 |
| C: dedicated | 512 | 1.0838114839108506 | 0.1197065947215846 | 0.9145945269261151 | 1.644440363360288 | 1.9314188280000053 |
| C: dedicated | 1024 | 1.0838114839108506 | 0.1211087764206689 | 0.8789287319830259 | 1.6522426405498303 | 4.058354277000035 |

Recipe 全体の実測 `seconds`: **8.226643230000036**。

### Recipe 2: residual tanh 0.2、最大 1,024 更新

中間更新は `h = h + 0.2 * tanh(W h + b)`。checkpoint は 256 / 512 / 1,024 更新。raw report: `residual-calibration.json`、recipe 値は `residual0.2`。

| arm | 更新数 | initial DEV loss | DEV loss | local error p95 | local error max | 累積 seconds |
|---|---:|---:|---:|---:|---:|---:|
| B: tied | 256 | 1.6647106811846746 | 0.12256662482168106 | 0.9817923124137509 | 1.6275863000606536 | 0.6939116300000023 |
| B: tied | 512 | 1.6647106811846746 | 0.12148532654912951 | 0.9296726896879657 | 1.6029482628032765 | 1.392404569000064 |
| B: tied | 1024 | 1.6647106811846746 | 0.12088469482239546 | 0.908773897828151 | 1.6407071377770581 | 2.8741755099999864 |
| C: dedicated | 256 | 1.63145610423933 | 0.12203516641701666 | 1.0070797446370279 | 1.6269784895444728 | 0.7299508780001815 |
| C: dedicated | 512 | 1.63145610423933 | 0.12139268451475341 | 0.9559106503595529 | 1.6418849016756427 | 1.5984965130001 |
| C: dedicated | 1024 | 1.63145610423933 | 0.12174126885956013 | 0.9072982804110294 | 1.6662153180497876 | 3.0307060210000145 |

Recipe 全体の実測 `seconds`: **5.987532839999858**。

### Recipe 3: SiLU + residual 0.2、最大 4,096 更新

入力段は SiLU、中間更新は `h = h + 0.2 * SiLU(W h + b)`。checkpoint は 1,024 / 2,048 / 4,096 更新。raw report: `silu-calibration.json`、recipe 値は `silu-residual0.2`。

| arm | 更新数 | initial DEV loss | DEV loss | local error p95 | local error max | 累積 seconds |
|---|---:|---:|---:|---:|---:|---:|
| B: tied | 1024 | 1.5837937458956748 | 0.11318073383211144 | 0.8756445486926276 | 1.700719989916176 | 3.1371692200000325 |
| B: tied | 2048 | 1.5837937458956748 | 0.07036684593835206 | 0.6861383565926327 | 1.2618554334497682 | 6.514496452000003 |
| B: tied | 4096 | 1.5837937458956748 | 0.04847159954944176 | 0.5498115998017812 | 1.0846230743939307 | 12.809716283999933 |
| C: dedicated | 1024 | 1.4372991561146962 | 0.11907176394125693 | 0.9324858764059185 | 1.7130696857092733 | 2.6949156340001537 |
| C: dedicated | 2048 | 1.4372991561146962 | 0.10301693089520984 | 0.8205046762168529 | 1.5839710626279002 | 5.203134107000096 |
| C: dedicated | 4096 | 1.4372991561146962 | 0.06044906252014592 | 0.6701050135024489 | 1.2434374482955466 | 11.574978719 |

Recipe 全体の実測 `seconds`: **24.475686794000012**。

この report の全六行で記録された scale-preserving TRAIN-mean baseline の DEV loss は **0.11882470139103402**。TRAIN 教師から incoming scale を除いた平均出力を作り、DEV の incoming scale を戻して比較するため、既知の scale を捨てた弱い定数対照にはしていない。

## 3. 観測から固定した判断

plain tanh の 1,024 更新後 DEV loss は B が約 0.12248、C が約 0.12111、residual tanh は B が約 0.12088、C が約 0.12174 だった。大きな初期 loss から下がったことだけで、入力に依存する有用な演算を学んだとは判断しない。上の TRAIN-mean baseline とほぼ同程度の水準に留まっている。

SiLU + residual 0.2 の 4,096 更新後は B が **0.04847159954944176**、C が **0.06044906252014592** となり、両者とも同じ mean baseline より低い。有限の学習手順で改善することは確認できた。一方で、この作者 DEV では **B の loss と局所誤差が C より小さい**。専用演算 C の優位性は確認していない。

| SiLU 4,096 更新後の局所指標 | B: tied | C: dedicated | 正式に固定する上限 |
|---|---:|---:|---:|
| local error p95 | 0.5498115998017812 | 0.6701050135024489 | 0.20 |
| local error max | 1.0846230743939307 | 1.2434374482955466 | 0.60 |

**両 arm とも局所誤差の上限を超えている。** 作者 DEV の結果を、正式 TEST の PASS や普遍的な誤差保証に読み替えない。この結果を見て品質限界を緩めない。正式実行は固定された native population と同じ gate で評価し、品質または費用を満たさなければ有効な `FAIL` として残す。

校正はこの三つの recipe で停止した。容量を増やす追加実験、第四の学習 recipe、4,096 更新を超える学習は実行していない。正式 recipe は **SiLU + residual 0.2、各 arm 10,423 parameters、4,096 updates、FINAL のみ、early stopping なし**とする。決定後に正式 TEST を見て学習器・更新数・gate を変更しない。

この有限な数値関数の模倣は、事前学習済みモデルの能力、自然言語の推論能力、学習した構造形成規則、独自原理の成立、Gate F の通過、12B 級への性能外挿を示さない。今回の B/C は共有した中間変換と別々の中間変換の比較であり、C をライブラリに登録したこと自体の効用を単独で測ったものでもない。

## 4. ソフトウェア fixture 検査との区別

この記録へ引き継いだ作者側のソフトウェア検査は **74 tests / 6.829 seconds**。科学的な母集団や学習成果の件数ではない。固定 fixture は domain `c364-invented-fixture-v1`、TRAIN 4 件、DEV 2 件、各 arm 2 更新を使う。上の 4,096 TRAIN / 256 DEV の校正とは別の domain・予算である。

fixture では数値一致、完全な入出力境界、provenance、実際の学習呼出し、自己出力を用いる合成、保存ファイルの独立再検証を確認する。2 更新の fixture が有効な品質 `FAIL` になることと、ソフトウェア検査が成功することは両立する。fixture を native 結果へ昇格させない。

正式 native population はここまで未生成・未参照であり、正式実験の成績は **NOT JUDGED** のままである。

## 5. 元の作者 report の byte identity

原記録は作者側作業領域の `c364-author/` にある次の三つの JSON。生成物そのものを repository の科学結果へ混入させず、本書に全 checkpoint と識別 hash を残す。以下は元ファイルの bytes に対する SHA256 であり、JSON を再整形した後の hash ではない。

| raw report | 全体 seconds | SHA256 |
|---|---:|---|
| `calibration.json` | 8.226643230000036 | `749d33fc9b89ddd61f880ba7ce936da19ac7827a48681a21e4f422774157fad2` |
| `residual-calibration.json` | 5.987532839999858 | `18887434ae071a94478f79a026fecdcb5739fc0cd8d906d65cef8827d6a4c1dc` |
| `silu-calibration.json` | 24.475686794000012 | `268b66d3a167e2bbd91ea60d35f96ee96e0b2b87154b3ae7b196db7e526b6dfa` |

三つの原記録の scope はいずれも作者 TRAIN/DEV のみであり、native または登録済み TEST を利用したとは記録していない。これらの作者校正費用は正式な algorithm acquisition 比較からの明示的な除外項目として扱い、無かったことにはしない。
