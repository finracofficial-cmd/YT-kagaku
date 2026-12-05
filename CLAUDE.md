# YT-kagaku — 日本の新技術解説チャンネルの自動制作

このリポジトリは、長尺（約20分）のナレーション解説動画を、**テーマ選定 → 調査 → 台本 → ファクトチェック →
絵コンテ → タイトル/概要欄 → 音声・画像生成 → 編集（Hypit） → サムネイル → QA** まで
Claude Code で作るための一式。参考にしたチャンネルの分析は `references/`。

## まず読むもの

- `references/channel/STRUCTURE.md` — **参考チャンネルの骨組み（TTP の正本）**。構造はこれに忠実に、中身は毎回オリジナル
- `channel/CHANNEL.md` — チャンネル設計書（コンセプト・語り手・構成・事実のルール）。**全工程で守る**
- `channel/config.yaml` — 機械設定（声・画像モデル・尺・予算）
- `channel/style/*.md` — 工程ごとのガイド
- `README.md` — セットアップと全体の流れ（人間向け）

## スキル（スラッシュコマンド）

| コマンド | 内容 |
| --- | --- |
| `/yt-episode [テーマ or slug]` | 1本を最初から最後まで通しで作る（下のスキルを順に実行） |
| `/yt-theme [分野]` | テーマ候補を調べて採点・提案 |
| `/yt-research <slug>` | 事実シート（出典つき）を作る |
| `/yt-script <slug>` | 台本を書く |
| `/yt-factcheck <slug>` | 台本の事実・読みを検証 |
| `/yt-storyboard <slug>` | 台本をシーン分割し episode.yaml（映像の正本）を作る |
| `/yt-footage <slug>` | 素材映像（公式・報道・Pexels）のリサーチ→ダウンロード→区間選び→割り当て→切り出し |
| `/yt-meta <slug>` | タイトル・サムネ文字・概要欄・タグ |
| `/yt-produce <slug>` | ビデオコンテ → 音声 → 画像 → 本編 → サムネ → 概要欄確定 |
| `/yt-qa <slug>` | 完成品の検査と公開前チェックリスト |
| `/yt-setup` | 環境セットアップ（新しいマシン・セッションで最初に） |

## 回のフォルダ（productions/<slug>/）

```
BRIEF.md              目的・選定理由・進捗チェックリスト
research/facts.md     事実シート（F01…、出典 S1…）
research/factcheck.md ファクトチェック結果
script.md             台本（人が読む版。〔F01〕で事実に紐づけ）
episode.yaml          絵コンテ＝映像と読み上げの正本（tools/ep.py が読む）
youtube/meta.yaml     タイトル・サムネ文字・概要欄・タグの正本
authors/ runs/ cards/ 自動生成（ep.py compile）。手で編集しない
state.json            Build と成果物の記録（再利用のため。消さない）
output/<slug>.mp4     完成動画
youtube/              title.txt description.txt tags.txt thumbnail.png transcript.txt
review/               コンタクトシート・コマ一覧・QA
```

slug は `YYYYMMDD-英小文字の短い名前`（例 `20261126-diamond-semiconductor`）。

## 守ること

1. **事実**：台本の数字・日付・固有名詞・発言は `research/facts.md` の出典つき事実だけ。URL を記憶から作らない。
2. **お金**：有料の生成（ElevenLabs の音声・OpenAI の画像・HypiHub）は、`channel/config.yaml` の
   `budget.per_episode_usd` の範囲でのみ実行。0 のときは毎回オーナーの承認を取る。
   `ep.py gen` / `ep.py build` は有料の生成があると見積もりを出して止まる（`--yes` は承認を得たときだけ付ける）。
   API キー（ELEVENLABS_API_KEY / OPENAI_API_KEY / PEXELS_API_KEY）の値は表示しない。
3. **再利用**：`media/` の素材と `state.json` に記録された成果物は自動で再利用される。消したり、同じ有料ビルドを理由なく再投入しない。
   `episode.yaml` の文や prompt を変えると、その部分だけが再生成（＝再課金）される。
   **ディスクの片付け（オーナー 2026-12-05）**：書き出しの前に、前の回の動画と中間ファイルは消してよい
   （`output/` の旧版・animatic、`build/parts`・`final-parts.mkv`、`.hypit/results/` のその回のビルド）。
   残すのは `media/`・`state.json`・youtube/ とアップロード用の `*-1080p-send.mp4`。セッションのディスクは約45GB しかない。
4. **TTP の線引き**：構造（順番・役割・言い回しの型・映像/サムネ/タイトル/概要欄の型）は忠実に再現する。
   参考チャンネルの台本の文・映像・画像そのもの、チャンネル名・語り手の名前と経歴・格言の文言は使わない。
   AI で実在の人物の顔・ロゴを生成しない。
5. **素材の権利**：企業・報道の映像と写真は、オーナーの提携・公式素材として `source:`（owner と basis つき）で使ってよい。
   `ep.py youtube` が `youtube/sources.md`（権利台帳）を作る。**公開前にオーナーが全件を確認・承認する**（`/yt-qa`）。
6. **生成物の編集**：`authors/*.svml` と `runs/*.svrun` は `tools/ep.py` が生成する。直すのは `episode.yaml` か `tools/`。
7. **長い処理**：`ep.py wait` / `animatic` / `build final` のレンダリングは数分〜1時間かかる。
   Bash の `run_in_background` で実行し、終わったら結果を確認する。
8. **完成の定義**：完成動画を `ep.py qa` で検査し、コマ一覧とコンタクトシートを実際に見て、
   オーナーに公開前チェックリスト（`/yt-qa`）を渡すまで。YouTube への公開はオーナーが行う。

## Hypit について

動画の組み立てには Hypit（`node_modules/@hypit/hypit`、グローバルスキル `hypit`）を使う。
コマンドは `npm exec --no -- hypit ...`。詳しい仕組みが必要なときは `hypit` スキルを読む。
このリポジトリでの使い方は `tools/ep.py` に集約してあるので、通常はそれを使う。
