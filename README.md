# YT-kagaku：日本の新技術解説チャンネルを Claude Code で自動制作する

「明日をつくる日本の技術」（2026年11月開設、3週間で10本・最大17万回再生）の**構造を忠実に TTP** し
（尺・語り手の型・章の順番・固定の章・つなぎの言い回しの型・映像/サムネ/タイトル/概要欄の型）、
台本と中身は毎回オリジナルで作るチャンネル（「町工場の目で見る 日本の新技術」）の動画を、
**テーマ選定 → 調査 → 台本 → ファクトチェック → 絵コンテ → タイトル/概要欄 → 音声・画像生成 → 編集 → サムネ → QA**
まで Claude Code で作るための一式です。動画の組み立てには [Hypit](https://github.com/hypit-ai/hypit) を使います。

## 全体の流れ

```
/yt-episode  ……… 下の全部を順番に実行（途中で止まるのは「有料の承認」と「要確認の事実」だけ）

 /yt-theme        Web検索で直近の日本発技術を集め、7観点で採点 → 上位3件を提案      無料
 /yt-research     一次情報から出典つき事実シート research/facts.md                    無料
 /yt-script       町工場の職人が語る約7,500字・21分の台本（参考チャンネルの骨組みどおり）  無料
 /yt-factcheck    全主張を出典にさかのぼって検証・読み方の確認                          無料
 /yt-storyboard   約150ショット（約7〜8秒ごと）に分割、写真プロンプトと図表を決定 episode.yaml 無料
 /yt-footage      公式・報道の映像を検索→取得→カット一覧を見て区間を選び各シーンに割り当て、
                  足りない分は Pexels で補い、切り出しまで自動                         無料
 /yt-meta         タイトル5案を採点、サムネ文字、概要欄（出典・注記）、タグ              無料
 /yt-produce      ① ビデオコンテ（仮音声・仮画像で全体確認）                            無料
                  ② 音声：ElevenLabs（章ごと・文字単位のタイミングつき）                 プランの文字数内
                  ③ 写真：OpenAI gpt-image-2（約50〜70枚）→ コンタクトシートで確認         有料
                     実写：提携・公式の映像（区間を切り出し・権利台帳に記録）＋Pexels で補う   無料
                  ④ 本編（Hypit）：言葉に合わせてショットを切り替え、ズーム、白フラッシュ＋
                     シュッ、章タイトル・文字・数字・パネル・枠つき写真・地図 → 1080p MP4     無料（ローカル）
                  ⑤ AI 一枚絵のサムネ2〜3案（文字まで画像生成）＋予備の合成サムネ、概要欄・タグ  有料3〜4枚
 /yt-qa           尺・音量・黒画面・コマ一覧・サムネ・概要欄を検査 → 公開前チェックリスト  無料
```

公開（YouTube へのアップロード）はオーナーが行います（`productions/<slug>/youtube/` に必要なものが揃います）。

## できあがるもの（1本あたり）

```
productions/<slug>/
├── output/<slug>.mp4          完成動画（約20分・1920×1080・30fps）
├── youtube/title.txt          タイトル
├── youtube/description.txt    概要欄（要約・チャプター・出典・注記・ハッシュタグ）
├── youtube/tags.txt           タグ
├── youtube/thumbnail.png      サムネイル（1280×720）
├── youtube/transcript.txt     字幕用の全文（YouTube の自動同期に使う）
├── review/CHECKLIST.md        公開前チェックリスト
├── script.md / research/      台本・事実シート・ファクトチェック記録
└── episode.yaml               映像と読み上げの正本（直したいときはここを直す）
```

## セットアップ

### 1. 環境（無料）

```bash
bash tools/setup.sh
```

Node.js 22 以上・Python 3.10 以上・ffmpeg が必要です。スクリプトが Hypit スキルのインストール
（`npx skills add hypit-ai/hypit -g`）、`npm ci`、レンダリング用ブラウザの準備まで行います。

動作確認（課金なし・数分）：

```bash
python3 tools/ep.py animatic 00-trailer --fast
```

`productions/00-trailer/output/00-trailer-animatic.mp4` ができれば OK です。

### 2. API キー（環境変数）

| 変数 | 用途 |
|---|---|
| `ELEVENLABS_API_KEY` | ナレーション（設定済み・Creator プラン） |
| `OPENAI_API_KEY` | 写真とサムネ背景（設定済み・gpt-image-2） |
| `PEXELS_API_KEY` | 無料の実写素材（取り方は下） |
| `PIXABAY_API_KEY` | 無料の実写素材（2つ目のサイト。https://pixabay.com/api/docs/ でログインするとキーが表示される） |

環境変数が無いときは `~/.config/yt-kagaku/<変数名を小文字>.key`（リポジトリの外）も読みます。クラウドのセッションでは
コンテナが作り直されると消えるので、長く使うキーは環境の設定（環境変数）に入れてください。
Pixabay はキーを URL に入れて送る方式のため、「ネットワークのシークレット」ではなく環境変数で設定します。

**Pexels の API キーの取り方（無料・5分）**

1. https://www.pexels.com/join でアカウントを作る（メールか Google で登録）
2. https://www.pexels.com/api/ を開き「Your API Key」（または Get Started）→ 用途の欄に「YouTube動画の制作に使う素材検索」などと書いて送信
3. 同じページにキーが表示される → Claude Code のクラウド環境の設定（セッション上部の環境メニュー → Edit）で
   環境変数 `PEXELS_API_KEY` として追加（ELEVENLABS_API_KEY と同じ場所）。**チャットには貼らない**。新しいセッションから有効

`channel/config.yaml` の `budget.per_episode_usd` に1本あたりの上限を書く（0 のままだと毎回承認を求めます）。
HypiHub 経由（Fish Audio・Nano Banana・WhisperX）に切り替えることもできます（config の provider: hypihub）。

### 3. ナレーターの声（初回だけ）

`channel/voice/previews/` に ElevenLabs の日本語の声の試聴ファイルがあります（`python3 tools/ep.py voices` で取得。
ボイスライブラリの年配の男性の候補は `channel/voice/previews/library/`）。
選んだ声の ID（ファイル名の末尾）を `channel/config.yaml` の `voice.elevenlabs.voice_id` に書きます。決定済み：**Takashi - Calm Narrator**（`ok4ERsdqy0XfV8XdOi3U`。ボイスライブラリの声なので、別のアカウントで使うときは ElevenLabs の Voice Library で Takashi を「Add to my voices」してから）。

### 4. 確定させる【仮】の項目

`channel/CHANNEL.md` と `channel/config.yaml` の【仮】（チャンネル名・ナレーターの名前と設定・締めの言葉・
ハッシュタグ）。BGM を使うなら `channel/audio/bgm.mp3` を置く。

## 使い方

Claude Code で：

```
/yt-episode
```

テーマを指定するなら `/yt-episode ペロブスカイト太陽電池の量産`、途中から再開するなら `/yt-episode <slug>`、
台本までで止めるなら `/yt-episode --until script`。工程ごとに個別のコマンド（`/yt-theme` など）も使えます。

コマンドラインで直接動かす場合（`python3 tools/ep.py --help`）：

```bash
python3 tools/ep.py lint <slug>               # episode.yaml の検査（字数・推定尺・実写/写真/図表の数）
python3 tools/ep.py animatic <slug> --fast    # 無料のビデオコンテ
python3 tools/ep.py gen <slug> voice          # 見積もりを表示して停止 → 承認後 --yes（ElevenLabs）
python3 tools/ep.py gen <slug> images --limit 4 --yes   # まず数枚で質を確認（OpenAI）
python3 tools/ep.py gen <slug> images --yes   # 残りの写真
python3 tools/ep.py footage <url>             # 提携・公式の映像を取得して時刻つきカット一覧を作る（区間選び用）
python3 tools/ep.py gen <slug> sources        # 提携・公式の映像/写真の取得と切り出し＋Pexels（無料）
python3 tools/ep.py contact <slug>            # 写真・カードのコンタクトシート
python3 tools/ep.py build <slug> final && python3 tools/ep.py wait <slug>
python3 tools/ep.py thumbai <slug> --yes      # AI 一枚絵（meta の thumbnail_ai）。ChatGPT 用プロンプトは youtube/thumbnail-prompts.md
python3 tools/ep.py thumbnail <slug> --yes
python3 tools/ep.py youtube <slug>
python3 tools/ep.py qa <slug>
```

## 費用と時間の目安

- **音声**：1本 約7,500字。ElevenLabs Creator プラン（月約23万字）の範囲なら追加料金なし（月に約30本分）。
- **写真**：Pexels のキーがあれば1本 約50〜70枚、無ければ約130枚（実写の代わりも写真）＋サムネ1枚。OpenAI の画像料金
  （gpt-image-2、1536×1024、quality=medium）×枚数。`--limit` で少数を試してから全体を作れます。
- **実写**：Pexels は無料。
- **再生成は差分だけ**：episode.yaml の一文やプロンプトを直すと、その章の音声・その画像だけが再生成されます
  （成果物は内容のハッシュで管理され、`state.json` に記録されます）。
- **レンダリング**：ローカル（無料）。実測で、4コアのクラウド環境で 1080p の2分動画が約5分半（実時間の約2.8倍）。
  20分の本編は約1時間。コア数の多いマシンほど速くなります（`hypit.runtime.json` の html.local は `"workers": "auto"`）。
  ビデオコンテ（`animatic --fast`、960×540・15fps）は数倍速く、20分でも十数分です。

## 提携・公式素材（報道・企業の映像と写真）

参考チャンネルは約6割が企業・報道の実写映像です。オーナーの提携先の素材を使えるように、`/yt-research` が
`research/footage.md` に候補（URL・権利者・根拠）を集め、`ep.py footage <url>` のカット一覧から区間を選んで
`episode.yaml` の `source:` に書きます。取得は Google Drive の共有リンク・動画/画像の直リンク・動画ページ（yt-dlp）に対応。
このクラウド環境では YouTube からの取得が制限されることがあるので、その場合は自分のPCで取得して Google Drive に置き、
共有リンクを渡してください。`ep.py youtube` が **権利台帳 `youtube/sources.md`** を作り、公開前に全件を確認します。

## 台本の質のチェック

- `python3 tools/ep.py scriptcheck <slug>`：参考チャンネルの骨組み（フックの型・3つの約束・章末の問い・固定の3章・
  条件付きの答え・二択）とコメントが伸びる仕掛け（お金の比較・特許/規制・序盤の呼びかけ・テーマ募集）を30項目で検査。
- `/yt-script` は書いたあと「65歳の視聴者」と「懐疑的なエンジニア」の2人の読者レビュー（subagent）で採点し、
  11/14点未満なら書き直す。仕掛けの根拠は参考チャンネルの実際のコメント分析（`references/channel/COMMENTS.md`）。

## 途中で止めて、あとで続きから作るとき

- 進捗は各回の `BRIEF.md` のチェックと `state.json`（生成済みの成果物の記録）に残ります。`/yt-episode <slug>` で再開できます。
- 生成した音声・画像は `productions/<slug>/media/` にもファイルとして書き出されます。同じマシンなら Hypit の
  Build Result から、別のマシン・新しいクラウドセッションならこのファイルから再利用されるので、**再課金されません**
  （ただしアライメントだけはファイル化できないため、別環境では再実行＝少額の課金になります）。
- `media/` は大きいので既定では git に入れません。クラウドのセッションをまたぐ場合は、1本を1セッションで
  仕上げるか、`media/` と `state.json` を保存しておいてください。
- クラウドの使い捨て環境では HypiHub のログインもセッションごとに必要です（`/yt-setup`）。

## 方針（チャンネル設計の要点）

- **構造は忠実に TTP**：骨組みの正本は `references/channel/STRUCTURE.md`（伸びた3本の字幕から抽出）。
  フック（日付と地名の情景→「〜ではありません」→伏線→答えの予告）→ 町工場の職人の自己紹介と格言 →
  3つの約束（会社の名前・作っている場所・今どこまで来ているか）→ 本編3〜5章（各章末「では〜でしょうか？」）→
  「弱点と疑問」→「いつ買えて、いくらなのか」→「では世界は」→ 伏線回収・格言の回収・条件付きの答え →
  二択のコメント質問・次回予告・締め。映像（紺の方眼の章タイトル、枠つき写真、写真の上の帯文字・箇条書きパネル・
  人物名、明るい背景の金色の棒グラフ、日本地図）、サムネ（日の丸＋主役＋現地、黄と水色の2行の極太文字）、
  タイトルの型、概要欄の型も同じ。
- **毎回変わるもの**：テーマ・事実・台本の文章・写真・図表。
- **名前だけは別**：チャンネル名・語り手の名前と経歴（大田区の旋盤職人）・格言の文言は、同じ型で別の言葉にしてある
  （なりすまし・重複コンテンツと判定されないため）。参考チャンネルの台本・映像・画像そのものは使わない。
- 品質で上回る点：読み仮名指定で読み間違いゼロ（参考チャンネルは「産総研→三相研」などの誤読がある）、概要欄に出典を必ず掲載。
- 事実は一次情報の出典つきのみ。実在の人物の顔・ロゴは生成しない。AI画像・合成音声・架空のキャラクターであることを
  概要欄に明記し、必要に応じて YouTube の「改変または合成されたコンテンツ」を申告。
- YouTube の収益化ポリシー（大量生産・繰り返しの多いコンテンツ）に当たらないよう、毎回の調査と独自の解説を必須にし、
  公開前に人間が最終確認する。

## 任意：許可プロンプトを減らす

制作中のコマンド確認が多いと感じたら、オーナー自身の判断で `.claude/settings.json` に次のような許可を追加できます
（有料の `--yes` と直接の `hypit build` は確認を残す例）：

```json
{
  "permissions": {
    "allow": ["Bash(python3 tools/ep.py *)", "Bash(npm exec --no -- hypit status *)", "Bash(npm exec --no -- hypit logs *)", "WebSearch", "WebFetch"],
    "ask": ["Bash(python3 tools/ep.py * --yes)", "Bash(npm exec --no -- hypit build *)"]
  }
}
```

## フォルダ

```
channel/        チャンネル設計書・設定・スタイルガイド・声・BGM・過去回
references/     参考チャンネル/動画の分析（字幕・メタデータ・ストーリーボード）
templates/      回のテンプレート（BRIEF・事実シート・meta・episode の例）
tools/          ep.py（制作コマンド）・cards.py（図表カード）・capture-cards.mjs・setup.sh
productions/    回ごとのフォルダ（00-trailer はチャンネル紹介動画の例）
.claude/skills/ Claude Code のスキル（/yt-episode ほか）
```
