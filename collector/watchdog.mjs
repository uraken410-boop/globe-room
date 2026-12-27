#!/usr/bin/env node
// 見張り：公開ページの自動収集が2時間以上止まっていたら、1回だけ知らせる。戻ったときも1回だけ知らせる
import path from 'node:path'; import { Notifier } from './notify.mjs'; import { readJson, writeJson } from './lib.mjs';
const URL_ = 'https://uraken410-boop.github.io/globe-room/', LIM = 2 * 36e5;
/** 前の状態 s と、最後に収集した時刻 t から、送る文を決める。t が null なら「確かめられない」 */
export function judge(s, t, now) { const bad = t == null ? null : now - t > LIM; if (bad == null) { s.miss = (s.miss || 0) + 1; if (s.miss < 3 || s.down) return null; s.down = 1; return { title: '公開ページの状態を確かめられません', text: '3回続けて、公開ページから収集の状態を読めませんでした。' }; } s.miss = 0; if (bad && !s.down) { s.down = 1; return { title: '自動収集が止まっています', text: `最後の収集から${Math.floor((now - t) / 36e5)}時間たっています。画面には、前に集めた情報が出ています。` }; } if (!bad && s.down) { s.down = 0; return { title: '自動収集が再開しました', text: '新しい情報の取り込みが、また動き始めました。' }; } return null; }
if (process.argv[1] && import.meta.url.endsWith(path.basename(process.argv[1]))) {
  const dir = process.argv[2] || 'watch', f = path.join(dir, 'state.json'), s = readJson(f, {}), now = Date.now(); let t = null;
  try { const r = await fetch(`${URL_}collect/collector_status.json?t=${now}`, { signal: AbortSignal.timeout(20000) }); if (r.ok) t = (await r.json()).t || null; } catch { }
  const m = judge(s, t, now), n = new Notifier(path.join(dir, 'notify.json')); await n.flush(now);
  if (m) { const r = await n.push({ schemaVersion: '1.0', kind: 'watchdog', generatedAt: new Date(now).toISOString(), ...m, markdown: `# ${m.title}\n\n${m.text}\n\n[公開ページを開く](${URL_})\n[動作の記録を開く](https://github.com/uraken410-boop/globe-room/actions)` }, 'watchdog|' + now, now); console.log(m.title, r.why || `送信 ${r.sent}`); } else console.log(t ? `最後の収集 ${Math.round((now - t) / 6e4)}分前` : '状態を読めない');
  writeJson(f, s);
}
