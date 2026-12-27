# 作りの案内（直す前に読む）

決まりは `CLAUDE.md`、機能ごとの説明は `README.md`。ここは「どこを見ればよいか」だけを書く。

## いまの状況を知る
| 知りたいこと | 見る所 |
|---|---|
| いま何が起きているか | 公開ページの `facts.txt`（読む用）、`facts.json`（プログラム用） |
| 何が読めていないか | `facts.txt` の「分からないこと」、くわしくは `collect/collector_status.json` |
| ある日のまとめ | `report/index.json` → `report/日付.json` |
| 年表 | `timeline_events.json`（`timeline-data` ブランチ） |

## データの流れ
1. `.github/workflows/update.yml` が約5分おきに `build.py` を動かす
2. `build.py`：`site/` を `out/` に写す → `page-data` ブランチ（人やClaudeの自動作業が書いた値）を重ねる → `scripts/*.py` を同時に動かす → `diff`、`snap`、`report` → `collector/run.mjs` → `facts.py` → `stamp.json`
3. 失敗した所は前の結果（`cache/`）を使い、状態を `collector_status.json` に残す

| ブランチ | 中身 | 書くもの |
|---|---|---|
| `main` | プログラムと画面 | プルリクエストだけ |
| `page-data` | `ships.json`、`manual.json`、`brief.json` | Claudeの自動作業 |
| `timeline-data` | 年表 | `update-timeline.yml` |

## 画面（`site/index.html` の1ファイル。ビルドなし）
同じファイルに、見た目（style）、枠（body）、動き（script）が順に入っている。探すときの目印：

| 直したいもの | 探す文字 |
|---|---|
| 地図の下のボタン、前に出すもの | `MO2=`、`MOF=` |
| 「もっと」の小窓 | `mpo=` |
| いちばん下の段、「もっと」の中身 | `const nav=`、`MOG=`、`PIN0=` |
| 読む画面で下を自動で広げる、「地図も出す」 | `RDP=`、`wide=` |
| 概況の並びと折りたたみ | `ovt=`、`OVO=` |
| 尖閣 | `skp=`。出どころごとの隻数は `skqv=`（計算は `scripts/facts.py` の `cross`） |
| きょうの要点 | `kyl=`、`kyo=` |
| 日報 | `rpp=` |
| 取り込みの状態 | `csget=` |
| 地図に出す種類 | `LY=` |

- `mk(タグ, クラス, 文字)` で部品を作る。文字は `textContent` に入るので、外から来た文字をそのまま渡してよい。`innerHTML` には入れない
- 画面の名前（`pan`）を足すときは、`body` の `section`、`nav` の `SB`、`MOG` の3か所に書く
- 短いクラス名は重なりやすい。足す前に同じ名前を検索する

## 直した後
```
python3 tools/check.py             # 画面（幅375・390・430）
python3 scripts/facts.py --self-test
python3 scripts/scrape_timeline.py --self-test
python3 scripts/test_report.py
python3 scripts/test_senkaku_stats.py
(cd collector && npm test)
```
