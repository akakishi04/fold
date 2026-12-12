# C361後の具体作業 — 共有基底の実言語学習pilotへ進む

2026-12-13（日本時間）。対象は **V5-F**。
判断: **C361の受理と参照統合を維持し、C362の固定TRAIN／既知DEV pilotを準備する。**
C362は**未実行 / NOT JUDGED**。実行登録・独立レビュー・ACTIVE設定は別途完了させる。

## 1. C361から引き継ぐ判断

[C361の受理記録](experiment-ledger-addendum-c361-acceptance.md)では、保存済みC360 FINAL
9 ownerに対する81比較が通り、凍結推論の数値互換性を受理した。
executionは`10e520f75809e8247fe29eeaf43a483dfae1fbff`、公開は
`5dc408b1a61682cb31d4c6577502dc4d4b54e6ba`、受理commitは
`142524a07e1b39009f0b3600069a079bcf51a407`。

同じ小規模処理の初回全評価ではCPU32のarm中央値がGPU32より短く、モデルと入力を
置いた反復評価ではGPU32のpaired中央値がCPU32の約3.79〜4.49倍速かった。
これは凍結済み重みの測定で、backward・optimizer更新は0回。
既存の[参照統合](research-direction-after-c361.md)と
[API・測定範囲](c361-frozen-runtime-reference.md)を保持し、GPU学習へ外挿しない。

今回の次作業はCPU64の新しい学習比較とする。C361のGPU学習資格を作ったことにせず、
具体的なGPU workloadがない段階で追加bridgeを先行させない。

## 2. 次の問いを共有基底に絞る理由

C360では固定2回反復core64のTEST byte NLL改善が容量対照GRU88に対して0.2265%で、
事前の1%条件へ届かなかった。平均更新時間も容量対照より約28.61%長かった。
[この固定比較の終了](research-direction-after-c360.md)と標準不採用を維持する。

既存`SharedBasisFixedRoutingCore`は、複数部品のrouted重みを
`W_base + A_module @ B_shared`で表す実装である。
[Gate Cの限定された合格](gate-c-decision-2026-09-14.md)を実言語全般へ広げず、
因果byte学習に接続した場合の品質・総容量・費用を直接調べる。

**C360の1部品へ単純に置換しても、この実装の圧縮比較にはならない。**
初期変換では部品平均が唯一のdense重みそのものになり、残差・係数はゼロとなる。
全dense baseを保持したまま基底・係数を追加するので、width64ではrank当たり
384 parameters増える。1部品のまま「共有で軽くなる」とは言えない。

そこで両armに共通する新しいscaffoldとして、二つの部品をroute **0→1**で使う。
内部更新は合計2回、width64、slot1、hidden multiplier2を固定する。
denseとrank8 Shared Basisの両方を同じ初期関数に揃え、routed重みの表現を比較する。
二つのrouteは双方で使うため、未使用部品を計上して圧縮を有利に見せる比較にしない。

## 3. 今回作るものと完了条件

[C362事前登録](c362-shared-basis-byte-preregistration.md)に従い、以下を一つの作業として
実行可能な状態まで整える。

1. 既存coreを接続する新しい因果byteモデル、明示的な初期関数copy、固定512更新と
   midpoint256保存・復元を実装する。受理済みmodelやcore sourceは変更しない。
2. 3seed×2armをTRAIN／既知DEVで測る。全ownerの学習改善0.05以上、全parameter bytes比
   0.90以下、pooled DEV NLL比1.01以下の3条件を実行前に固定する。
3. 主品質はmaterializedで比較し、同じFINAL Shared stateのGEMM評価を追加更新なしで照合する。
   raw出力を保存し、独立saved verifierが数値と実workを再構成する。
4. 作者側検査とcommit済みsourceの独立レビューを終え、実機の必要な現在検査から
   本測定・保存照合・公開まで進む一回のlauncherへまとめる。

今回の完了報告は「software checksが通った」だけでは終えず、上の本測定を含む
具体的な実行引き継ぎを用意する。実機完了後は公開データを取得・レビューして判定し、
その結果に応じた次の具体作業まで進める。追加の「進めて」を待たない。

専用の探索状態体系や別publisherは新設せず、既存の正式C362実行で小さなpilotを行う。
番号を作ること自体を成果にせず、**共有基底を次の言語比較へ進める価値があるか**という
判断に結び付ける。無効実行なら科学条件を保って同Cを修復する。

## 4. この比較で分かることと残ること

CPU64の全parameterはdense108675、Shared96899。容量比約0.89164は形状から分かる。
未知なのは、この初期化・更新予算で学習が成立し、既知DEVの品質差を登録範囲に
収められるか、保存・変換・更新・推論の費用がどうなるかである。
TRAIN／DEVの結果は探索に使う既知資料であり、未見TESTの品質証拠にはしない。
既存TESTは入力bundle全体の認証では読み込まれるが、neural利用は行わない。

独立基底のlowrank対照は今回含めない。denseとの差には共有、低rank表現、
parameterizationによる最適化の違いが含まれるため、**sharingだけの因果効果**とは呼ばない。
通常GRUよりcoreが有用かも、この2armからは判断しない。C360を合格へ調整する試行ではない。

PASSなら露出済みデータ上の接続・学習・容量条件が成立したとだけ受け取り、次に未見品質や
費用の比較を行う判断価値を検討する。VALID NEGATIVEなら未達条件を区別し、この固定比較を
閉じる。追加seed、rankや更新数の変更で今回の結果を救済しない。

自己形成型の軸生成・階層化・成長縮約は方向性として保持し、未確定の演算式や学習法を
採用しない。Gate F、C351の保留、C360の陰性、C361の限定PASSを変更しない。
