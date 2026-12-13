# FOLD トークナイザー・入出力方式の研究範囲（2026-12-13）

## 当初からの検討対象

FOLDの第一目的は**独自の計算原理を備えた汎用推論アーキテクチャ**の開発。初期構想にはトークナイザーの独自設計も含まれていた。単なるBPE語彙の置換だけではなく、**入力分割・語彙・Embedding・表現生成・出力層**を計算コアと併せて研究する。

既存の `architecture-v0.5.md` §4 はUTF-8 byteから軽量encoder/causal groupingを経て重いcoreへ渡す候補を、`theory-v0.5.md` §10 はfuture byteのリーク禁止を、`development-roadmap-v0.5.md` V5-Gは可変長I/Oの試作を記録している。したがって**予定を廃止したのではなく、初期科学比較で入出力変更を混ぜないため後段に分離していた**と整理する。

## 候補（最終採用未決定）

| 研究軸 | 主な候補・論点 |
|---|---|
| 入力分割 | UTF-8 byte固定、BPE/Unigram、byte fallback、causal variable byte grouping / patching |
| 表現 | 軽量local encoder、segment Embedding、共通・合成Embedding、境界の学習 |
| 出力 | 内部状態→byte列decoder、正確なcopy向けraw-byte経路、出力headの圧縮 |
| 計算との接続 | segment境界・長さ・位置・raw evidenceをFOLDのworking stateにどう渡すか |
| データ | tokenizer非依存のUTF-8原文を正本、token/segment化データはバージョン付き派生物として再生成 |

BLTなどの**予測難度に応じた可変長byte groupingは研究候補**であり、採用済み方式ではない。BPE/Unigramの固定語彙も比較対照として保持し、「tokenizer-free」自体を採用条件としない。

## どこまで実装・実証したか

- 現行小型言語モデルの実験は基本的に**UTF-8 byte＋PAD/BOS/EOS（計259語彙）**という固定単位を使用する。これは比較条件であり、最終トークナイザーの決定ではない。
- C359–C363の学習・推論・容量の受理結果は**byte固定の限定課題**での知見。独自可変長tokenizerの品質・速度を検証した結果ではない。
- C363後のFINAL読込・文章評価APIもbyte固定の参照実装。12B級は最終実用規模の参照点であり、tokenizerの成功や能力同等性を示す数字ではない。
- 元のTEST60記事は既に評価済み。将来の新Tokenizer研究で未見評価として再利用しない。

## 今後の設計上の区切り

**早期に定めるべきはI/Oインターフェース、後段で検証するのはtokenizerの具体方式。** FOLD独自コアが「必ず1 byte＝1計算step」に依存すると可変長I/Oの導入が難しくなる。少なくとも原文とsegmentの対応・boundary/position・生成時因果性・exact-copy・出力復号の境界を考慮する。実装式やnetwork形状は固定しない。

正式比較では**同じ原文・同じ課題**で、byte当たりNLL、推論品質、多言語・コード・正確な複写、encoder＋core＋decoderを含む全wall-clock、TTFT、peak RAM/VRAM、状態/KV容量、学習総費用を測る。異なるtokenizerの**tokens/sやper-token lossをそのまま比較しない**。token数削減が必ず計算効率改善になるとも仮定しない。

本書は研究範囲の整理のみ。旧実験の受理・source・閾値、C351保留、Gate F未通過、12B級参照の位置付けは保持。**C364その他の新実験や実機実行を登録しない**。
