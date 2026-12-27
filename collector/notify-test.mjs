#!/usr/bin/env node
// 通知の試し送り。送り先（NOTIFY_*）に、試験用の文を1通だけ送る。送り先の中身は画面に出さない
import os from 'node:os'; import path from 'node:path'; import { Notifier } from './notify.mjs';
const n = new Notifier(path.join(os.tmpdir(), 'notify-test.json')), T = n.targets().map(([c]) => c); if (!T.length) { console.log('送り先がまだ登録されていません。Settings → Secrets and variables → Actions に NOTIFY_DISCORD などを入れてください。'); process.exit(1); }
const r = await n.push({ schemaVersion: '1.0', kind: 'test', generatedAt: new Date().toISOString(), title: '通知の試験', text: '地球情報管制室からの試し送りです。', markdown: '# 通知の試験\n\n地球情報管制室からの試し送りです。これが見えていれば、尖閣に変化があったときに同じ場所へ届きます。' }, 'test|' + Date.now());
console.log(`送り先 ${T.join('、')}：成功 ${r.sent}、失敗 ${r.queued}`); process.exit(r.sent === T.length ? 0 : 1);
