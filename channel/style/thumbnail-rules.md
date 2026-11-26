# サムネイルのルール

`/yt-thumbnail`（`tools/ep.py thumbnail`）が作る。1280×720 PNG。

## 構図

- **背景**：AI生成画像（16:9）。主役の物体を中央〜右寄りに大きく、背景に現地を思わせる風景（工場・海・山）。
  日本らしさを示す要素（日の丸の旗、日本の地方の風景）を1つ入れる。人物の顔は入れない。
  画像の下側40%は文字が乗るので、暗めで情報量の少ない構図にする。
- **文字**：下部に2行の極太ゴシック（Dela Gothic One）。
  - 1行目：白文字＋黒の太いフチ（何が起きたか）
  - 2行目：赤（#E60012）文字＋白フチ＋外側に黒フチ（どこで/世界初/数字）
- **バッジ**：左上に「実用化の通信簿 ★★★☆☆」の小さな札（通信簿の総合点。★は第9章の採点の平均を四捨五入）。
- 参考チャンネルの配色（黄色/水色の文字）とは変える。

## 背景画像プロンプトの型

```
Cinematic editorial key visual, 16:9. <主役の物体> displayed large in the center-right,
glowing softly, with <現地の風景> in the background under a clear sky. A Japanese national flag
waves on the left side. Strong contrast, vivid but natural colors, the lower 40% of the frame is darker
and simple. No text, no letters, no logos, no faces.
```

## チェック

- スマホの一覧サイズ（幅320px程度）で2行の文字が読めるか
- タイトルと言葉が重複していないか
- 誇張が事実の範囲内か
