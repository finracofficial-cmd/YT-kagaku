# 絵コンテ（episode.yaml）の書き方

`/yt-storyboard` が `script.md` を **シーン（＝1枚の絵）** に分割し、`productions/<slug>/episode.yaml` を書く。
`tools/ep.py compile` がこれを Hypit のソース（`authors/main.svml`）・図表カード・Run に変換する。
**episode.yaml がこの回の映像の唯一の正本**。台本の文言を直すときも episode.yaml を直す。

完全な例：`templates/episode.example.yaml`

## 構造

```yaml
slug: 20261126-diamond
title: 仮タイトル
chapters:
  - id: intro              # 英小文字・数字・ハイフン
    title: null            # 導入は見出しなし。それ以外は章タイトル（カードに出る）
    scenes:
      - text: 2026年5月、福島県の[[大熊町|おおくままち]]。   # 読み上げる文（このシーンの間に流れる）
        visual:
          type: photo
          prompt: A quiet coastal town in Fukushima at dawn, ...
          motion: push-in
      - text: ここで作っているのは、ダイヤモンドです。
        visual: {type: number, value: "世界初", label: "量産を見据えた工場", note: "会社発表"}
```

## シーンの長さ

- 1シーン **35〜110字**（約6〜20秒）。平均60〜80字。1章あたり8〜14シーン。
- 数字カード・グラフは、その数字を言う文と同じシーンに置く。
- 章の最初のシーンは必ず `type: title`（章見出しを読む文）。導入の最初のシーンは強い `photo`。

## visual の種類

| type | 用途 | 必須フィールド | 任意 |
| --- | --- | --- | --- |
| `photo` | AI生成のイメージ写真 | `prompt`（英語、被写体・場所・光・色） | `motion`, `label`（左下に出す地名などの札）, `reuse`（他シーンの画像を再利用: シーン番号 `s012`） |
| `title` | 章タイトル（黒板） | — （章の `title` を使う） | `kicker`（例「第3章」） |
| `number` | 大きな数字 | `value`, `label` | `unit`, `note`（出典・注記） |
| `bars` | 棒グラフ（2〜5本） | `title`, `items: [{label, value, display}]` | `unit`, `note`, `highlight`（強調する項目の番号, 0始まり） |
| `bullets` | 箇条書き | `title`, `items: [..]` | `note` |
| `compare` | 2列比較 | `left: {title, items}`, `right: {title, items}` | `title`, `note` |
| `timeline` | 年表 | `items: [{when, text}]` | `title`, `now`（強調する項目の番号） |
| `quote` | 人物の言葉 | `text`, `who` | `role` |
| `person` | 人物の名札（顔なし） | `name`, `role` | `org` |
| `place` | 地名カード | `name` | `sub`（「福島県」など） |
| `board` | 黒板の説明（たとえ話） | `title`, `lines: [..]` | — |
| `reportcard` | 通信簿 | `items: [{label, stars, comment}]` | `title` |
| `question` | 今日の宿題 | `text`, `choices: [a, b]` | — |

`motion`: `push-in`（寄る）/ `pull-out`（引く）/ `pan-left` / `pan-right` / `still`。省略時は自動で変化をつける。

## photo の prompt の書き方

- 英語で、**被写体 → 状況 → 場所 → 光と色** の順に1〜3文。`config.yaml` の `style_prefix` と `suffix` は自動で付く。
- 実在の人物の顔、企業ロゴ、看板の文字は描かせない（`suffix` で禁止済み。プロンプトで求めない）。
- 「研究者が装置をのぞき込む（後ろ姿）」「クリーンルームで作業する人（顔はマスクと防護服）」のように人物は匿名に。
- 同じ回で似た絵が続かないよう、被写体の距離（寄り/引き）と場所を変える。
- 実在の施設を写実的に描く場合は「イメージ」であることを `label` に入れる（例 `label: 工場のイメージ`）。

## よくある組み立て

- 会社紹介：`place` → `photo`（工場のイメージ） → `person` → `quote`
- 数字の比較：`photo` → `number` → `bars`
- 黒板の時間：`title` → `board` → `photo` → `bars` → `board`
- 弱点：`title` → `bullets`（課題の一覧） → 各課題の `photo`/`number`
- いつ・いくら：`timeline` → `number`（投資額）
- 通信簿：`title` → `reportcard` → `photo` → `question` → `photo`（次回予告）
