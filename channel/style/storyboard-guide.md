# 絵コンテ（episode.yaml）の書き方

`/yt-storyboard` が `script.md` を **シーン（＝1ショット）** に分割し、`productions/<slug>/episode.yaml` を書く。
`tools/ep.py` がこれを Hypit のソース・図表・Run に変換する。**episode.yaml がこの回の映像と読み上げの正本**。
画面の型は参考動画の解析（`references/ship-engine/ANALYSIS.md`）に合わせる。完全な例：`templates/episode.example.yaml`

## 目標の配分（21〜22分・1本あたり）

| 項目 | 目安 | 参考動画 |
|---|---|---|
| ショット数 | 140〜170 | 157 |
| 1ショットの長さ | 35〜110字（約6〜19秒）、平均 45〜55字 | 中央値6.5秒・平均8.4秒 |
| 実写の動画（`type: video`） | 約5〜6割 | 約6割 |
| 写真（`type: photo`） | 約2〜3割 | 約2割 |
| 図・グラフ・地図・2枚並べ | 約1割 | 約1割 |
| 白フラッシュ（`transition: flash`） | 12〜18回 | 約17回 |
| 枠つき（`frame:`） | 15〜20回 | 約20回 |
| 実写の上の文字（`headline`） | 6〜10回 | 約8回 |
| 情報パネル（`panel`） | 6〜8回 | 約8回 |
| 2つの箱（`link`） | 4〜6回 | 約5回 |
| 大きな数字（`bignum`） | 3〜4回 | 3回 |

`python3 tools/ep.py lint <slug>` が実写/写真/図表の数と白フラッシュの回数を表示する。

## 構造

```yaml
slug: 20261126-diamond
title: 仮タイトル
next: 次回予告のタイトル（エンドカードに出る）
chapters:
  - title: null                    # フック・自己紹介と約束・答え・CTA は見出しなし
    scenes:
      - text: 2026年5月、福島県[[大熊町|おおくままち]]。     # 読み上げる文（このショットの間に流れる）
        visual:
          type: video
          stock: aerial view coastal town japan morning      # Pexels の検索語（英語）
          prompt: Aerial view at dawn of a quiet coastal town in Fukushima, ...   # キーが無いときの代わりの写真
          label: 福島県大熊町（イメージ）
  - title: シリコンが壊れる場所       # 見出しのある章
    scenes:
      - text: シリコンが壊れる場所。…
        transition: flash             # 話題の切り替わりに白フラッシュ＋シュッ
        visual: {type: title, stock: nuclear power plant coast aerial, prompt: ...}   # 章タイトルを実写の上に
```

## visual の種類

### 実写・写真（9割）

| フィールド | 内容 |
| --- | --- |
| `type: video` | 実写の映像素材。`stock:` に Pexels の検索語（英語・具体的に「cargo ship sailing ocean aerial」）。`prompt:` を必ず併記（Pexels のキーが無い環境では AI 写真で代用）。`src:` でローカルファイルも可。`start:` で開始秒 |
| `type: photo` | AI 生成のイメージ写真。`prompt` は英語で「被写体 → 状況 → 場所 → 光と色」 |
| `motion` | `push-in` / `pull-out` / `pan-left` / `pan-right` / `still`（写真は省略時に自動で変化。実写は既定 still） |
| `frame` | 枠つき：`blur`（同じ素材をぼかした背景）/ `grid`（紺の方眼）/ `cork`（コルクボード）/ `dark`（暗い星空）。`true` は blur |
| 重ね文字（1つまで） | `headline: {text, sub, style}` style = `plain`（中央に大きく）/ `glitch`（赤青ずれで出る）/ `marker`（黄色いマーカー）/ `box`（角かっこの枠）/ `band`（暗い帯）<br>`bignum: {value, unit, label}` 大きな数字<br>`panel: {title, items, side: left/right}` 情報パネル<br>`link: {left, right}` 2つの箱を点線でつなぐ<br>`name: {name, role, org}` 人物名（顔の写真は使わない） |
| `label` | 左下の地名札・「イメージ」の表示 |
| `callouts` | 引き出し線とラベル `[{x, y, text}]`（x/y は画面の%）。画像を見てから位置を決める（コンタクトシートの後） |
| `reuse: s012` | 別シーンの写真を再利用 |

### 図・カード（1割）

| type | 見た目 | 必須 | 任意 |
| --- | --- | --- | --- |
| `title` | 章タイトル。`stock`/`prompt` を付けると**実写/写真の上**に（参考動画の型。基本はこれ）。無ければ紺の方眼 | — | `stock`, `prompt`, `title` |
| `pair` | 暗い背景に枠つき写真を左右に並べ、下にキャプション | `left: {prompt, caption}`, `right: {prompt, caption}` | — |
| `map` | 日本地図で県を金色に | `pref` | `name`, `sub`, `note` |
| `bars` | 明るい方眼の棒グラフ（強調は金色） | `title`, `items: [{label, value, display}]` | `unit`, `note`, `highlight` |
| `compare` | 2列比較 | `left: {title, items}`, `right: {title, items}` | `title`, `note` |
| `timeline` | 年表 | `items: [{when, text}]` | `title`, `now` |
| `number` | 暗い背景に大きな数字（実写がない場合。基本は photo/video の `bignum`） | `value`, `label` | `unit`, `sub`, `note` |
| `bullets` / `quote` / `person` | 紺の方眼の箇条書き / 引用 / 人物名（写真がない場合） | — | — |

## 転換

- 基本はカット（短いクロスフェード）。
- `transition: flash`（シーン直下に書く）で、そのシーンの頭に **白フラッシュ＋シュッ**。話題が変わるところに1本で12〜18回。
  章の頭とは限らない（参考動画でも章タイトルの前に無いことがある）。

## prompt / stock の書き方

- `stock`：Pexels の検索語。英語で具体的に（被写体＋動き＋場所＋撮り方）。日本固有のものは「japan」を入れる。
  実在企業の工場は出てこないので、**同じ種類の現場**（factory workers assembling engine、cargo ship port cranes）で探す。
- `prompt`：AI 写真。`config.yaml` の `style_prefix` と `suffix` は自動で付く。実在の人物の顔・ロゴ・看板の文字は描かせない。
  人物は後ろ姿・遠景・手元・防護服。実在の施設を写実的に描くときは `label: 〇〇（イメージ）`。
- 図解の代わりに「technical cutaway illustration of ..., clean white background」で構造図風の画像を作り、`callouts` で名前を付ける。
- 似た絵を続けない（寄り/引き、屋内/屋外、物/人/風景を交互に）。
