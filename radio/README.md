# 受信ログの自動整理（Windows 常駐）

自分の受信機の録音やデコード結果を `rf_events.json` にまとめ、アプリの「無線」→「ログを読み込む」で見るための道具です。

## はじめ方
1. Python 3.10以上を入れる（python.org。「Add to PATH」に印）
2. `start.bat` を開く（初回だけ、必要な部品と文字起こしのモデルを取りに行く）
3. SDRソフトの録音の保存先を `radio\inbox` にする。名前は `20261226_113000_7090kHz_USB.wav` の形だと、時刻と周波数を自動で読む
4. できた `radio\data\rf_events.json` を、アプリで選ぶ

## 動作の確かめ
- `.venv\Scripts\python test_rf.py` で3つとも OK と出る
- `inbox` に `20261226_113000_7090kHz_USB.txt` を作り、`CQ JA1ABC` と1行書く → 数秒後に「新しい記録 1」
- 文字起こしなしで試す：`start.bat --once --no-asr`

## 公開KiwiSDR（既定では止めてある）
`config.yaml` の `kiwi.enabled` を true、`recorder` に kiwiclient の `kiwirecorder.py` の場所を書き、`sdr_schedule.json` の `host` を使ってよい局に直す。
同時に1局、1回180秒まで、同じ局は15分空ける。失敗したら間隔を倍に延ばし、別の局を探し回らない（この上限は設定で変えられない）。

## 守ること
- 聞いた内容を他人に伝えたり利用したりすることは、電波法59条で禁じられています。`rf_events.json` は公開しないでください（リポジトリには入らない設定です）
- `--sanitize-public public.json` は、文、コールサイン、音声、場所、局名を落とし、時刻（10分単位）と帯だけを残します
- 軍の通信に使われる帯と周波数（225〜399.95MHz、短波の6つ）は取り込みません。電波の発信場所も割り出しません
