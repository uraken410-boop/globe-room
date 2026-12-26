// 自動更新。データ元ごとに間隔、失敗時の待ち時間（倍々に延ばす）、制限時の停止を管理し、失敗しても前の結果を残す
export class Scheduler {
  constructor(adapters, { onData, onState, getBbox }) { Object.assign(this, { adapters, onData, onState, getBbox }); this.st = {}; for (const id in adapters) this.st[id] = { id, on: false, busy: false, ok: 0, fail: 0, calls: 0, errors: 0, at: 0, next: 0, last: [], msg: '', kind: '', ms: 0, wait: 0 }; this.interval = 120; setInterval(() => this.tick(), 1000); }
  enable(id, on) { const s = this.st[id]; s.on = on; s.next = 0; s.fail = 0; s.msg = ''; s.kind = ''; if (!on) { s.ctl?.abort(); s.last = []; this.onData(id, [], s); } this.onState(s); if (on) this.run(id, true); }
  tick() { if (document.hidden) return; const n = Date.now(); for (const id in this.st) { const s = this.st[id]; if (s.on && !s.busy && s.next && n >= s.next) this.run(id); } }
  /** 手動更新。制限中（limit）は、相手が指定した時刻まで呼ばない */
  refresh() { for (const id in this.st) if (this.st[id].on) this.run(id, true); }
  async run(id, manual) {
    const s = this.st[id], a = this.adapters[id], n = Date.now(); if (s.busy) return; if (s.kind === 'limit' && n < s.next) { this.onState(s); return; } if (manual && s.at && n - s.at < Math.min(15, a.minInterval) * 1e3 && !s.force) { this.onState(s); return; }
    s.force = false; s.busy = true; s.calls++; s.ctl = new AbortController(); const kill = setTimeout(() => s.ctl.abort(), 45e3); this.onState(s);
    try { const L = await a.fetch({ bbox: this.getBbox(), signal: s.ctl.signal }); if (!s.on) return; s.ms = Date.now() - n; s.at = Date.now(); s.last = L; s.fail = 0; s.ok++; s.msg = L.partial ? '一部の範囲は読めませんでした' : ''; s.kind = L.partial ? L.partial.kind : ''; const w = s.kind === 'limit' ? L.partial.retryAfter : Math.max(this.interval, a.minInterval); s.next = this.interval || s.kind === 'limit' ? Date.now() + w * 1e3 : 0; this.onData(id, L, s); }
    catch (e) { if (!s.on) return; s.errors++; s.fail++; s.kind = e.kind || (e.name === 'AbortError' ? 'timeout' : 'error'); s.msg = e.name === 'AbortError' ? '時間切れ' : e.message; const base = s.kind === 'limit' ? e.retryAfter : Math.min(900, 15 * 2 ** (s.fail - 1)); s.wait = Math.round(base * (1 + Math.random() * .2)); s.next = s.kind === 'auth' || s.kind === 'range' ? 0 : Date.now() + s.wait * 1e3; }
    finally { clearTimeout(kill); s.busy = false; this.onState(s); }
  }
}
