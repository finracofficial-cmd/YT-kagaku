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

## AI 一枚絵（2026-12-08 から第1案）

参考チャンネルのサムネは、文字まで画像生成で1枚に描いた絵（主役の物体を大きく・日の丸・青空・富士山・工場、
下に極太の2行）。オーナーの EP1・EP2 も ChatGPT で作った一枚絵で、クリック率 5% 前後。
meta.yaml の `thumbnail_ai` に2〜3案を書き、`python3 tools/ep.py thumbai <slug>` で作る
（`youtube/thumbnail-ai-<name>.jpg`・有料1案1枚＝これまでの背景1枚と同じ単価。予算0のあいだは承認後に `--yes`）。
同時に `youtube/thumbnail-prompts.md`（ChatGPT にそのまま貼るプロンプト）も出る。オーナーが ChatGPT で作るなら API の料金はかからない。

| 欄 | 中身 | 字数 | 例（参考チャンネル） |
|---|---|---|---|
| `line1` | 黄→橙の行（`layout: label` なら赤い札・白字） | 4〜9字 | 水素95%の船エンジン／充電待ちが消える／人手不足 |
| `line2` | 水色→青の行（`label` なら白い箱・黒字） | 6〜11字 | 重油の船が消える／走りながら充電／国産の人型ロボット |
| `scene` | 主役の物体と現場（英語）。ロゴ・顔・文字は描かせない | — | 「a huge ... (a generic original design with no markings)」 |
| `layout` | `bottom2`（既定・下に2行）か `label`（赤札＋白箱） | — | |
| `fuji` | true で遠景に富士山 | — | |

- 2行のどちらかに **王者が消える** か **主役の数字** を入れる。「!?」は1回まで。事実の範囲（会社の発表は本編で「会社によれば」と言っているもの）。
- **出来た絵は必ず目で見る**：文字が1字ずつ正しいか（数字・送りがな・「ー」）、ロゴや看板の文字・実在の人の顔が出ていないか、
  日の丸が正しいか（白地に赤丸だけ）。1字でも違えば、その案だけ `--force` で作り直すか、下の kieru 型（文字は合成なので必ず正しい）を使う。
- 「テストと比較」は AI 2案＋kieru 1案の3枚を基本にする。

## 文字の型：「〇〇が消える!?」（文字を合成する型。AI 一枚絵の文字が崩れたときの予備）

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
