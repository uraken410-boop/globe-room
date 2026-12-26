// 事案カード：異常候補を起点に、ほかの種類のデータを並べて照会し、1つにまとめる
// 照会の結果は必ず match（一致あり）/ none（一致なし）/ unavailable（データ未到達）に分ける。未取得を「異常なし」としない
import { nm, dest } from './schema.js';
import { KINDS } from './anomaly.js';
export const TRIGGERS = ['gap', 'reappear', 'jump', 'meet', 'pair', 'cable', 'survey'], ST = { match: '一致あり', none: '一致なし', unavailable: 'データ未到達', error: '照会に失敗' };
const H = 36e5;
/** 起点：時間の窓と、届きうる範囲 */
export function scope(a, now = Date.now()) { const t0 = a.t, t1 = Math.min(now, a.t1 || a.t), h = Math.max(1, (t1 - t0) / H), kt = Math.max(6, a.sog || a.kt || 12), r = Math.min(240, a.kind === 'gap' || a.kind === 'reappear' ? kt * h * (a.kind === 'reappear' ? .6 : 1) : 15), la = a.lat2 != null ? (a.lat + a.lat2) / 2 : a.lat, lo = a.lon2 != null ? (a.lon + a.lon2) / 2 : a.lon, [n] = dest(la, lo, r, 0), [s] = dest(la, lo, r, 180), [, e] = dest(la, lo, r, 90), [, w] = dest(la, lo, r, 270); return { t0: t0 - H, t1: t1 + H, bbox: [w, s, e, n], lat: la, lon: lo, r }; }
/** 同じ船の72時間以内、または同じ海域（30海里、12時間）の同じ種類なら、既存の事案に足す */
export const findCase = (C, a) => C.find(c => !c.closed && (c.keys.includes(a.key) && a.t - c.t1 < 72 * H && c.t0 - a.t < 72 * H || nm(c.scope.lat, c.scope.lon, a.lat, a.lon) < 30 && Math.abs(a.t - c.t1) < 12 * H && c.events.some(e => e.kind === a.kind) && !c.keys[0].startsWith('mock') === !a.key.startsWith('mock')));
export function addEvent(C, a, now = Date.now()) {
  const e = { id: a.id, kind: a.kind, t: a.t, t1: a.t1 || null, lat: a.lat, lon: a.lon, score: a.score, evidence: a.evidence, alt: a.alt, name: a.name, mmsi: a.mmsi, imo: a.imo, source: a.source }; let c = findCase(C, a), fresh = false;
  if (!c) { c = { id: 'C' + new Date(a.t).toISOString().slice(2, 10).replace(/-/g, '') + '-' + Math.abs([...a.id].reduce((h, x) => h * 31 + x.charCodeAt(0) | 0, 7)).toString(36).slice(0, 4).toUpperCase(), keys: [a.key], names: [a.name], t0: a.t, t1: a.t1 || a.t, events: [], checks: {}, scope: scope(a, now), status: 'new', memo: '', made: now, mock: a.source === 'mock' }; C.unshift(c); fresh = true; }
  const o = c.events.find(x => x.id === e.id); if (o) { Object.assign(o, e); return { c, fresh: false, added: false }; } c.events.push(e); if (!c.keys.includes(a.key)) { c.keys.push(a.key); c.names.push(a.name); } c.t0 = Math.min(c.t0, a.t); c.t1 = Math.max(c.t1, a.t1 || a.t); if (a.score >= Math.max(...c.events.map(x => x.score))) c.scope = scope(a, now); c.dirty = true; c.score = caseScore(c); return { c, fresh, added: true };
}
export const caseScore = c => Math.min(100, Math.max(...c.events.map(e => e.score)) + Math.min(15, (new Set(c.events.map(e => e.kind)).size - 1) * 7) + (['gfw', 'intel'].some(k => c.checks[k]?.s === 'match') ? 6 : 0) - (c.checks.sea?.s === 'match' ? 10 : 0));
/** providers：{名前: async (scope, case) → {s,t,items?,src?,url?}}。1つが失敗しても、ほかは続ける */
export async function investigate(c, providers, now = Date.now()) {
  const L = Object.entries(providers), R = await Promise.all(L.map(async ([k, f]) => { try { const r = await f(c.scope, c); return [k, { ...r, at: now }]; } catch (e) { return [k, { s: 'error', t: `照会できませんでした（${e.message}）`, at: now }]; } })); for (const [k, r] of R) if (!(r.s === 'error' && c.checks[k] && c.checks[k].s !== 'error')) c.checks[k] = r; c.dirty = false; c.score = caseScore(c); c.read = reading(c); return c;
}
/** 照会の結果から言えること。断定しない */
export function reading(c) { const k = c.checks, o = [], has = (n, s) => k[n]?.s === s; if (has('sea', 'match')) o.push(['荒天を避けた可能性', '中', k.sea.t]); if (has('gnss', 'match')) o.push(['1隻の異常ではなく、広い範囲のGPSの乱れの可能性', '中', k.gnss.t]); else if (has('gnss', 'none') && c.events.some(e => e.kind === 'jump')) o.push(['広い範囲の乱れは見えず、その船か受信データの誤りの可能性', '低', k.gnss.t]); if (has('gfw', 'match')) o.push(['衛星や会合の記録と、時間と場所が重なる', '中', k.gfw.t]); if (has('intel', 'match')) o.push(['公開情報と、時間と場所が重なる', '低', k.intel.t]); if (has('net', 'match')) o.push(['近くで通信の障害があり、受信データが欠けた可能性', '低', k.net.t]); const na = Object.entries(k).filter(([, r]) => r.s === 'unavailable' || r.s === 'error').length; if (na) o.push([`${na}種類のデータが、まだ届いていないか照会できていない`, '—', '「異常なし」という意味ではない']); if (!o.length) o.push(['ほかのデータからは、理由を絞れない', '低', '受信範囲の切れ目や機器の故障も残る']); return o; }
export const caseMd = c => [`### ${c.id}　${c.names.slice(0, 3).join('、')}（点数${c.score}）`, '**事実**', ...c.events.map(e => `- ${new Date(e.t).toISOString().slice(0, 16)}Z　${KINDS[e.kind]}：${e.evidence.join('。')}`), '**照会**', ...Object.values(c.checks).map(r => `- ${r.n || ''}：${ST[r.s]}　${r.t}`), '**推定**', ...(c.read || []).map(([t, q]) => `- ${t}（確度 ${q}）`)].join('\n');
