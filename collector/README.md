# 裏の収集（collector）

Node 20以上。追加のライブラリは不要（22.13以上なら SQLite、それより古ければ NDJSON に保存）。

## 使い方
- 1回だけ：`node collector/run.mjs --once`
- 常駐して、アプリも手元で開く：`node collector/run.mjs --watch --serve` → http://127.0.0.1:8787/osint.html
- Tailscale などで別の端末から見る：`--host <その機器のTailscaleのIP>` を足す（既定は自分のPCだけ）
- 試験：`node --test collector/test/all.test.mjs`
- GitHub Actions：`.github/workflows/update.yml` が約10分おきに `build.py` → `run.mjs --profile public` を動かす

## 鍵と送り先（環境変数だけ。コードにも設定ファイルにも書かない）
| 変数 | 用途 |
|---|---|
| `CLOUDFLARE_API_TOKEN` | 通信障害（Radar） |
| `FIRMS_MAP_KEY` | 熱源（NOAA-20、NOAA-21） |
| `MSIL_API_KEY` | 海しるAPI v3 |
| `GFW_TOKEN` | 事案カードの衛星検知と会合（ローカル） |
| `FIRECRAWL_API_KEY` | scrape の本文取得（なければ普通の取得） |
| `ANTHROPIC_API_KEY` | 記事の読み取りの補助（なければ決まりごとだけ） |
| `NOTIFY_DISCORD` `NOTIFY_SLACK` `NOTIFY_ZAPIER` `NOTIFY_POST` | 通知の送り先（なければ送らない） |

## 決まり
- 船ごとの位置は、ローカルの保存だけ。公開側の `run.mjs` は、許可したファイル（`PUBLIC`）以外を書こうとすると止まる
- 監視リスト：アプリの「監視」→「書き出す」の `watchlist.json` を `collector/` に置く（公開リポジトリには入らない）
- `inbox/` に受信ログを置くと、追記分だけ読む。軍の帯域、軍・官公庁・自家用の機体、軍艦は取り込まない。`rf_events.json` は公開しない
- 巡回先は `intel_sources.json`、間隔は `config.json`。新しいデータ元は `plugins/_template.mjs` を写して作る
