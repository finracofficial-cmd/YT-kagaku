---
name: yt-setup
description: このリポジトリで動画制作を始めるための環境を整える（依存関係、Hypit、ブラウザ、HypiHubログイン、ナレーターの声、BGM）。新しいマシンやクラウドセッションで最初に、または制作コマンドが環境エラーで止まったときに使う。
argument-hint: "[voice]"
---

# セットアップ

引数が `voice` のときは「4. ナレーターの声」だけを行う。

## 1. 依存関係（無料・数分）

```bash
bash tools/setup.sh
```

内容：Hypit スキル（`npx skills add hypit-ai/hypit -g -y`）、`npm ci`（Hypit 本体・フォント）、
Python の PyYAML/Pillow、レンダリング用ブラウザ（`hypit programs prepare`）、カード書き出し用ブラウザ
（`hypit capture install-browser`）、Runtime Profile の選択。最後に `hypit doctor` の結果が出る。

## 2. 無料の動作確認

```bash
python3 tools/ep.py animatic 00-trailer --fast
```

仮音声・仮画像で `productions/00-trailer/output/00-trailer-animatic.mp4` ができれば、編集・レンダリングは正常。

## 3. HypiHub（有料の生成サービス）

音声合成（Fish Audio）・画像生成（Nano Banana 等）・アライメント（WhisperX）は HypiHub 経由。
**アカウント作成とプラン/クレジットの購入はオーナーが行う**（https://hypit.ai ）。ログイン：

```bash
npm exec --no -- hypit auth login hypihub.default
```

これはバックグラウンドで実行し、出力の `Opening sign-in:` の後のURLをオーナーに渡す。ログイン完了後
`npm exec --no -- hypit doctor --endpoint hypihub.default` で確認。
クラウドの使い捨て環境では資格情報がセッションごとに消えるので、毎回ログインが必要になる点を伝える。

予算：オーナーに1本あたりの上限（USD）を聞き、`channel/config.yaml` の `budget.per_episode_usd` に書く。

## 4. ナレーターの声（初回のみ・有料 数件）

1. `channel/config.yaml` の `voice.design_description` と `sample_line` をオーナーと確認（町工場の職人のキャラクター）。
2. `python3 tools/ep.py voice-design --n 3` → 有料件数が出て止まる → 承認後 `--yes` で再実行。
3. 候補 `channel/voice/candidates/*.wav` をオーナーに渡して試聴してもらう（SendUserFile）。
4. 選ばれたものを `python3 tools/ep.py voice-accept channel/voice/candidates/<file>.wav`。
   これが全エピソードで使う声の基準（`channel/voice/narrator.wav`）になる。**一度決めたら変えない**
   （変えると声が回ごとに変わり、過去回の音声IDも変わる）。

## 5. BGM（任意）

YouTube で使えるライセンスのBGM（例：YouTube オーディオライブラリ）をオーナーが選び、
`channel/audio/bgm.mp3` に置く。無ければBGMなしで制作される。ライセンス表記が必要なら meta.yaml の概要欄に入れる。

## 6. チャンネル情報

`channel/CHANNEL.md` と `config.yaml` の【仮】（チャンネル名・ナレーター名・締めの言葉・ハッシュタグ）を
オーナーと確定させる。
