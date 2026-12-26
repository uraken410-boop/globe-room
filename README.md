# 地球情報管制室

公開情報を地球儀に重ねて見る画面です。https://uraken410-boop.github.io/globe-room/

GitHub Actions が約10分おきに公開データを取り直し、画面を作り直します（混雑時は遅れます）。

- `build.py` … 更新の本体。`scripts/` のプログラムを順に動かし、`out/` に画面一式を作る
- `site/` … 画面と、動かないデータ（基地、公表戦力、海底ケーブル、データセンター、原子力発電所）
- 自動で更新するもの … 地震、天気、火山、民間機、衛星、カメラ、ニュース、災害警報、サイバー、為替、暗号資産、原子炉の運転状況、受信機の一覧、台湾周辺の数
- 自動では変わらないもの … `site/live.json` の艦船と周辺国の動き、`site/manual.json`

データの提供元とライセンスは、画面の「概況」の「情報源」にあります。
海底ケーブルとデータセンター：© OpenStreetMap contributors（ODbL）。軍の今の位置や動きは扱いません。

## 毎日の手入れ（Claudeの自動作業）

- `site/brief.json` … 朝のまとめ。`date`、`time`、`title`、`items`（[分野, 文, [[出典名, URL], …]]）
- `site/live.json` の `summary`・`events`・`fleet`・`numbers`・`sar` と `site/manual.json` … 艦船、周辺国の動き、尖閣、政府の発表


## 追加した収集（2026-12-26）
- `scripts/cams2.py` 国道カメラ（国土交通省）、国立公園カメラ（環境省）、シンガポールの道路カメラ。約20分ごと
- `scripts/wind.py` 世界の風の予報（NOAA GFS）。`wind.json` と `wind.bin`
- `scripts/events.py` 報道から機械が集計した出来事の場所（GDELT）。誤りを含むことがある
- `scripts/radio.py` OpenWebRX の一覧を rx-tx.info からも読む

## いまの船（AIS）
- 見ている端末が Open Waters AIS から直接読む。位置をこのリポジトリや公開ページのファイルに保存しない（AISHub の規約で、位置データの再配布は禁止）
- 画面に「Data: AISHub contributors」とリンクを必ず出す。非営利の利用に限る
- 軍、官公庁、種類の分からない船、24m未満の漁船、ヨットは表示しない

## アプリ化（ホーム画面への追加）
- `app.webmanifest`、`sw.js`、`icon-*.png`。通信できるときは新しいデータ、できないときは前回の控えを出す
- `sw.js` の控え方を変えたら、先頭の `V` の番号を上げる

## リアルタイムの仕組み（2026-12-26）
- 端末が直接つなぐもの：地震と津波（P2P地震情報のWebSocket）、世界の地震（USGS、1分ごと）、暗号資産（KrakenのWebSocket）、船（Open Waters AIS、約1分ごと）
- それ以外は約10分ごとに作り直し、画面は `stamp.json` を1分ごとに見て、変わったファイルだけ読み直す
- `scripts/video.py`：報道各社の公式YouTubeの新着。埋め込みを許可している動画だけ。`scripts/news.py` の `jp`：日本語の見出しを分野ごとに集計

## 船の写真、SNS
- 船の写真は、端末が Wikimedia Commons を IMO番号で探す（同じ名前の別の船を出さないため）。造った会社などは Wikidata。撮影者とライセンスを必ず出す
- SNS：Bluesky の公式アカウント（本人確認済み）を端末が直接読む。X は、利用者が貼った投稿だけを公式の埋め込みで出す（取得や転載はしない）

## ヒートマップ、サイト見張り、画面のたたみ方
- ヒートマップは TradingView の公式部品。日本株（NI225 など）は無料の部品では米国株に置き換わるので、日本株とは表示しない
- `scripts/watch.py`：`scripts/watch.json` のサイトの新着（題名、日付、リンクだけ）を30分ごとに集める。足すときは [名前, 分野, URL, "rss" か "html"] の行を加える。robots.txt に従う

## 日本の3D都市（city.html）
- 見ている場所の周りだけを、端末がその場で読んで組み立てる。建物の形は国土地理院の最適化ベクトルタイル（全国）、高さは PLATEAU 2023年（211都市、shi-works の PMTiles、CC BY 4.0）。高さの記録がない建物は種類から決めた目安で、画面にも「目安」と出す
- 浸水想定はハザードマップポータル。駐屯地や基地の名前と、防衛施設の階数や使い道は出さない
