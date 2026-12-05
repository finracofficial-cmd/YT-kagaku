# 素材映像リスト: 超電導リニア（20261205-superconducting-maglev）
調査日: 2026-12-05

## 使わないと決めたもの（権利）
- **JR東海 リニア中央新幹線サイト（linear-chuo-shinkansen.jr-central.co.jp）のギャラリー**：利用条件が「私的利用としてのみ」、サイトの規約で無断転用を禁止。使わない。
- **JR東海の会社サイト（company.jr-central.co.jp）の画像**：同じ会社の規約のため使わない（オーナーの提携・許諾が取れたら差し替え候補）。
- **山梨県立リニア見学センターの公式ギャラリー**：使わない（Commons にある来館者撮影の写真は CC ライセンスなので使う）。
- **鉄道総研（rtri.or.jp）の原理図**：利用条件を確かめていないため使わない。仕組み図は AI の構造図1枚（s037）で代用し、言葉は図表カードで出す。
- Commons の写真のうち、実在の人物（政治家など）の顔が大きく写るもの（米国メリーランド州知事の試乗写真、駐日大使の写真）は使わない。

## 候補（Wikimedia Commons の動画・CC ライセンス）
取得は Commons の変換済みの版（transcoded）。原寸のファイルはこの環境から 429 になるため。

| ID | 内容 | URL（ファイルページ） | 権利者 | ライセンス | 長さ | 使ったカット（秒） | 使うシーン |
|---|---|---|---|---|---|---|---|
| VID4 | L0系の試乗会、見学台から見た通過（山梨） | https://commons.wikimedia.org/wiki/File:SC_Maglev_L0_Series_Shinkansen_Test_Ride_Slow_Motion.webm | Calvin411 | CC BY-SA 4.0 | 0:21 | 0-9 トンネルから接近、8-17 通過、9-18 通過 | s001, s017, s136 |
| VID1 | 超電導体の上で磁石が浮く実験 | https://commons.wikimedia.org/wiki/File:MAGNETIC_LEVITATION_(HD1080p).webm | Kauko Helavuo | CC BY 3.0 | 1:56 | 63-80 浮いた磁石（人は後ろでぼけている） | s059 |
| VID0 | 高温超電導の高速リニア試作車と試験線（中国・成都、2021年1月） | https://commons.wikimedia.org/wiki/File:世界首台高温超导高速磁浮工程化样车及试验线在成都启用.webm | 中国新闻网 | CC BY 4.0 | 2:54 | 25.7-37.5 車両の先頭・台車、52.4-66.2 車両の先頭・台車・ガイドウェイ（CG と取材の顔は避けた） | s112, s113 |
| VID7 | 上海の空港線の発車（龍陽路駅） | https://commons.wikimedia.org/wiki/File:ShanghaiMaglevStart.ogv | Elgaard | CC BY-SA 3.0 | 0:28 | 0-14 ホームから発車 | s114 |
| VID3 / VID9 / VID12 | 上海線の車内・中国の中低速リニア | （取得済み・未使用） | — | — | — | — | — |

## 写真素材（Wikimedia Commons）
episode.yaml の `source` に owner・basis（ライセンス）・credit を記入。`ep.py youtube` が youtube/sources.md（権利台帳）と概要欄の「映像・写真提供」を作る。
- L0系：Saruno Hirobano（CC BY-SA 3.0/4.0）、Hisagi（CC BY-SA 4.0）、ひろばのさるの（CC BY 4.0・M10）、Maryland GovPics（CC BY 2.0・車両だけが写るもの）
- 実験線・MLX01：Yosemite、Rsa、Morio、nubobo、Daylight9899（CC BY-SA 3.0 / CC BY 2.0）
- 見学センターの展示（超電導磁石・車内）・空撮：tataquax（CC BY-SA 2.0）、江戸村のとくぞう（CC BY-SA 4.0）、ブルーノ・プラス（CC BY 4.0）
- 工事：品川（Benlisquare、電車(新幹線)でゴー！ CC BY-SA 4.0）、岐阜県駅・長野県駅・瑞浪（Dr.yellow CC0）、神奈川県駅（CC0）、路線図（Hisagi CC BY-SA 3.0）
- 風景：大井川（Zairon・IXTA9839 CC BY-SA 4.0）、南アルプス（Alpsdake CC0）、宮崎実験線の跡（Saigen Jiro CC0）
- 海外：上海線（A Chinese ID CC BY-SA 4.0）、ドイツ・エムスラントの試験線（Bjoertvedt CC BY-SA 4.0）
- 液体ヘリウムの容器（Adville CC BY-SA 4.0）

## PCで取得（この環境から取得できなかったもの）
- なし（Commons は縮小版・変換版で取得できた）

## Pexels / Pixabay で埋めたシーン
episode.yaml の stock・provider・pick を参照（ep.py youtube が sources.md に一覧を出す）。主なもの：
- 新幹線・駅（shinkansen / bullet train japan / tokyo station / japanese businessman station / maglev train）
- トンネル工事（subway tunnel construction / train tunnel / tunnel construction）、夜間工事（construction site night）
- 旋盤（lathe machining / lathe）、鋳造（metal casting）、測る道具（caliper measuring）
- 南アルプス・川（japanese alps / river valley japan）、雨（rain window）
- タンカー（oil tanker ship）、変電所（electric substation）、ミュンヘン・ワシントン（munich / washington dc）
- 中国の高速鉄道の空撮（high speed train china：s108・s110。車輪の鉄道なので、600km/hのリニア車両の話（s112）には使わず成都の実写にした）
- スマホ（smartphone typing）、シャワー・蛇口（shower water / tap water）、止まった工場（empty factory）

## AI 生成（有料・承認済みの範囲）
- s037：超電導リニアのガイドウェイの構造図（文字なし）。s040 で再利用。
