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

## 鍵が要るもの（なくても動きます）

Settings → Secrets and variables → Actions に入れます。ファイルやチャットには書きません。

- `NTFY_TOPIC` … スマホ通知（ntfy）の送り先の名前
- `AISSTREAM_KEY` … 商船の位置（aisstream.io）の鍵
