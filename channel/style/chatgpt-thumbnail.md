# ChatGPT でサムネを作る指示書（「〇〇が消える!?」型）

EP1・EP2 で伸びた型（クリック率 約5%）を、ChatGPT の画像生成で、文字まで入った一枚絵として作るための手順です。
文字が崩れた場合は、ツールで文字を重ねた合成版（各回の `youtube/thumbnail.png`）を使います。合成版の文字は必ず正しく出ます。

## 1. 型（この配置を毎回まもる）

```
┌──────────────────────────────────────┐
│ 上の行（白・黒フチ）               ［赤い札・白字］ │
│                                      │
│ 消える!?          主役の物体（右55%・大きく光る）│
│ （特大・黄→橙・赤と黒のフチ）     うしろに日の丸   │
│                                      │
│▓▓▓▓▓▓ 下の帯（紺の帯に水色→白の字）▓▓▓▓▓▓│
└──────────────────────────────────────┘
```

| 場所 | 中身 | 字数 | 例 |
|---|---|---|---|
| 上の行 | 毎日見ている「王者」や不便。「〇〇が」で終える | 4〜9字 | 水道管が／石炭の鉄が／中国製の空が／夜と雲の死角が |
| 特大 | 原則「消える!?」。言えないときは主役の数字＋「!?」 | 2〜7字 | 消える!?／40分に!?／98%再生!? |
| 下の帯 | 主役を1行で。事実の数字を入れる | 8〜15字 | 100Lで約100人がシャワー |
| 赤い札 | 場所・数・状況 | 4〜10字 | 熊本に234台／開業日は未定 |

- 「!?」は特大の行だけに使います。
- 言葉は、本編で言っている範囲にとどめます。本編で「会社によれば」「〜かもしれない」と言っている話は、サムネでは「!?」の形にします。
- ロゴ・社名のマーク・実在の人の顔は描かせません。実在の会社の公式動画に見えないようにするためと、商標や肖像の権利を守るためです。

## 2. 手順

1. **ChatGPT で新しいチャットを開きます。** 下の「いま作る3本」から、枠の中を丸ごと1つ貼って送ります。
   - ツールの「画像を作成」を選んでから送ると、確実に画像になります。
   - 正方形で出てきたら「横長で作り直して」と送ります。
2. **「3. チェック」で確認します。** 直すところがあれば、同じチャットで「4. 直し方」の文を送ります。
   - 2回直しても文字が崩れるときは、その案はやめて、合成版の `thumbnail.png` を使います。
3. **16:9 に切ります。** 同じチャットで次の文を送ります。
   > この画像の上と下を同じだけ切って 16:9 にし、1280×720 の JPG（2MB以下）にして、ダウンロードできるようにしてください。文字と赤い札は切らないでください。
4. **YouTube Studio に入れます。** 動画の「詳細」→「サムネイル」→「テストと比較」に、次の3枚を入れます。
   - AI の a
   - AI の b
   - 合成版の `thumbnail.png`
   - 結果が出るまで、そのまま回してください（YouTube が最長2週間ほどで勝ち案を決めます）。

## 3. チェック（使う前に必ず）

- [ ] 4か所の文字が、1字ずつ指示どおりになっている。とくに数字、「!?」、「ー」、送りがな、「キロ」「センチ」「%」を見る。
- [ ] スマホの一覧くらいの大きさ（親指の幅）に縮めても、上の行と特大の行が読める。
- [ ] 日の丸が「白地に赤い丸1つ」だけになっている。
- [ ] ロゴ・社名・看板の文字・ナンバープレート・はっきりした人の顔が入っていない（列車や機械の側面のマークにも注意）。
- [ ] 上と下を切ったあとも、文字と赤い札が欠けていない。

## 4. 直し方（同じチャットにそのまま送る）

| 直したいこと | 送る文 |
|---|---|
| 文字がまちがっている | 絵はこのままで、文字だけ直してください。上の行は「◯◯」、特大は「◯◯」、下の帯は「◯◯」、赤い札は「◯◯」です。1字も変えないでください。 |
| 1か所だけちがう | 下の帯の「（今の字）」を「（正しい字）」に直してください。ほかは変えないでください。 |
| 特大の行が小さい | 「◯◯」をもっと大きくして、画面の高さの3分の1くらいにしてください。 |
| 文字が読みにくい | 画面の左側を少し暗くして、文字の黒いフチを太くしてください。 |
| ロゴやマークが出た | （場所）のマークと文字を消して、無地にしてください。 |
| 人の顔が出た | 人物は小さく、後ろ姿にして、顔が見えないようにしてください。 |
| 旗がおかしい | 旗は、白地に赤い丸1つだけの日本の国旗にしてください。 |
| 主役が小さい | （主役）を今の1.5倍くらいに大きくして、画面の右半分をほぼ埋めてください。 |

## 5. いま作る3本（EP3・EP4・EP5）

それぞれ AI の a と b を作り、合成版の `thumbnail.png` とあわせて3枚で「テストと比較」に入れます。

### EP3 超電導リニア（差し替え用）

- 合成版（3枚目）：`productions/20261205-superconducting-maglev/youtube/thumbnail.png`（新幹線で1時間半が／40分に!?／10センチ浮いて時速500キロ＋札「開業日は未定」）

**a：新幹線で1時間半が／40分に!?／10センチ浮いて時速500キロ＋札「開業日は未定」**

```
A YouTube thumbnail for a Japanese technology news channel, landscape. Photorealistic, hyper-detailed commercial key visual with vivid saturated colors, bright daylight, a deep blue sky with a few white clouds, high contrast and sharp focus. The main subject: a huge, sleek white high-speed maglev train with a very long pointed aerodynamic nose and a thin dark blue stripe (a generic original design with no markings or logos), floating slightly above a U-shaped concrete guideway on a tall viaduct, a glowing cyan gap of light underneath it, strong motion streaks behind it. Green forested mountains of Yamanashi below. Composition: the main subject is huge, sharp and glowing with cyan-blue light accents, filling the right 55% of the frame. A large Japanese national flag (a plain white field with a single red disc, nothing else on it) waves behind the main subject, in the middle right. Snow-capped Mount Fuji rises in the far distance. The left 45% of the frame is simpler and slightly darker (a soft dark gradient from the left edge) so the text stands out. Exactly four text elements, all in an ultra-bold heavy Japanese gothic typeface like a TV variety-show caption, with drop shadows: (1) upper left: 「新幹線で1時間半が」 in pure white with a thick black outline, about 12% of the frame height. (2) directly below it on the left, the largest element of the whole image: 「40分に!?」, about 28% of the frame height and up to 60% of the frame width, bright yellow-to-orange vertical gradient fill, a thick red outline and a thicker black outer outline, tilted slightly up to the right. (3) near the bottom: a full-width dark navy semi-transparent band, with 「10センチ浮いて時速500キロ」 centered in it in a bright cyan-to-white gradient fill with a black outline, spanning most of the width. (4) upper right corner: a small red rectangular badge with a thick white border, tilted slightly counterclockwise, with 「開業日は未定」 in white. The picture will be cropped to 16:9 by cutting about 8% off the top and 8% off the bottom: keep every letter and the badge at least 11% of the image height away from the top and bottom edges. Render every Japanese character exactly as given, with no missing, extra or altered characters, no translation and no romaji. No other text anywhere in the image. No logos, brand names, emblems, signage, license plates or watermarks. No recognizable real person; any worker is small, seen from behind, face not visible.
```

**b：車輪の速さの限界が／消える!?／10センチ浮いて時速500キロ＋札「開業日は未定」**

```
A YouTube thumbnail for a Japanese technology news channel, landscape. Photorealistic, hyper-detailed commercial key visual with vivid saturated colors, bright daylight, a deep blue sky with a few white clouds, high contrast and sharp focus. The main subject: a huge, sleek white high-speed maglev train with a very long pointed aerodynamic nose (a generic original design with no markings or logos), floating above a U-shaped concrete guideway with a clearly visible glowing cyan gap of light between the train and the guideway, motion streaks behind it. Green forested mountains of Yamanashi below. In the lower left background, a translucent ghost image of an ordinary steel train wheel on a steel rail is dissolving into glittering particles of light. Composition: the main subject is huge, sharp and glowing with cyan-blue light accents, filling the right 55% of the frame. A large Japanese national flag (a plain white field with a single red disc, nothing else on it) waves behind the main subject, in the middle right. Snow-capped Mount Fuji rises in the far distance. The left 45% of the frame is simpler and slightly darker (a soft dark gradient from the left edge) so the text stands out. Exactly four text elements, all in an ultra-bold heavy Japanese gothic typeface like a TV variety-show caption, with drop shadows: (1) upper left: 「車輪の速さの限界が」 in pure white with a thick black outline, about 12% of the frame height. (2) directly below it on the left, the largest element of the whole image: 「消える!?」, about 28% of the frame height and up to 60% of the frame width, bright yellow-to-orange vertical gradient fill, a thick red outline and a thicker black outer outline, tilted slightly up to the right. (3) near the bottom: a full-width dark navy semi-transparent band, with 「10センチ浮いて時速500キロ」 centered in it in a bright cyan-to-white gradient fill with a black outline, spanning most of the width. (4) upper right corner: a small red rectangular badge with a thick white border, tilted slightly counterclockwise, with 「開業日は未定」 in white. The picture will be cropped to 16:9 by cutting about 8% off the top and 8% off the bottom: keep every letter and the badge at least 11% of the image height away from the top and bottom edges. Render every Japanese character exactly as given, with no missing, extra or altered characters, no translation and no romaji. No other text anywhere in the image. No logos, brand names, emblems, signage, license plates or watermarks. No recognizable real person; any worker is small, seen from behind, face not visible.
```

### EP4 水を回す箱

- 合成版（3枚目）：`productions/20261206-water-recycling/youtube/thumbnail.png`（水道管が／消える!?／100Lで約100人がシャワー＋札「熊本に234台」）

**a：水道管が／消える!?／100Lで約100人がシャワー＋札「熊本に234台」**

```
A YouTube thumbnail for a Japanese technology news channel, landscape. Photorealistic, hyper-detailed commercial key visual with vivid saturated colors, bright daylight, a deep blue sky with a few white clouds, high contrast and sharp focus. The main subject: a huge, compact, waist-high white and light-blue water recycling machine, a plain box-shaped unit with a few hoses (a generic original design with no markings), with a glowing loop of crystal-clear water arcing out of its top and flowing back into it, sparkling water droplets in the air. Beside it, a light-blue shower tent at a disaster evacuation shelter in a small Japanese town with green mountains. In the lower left background, a section of old rusty underground water pipes is cracking apart and dissolving into glittering dust. Composition: the main subject is huge, sharp and glowing with cyan-blue light accents, filling the right 55% of the frame. A large Japanese national flag (a plain white field with a single red disc, nothing else on it) waves behind the main subject, in the middle right. The left 45% of the frame is simpler and slightly darker (a soft dark gradient from the left edge) so the text stands out. Exactly four text elements, all in an ultra-bold heavy Japanese gothic typeface like a TV variety-show caption, with drop shadows: (1) upper left: 「水道管が」 in pure white with a thick black outline, about 12% of the frame height. (2) directly below it on the left, the largest element of the whole image: 「消える!?」, about 28% of the frame height and up to 60% of the frame width, bright yellow-to-orange vertical gradient fill, a thick red outline and a thicker black outer outline, tilted slightly up to the right. (3) near the bottom: a full-width dark navy semi-transparent band, with 「100Lで約100人がシャワー」 centered in it in a bright cyan-to-white gradient fill with a black outline, spanning most of the width. (4) upper right corner: a small red rectangular badge with a thick white border, tilted slightly counterclockwise, with 「熊本に234台」 in white. The picture will be cropped to 16:9 by cutting about 8% off the top and 8% off the bottom: keep every letter and the badge at least 11% of the image height away from the top and bottom edges. Render every Japanese character exactly as given, with no missing, extra or altered characters, no translation and no romaji. No other text anywhere in the image. No logos, brand names, emblems, signage, license plates or watermarks. No recognizable real person; any worker is small, seen from behind, face not visible.
```

**b：水道につながずに／98%再生!?／100Lで約100人がシャワー＋札「熊本に234台」**

```
A YouTube thumbnail for a Japanese technology news channel, landscape. Photorealistic, hyper-detailed commercial key visual with vivid saturated colors, bright daylight, a deep blue sky with a few white clouds, high contrast and sharp focus. The main subject: a huge, compact, waist-high white and light-blue water recycling machine (a generic original design with no markings) in front of a Japanese school gymnasium used as an evacuation shelter, with a light-blue shower tent beside it. Grey used water flows into the machine through a clear hose and comes back out as sparkling crystal-clear water, forming a big glowing circular loop around the machine. Composition: the main subject is huge, sharp and glowing with cyan-blue light accents, filling the right 55% of the frame. A large Japanese national flag (a plain white field with a single red disc, nothing else on it) waves behind the main subject, in the middle right. The left 45% of the frame is simpler and slightly darker (a soft dark gradient from the left edge) so the text stands out. Exactly four text elements, all in an ultra-bold heavy Japanese gothic typeface like a TV variety-show caption, with drop shadows: (1) upper left: 「水道につながずに」 in pure white with a thick black outline, about 12% of the frame height. (2) directly below it on the left, the largest element of the whole image: 「98%再生!?」, about 28% of the frame height and up to 60% of the frame width, bright yellow-to-orange vertical gradient fill, a thick red outline and a thicker black outer outline, tilted slightly up to the right. (3) near the bottom: a full-width dark navy semi-transparent band, with 「100Lで約100人がシャワー」 centered in it in a bright cyan-to-white gradient fill with a black outline, spanning most of the width. (4) upper right corner: a small red rectangular badge with a thick white border, tilted slightly counterclockwise, with 「熊本に234台」 in white. The picture will be cropped to 16:9 by cutting about 8% off the top and 8% off the bottom: keep every letter and the badge at least 11% of the image height away from the top and bottom edges. Render every Japanese character exactly as given, with no missing, extra or altered characters, no translation and no romaji. No other text anywhere in the image. No logos, brand names, emblems, signage, license plates or watermarks. No recognizable real person; any worker is small, seen from behind, face not visible.
```

### EP5 レーダー衛星

- 合成版（3枚目）：`productions/20261209-radar-satellite/youtube/thumbnail.png`（夜と雲の死角が／消える!?／夜も雲の下も見えるレーダー衛星＋札「九州の町工場25社以上」）

**a：夜と雲の死角が／消える!?／夜も雲の下も見えるレーダー衛星＋札「九州の町工場25社以上」**

```
A YouTube thumbnail for a Japanese technology news channel, landscape. Photorealistic, hyper-detailed commercial key visual with vivid saturated colors, bright daylight, a deep blue sky with a few white clouds, high contrast and sharp focus. The main subject: a huge compact radar satellite in orbit high in the sky, a small cube-shaped body with two solar panels and a large gleaming silver umbrella-like parabolic dish antenna made of thin curved spring ribs and fine metal mesh, fully deployed (a generic original design with no markings). A bright cyan radar beam shoots from the dish down through a thick layer of dark storm clouds to a small Japanese town with a modest machine shop far below. Where the cyan beam passes, the dark storm clouds are torn open and dissolve into glittering particles of light, revealing the town clearly. Composition: the main subject is huge, sharp and glowing with cyan-blue light accents, filling the right 55% of the frame. A large Japanese national flag (a plain white field with a single red disc, nothing else on it) waves behind the main subject, in the middle right. The left 45% of the frame is simpler and slightly darker (a soft dark gradient from the left edge) so the text stands out. Exactly four text elements, all in an ultra-bold heavy Japanese gothic typeface like a TV variety-show caption, with drop shadows: (1) upper left: 「夜と雲の死角が」 in pure white with a thick black outline, about 12% of the frame height. (2) directly below it on the left, the largest element of the whole image: 「消える!?」, about 28% of the frame height and up to 60% of the frame width, bright yellow-to-orange vertical gradient fill, a thick red outline and a thicker black outer outline, tilted slightly up to the right. (3) near the bottom: a full-width dark navy semi-transparent band, with 「夜も雲の下も見えるレーダー衛星」 centered in it in a bright cyan-to-white gradient fill with a black outline, spanning most of the width. (4) upper right corner: a small red rectangular badge with a thick white border, tilted slightly counterclockwise, with 「九州の町工場25社以上」 in white. The picture will be cropped to 16:9 by cutting about 8% off the top and 8% off the bottom: keep every letter and the badge at least 11% of the image height away from the top and bottom edges. Render every Japanese character exactly as given, with no missing, extra or altered characters, no translation and no romaji. No other text anywhere in the image. No logos, brand names, emblems, signage, license plates or watermarks. No recognizable real person; any worker is small, seen from behind, face not visible.
```

**b：1トン級の衛星が／5分の1に!?／重さ180キロ台のレーダー衛星＋札「九州の町工場25社以上」**

```
A YouTube thumbnail for a Japanese technology news channel, landscape. Photorealistic, hyper-detailed commercial key visual with vivid saturated colors, bright daylight, a deep blue sky with a few white clouds, high contrast and sharp focus. The main subject: a huge compact radar satellite (a small cube-shaped body with two solar panels and a large gleaming silver umbrella-like parabolic mesh dish antenna, a generic original design with no markings) in orbit, in front of a much larger, bulky old-style radar satellite with long flat panel antennas that appears only as a pale translucent silhouette behind it. Below, a sea of white clouds and the green coastline of Kyushu. Composition: the main subject is huge, sharp and glowing with cyan-blue light accents, filling the right 55% of the frame. A large Japanese national flag (a plain white field with a single red disc, nothing else on it) waves behind the main subject, in the middle right. The left 45% of the frame is simpler and slightly darker (a soft dark gradient from the left edge) so the text stands out. Exactly four text elements, all in an ultra-bold heavy Japanese gothic typeface like a TV variety-show caption, with drop shadows: (1) upper left: 「1トン級の衛星が」 in pure white with a thick black outline, about 12% of the frame height. (2) directly below it on the left, the largest element of the whole image: 「5分の1に!?」, about 28% of the frame height and up to 60% of the frame width, bright yellow-to-orange vertical gradient fill, a thick red outline and a thicker black outer outline, tilted slightly up to the right. (3) near the bottom: a full-width dark navy semi-transparent band, with 「重さ180キロ台のレーダー衛星」 centered in it in a bright cyan-to-white gradient fill with a black outline, spanning most of the width. (4) upper right corner: a small red rectangular badge with a thick white border, tilted slightly counterclockwise, with 「九州の町工場25社以上」 in white. The picture will be cropped to 16:9 by cutting about 8% off the top and 8% off the bottom: keep every letter and the badge at least 11% of the image height away from the top and bottom edges. Render every Japanese character exactly as given, with no missing, extra or altered characters, no translation and no romaji. No other text anywhere in the image. No logos, brand names, emblems, signage, license plates or watermarks. No recognizable real person; any worker is small, seen from behind, face not visible.
```

## 6. 次の回からのひな形（空欄【】を埋めて貼る）

ふつうは、私が毎回 `productions/<slug>/youtube/thumbnail-prompts.md` に、そのまま貼れる形で作ります。
ご自分で言葉を変えて作りたいときは、このひな形を使ってください（日本語のままで大丈夫です）。

```
YouTubeのサムネイル画像を1枚作ってください。横長。日本の新技術を紹介するチャンネル用です。

【絵】
・写真のようにリアルで色が鮮やかな広告ビジュアル。明るい昼の光、濃い青空に白い雲が少し。くっきり、コントラスト強め。
・主役：【主役の物体を具体的に。実在の製品そのままにせず「マークのない、オリジナルのデザイン」と書く】。画面の右55%に大きく、シアン色の光をまとって輝かせる。
・消えていくもの：【例：左下の奥で、古い錆びた水道管がひび割れて、光の粒になって消えていく】（なければこの行を消す）
・背景：【現場の風景。例：避難所のシャワーテント、緑の山と小さな日本の町】
・主役のうしろの右寄りに、大きな日本の国旗（白地に赤い丸1つだけ）がはためいている。
・画面の左45%は文字が読めるように、少し暗く、シンプルにする。

【文字】太い日本語ゴシック（バラエティ番組のテロップ風）、すべて影つき。次の4つだけ。
1. 左上：「【上の行】」白、太い黒フチ。画面の高さの12%くらい。
2. その下・左：「【特大】」画像でいちばん大きい文字。画面の高さの28%くらい。黄色→オレンジのグラデーション、太い赤フチの外にさらに太い黒フチ。少し右上がり。
3. 下：横いっぱいの濃い紺の半透明の帯に「【下の帯】」。水色→白のグラデーション、黒フチ。
4. 右上の角：白い太枠の赤い札に「【赤い札】」白文字。少し左に傾ける。

【守ること】
・あとで上下を約8%ずつ切って16:9にするので、文字と札は、上下の端から画像の高さの11%以上はなす。
・文字は上の4つを1字も変えない（足さない・抜かない・英語にしない）。ほかの文字は入れない。
・ロゴ、ブランド名、看板の文字、ナンバープレート、透かしは入れない。
・実在の人とわかる顔は入れない（人を入れるなら小さく後ろ姿）。
```

## 7. 料金と、私が作る場合

- ChatGPT で作るときは、ChatGPT のプランの範囲で作れます。API の料金はかかりません。
- 私が API で作る場合は `python3 tools/ep.py thumbai <slug> --yes` を使います。費用は1案1枚で、これまでのサムネ背景1枚と同じです。予算が0のあいだは、毎回承認をいただいてから作ります。
