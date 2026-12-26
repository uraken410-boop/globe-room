// データ元の部品。どれも {id,label,fetch({bbox,signal})→VesselState[]} の形。aisstream.io には依存しない
import { vessel, nm, bearing, dest } from './schema.js';
import { parseAny } from './nmea.js';
export class SourceError extends Error { constructor(m, o = {}) { super(m); Object.assign(this, o); } }
async function http(u, o = {}) {
  let r; try { r = await fetch(u, o); } catch (e) { if (e.name === 'AbortError') throw e; throw new SourceError('つながりません', { kind: 'network' }); }
  if (r.status === 429) throw new SourceError('回数の制限に達しました', { kind: 'limit', retryAfter: +r.headers.get('Retry-After') || 60 });
  if (r.status === 401 || r.status === 403) throw new SourceError('トークンが使えません', { kind: 'auth' });
  if (!r.ok) throw new SourceError('エラー ' + r.status, { kind: 'http' });
  return r;
}
/** 画面の範囲を10度四方のマスに分け、中心に近い順に最大 max 個 */
export function tiles([w, s, e, n], max = 6) {
  const cx = (w + e) / 2, cy = (s + n) / 2, o = [];
  for (let y = Math.floor(Math.max(-80, s) / 10) * 10; y < Math.min(80, n); y += 10) for (let x = Math.floor(w / 10) * 10; x < e; x += 10) { const lo = ((x + 180) % 360 + 360) % 360 - 180; o.push([Math.hypot(x + 5 - cx, y + 5 - cy), [y, lo, y + 10, lo + 10]]); }
  return o.sort((a, b) => a[0] - b[0]).slice(0, max).map(x => x[1]);
}
const OW = 'https://ais.openwaters.io'; let rid = 0;
/** Open Waters の MCP を JSON-RPC で直接呼ぶ */
export async function owMcp(name, args, signal) {
  const r = await http(OW + '/mcp', { method: 'POST', signal, headers: { 'Content-Type': 'application/json', Accept: 'application/json, text/event-stream', 'Mcp-Protocol-Version': '2025-06-18' }, body: JSON.stringify({ jsonrpc: '2.0', id: ++rid, method: 'tools/call', params: { name, arguments: args } }) });
  const t = await r.text(), j = JSON.parse(t.slice(t.indexOf('{'), t.lastIndexOf('}') + 1)); if (j.error) throw new SourceError(j.error.message, { kind: 'http' }); const c = j.result; if (c.isError) throw new SourceError((c.content?.[0]?.text || 'エラー').slice(0, 160), { kind: /limit|retry/i.test(c.content?.[0]?.text) ? 'limit' : 'http', retryAfter: 60 }); return c.structuredContent || JSON.parse(c.content[0].text);
}
const owv = (p, at) => vessel({ ...p, lastPositionAt: p.seen, typeCode: p.type, feed: p.source }, 'openwaters', at);
export const openwaters = {
  id: 'openwaters', label: 'Open Waters AIS', note: 'いまの船。広い範囲はまとめて取得し、航跡・船名検索・受信状況はMCPを使う', credit: ['Data: AISHub contributors', 'https://www.aishub.net'], minInterval: 60, mode: 'auto',
  async fetch({ bbox, signal, max = 20 }) {
    const at = new Date().toISOString(), out = [];
    if (this.mode === 'mcp') { const [w, s, e, n] = bbox, a = (e - w) * (n - s); if (a > 100) throw new SourceError('MCPだけのときは、100平方度より狭い範囲に拡大してください', { kind: 'range' }); const j = await owMcp('find_vessels_in_area', { bbox: { min_lat: s, min_lon: w, max_lat: n, max_lon: e }, kind: 'vessel', limit: 200 }, signal); for (const p of j.vessels || j.results || []) { const v = owv(p, at); v && out.push(v); } return out; }
    let err; for (const b of tiles(bbox, max)) { try { const j = await (await http(`${OW}/v1/vessels?bbox=${b}`, { signal })).json(); for (const f of j.features || []) { const p = f.properties; if (p.kind !== 'vessel' || p.source === 'aisstream') continue; const v = owv({ ...p, lon: f.geometry.coordinates[0], lat: f.geometry.coordinates[1] }, at); v && out.push(v); } } catch (e) { if (e.name === 'AbortError') throw e; err = e; if (e.kind === 'limit') break; } }
    if (!out.length && err) throw err; out.partial = err || null; return out;
  },
  async track(v, hours, signal) {
    const pts = [], from = new Date(Date.now() - hours * 36e5).toISOString().slice(0, 19) + 'Z', iv = hours > 100 ? 60 : hours > 30 ? 20 : 8;
    const j = await owMcp('get_vessel_track', { mmsi: +v.mmsi, from, interval_minutes: iv, limit: 200 }, signal); for (const p of j.positions || []) pts.push({ t: Date.parse(p.seen), lat: p.lat, lon: p.lon, sog: p.sog, cog: p.cog }); return pts.sort((a, b) => a.t - b.t);
  },
  async search(name, signal) { const at = new Date().toISOString(), j = await owMcp('search_vessels_by_name', { name }, signal); return (j.vessels || j.results || []).map(p => owv(p, at)).filter(Boolean); },
};
const GFW = 'https://gateway.api.globalfishingwatch.org/v3/events', GD = { gaps: 'public-global-gaps-events:latest', encounters: 'public-global-encounters-events:latest', loitering: 'public-global-loitering-events:latest', port_visits: 'public-global-port-visits-events:latest' };
/** 照会条件。MCP（Claudeなど）にも API にもこのまま渡せる形 */
export function gfwQuery({ from, to, bbox, vessel: v, types = ['gaps', 'encounters', 'loitering'] }) { const d = t => new Date(t).toISOString().slice(0, 10); return { server: 'https://mcp.globalfishingwatch.org/mcp', tool: 'vessel-events', arguments: { eventTypes: types, startDate: d(from), endDate: d(Math.max(to, from + 864e5)), bbox: bbox.map(x => +x.toFixed(3)), vessel: v ? { imo: v.imo || null, mmsi: v.mmsi || null, name: v.name || null } : null } }; }
export const gfwPrompt = q => `Global Fishing Watch の MCP（${q.server}）で、次の条件のイベントを調べてください。\n- 種類：${q.arguments.eventTypes.join('、')}\n- 期間：${q.arguments.startDate} 〜 ${q.arguments.endDate}（UTC）\n- 範囲：西${q.arguments.bbox[0]}、南${q.arguments.bbox[1]}、東${q.arguments.bbox[2]}、北${q.arguments.bbox[3]}\n${q.arguments.vessel ? `- 船：${q.arguments.vessel.name || '名前なし'}（IMO ${q.arguments.vessel.imo || '不明'}、MMSI ${q.arguments.vessel.mmsi || '不明'}）\n` : ''}観測された事実と推定を分け、データの遅れ（数日）と受信範囲の限界も書いてください。`;
export const gfw = {
  id: 'gfw', label: 'Global Fishing Watch', note: '数日遅れの履歴とイベント。無料トークンが必要。非営利の利用に限る', credit: ['Powered by Global Fishing Watch', 'https://globalfishingwatch.org'], minInterval: 3600, token: '',
  async events(q, signal) {
    if (!this.token) throw new SourceError('トークンが入っていません', { kind: 'auth' }); const a = q.arguments, [w, s, e, n] = a.bbox;
    const r = await http(GFW + '?limit=200&offset=0', { method: 'POST', signal, headers: { Authorization: 'Bearer ' + this.token, 'Content-Type': 'application/json' }, body: JSON.stringify({ datasets: a.eventTypes.map(t => GD[t]).filter(Boolean), startDate: a.startDate, endDate: a.endDate, geometry: { type: 'Polygon', coordinates: [[[w, s], [e, s], [e, n], [w, n], [w, s]]] } }) });
    return ((await r.json()).entries || []).map(x => ({ id: x.id, type: x.type, start: x.start, end: x.end, lat: x.position?.lat, lon: x.position?.lon, name: x.vessel?.name || '', mmsi: x.vessel?.ssvid || '', flag: x.vessel?.flag || '', vtype: x.vessel?.type || '' })).filter(x => x.lat != null);
  },
  async fetch({ bbox, signal }) { const at = new Date().toISOString(), L = await this.events(gfwQuery({ from: Date.now() - 10 * 864e5, to: Date.now(), bbox }), signal); return L.map(x => vessel({ mmsi: x.mmsi, name: x.name || 'GFWの記録', lat: x.lat, lon: x.lon, lastPositionAt: x.end || x.start, feed: x.type }, 'gfw', at)).filter(Boolean); },
};
export const importer = {
  id: 'import', label: 'ファイル・外部API', note: 'JSON、CSV、NMEAのログ。URLを入れると決めた間隔で読み直す', minInterval: 30, url: '', files: [], last: null,
  add(name, text) { const r = parseAny(text); this.files.push({ name, ...r }); this.last = r; return r; },
  async fetch({ signal }) { const out = this.files.flatMap(f => f.list); if (this.url) { const r = parseAny(await (await http(this.url, { signal })).text()); this.last = r; out.push(...r.list); } return out; },
};
/** 架空の船。実在の船とは鍵も色も分ける。異常候補の型を一通り入れてある */
export const mock = {
  id: 'mock', label: '練習用データ', note: 'すべて架空の船。検出の動きを確かめるためのもの', minInterval: 5, t0: 0,
  scene(now = Date.now()) {
    const V = [], add = (o, pts) => V.push({ o, pts }), H = 36e5, line = (la, lo, br, kn, n, step = .25, t = now) => Array.from({ length: n + 1 }, (_, i) => { const [a, b] = dest(la, lo, kn * step * i, br); return { t: t - (n - i) * step * H, lat: a, lon: b, sog: kn, cog: br }; });
    add({ mmsi: '999000001', imo: '9000003', name: 'MOCK CARGO A', typeCode: 70, length: 180 }, line(25.4, 123.6, 60, 13, 24));
    { const p = line(24.2, 125.2, 40, 12, 24); add({ mmsi: '999000002', name: 'MOCK GAP', typeCode: 80, length: 160 }, p.filter((_, i) => i < 6 || i > 18)); }
    add({ mmsi: '999000003', name: 'MOCK DARK', typeCode: 70, length: 120 }, line(26.4, 125.1, 200, 11, 12, .25, now - 7 * H));
    { const p = line(27, 123.8, 90, 9, 16); p[9] = { ...p[9], lat: p[9].lat + 3, lon: p[9].lon - 2 }; add({ mmsi: '999000004', name: 'MOCK JUMP', typeCode: 30, length: 45 }, p); }
    { const p = []; let la = 25.1, lo = 126.3; for (let i = 0; i < 8; i++) { const e = i % 2 ? 270 : 90; for (let k = 0; k < 5; k++) { [la, lo] = dest(la, lo, 1.5, e); p.push([la, lo, e]); } [la, lo] = dest(la, lo, .8, 0); p.push([la, lo, 0]); } add({ mmsi: '999000005', name: 'MOCK SURVEY', typeCode: 90, length: 90 }, p.map(([a, b, c], i) => ({ t: now - (p.length - 1 - i) * .25 * H, lat: a, lon: b, sog: 6, cog: c }))); }
    add({ mmsi: '999000006', name: 'MOCK LOITER', typeCode: 70, length: 100 }, Array.from({ length: 28 }, (_, i) => ({ t: now - (27 - i) * .25 * H, lat: 23.6 + Math.sin(i) * .012, lon: 124.6 + Math.cos(i * 1.3) * .012, sog: .8, cog: i * 57 % 360 })));
    for (const [i, d] of [[7, 0], [8, .004]]) add({ mmsi: '99900000' + i, name: 'MOCK MEET ' + 'AB'[i - 7], typeCode: 80, length: 140 }, line(24.9 + d, 124.4 + d, 80, 1.5, 12));
    for (const [i, d] of [[9, 0], [10, .008]]) add({ mmsi: '9990000' + String(i).padStart(2, '0'), name: 'MOCK PAIR ' + 'AB'[i - 9], typeCode: 70, length: 110 }, line(22.9 + d, 123.4 + d, 30, 10, 16));
    for (const m of ['999000011', '999000012']) add({ mmsi: m, imo: '9074729', name: 'MOCK TWIN', typeCode: 70, length: 190 }, line(26 + (m > '999000011' ? .9 : 0), 122.4, 45, 12, 8));
    add({ mmsi: '999000013', name: 'MOCK CABLE', typeCode: 70, length: 130 }, Array.from({ length: 14 }, (_, i) => ({ t: now - (13 - i) * .25 * H, lat: 23.5 + Math.sin(i) * .004, lon: 123.36 + Math.cos(i) * .004, sog: .9, cog: i * 40 % 360 })));
    return V;
  },
  tracks: new Map(),
  async fetch() { const at = new Date().toISOString(), out = []; this.tracks.clear(); for (const { o, pts } of this.scene()) { const z = pts[pts.length - 1], v = vessel({ ...o, ...z, flag: '', lastPositionAt: new Date(z.t).toISOString() }, 'mock', at); if (o.name === 'MOCK TWIN') v.key = 'mock:mmsi:' + o.mmsi; out.push(v); this.tracks.set(v.mmsi, pts); } return out; },
};
export const ADAPTERS = { openwaters, gfw, import: importer, mock };
