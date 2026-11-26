# サムネイルのルール

参考チャンネルのサムネの型をそのまま使う。`python3 tools/ep.py thumbnail <slug>` が
AI背景画像（1枚・有料）と文字を合成して 1280×720 PNG を作る。

## 構図（参考チャンネルと同じ）

- **背景**：AI生成画像（16:9）。
  - 左に**日の丸の旗**（はためいている）
  - 中央に**主役の物体**を大きく、光らせる（例：巨大なダイヤモンドの結晶の中で光るチップ）
  - 右や背景に**現地の風景**（工場、海、山、青空）
  - 下側40%は文字が乗るので、比較的シンプルに
  - 人物の顔・ロゴ・文字は入れない
- **文字**：下部に2行の極太ゴシック（Dela Gothic One）、中央揃え、太い黒フチ
  - 1行目：**黄色→橙のグラデーション**（主役：「次はダイヤ半導体」）
  - 2行目：**水色→青のグラデーション**（場所/世界初/数字：「福島に世界初の工場」）

## 背景画像プロンプトの型

```
Vivid cinematic key visual for a Japanese technology news thumbnail, 16:9, bright daylight with a clear blue sky.
On the left, a large Japanese national flag waving. In the center, <主役の物体を具体的に>, huge and glowing,
sparkling with light. In the background on the right, <現地の風景：factory buildings / coastline / green mountains>.
High contrast, saturated colors, sharp focus, the lower 40% of the frame is simpler for text.
No text, no letters, no logos, no faces.
```

## チェック

- スマホの一覧サイズ（幅320px程度）で2行の文字が読めるか（1行9字まで）
- タイトルと言葉が重複しすぎていないか（サムネは「次は〇〇」、タイトルは問いと具体）
- 誇張が事実の範囲内か
