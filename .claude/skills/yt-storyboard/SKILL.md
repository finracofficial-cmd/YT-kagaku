---
name: yt-storyboard
description: 確定した台本をシーン（1枚の絵）に分割し、画像プロンプトと図表カードを決めて episode.yaml（映像と読み上げの正本）を作る。絵コンテ、シーン分割、映像構成を作るときに使う。
argument-hint: "<slug>"
---

# 絵コンテ（episode.yaml）

対象: `productions/$0/`

## 読むもの

1. `channel/style/storyboard-guide.md` — **episode.yaml の仕様**（visual の種類・重ね文字・必須フィールド）
   と `references/channel/STRUCTURE.md` の「映像の型」
2. `templates/episode.example.yaml` — 完全な例
3. `channel/CHANNEL.md` 5章（映像のルール）、`channel/config.yaml` の images
4. `productions/$0/script.md`（ファクトチェック済みのもの）と `research/facts.md`

## 作り方

1. script.md の `## ` 見出しごとに chapter を作る。フック・自己紹介と約束・答え・CTA は `title: null`
   （連続する見出しなしブロックは1つの chapter にまとめてよい）。
2. 各章の文を **35〜110字（平均45〜55字、約7〜8秒）** のショットに区切る（参考動画は157ショット・中央値6.5秒）。文の途中で切らない。
   **例外（2026-12-08〜）：最初の30秒は1ショット15〜30字（3〜5秒）で、文の途中（読点）で切ってよい。1ショット目はサムネの主役の動く実写**
   （storyboard-guide.md の「冒頭30秒」）。
   `text` は台本の文をそのまま（`[[表記|よみ]]` を保持、〔F..〕は残しても自動で除かれる）。
   **台本の文言をここで変えない**。変えるなら script.md も直す。
3. 各シーンの `visual` を決める:
   - 見出しのある章の最初のシーン（見出しを読む文）は `type: title`
   - 数字を言うシーン → `number` / `bars`、比較 → `compare`、列挙 → 写真の `panel`（写真がなければ `bullets`）、
     年や計画 → `timeline`、人物の発言 → `quote`、人物の紹介 → 写真の `name`、地名・県 → `map`、
     強調したい一言（「世界初」「2028年度」）→ 写真の `headline`
   - それ以外は `photo`。prompt は英語で「被写体 → 状況 → 場所 → 光と色」。人物は匿名（後ろ姿・遠景・手元・防護服）。
     実在施設を写実的に描くときは `label: 〇〇（イメージ）`。3〜4枚に1枚は `frame: true`（枠つき写真）にする。
   - 配分は storyboard-guide.md の「目標の配分」どおり：**実写の動画 5〜6割**（`type: video` + `stock` + 代わりの `prompt`）、
     写真 2〜3割、図・カード 1割。実写は `research/footage.md` の提携・公式素材を優先して
     `source: {url, start, end, owner, basis, credit}`（区間は `ep.py footage` のカット一覧で決め、シーンより長め＝10〜15秒）、
     足りなければ `stock`（Pexels）、それも無ければ `prompt`（AI写真）。白フラッシュ（`transition: flash`）は話題の切り替わりに12〜18回。
     章タイトルは `type: title` に `stock`/`prompt` を付けて実写の上に出す。枠つき（`frame: blur/grid/cork/dark`）15〜20回、
     実写の上の文字（`headline` の style を使い分け）6〜10回、`panel` 6〜8回、`link` 4〜6回、`bignum` 3〜4回。
   - カードに出す数字・出典注記（`note`）は facts.md と一致させる。
4. ファイル冒頭に `slug`、`title`（仮タイトル）、`next`（次回予告のタイトル。台本の予告と一致）を書く。
5. 検査する: `python3 tools/ep.py lint $0`
   - 「注意」を解消する（短すぎ/長すぎのシーン、英字の読み未指定、記号、章頭が title でない）
   - 推定尺が19〜21分前後（18〜22分）に収まっているか（2026-12-08 改）
   - 表示される実写/写真/図表の数と白フラッシュの回数が目標の配分に近いか

## 完了

`productions/$0/episode.yaml` を保存し、BRIEF.md の進捗にチェック。チャットに lint の要約
（章・シーン・生成画像の枚数・推定尺）を報告する。続けて `/yt-meta $0`。
