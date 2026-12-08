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
- **文字（前の2行型・`thumbnail_alt` の tsugi）**：下部に2行の極太ゴシック（Dela Gothic One）、中央揃え、太い黒フチ
  - 1行目：**黄色→橙のグラデーション**（主役：「次はダイヤ半導体」）
  - 2行目：**水色→青のグラデーション**（場所/世界初/数字：「福島に世界初の工場」）

## 文字の型：「〇〇が消える!?」（2026-12-08 から既定）

オーナーが公開時に自作したサムネのうち、この型の2本（EP1・EP2）が伸び、文字の多い EP3 は伸びなかった
（`channel/topics/performance.md`）。meta.yaml の `thumbnail` に `style: kieru` と次の4つを書く（背景は上の構図のまま）。

| 欄 | 位置・色 | 字数 | 例 |
|---|---|---|---|
| `top` | 左上・白（黒フチ） | 4〜8字 | 水道管が／石炭の鉄が／中国製の空が |
| `main` | 左・特大の黄（赤と黒のフチ） | 2〜6字 | 消える!?／40分に!? |
| `bottom` | 下の紺の帯・水色 | 8〜14字 | 100Lで約100人がシャワー |
| `badge` | 右上の赤い札・白 | 4〜7字 | 熊本に234台／開業日は未定 |

- `main` は原則「消える!?」。置き換えが言えないテーマは、主役の数字に「!?」（「40分に!?」）。「!?」はここだけ。
- `bottom` と `badge` は事実そのもの（会社の発表なら本編で「会社によれば」と言っていること）。
- **別案を2つ** `thumbnail_alt` に書く（YouTube Studio の「テストと比較」で3枚を試す）：
  `{name: b, style: kieru, top, main, bottom, badge}`（主役を言い換えた案）と `{name: tsugi, line1, line2}`（前の2行型）。
  `python3 tools/ep.py thumbnail <slug>` が `youtube/thumbnail.png`・`thumbnail-b.png`・`thumbnail-tsugi.png` を作る（背景は1枚を共用・追加料金なし）。

## 背景画像プロンプトの型

```
Vivid cinematic key visual for a Japanese technology news thumbnail, 16:9, bright daylight with a clear blue sky.
On the left, a large Japanese national flag waving. In the center, <主役の物体を具体的に>, huge and glowing,
sparkling with light. In the background on the right, <現地の風景：factory buildings / coastline / green mountains>.
High contrast, saturated colors, sharp focus, the lower 40% of the frame is simpler for text.
No text, no letters, no logos, no faces.
```

## チェック

- スマホの一覧サイズ（幅320px程度）で「消える!?」と下の帯が読めるか。文字が赤札や画面の端にかかっていないか
- タイトルと言葉が重複しすぎていないか（サムネは「次は〇〇」、タイトルは問いと具体）
- 誇張が事実の範囲内か
