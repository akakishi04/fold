# C361後の研究判断 — 凍結推論の比較を閉じ、実測した参照経路を統合する

2026-12-12（日本時間）。対象段階は **V5-F**。

状態: **REFERENCE INTEGRATION / NO ACTIVE EXPERIMENT**。
C361 R2は[受理コミット](https://github.com/akakishi04/fold/commit/142524a07e1b39009f0b3600069a079bcf51a407)
で **ACCEPTED PASS（凍結推論の数値互換性）** として確定した。
本書は受理後の設計判断である。受理と参照統合を別commitに分ける。

## 1. 今回決めたこと

**C361の固定した精度・実行費用の比較を終了し、CPU64参照、CPU32、GPU32の
使い分けを、次の実装が参照する契約として統合する。**

| 用途 | 採用する実験用の参照方針 | 判断の根拠 |
| --- | --- | --- |
| 元の計算と保存済み出力を確かめる | 元のCPU64実装と保存logitsをoracleとして保持 | 元のCPU64、新CPU64 adapter、C360保存出力が一致 |
| 今回と同じ小規模処理の初回評価 | CPU32をGPU32との比較における参照選択とする | 準備から最初の全評価完了までのarm中央値がGPU32より短い |
| 同じ形状でモデルと入力を置いたまま反復評価 | GPU32を選択可能な参照経路とする | 全9件でCPU32よりwarm実行が速い。arm別paired中央値は約3.79〜4.49倍 |
| FOLDコアの品質・費用を比較する | GRU64/GRU88を対照、core64を比較対象として保持 | C360の品質条件は未達。C361でもcore64の反復実行費用は容量対照より大きい |

この統合で確定するのは、[再利用するAPI・測定範囲・実行契約](c361-frozen-runtime-reference.md)
である。選択はconsumerが明示する。既存の科学実装を変更したり、GPUが使えない場合に
CPUへ黙って切り替える動作を追加したりはしない。常駐serviceや生成UIの実装完了も
意味しない。実測済みの推論経路を、次の設計から正しく参照できる状態にした。

## 2. 何が実測で分かったか

[受理記録](experiment-ledger-addendum-c361-acceptance.md)は、9個の保存済みFINAL owner、
同じ既観測TEST、4経路、36 measurement jobs、81比較を固定している。
113件の現在テストと全49子プロセスが正常終了し、独立した公開証拠の監査2件が通った。
R0/R1は無効試行の履歴として保持し、R2で初めてこの科学的結果を受理した。

元のCPU64と新CPU64 adapterの差、および同一経路内の再評価差は0。
float32を含む比較の最大logit絶対差は **8.4757804871e-5**、最大byte NLL差は
**1.3013089806e-7**、最大EOS NLL差は **3.7279732226e-6** だった。
固定した許容差条件を全81比較が満たし、最大値を取る出力IDの変更は0件だった。

warm欄は、各jobの5回のtiming passの中央値を、さらに3seed間の中央値で集計した値である。
初回全評価完了欄は、各jobで1回記録した値の3seed中央値である。
1回は16文書、8192 byteと16 EOS、80 windows、10 batchesの全評価を指す。

| Arm | CPU32 warm | GPU32 warm | CPU32 初回全評価完了 | GPU32 初回全評価完了 |
| --- | ---: | ---: | ---: | ---: |
| gru64 | 118.963 ms | 29.073 ms | 1.481 s | 1.884 s |
| core64 | 213.097 ms | 52.114 ms | 1.671 s | 2.095 s |
| gru88 | 162.197 ms | 36.997 ms | 1.701 s | 2.136 s |

warmの倍率は、同じseed/armのCPU32中央値÷GPU32中央値を先に求めてから集計する。
そのarm別中央値は **4.0918 / 3.7857 / 4.4935倍**。上表の別々に集計した中央値を
単純に割った値とは一致しない場合がある。GPU側のseed間変動も残しており、
一定の倍率を保証する値として使わない。

warmにはmodel実行、有限値・runtime検査、valid-target選別、同期が入る。
出力のCPU転送、保存用encoding、file writeは別である。初回全評価にはjob内部の
runtime設定、親データ認証・読込、復元、cast、転送、最初の評価が入り、process起動と
importは入らない。最初の1 tokenのlatencyや、完全に未使用のPCからのcold startを
測ったものではない。全統合実行925.815秒の短縮率へwarm倍率を外挿しない。

## 3. C360の品質判断を維持する理由

[C360の受理記録](experiment-ledger-addendum-c360-acceptance.md)では、core64の
平均TEST byte NLL改善はGRU64に対して3.2453%、容量対照GRU88に対して0.2265%で、
両対照に1%以上改善する条件を満たさなかった。全ownerは学習条件を満たしていた。
この固定2回反復構成を標準経路にする判断は採用していない。

C361は同じ保存重み、同じ既観測TESTを使い、更新回数は0である。
GPUで速く実行できても、新しい品質改善の証拠にはならない。
core64/GRU88のpaired warm時間比はCPU32で **1.284倍**、GPU32で **1.379倍**。
検査を含む計測なので差の全量をcore演算だけへ帰属させないが、この結果にも
固定コアの標準不採用を覆す根拠はない。

今後の構造研究では、通常GRUへの改善だけでなく、容量を揃えた対照、総保存量、
学習・推論の全費用を併記する。今回の比較をseed追加や閾値変更で再判定しない。

## 4. 次の研究を始める条件

残る主要な研究課題は、FOLD独自の計算が、容量増加だけでは得られない品質・費用上の
利益を生むかどうかである。C361は、その比較で数値精度と実行経路の影響を扱うための
参照を整えた。次の番号を作ること自体を研究上の目的にしない。

GPU学習のbridgeは、具体的な学習workloadが決まり、GPU化の可否によって実験規模や
採用判断が変わる段階で別に検討する。その場合は初期state、data/更新順、予算を実行前に
固定し、gradient、optimizer state、学習軌跡、最終品質、総費用の比較方法と判定基準を登録する。
今回の凍結推論にbackward・optimizer・updateの実測はない。

[自己形成型可変多次元構想](https://github.com/akakishi04/fold/blob/8d18d1877a54baef6797b5bdb27f8819b6381ec3/docs/proposals/self-forming-variable-dimensional-architecture-2026-12-12.md)
と[次世代FOLDの方向性](https://github.com/akakishi04/fold/blob/dcf6351bf38764cb34aaad454f77f2d46f45ae4b/docs/proposals/next-generation-fold-design-direction-2026-12-10.md)
は、原文どおり研究方針として保持する。軸や接続の生成、階層化、成長・縮約の式や
学習法を、本結果だけで選択しない。具体的な一介入、対照、総予算、採用判断を
結び付けてから、別の科学的比較として登録する。

**C362は未登録。ACTIVEな科学実験はない。** C351は引き続き保留、Gate Fは未通過。
今回は受理と参照統合まで完了しており、追加のソフトウェア検査だけをユーザーへ
引き継ぐ作業はない。将来の実機引き継ぎでは、実装・独立レビュー・本測定・保存照合・
公開までを一つの登録済み実行へまとめる。

## 5. 記録と引き継ぎ

受理済みhandoffを
`handoff-history/c361-before-runtime-reference-integration.md` にbyte-exactで保存した。
**43343 bytes**、SHA256
`5bdc74076cb732da3d282442c339d4dce5d556134beef5ccb9fae093de43f15f`。
受理commitは `142524a07e1b39009f0b3600069a079bcf51a407`。
archive内の相対リンクは元の`docs/experiment-ledger-and-handoff.md`を基準とする。
リンクを辿る場合は受理commit内の元handoffを参照する。

そのclean checkoutで既存dispatcherを作者側PowerShell 7.5.4から確認し、
`ACTIVE_EXPERIMENT_UNRESOLVED`、`matches=0`、`experiment_executed=False`、
`execution_log_publish_attempted=False`、exit 0だった。これは制御状態の確認であり、
追加のnative実験やGPU計測ではない。参照統合後もFormal stateのACTIVEは0件とする。

統合文書は、既存sourceとのAPI・状態・精度・計数契約の照合と、数値・費用・研究判断の
範囲の照合を独立に受けた。初回とwarmの集計方法、将来の学習bridgeで条件と判定方法を
固定する意味を明確にし、指摘を反映した。追加の科学測定やsource変更は行っていない。

R2の完全なnative folder・marker、R0/R1の無効試行、C360親artifact、Q1、受理済みsource
を保持する。旧C361 launcherはこの凍結実験専用であり、汎用の推論コマンドとして
再実行しない。新しいconsumerは下記参照契約を、自身の実行登録と保護集合へ結び付ける。

- [凍結推論の参照契約](c361-frozen-runtime-reference.md)
- [最新の実験台帳](experiment-ledger-and-handoff.md)
- [C361受理証拠](experiment-ledger-addendum-c361-acceptance.md)
