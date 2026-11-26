---
name: yt-produce
description: episode.yaml と meta.yaml から、Hypit で音声・画像を生成し、本編をレンダリングし、サムネイルと概要欄を完成させる。動画編集、音声生成、画像生成、レンダリング、書き出しのときに使う。
argument-hint: "<slug> [animatic|voice|images|final|thumb|all]"
---

# 制作（音声 → 画像 → 編集 → サムネ → 概要欄）

対象: `productions/$0/`　　段階: $1（省略時は all＝残っている工程を順に）

すべて `python3 tools/ep.py ...` で行う（内部で Hypit を呼ぶ）。仕組みの詳細が必要なときだけ `hypit` スキルを読む。
長い処理（`wait`・`animatic`・final のレンダリング）は Bash の `run_in_background: true` で実行し、
完了通知を待ってから結果を確認する。待っている間に別の工程（サムネ文言の見直し等）を進めてよい。

## 0. 事前確認

- `python3 tools/ep.py status $0` で進捗と記録済みの成果物を確認する（**記録済みのものは再生成しない**）。
- `channel/voice/narrator.wav` が無ければ止める → `/yt-setup` の「声を作る」を案内。
- `npm exec --no -- hypit doctor` で HypiHub にログイン済みか確認。未ログインならオーナーに
  `npm exec --no -- hypit auth login hypihub.default`（バックグラウンド実行し、表示されたURLを渡す）を依頼。
- **予算**：`channel/config.yaml` の `budget.per_episode_usd`。0 なら有料ビルドの前に毎回オーナーの承認を取る。
  `python3 tools/ep.py pricing $0 voice` / `images` で料金資料を表示し、リクエスト数と単価から見積もりを出して伝える。

## 1. ビデオコンテ（無料・任意だが推奨）

`python3 tools/ep.py animatic $0 --fast` — 仮音声（字数から推定した長さの無音）と、プロンプトを書いた仮画像で、
カード・構成・テンポを確認する 960×540 の動画を作る（ローカルのみ・課金なし）。
`output/$0-animatic.mp4` のコマ一覧（`ep.py qa $0 --video productions/$0/output/$0-animatic.mp4`）を見て、
カードの文字あふれ・同じ絵の連続・章の長さの偏りを episode.yaml で直す。

## 2. 音声（有料）

1. `python3 tools/ep.py build $0 voice` → 有料件数と料金資料が出て止まる → 予算内/承認済みなら `--yes` を付けて再実行。
2. `python3 tools/ep.py wait $0`（バックグラウンド）→ 完了で章ごとの実測秒数と読み上げ速度が出る。
3. **試聴**：`media/voice/*` をオーナーに渡す（SendUserFile）。特に読み間違い。直す場合は
   episode.yaml の該当文に `[[表記|よみ]]` を足して voice を再ビルド（その章だけが再生成される）。
4. 実測の速度（字/秒）が `config.yaml` の `chars_per_second` と大きく違えば、config を更新する（次回の見積もり用）。

## 3. 画像（有料）

1. `python3 tools/ep.py build $0 images`（→ 承認後 `--yes`）→ `python3 tools/ep.py wait $0`（バックグラウンド）
2. `python3 tools/ep.py contact $0` → `review/contact-*.jpg` を**実際に見る**。
   不自然な画像（文字やロゴが出ている、人の顔がはっきり写っている、指や機械が破綻している、テーマと無関係）は
   episode.yaml の prompt を直し、もう一度 images をビルド（直したものだけ再生成される）。

## 4. 本編（ローカル・無料）

1. まず冒頭90秒のプレビュー：`python3 tools/ep.py build $0 preview --range 0:90` → `wait`。
   出力を `ep.py qa $0 --video <preview>` で確認（絵の切り替えが言葉に合っているか、ラベル、カード）。
2. 全編：`python3 tools/ep.py build $0 final` → `python3 tools/ep.py wait $0`（20分の動画で数十分）。
   完了すると音量を -14 LUFS にそろえて `output/$0.mp4` に書き出される。
3. 有料件数が 0 でない場合（音声や画像の記録漏れ）は止まる。`status` で原因を確認する。

## 5. サムネイル・概要欄

1. `python3 tools/ep.py thumbnail $0`（背景画像の生成は有料1件 → 承認後 `--yes`）→ `youtube/thumbnail.png` を見て確認
   （日の丸・主役・現地の風景が入っているか、2行の文字が読めるか）。
   文字が読みにくければ meta.yaml の line1/line2 を短くし、`python3 tools/ep.py thumbnail $0` を再実行（背景は再利用）。
2. `python3 tools/ep.py youtube $0` → title.txt / description.txt / tags.txt / transcript.txt
   （チャプターは config の publish.chapters が true のときだけ、実際の音声の長さから入る）。

## 完了

BRIEF.md の進捗にチェック。`/yt-qa $0` に進む。チャットには、かかった有料リクエスト数、完成動画の尺、
気になった点を報告する。失敗した Build は `npm exec --no -- hypit logs <build-id> --lines 80` で原因を読み、
完了済みの成果物は記録されているので、直して同じ段階を再実行する（続きから進む）。
