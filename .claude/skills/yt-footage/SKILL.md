---
name: yt-footage
description: 絵コンテ（episode.yaml）の実写シーンに使う素材映像を、公式・報道の映像からリサーチしてダウンロードし、カットを見て区間を選んで各シーンに割り当て、足りない分を Pexels で埋め、切り出しまで自動で行う。素材集め、映像リサーチ、Bロール、実写素材のときに使う。
argument-hint: "<slug>"
---

# 素材映像のリサーチ → ダウンロード → 選定 → 割り当て → 切り出し

対象: `productions/$0/`（`episode.yaml` があること）。参考チャンネルは約6割が実写の映像（企業の PR 映像・報道映像）。
オーナーは報道機関・企業と提携しているので公式・報道の映像を使う。**権利の最終確認は公開前にオーナーが行う**（`youtube/sources.md`）。

## 素材の優先順位（上から探し、無ければ下へ）

| 順 | 取り方 | コマンド | 向いている場面 | 権利・表記 |
|---|---|---|---|---|
| 1 | 提携先・公式の**映像**（報道・企業PR） | `ep.py ytsearch` → `ep.py footage <URL>`（YouTube は**PCで**）／提携先から Drive で受け取る | 現場・式典・工場の稼働・人の作業 | 提携・公式。owner と basis を書き、公開前にオーナーが確認 |
| 2 | 出典ページの**写真**（公式リリース・官公庁） | `ep.py pressphotos $0` → `research/press-photos.md` と `review/press-photos.jpg` | その回の本物の炉・製品・施設・式典の写真（ゆっくりズーム／枠つき） | 公式プレスリリース画像。写真の中のクレジット（他社提供など）を確認 |
| 3 | Wikimedia Commons（自由ライセンス） | `ep.py commons "<検索語>" [--kind photo/video]` | 地名・史跡・建物・街並み・古い記録映像 | CC0／パブリックドメイン／CC BY／CC BY-SA のみ（NC・ND は自動で除外）。**作者とライセンスを credit に必ず書く** |
| 4 | Pexels・Pixabay（無料の実写素材） | `ep.py stocksearch "<英語>"`（両方を一度に一覧）→ `stock:`・`provider: pexels/pixabay`・`pick:` | 汎用の動き（溶けた金属・火花・工場・港・街・空撮） | 各サイトのライセンス（表記不要。台帳には自動で残る）。**Pixabay は1〜2語の検索語**（3語以上だと無関係な動画が混ざる）。見つからなければもう一方のサイトで自動的に探す |
| 5 | AI 写真（OpenAI） | `prompt:`（有料・承認制） | 撮れないもの（炉の中、将来の工場、仕組みのイメージ） | 「イメージ」と表示。実在の人物の顔・ロゴは描かせない |
| 6 | 図・アニメーション（cards） | `card:` | 仕組み・数字・比較・地図 | 自前 |

目安（参考チャンネルは実写の映像 約6割・写真 約2割・図 約1割）：1 が取れないクラウド環境では、
**2＋3 で「その回の本物の写真」を2割以上**、4 で実写の動きを4割前後、残りを 5・6 で埋める。
YouTube の映像（1）はクラウドから取得できないため、PC（Claude デスクトップアプリ／`claude` をリポジトリで実行）で
`/yt-footage $0` を動かすか、提携先から受け取ったファイルを Google Drive の共有リンクで渡してもらう。

## 0. 何が必要か洗い出す

- `python3 tools/ep.py lint $0` で実写/写真/図表の数を確認。目標は実写 5〜6割（`channel/style/storyboard-guide.md`）。
- `episode.yaml` の `type: video` のシーン（と、実写にしたほうが良い `photo` のシーン）を一覧にし、それぞれ「何が映っていればよいか」を
  1行で書く（例：s014「ジャパンエンジンの工場でエンジンを組み立てる人」）。`research/facts.md` から会社名・製品名・地名・人物・
  研究機関を拾う。

## 1. リサーチ（候補を集める）

1. YouTube：`python3 tools/ep.py ytsearch "<会社名> <製品/技術>" --official "<会社名>,<略称>"` を会社・製品・地名・技術ごとに
   5〜10回。★（公式・報道）を優先。企業の公式チャンネル、報道機関（NHK・日経・テレ東・地方局）、官公庁・自治体、研究機関。
2. Web：WebSearch で「<会社名> プレスリリース 動画」「<会社名> 映像素材」「<会社名> press kit video」「<会社名> 工場 動画」。
   企業のニュースルーム・プレスキットには mp4 の直リンクや画像素材があることが多い（この環境から直接取得できる）。
3. 候補を `research/footage.md` に記録（形式は `templates/footage.md`）：内容・URL・権利者・根拠（提携先なら「提携：〇〇」、
   公式素材なら「公式PR素材」、わからなければ「要確認」）・長さ・使えそうなシーン。

## 2. ダウンロードとカット一覧

- 候補ごとに `python3 tools/ep.py footage <URL>` → `footage/sheets/<key>-NN.jpg`（時刻つきカット一覧）と `<key>.shots.txt`。
- **シートを実際に見て**（Read で画像を開く）、使えるカットの時刻を `research/footage.md` に書く。ロゴや字幕・テロップが大きく
  入ったカット、人物の顔のアップ、他局のウォーターマークは避ける。
- **YouTube の取得がこの環境で失敗したら**（YouTube がクラウドからのダウンロードを制限している）：その URL を
  `research/footage.md` の「PCで取得」に入れて先へ進む。オーナーの PC 上のセッション（Claude デスクトップアプリ、または
  リポジトリで `claude remote-control`）で `/yt-footage $0` を実行すれば同じ手順で取得できる。Google Drive に置かれた
  共有リンクはこの環境でも取得できる。

## 3. 割り当て（episode.yaml を書き換える）

- 各シーンの言葉と映像の中身が合うカットを選び、`source:` を書く：

  ```yaml
  visual:
    type: video
    source: {url: <URL>, start: 12.5, end: 25.0, owner: <権利者>, basis: <根拠>, credit: "映像提供：<権利者>"}
    prompt: <元の prompt は残す（素材が無い環境での代わり）>
  ```

- 区間はシーンより長め（10〜15秒）。同じカットを何度も使わない（1本の素材から複数シーンに別の区間を使うのはよい）。
- 本物の写真が合うシーンは `pressphotos` の候補（その回の現場）か `commons` の候補（地名・史跡）を `type: photo` の `source:` に。
  Commons は `footage/search/commons-*.json` の `credit` をそのまま書く（例 `credit: "写真：そらみみ / CC BY-SA 4.0（Wikimedia Commons）"`）。
- 公式・報道で埋まらないシーンは無料素材：`python3 tools/ep.py stocksearch "<英語の検索語>"` → 一覧画像（Pexels と Pixabay）を見て
  `stock: <検索語>`・`provider: <pexels|pixabay>`・`pick: <番号>` を書く。同じ回で2つのサイトを混ぜると絵の幅が広がる。
- 実写が合わないシーンは `photo` のまま（AI写真）。

## 4. 切り出しと確認

1. `python3 tools/ep.py gen $0 sources` — 全素材を取得・区間を切り出して `media/videos/` に置く（無料）。
2. `python3 tools/ep.py contact $0` → `review/contact-*.jpg` を見て、言葉と映像が合っているか、似たカットが続いていないか確認。
3. `python3 tools/ep.py lint $0` で実写の割合と「権利の根拠」の警告を確認。

## 完了

チャットに：実写シーンの数（公式・報道 / Pexels / AI写真）、取得できなかった URL（PC で取得が必要なもの）、
権利が「要確認」の素材の数を報告する。権利台帳は `ep.py youtube $0` で `youtube/sources.md` に出る。
