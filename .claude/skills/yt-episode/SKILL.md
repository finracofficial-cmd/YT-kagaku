---
name: yt-episode
description: 日本の新技術解説動画を1本、テーマ選定から台本・ファクトチェック・絵コンテ・概要欄・音声/画像生成・編集・サムネ・QAまで通しで作る。「1本作って」「新しい回を作って」「動画を自動で作って」のときに使う。
argument-hint: "[テーマ / slug / 空欄=テーマから探す] [--until script|storyboard|meta|final]"
---

# 1本を通しで作る

引数: $ARGUMENTS

- 空欄 → テーマ選定から始める
- テーマの説明 → そのテーマで slug を作って調査から始める
- 既存の slug（`productions/<slug>/` がある）→ `python3 tools/ep.py status <slug>` と BRIEF.md の進捗を見て、
  終わっていない工程から再開する
- `--until <工程>` があれば、その工程まで進めて止まる

最初に `channel/CHANNEL.md` と `CLAUDE.md` の「守ること」を読む。TaskCreate で下の工程をタスク化し、
進むたびに更新する。各工程の詳細は対応するスキルの指示に従う（Skill ツールで呼ぶか、
`.claude/skills/<name>/SKILL.md` を読んでその手順を実行する）。

## 工程

| # | 工程 | スキル | 止まる条件 |
|---|---|---|---|
| 1 | テーマ選定 | `yt-theme` | 最高点が15点未満 → 候補を見せてオーナーに相談 |
| 2 | 事実シート | `yt-research <slug>` | 一次情報が足りず章が書けない |
| 3 | 台本 | `yt-script <slug>` | — |
| 4 | ファクトチェック | `yt-factcheck <slug>` | 「要確認」が残った → オーナーに確認 |
| 5 | 絵コンテ | `yt-storyboard <slug>` | lint の注意が解消できない |
| 5b | 素材映像（リサーチ→DL→割り当て→切り出し） | `yt-footage <slug>` | — （取得できない YouTube は PC で取得として記録し先へ） |
| 6 | タイトル・概要欄 | `yt-meta <slug>` | — |
| 7 | ビデオコンテ | `yt-produce <slug> animatic` | — |
| 8 | 音声 | `yt-produce <slug> voice` | **有料**：予算外 or 予算0 → 見積もりを出して承認待ち |
| 9 | 画像 | `yt-produce <slug> images` | **有料**：同上。コンタクトシートで破綻が多い |
| 10 | 本編 | `yt-produce <slug> final` | — |
| 11 | サムネ・概要欄 | `yt-produce <slug> thumb`（`ep.py thumbai`→`thumbnail`）→ `ep.py youtube` | **有料3〜4件**（AI 一枚絵2〜3＋背景1）：同上 |
| 11b | ショート2本 | `yt-produce <slug>` の6（`ep.py shorts`） | — （無料） |
| 12 | QA | `yt-qa <slug>` | 完了。オーナーに成果物とチェックリストを渡す |

## 進め方の原則

- 1〜7 は無料（Web検索と執筆とローカル処理）。止まらずに進めてよい。
- 8・9・11 は有料。`channel/config.yaml` の `budget.per_episode_usd` が 0 なら、**8の前に一度だけ**
  音声・画像・サムネをまとめた見積もり（`ep.py pricing <slug> voice` / `images` の結果から計算）を出して
  承認をもらい、承認額を BRIEF.md に記録してから 8・9・11 を続けて行う。予算が設定されていて見積もりが
  その範囲内なら確認なしで進めてよい。
- 時間のかかる処理はバックグラウンドで走らせ、その間に次の無料工程（例：画像生成中にサムネ文言の見直し）を進める。
- 工程ごとに BRIEF.md の進捗チェックを更新する（会話が途切れても再開できるように）。
- 各工程の終わりにチャットで1〜3行の進捗を伝える。最後に、完成動画・サムネ・概要欄・チェックリストのパスと、
  有料リクエストの合計、オーナーが判断すべき点をまとめて報告する。
