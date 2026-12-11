---
name: yt-meta
description: 完成した台本からYouTubeのタイトル案・サムネイル文字・サムネ背景プロンプト・概要欄・タグを作り youtube/meta.yaml に書く。タイトル付け、概要欄、説明文、タグ、サムネ文言を作るときに使う。
argument-hint: "<slug>"
---

# タイトル・サムネ文字・概要欄・タグ

対象: `productions/$0/`

## 読むもの

- `channel/style/title-formulas.md`（タイトルの型と採点）
- `channel/style/thumbnail-rules.md`（サムネの文字・背景プロンプト）
- `channel/style/description-template.md`（概要欄の構成・タグ）
- `channel/config.yaml`（チャンネル名・ナレーター名・default_hashtags）
- `references/channel/STRUCTURE.md`（概要欄・タグ・サムネ・タイトルの型）
- `productions/$0/script.md`、`research/facts.md`
- `channel/topics/history.md`（直近のタイトルの型が連続しないように）

## 作るもの → `productions/$0/youtube/meta.yaml`

1. **タイトル**（オーナーの決まり・毎回）：**3パターン**（①型A 過去のもの ②型B/C 作った・量産へ ③型E 見出し）で1案ずつ作り、
   チャットに各案の**おすすめ度（★1〜3）と理由**、最後に**1位**を出す。1位を `title`、残りを `title_candidates` に入れ、
   5観点の採点（各0〜2点）は meta.yaml のコメントに残す。事実の範囲を超える誇張は不可（facts.md と照合。
   「誰も不可能だと思った」「新発明」の言い換えは title-formulas.md）。
2. **サムネ**（thumbnail-rules.md）：
   - `thumbnail_ai`：**AI 一枚絵を2案、`layout: kieru`**（name・top・main・bottom・badge・scene、任意で vanish・fuji: true）。a は合成版の `thumbnail` と同じ言葉、b は言い換えか数字版。書き方は `channel/style/thumbnail-rules.md`、オーナーが ChatGPT で作る手順は `channel/style/chatgpt-thumbnail.md`。
   - `thumbnail`：`style: kieru`（top・main・bottom・badge）と `prompt`（背景画像・英語）。文字を合成する予備の型。
   - `thumbnail_alt`：kieru の別案1つ。数字・言い切りは facts.md と照合し、根拠をコメントで書く。
3. **概要欄** `description`：description-template.md の順番どおり（要約段落 → 職人の段落 → `{{CHAPTERS}}` →
   出典 → ご注意 → ハッシュタグ5個）。`{{CHAPTERS}}` はそのまま残す（config の publish.chapters が false なら消える）。
   出典は facts.md のうち台本で使ったものだけ、URL つき。架空のキャラクター・合成音声・AI画像の注記は必ず入れる。
4. **タグ** `tags`：15〜25個、合計500字以内。
5. `upload.altered_content`：実在の施設・場所を写実的にAI生成している回は true。

## 完了

meta.yaml を保存し、BRIEF.md の進捗にチェック。チャットにタイトル（採用案と次点）、サムネ2行、
タグ数を報告する。制作に進むなら `/yt-produce $0`。
