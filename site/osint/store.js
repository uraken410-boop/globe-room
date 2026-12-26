// 端末の中だけに保存する（IndexedDB。使えないときは一時的な記憶）。外には送らない
let db = null; const mem = new Map();
const open = () => db || (db = new Promise(ok => { try { const r = indexedDB.open('globe-osint', 1); r.onupgradeneeded = () => r.result.createObjectStore('kv'); r.onsuccess = () => ok(r.result); r.onerror = () => ok(null); } catch { ok(null); } }));
export async function get(k, d) { const x = await open(); if (!x) return mem.has(k) ? mem.get(k) : d; return new Promise(ok => { const r = x.transaction('kv').objectStore('kv').get(k); r.onsuccess = () => ok(r.result === undefined ? d : r.result); r.onerror = () => ok(d); }); }
export async function set(k, v) { mem.set(k, v); const x = await open(); if (!x) return false; return new Promise(ok => { try { const t = x.transaction('kv', 'readwrite'); t.objectStore('kv').put(v, k); t.oncomplete = () => ok(true); t.onerror = t.onabort = () => ok(false); } catch { ok(false); } }); }
export const persistent = async () => !!(await open());
/** 監視リストの1件。key は IMO か MMSI。隻数の上限はない */
export const watchItem = (v, o = {}) => ({ key: v.key, imo: v.imo || '', mmsi: v.mmsi || '', name: v.name || '', group: '個別追跡', memo: '', priority: 2, color: '#ffd166', rules: { gap: true, identity: true, fences: [] }, state: {}, added: new Date().toISOString(), ...o });
/** 外部（Webhook、Zapier など）へそのまま渡せる共通の形 */
export function toEvent(type, v, x = {}) { const ais = v.source === 'openwaters' && v.feed === 'aishub'; return { schema: 'globe-room.event/1', eventType: type, vessel: { imo: v.imo || null, mmsi: v.mmsi || null, name: v.name || null, flag: v.flag || null, type: v.type || null }, coordinates: v.lat == null ? null : { lat: +v.lat.toFixed(4), lon: +v.lon.toFixed(4) }, timestamp: new Date(x.t || Date.now()).toISOString(), evidence: x.evidence || [], confidence: x.confidence ?? null, source: v.source || 'app', restricted: ais }; }
/** 端末の外へ出すとき。AISHub 由来の位置は再配布できないので、座標を抜く */
export const outbound = e => { const { restricted, ...o } = e; return restricted ? { ...o, coordinates: null, note: 'AISHub由来の位置は規約により送れないため、座標を除きました' } : o; };
