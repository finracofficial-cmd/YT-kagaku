---
name: yt-qa
description: 完成動画・サムネイル・概要欄を検査し、公開前チェックリストを作ってオーナーに渡す。QA、最終確認、公開前チェック、レビューのときに使う。
argument-hint: "<slug>"
---

# QA と公開前チェック

対象: `productions/$0/`

## 機械チェック

1. `python3 tools/ep.py qa $0` — 尺・解像度・音量（-14 LUFS 目安）・黒画面・長い無音・コマ一覧（`review/frames.jpg`）。
2. `review/frames.jpg` と `review/contact-*.jpg` を**実際に見る**（Read ツールで画像を開く）。確認点：
   - 画像に文字・ロゴ・はっきりした人の顔が出ていないか、破綻がないか
   - カードの文字がはみ出していないか、数字が facts.md と一致しているか
   - 同じような絵が長く続いていないか、章タイトルが正しい位置に出ているか
3. 冒頭・各章の頭・エンディングを数か所、`ffmpeg -ss <秒> -i output/$0.mp4 -frames:v 1 review/at-<秒>.jpg` で
   切り出して確認する（言葉と絵が合っているか。チャプター時刻は youtube/description.txt）。
4. `youtube/thumbnail.png` を見る（スマホ一覧サイズでも2行が読めるか）。
5. `youtube/title.txt`・`description.txt`・`tags.txt`：長さ、出典URL、注記、チャプターが 0:00 から始まるか。

## オーナーに渡すチェックリスト → `productions/$0/review/CHECKLIST.md`

```markdown
# 公開前チェック: <タイトル>
- [ ] 全編を通して視聴した（読み間違い・不自然な間がない）
- [ ] 事実：要確認の項目（research/factcheck.md）を確認した
- [ ] タイトルとサムネが内容より誇張されていない
- [ ] 概要欄の出典リンクが開ける
- [ ] **素材の権利**：`youtube/sources.md` の全件（提携・公式の映像と写真）について、提携契約・利用条件の範囲内であることを確認した
      （「要確認」が残っていないこと。クレジット表記が必要なものは概要欄の「映像・写真提供」に入っていること）
- [ ] YouTube Studio の設定：
  - 「改変または合成されたコンテンツ」: <はい/いいえ>（meta.yaml の upload.altered_content）
  - 子ども向けではない / カテゴリ: 科学と技術 / 言語: 日本語
  - 字幕：youtube/transcript.txt を「文字起こしの自動同期」で追加
  - 終了画面：次回作または関連動画、チャンネル登録
  - サムネ：「テストと比較」に3枚（thumbnail-ai-a.jpg・thumbnail-ai-b.jpg・thumbnail.png。AI 案が無い回は thumbnail.png・-b・-tsugi）
  - 再生リスト「町工場の目で見る 日本の新技術」に追加
  - 公開時刻：アナリティクスの「視聴者」→「視聴者が YouTube にアクセスしている時間帯」の山の1〜2時間前
- [ ] ショート2本（output/shorts/・youtube/shorts.md）：本編の前後の日に1本ずつ公開し、それぞれ「関連動画」に本編を設定
- [ ] 公開直後に、台本の「途中の二択」と同じ問いを固定コメントにする
- [ ] 公開後、channel/topics/history.md に追記し、5日後の数字（インプレッション・クリック率・平均視聴時間・視聴回数）を
      channel/topics/performance.md に書く
```

機械チェックで見つけた問題は、直せるものは直して（episode.yaml → `ep.py build $0 final` → `wait`）再チェックする。

## 完了

チャットに、完成動画・サムネ・チェックリストのパスと、QA結果の要約、オーナーに判断してほしい点を伝え、
完成動画とサムネイルを SendUserFile で渡す。公開後に `channel/topics/history.md` へ1行追記する
（日付・slug・タイトル・テーマ・URL）。
