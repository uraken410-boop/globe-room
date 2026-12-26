// 配信口。送り先は環境変数だけに置く（NOTIFY_DISCORD / NOTIFY_SLACK / NOTIFY_ZAPIER / NOTIFY_POST）。設定がなければ何も送らない
import { readJson, writeJson, http } from './lib.mjs';
const cut = (s, n) => s.length > n ? s.slice(0, n - 1) + '…' : s;
export const CHANNELS = { discord: ['NOTIFY_DISCORD', m => ({ content: cut(m.markdown, 1900), allowed_mentions: { parse: [] } })], slack: ['NOTIFY_SLACK', m => ({ text: cut(m.markdown.replace(/\*\*(.+?)\*\*/g, '*$1*').replace(/^#+\s*(.+)$/gm, '*$1*').replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<$2|$1>'), 3500) })], zapier: ['NOTIFY_ZAPIER', m => m], post: ['NOTIFY_POST', m => m] };
export class Notifier {
  constructor(file, { env = process.env, coolHours = 6, send = http } = {}) { this.f = file; this.s = readJson(file, { sent: {}, queue: [] }); this.env = env; this.cool = coolHours * 36e5; this.send = send; }
  targets() { return Object.entries(CHANNELS).filter(([, [k]]) => /^https:\/\//.test(this.env[k] || '')); }
  /** 同じ船・同じ種類は、決めた時間は再び送らない。失敗したら待ち行列に残す */
  async push(m, key, now = Date.now(), cool = this.cool) { const T = this.targets(); if (!T.length) return { sent: 0, why: '送り先がない' }; if (now - (this.s.sent[key] || 0) < cool) return { sent: 0, why: '再通知の待ち時間' }; this.s.sent[key] = now; let n = 0; for (const [c, d] of T) if (await this.one(c, d, m)) n++; else this.s.queue.push({ c, m, at: now, tries: 1, next: now + 6e4 }); this.save(now); return { sent: n, queued: T.length - n }; }
  async one(c, [k, f], m) { try { await this.send(this.env[k], { method: 'POST', tries: 2, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(f(m)) }); return true; } catch { return false; } }
  async flush(now = Date.now()) { const Q = this.s.queue; this.s.queue = []; for (const q of Q) { if (now - q.at > 48 * 36e5) continue; if (now < q.next || !this.env[CHANNELS[q.c][0]]) { this.s.queue.push(q); continue; } if (!await this.one(q.c, CHANNELS[q.c], q.m)) this.s.queue.push({ ...q, tries: q.tries + 1, next: now + Math.min(6 * 36e5, 6e4 * 2 ** q.tries) }); } this.save(now); }
  save(now) { for (const k in this.s.sent) if (now - this.s.sent[k] > 7 * 864e5) delete this.s.sent[k]; writeJson(this.f, this.s); }
}
