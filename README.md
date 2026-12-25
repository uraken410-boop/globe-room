# 地球情報管制室

公開情報を地球儀に重ねて見る、個人用の画面です。GitHub Actions が10分おきに公開データを取り直し、GitHub Pages に表示します。

## 始め方

1. このフォルダの中身を、公開リポジトリの `main` ブランチに入れる
2. リポジトリの Settings → Pages → Build and deployment の Source を「GitHub Actions」にする
3. Actions タブで「10分おきに更新」を選び、「Run workflow」を押す
4. 終わると、Settings → Pages に画面のアドレスが出る

## 10分おきに変わるもの

飛行機、公的機関のカメラ画像、雲、雨雲、地震、天気、火山、台風、自然災害、宇宙天気、台湾周辺の毎日の数、短波受信機の空き。衛星の軌道は5時間おき、打ち上げ予定は1時間おきに取り直します（画面の衛星は、軌道から今の位置を計算しています）。

GitHub の混み具合で、更新が遅れたり、1回抜けたりすることがあります。

## 自動では変わらないもの

艦船の確認記録（`site/live.json` の `events` と `fleet`）、尖閣諸島周辺と政府の発表（`site/manual.json`）は、発表を読んで書き直す必要があります。書き直して `main` に入れると、画面に反映されます。

## 使っているデータ

防衛省統合幕僚監部、台湾国防部、国立中山大学、八重山日報、気象庁、米国地質調査所、NASA EONET、米国海洋大気庁、SatNOGS、The Space Devs、adsb.fi（https://adsb.fi/ 個人の非営利利用に限る）、KiwiSDR、欧州の衛星Sentinel-1、Natural Earth、Global Shipping Lanes（CC BY 4.0）、国土地理院。写真の撮影者と利用条件は `site/photos.json` にあります。

自衛隊と米軍の現在位置、軍用機、個人の情報は載せていません。
