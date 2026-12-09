---
name: yt-produce
description: episode.yaml と meta.yaml から、ElevenLabs で音声、OpenAI で写真、Pexels で実写素材を用意し、Hypit で本編をレンダリングして、サムネイルと概要欄を完成させる。動画編集、音声生成、画像生成、レンダリング、書き出しのときに使う。
argument-hint: "<slug> [animatic|voice|images|videos|final|thumb|all]"
---

# 制作（音声 → 画像・実写 → 編集 → サムネ → 概要欄）

対象: `productions/$0/`　　段階: $1（省略時は all＝残っている工程を順に）

すべて `python3 tools/ep.py ...` で行う。素材の生成は外部APIを直接呼ぶ（`ep.py gen`）、編集とレンダリングは Hypit（ローカル・無料）。
長い処理（`animatic`・`build final`→`wait`）は Bash の `run_in_background: true` で実行し、完了通知を待ってから確認する。

## 0. 事前確認

- `python3 tools/ep.py status $0` で進捗を確認（**media/ にある素材は再生成しない**。`ep.py gen` も自動でスキップする）。
- API キー（値は表示しない）：`ELEVENLABS_API_KEY`（音声）、`OPENAI_API_KEY`（写真）、`PEXELS_API_KEY`（実写・任意）。
  Pexels が無いと `type: video` は `prompt` の写真で代用される（`lint` の「実写 0」で分かる）。参考動画は実写が約6割なので、
  オーナーに Pexels の無料キー（https://www.pexels.com/api/ ）の追加を勧める。
- **予算**：`channel/config.yaml` の `budget.per_episode_usd`。0 なら有料生成の前に毎回オーナーの承認を取る。
  `ep.py gen` は `--yes` が無いと見積もり（章数・字数と ElevenLabs の残り文字数、画像の枚数・モデル・品質）を出して止まる。
  ElevenLabs はプランの月間文字数の範囲なら追加料金なし。OpenAI 画像は枚数×単価（1本で約70〜80枚＋サムネ）。

## 1. ビデオコンテ（無料・推奨）

`python3 tools/ep.py animatic $0 --fast` — media/ にある本物の素材はそのまま使い、無いものは仮素材（無音・プロンプトを書いた画像・
テスト映像）で 960×540 の動画を作る。`ep.py qa $0 --video productions/$0/output/$0-animatic.mp4` のコマ一覧を見て、
文字あふれ・同じ絵の連続・白フラッシュの位置・章の長さの偏りを episode.yaml で直す。

## 2. 音声（ElevenLabs）

0. **読み表**：ElevenLabs（multilingual v2）は漢字を中国語の読みに引っぱられて読むことがある（石炭→「じったん」）。
   config の `voice.elevenlabs.kana: true` のとき、読み上げ文の漢字は `research/yomi.yaml`（表記: よみ）ですべてひらがなに開く。
   `python3 tools/ep.py yomi $0 --init` で台本の漢字の語を表に足し、読みを1語ずつ書く（送りがなで読みが変わる字は
   「出す: だす」「出る: でる」のように送りがなまで含める。音の変わる数字＋助数詞は「1本: いっぽん」）。
   `python3 tools/ep.py yomi $0` で漢字の残りが0になり、`research/yomi-check.md` が出来たら、
   `ep.py` で開いた全文（`python3 -c` で ch["speech"] を表示）を通して読み、語の切れ目の取り違え
   （「割り当て」→わりりあて、「量産で刃物」→りょうさんではもの）を直す。区切りがまぎらわしい語はカタカナにする。
1. `python3 tools/ep.py gen $0 voice` → 見積もり → 承認後 `--yes`。章ごとに mp3 と文字単位のタイミング（.align.json）が
   `media/voice/` に保存され、絵の切り替えは言葉に合わせて自動で決まる（WhisperX 不要）。
2. **試聴**：`media/voice/*.mp3` をオーナーに渡す（SendUserFile）。読み間違いは `research/yomi.yaml`（その回だけ）か episode.yaml の `[[表記|よみ]]` を直して
   もう一度 `gen voice --yes`（変わった章だけ作り直す）。
3. 実測の速度（字/秒）が config の `chars_per_second` と大きく違えば更新する。

## 3. 写真（OpenAI）と実写（Pexels）

1. まず数枚で質を確認：`python3 tools/ep.py gen $0 images --limit 4 --yes` → `python3 tools/ep.py contact $0` を見る。
2. 良ければ残り：`python3 tools/ep.py gen $0 images --yes`、実写：`python3 tools/ep.py gen $0 videos`（無料）。
3. `review/contact-*.jpg` を**実際に見る**。文字やロゴ、はっきりした顔、破綻、テーマ違いは prompt（実写は stock の検索語。別の素材は
   `pick: 1` など）を直して再実行（直したものだけ作り直す）。図解の画像には、ここで `callouts` の位置を決めて書き込む。

## 4. 本編（ローカル・無料）

1. 冒頭90秒のプレビュー：`python3 tools/ep.py build $0 preview --range 0:90` → `python3 tools/ep.py wait $0`。
2. 全編：`python3 tools/ep.py render $0`（1080p・30fps の22分で3〜4時間。Bash の run_in_background で）。
   章の切れ目で約4分ずつに区切って書き出し、最後につなぐ。終わった区間は build/parts/ に残るので、
   コンテナの再起動や2時間の打ち切りで止まっても、同じコマンドをもう一度実行すれば続きから進む。
   完了すると、字幕を焼き込み（config の subtitles.enabled）、音量を -14 LUFS にそろえて `output/$0.mp4` に書き出す。
   字幕は ElevenLabs の文字タイミングから作る（`youtube/captions.srt` も出る）。字幕だけ直すときは本編を作り直さず
   `python3 tools/ep.py subs $0 --burn`（十数分）。BGM はナレーションの実測音量から `audio.bgm_below_voice_db` だけ下げる。

## 5. サムネイル・概要欄

0. **AI 一枚絵（第1案）**：`python3 tools/ep.py thumbai $0` → 見積もり → 承認後 `--yes`（meta の thumbnail_ai 1案1枚）。
   `youtube/thumbnail-ai-<name>.jpg` を**1枚ずつ開いて**、文字が1字ずつ正しいか・ロゴ/看板の文字/実在の顔が無いか・日の丸が正しいかを見る。
   違えばその案だけ `--only <name> --force --yes`（1回まで）。それでも崩れる案は使わない。`youtube/thumbnail-prompts.md` は ChatGPT 用。
1. `python3 tools/ep.py thumbnail $0 --yes`（背景画像 1枚・OpenAI 高品質。承認後）→ `youtube/thumbnail.png` を見て確認。
   既定は「〇〇が消える!?」型（meta.yaml の thumbnail に style: kieru・top/main/bottom/badge）。`thumbnail_alt` の別案
   （thumbnail-b.png・thumbnail-tsugi.png）も同じ背景で作られる（YouTube の「テストと比較」用・追加料金なし）。
   文字が読みにくければ meta.yaml の文字を短くして再実行（背景は再利用）。
2. `python3 tools/ep.py youtube $0` → title.txt / description.txt / tags.txt / transcript.txt。
   Pexels の素材を使った回は、クレジットは不要だが `state.json` の video_credits に出典が残っている。

## 6. ショート（本編の入口・無料）

本編を書き出したら、`youtube/shorts.yaml` に2本書く（書き方は既存の回の shorts.yaml）：
- `hook`：冒頭のフック（字幕番号 1〜「なぜ〜のか」まで、約60秒以内）。帯はサムネと同じ「〇〇が／消える!?／数字」。
- `world`：「では世界は」の中で、中国・アメリカなどとの対比が1つの話で完結する40〜60秒。
- **1文目は数字か主張**から始める。「では世界は…日本はどこにいるのでしょうか？」「お金の差もあります」のような章のつなぎ・問いかけで始めない
  （EP3 の world はこの出だしで 51.6% がスワイプで離れた。`ep.py shorts` が警告を出す）。帯の2行目の数字が1〜3秒目に声でも出るのが理想。
`python3 tools/ep.py shorts $0`（1本あたり区間の書き出しに約8分。素材は再利用で有料0）→ `output/shorts/<slug>-<id>.mp4`・
`youtube/shorts.md`（投稿用のタイトルと説明）。コマを数枚切り出して、帯・字幕・最後の「続きは本編で」を確認する。

## HypiHub を使う場合（config の provider: hypihub）

音声は `ep.py build $0 voice`、画像は `ep.py build $0 images`（承認後 `--yes`）→ `ep.py wait $0`。以降は同じ。

## 完了

BRIEF.md の進捗にチェック。`/yt-qa $0` に進む。チャットには、生成した素材の数（音声の字数・画像枚数・実写本数）、
完成動画の尺、気になった点を報告する。失敗は `ep.py gen` の失敗一覧、または `npm exec --no -- hypit logs <build-id> --lines 80` で原因を読む。
