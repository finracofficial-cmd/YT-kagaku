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
- `productions/$0/script.md`、`research/facts.md`、`episode.yaml`（通信簿の★）
- `channel/topics/history.md`（直近のタイトルの型が連続しないように）

## 作るもの → `productions/$0/youtube/meta.yaml`

1. **タイトル**：型A〜Fから5案 → 採点表（各0〜2点×5観点）をチャットに出し、最高点を `title`、
   残りを `title_candidates` に入れる。事実の範囲を超える誇張は不可（facts.md と照合）。
2. **サムネ**：`thumbnail.line1`（白・4〜9字）、`line2`（赤・4〜9字）、`badge`（通信簿の総合★。
   episode.yaml の reportcard の平均を四捨五入、例 `★★★☆☆`）、`prompt`（背景画像。thumbnail-rules.md の型で、
   主役の物体と現地の風景を具体的に。英語）。
3. **概要欄** `description`：description-template.md の順番どおり。`{{CHAPTERS}}` はそのまま残す
   （`ep.py youtube` が実際の音声の長さから差し込む）。出典は facts.md のうち台本で使ったものだけ、URL つき。
   ナレーター・合成音声・AI画像の注記は必ず入れる。ハッシュタグは最後に3〜5個。
4. **タグ** `tags`：15〜25個、合計500字以内。
5. `upload.altered_content`：実在の施設・場所を写実的にAI生成している回は true。

## 完了

meta.yaml を保存し、BRIEF.md の進捗にチェック。チャットにタイトル（採用案と次点）、サムネ2行、
タグ数を報告する。制作に進むなら `/yt-produce $0`。
