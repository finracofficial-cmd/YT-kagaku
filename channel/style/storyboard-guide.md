# 絵コンテ（episode.yaml）の書き方

`/yt-storyboard` が `script.md` を **シーン（＝1枚の絵）** に分割し、`productions/<slug>/episode.yaml` を書く。
`tools/ep.py compile` がこれを Hypit のソース・図表カード・Run に変換する。
**episode.yaml がこの回の映像と読み上げの正本**。台本の文言を直すときも episode.yaml を直す。
映像の型は参考チャンネルと同じ（`references/channel/STRUCTURE.md` の「映像の型」）。完全な例：`templates/episode.example.yaml`

## 構造

```yaml
slug: 20261126-diamond
title: 仮タイトル
next: 次回予告のタイトル（エンドカードに出る）
chapters:
  - title: null              # フック・自己紹介・答え・CTA は見出しなし（タイトルカードなし）
    scenes:
      - text: 2026年5月、福島県[[大熊町|おおくままち]]。     # 読み上げる文（このシーンの間に流れる）
        visual:
          type: photo
          prompt: Aerial view of a quiet coastal town in Fukushima at dawn, ...
          label: 福島県大熊町（イメージ）
  - title: 千葉の白い粉        # 見出しのある章。最初のシーンは type: title
    scenes:
      - text: 千葉の白い粉。…
        visual: {type: title}
```

script.md の `## フック` `## 自己紹介と約束` `## 答え` `## CTA` は `title: null` の章にする（見出しを読まないので）。
連続する見出しなしブロック（フック＋自己紹介）は1つの章にまとめてよい。

## シーンの長さ

- 1シーン **35〜110字**（約6〜19秒）。平均55〜70字（参考チャンネルは約10秒ごとに絵が変わる）。1章あたり8〜16シーン。
- 数字カード・グラフは、その数字を言う文と同じシーンに置く。
- 見出しのある章の最初のシーンは必ず `type: title`（見出しを読む文）。

## visual の種類

### 写真（全体の6〜7割）

| フィールド | 内容 |
| --- | --- |
| `type: photo` | AI生成のイメージ写真 |
| `prompt` | 英語。被写体 → 状況 → 場所 → 光と色（下の「prompt の書き方」） |
| `motion` | `push-in` / `pull-out` / `pan-left` / `pan-right` / `still`（省略時は自動で変化） |
| `frame: true` | **枠つき写真**：同じ写真をぼかして暗くした背景の上に、白枠の写真を小さめに重ねる（参考チャンネルで多用） |
| `reuse: s012` | 別シーンの写真を再利用（別のズームで） |
| 重ね文字（どれか1つ） | `headline: {text, sub}` 写真の中央に暗い帯と大きな白文字（「本格生産」「2028年度」）／ `panel: {title, items}` 写真の左に暗いパネルと箇条書き／ `name: {name, role, org}` 人物名テロップ（顔の写真は使わず、研究所や工場の写真に重ねる） |
| `label` | 左下の小さな札（地名・「イメージ」の表示）。重ね文字と併用できる |

### 図表カード

| type | 見た目 | 必須 | 任意 |
| --- | --- | --- | --- |
| `title` | 紺の方眼に白い大きな文字（章タイトル） | — （章の `title` を使う） | `title` |
| `number` | 暗い背景に大きな白い数字 | `value`, `label` | `unit`, `sub`, `note`（出典） |
| `bars` | 明るい背景の棒グラフ、強調は金色 | `title`, `items: [{label, value, display}]` | `unit`, `note`, `highlight`（0始まり） |
| `compare` | 明るい背景の2列比較 | `left: {title, items}`, `right: {title, items}` | `title`, `note` |
| `timeline` | 明るい背景の年表 | `items: [{when, text}]` | `title`, `now`（強調する番号） |
| `bullets` | 紺の方眼に箇条書き（写真がないとき。写真があるなら photo の `panel`） | `title`, `items` | `note` |
| `quote` | 暗い背景に人物の言葉 | `text`, `who` | `role`, `note` |
| `person` | 暗い背景に人物名（写真なし） | `name`, `role` | `org` |
| `map` | 日本地図で県を金色に | `pref`（県名。例 `福島県`、複数は配列） | `name`（大きな地名）, `sub`, `note` |

## photo の prompt の書き方

- 英語で、**被写体 → 状況 → 場所 → 光と色** の順に1〜3文。`config.yaml` の `style_prefix` と `suffix` は自動で付く。
- 参考チャンネルの絵柄：工場の外観・内部、研究室の装置、素材のクローズアップ、町や港の風景、空撮、作業する人の手元。
  ニュース・ドキュメンタリー写真の質感。
- 実在の人物の顔、企業ロゴ、看板の文字は描かせない。人物は後ろ姿・遠景・手元・防護服。
- 実在の施設・製品を写実的に描くときは `label: 〇〇（イメージ）`。
- 似た絵を続けない（寄り/引き、屋内/屋外、物/人/風景を交互に）。

## よくある組み立て（参考チャンネルの並び）

- フック：`photo`（空撮・町）→ `photo + headline`（「世界初」など）→ `number`（主役の数字）→ `photo`
- 会社紹介：`map` → `photo + label`（工場のイメージ）→ `photo + name`（社長）→ `quote` → `bars`（人員計画など）
- なぜ〇〇なのか：`title` → `photo` → `compare` or `bars`（性能比較）→ `photo frame:true`
- 最新成果：`title` → `photo + label` → `number`（記録値）→ `photo frame:true`
- 弱点と疑問：`title` → `photo + panel`（課題の一覧）→ 各課題の `photo` / `number`
- いつ買えて、いくらなのか：`title` → `timeline` → `number`（投資額）→ `photo`
- では世界は：`title` → `map` は使わず `photo + panel`（各国の動き）→ `bars`（特許・シェア）
- CTA：`photo`（工場や風景の引き）を長めに
