// NMEA（AIVDM）、CSV、JSON の読み取り
import { vessel } from './schema.js';
const bits = p => { let s = ''; for (const c of p) { let v = c.charCodeAt(0) - 48; if (v > 40) v -= 8; s += (v & 63).toString(2).padStart(6, '0'); } return s; };
const U = (b, i, n) => parseInt(b.substr(i, n) || '0', 2), S = (b, i, n) => { const v = U(b, i, n); return b[i] === '1' ? v - 2 ** n : v; };
const T = (b, i, n) => { let s = ''; for (let k = i; k + 6 <= i + n && k + 6 <= b.length; k += 6) { const v = U(b, k, 6); if (!v) break; s += String.fromCharCode(v < 32 ? v + 64 : v); } return s.trim(); };
export const checksum = l => { const m = /^[!$](.*)\*([0-9A-F]{2})/i.exec(l); if (!m) return false; let c = 0; for (const x of m[1]) c ^= x.charCodeAt(0); return c === parseInt(m[2], 16); };
export function decode(b) {
  const t = U(b, 0, 6), mmsi = String(U(b, 8, 30)).padStart(9, '0');
  const pos = (sog, lon, lat, cog, hdg) => ({ sog: U(b, sog, 10) / 10, lon: S(b, lon, 28) / 6e5, lat: S(b, lat, 27) / 6e5, cog: U(b, cog, 12) / 10, hdg: U(b, hdg, 9) });
  if (t >= 1 && t <= 3) return { t, mmsi, navStatus: U(b, 38, 4), ...pos(50, 61, 89, 116, 128) };
  if (t === 18 || t === 19) return { t, mmsi, ...pos(46, 57, 85, 112, 124), ...(t === 19 ? { name: T(b, 143, 120), typeCode: U(b, 263, 8) } : {}) };
  if (t === 5) return { t, mmsi, imo: U(b, 40, 30) || '', callsign: T(b, 70, 42), name: T(b, 112, 120), typeCode: U(b, 232, 8), length: U(b, 240, 9) + U(b, 249, 9), beam: U(b, 258, 6) + U(b, 264, 6), draught: U(b, 294, 8) / 10, destination: T(b, 302, 120) };
  if (t === 24) return U(b, 38, 2) === 0 ? { t, mmsi, name: T(b, 40, 120) } : { t, mmsi, typeCode: U(b, 40, 8), callsign: T(b, 90, 42), length: U(b, 132, 9) + U(b, 141, 9), beam: U(b, 150, 6) + U(b, 156, 6) };
  return null;
}
/** 1行ごとの時刻は、タグブロックの c:、行頭の ISO 時刻の順に探す */
export function parseNMEA(text, now = Date.now()) {
  const st = {}, part = {}, out = []; let bad = 0, noTime = 0;
  for (const raw of text.split(/\r?\n/)) {
    const i = raw.search(/!(AI|BS|AB|AN|AR|AS|AT|AX|SA)VD[MO]/); if (i < 0) continue; const l = raw.slice(i).trim(); if (!checksum(l)) { bad++; continue; }
    const c = /\bc:(\d{10,13})/.exec(raw.slice(0, i)), d = /\d{4}-\d\d-\d\d[T ]\d\d:\d\d(:\d\d)?(\.\d+)?(Z|[+-]\d\d:?\d\d)?/.exec(raw.slice(0, i)); let ts = c ? +c[1] * (c[1].length > 11 ? 1 : 1e3) : d ? Date.parse(d[0].replace(' ', 'T') + (d[3] ? '' : 'Z')) : NaN;
    const f = l.split(','), n = +f[1], k = +f[2], id = f[3] + f[4]; let p = f[5];
    if (n > 1) { if (k === 1) part[id] = { p, ts }; else if (part[id]) { part[id].p += p; if (isNaN(ts)) ts = part[id].ts; } else continue; if (k < n) continue; p = part[id].p; delete part[id]; }
    const m = decode(bits(p)); if (!m) continue; if (isNaN(ts)) { ts = now; noTime++; }
    const s = st[m.mmsi] = st[m.mmsi] || {}; for (const q in m) if (q !== 't' && m[q] !== '' && m[q] != null && (q !== 'typeCode' || m[q])) s[q] = m[q];
    if (m.lat != null && Math.abs(m.lat) <= 90 && Math.abs(m.lon) <= 180) out.push({ mmsi: m.mmsi, ts, lat: m.lat, lon: m.lon, sog: m.sog, cog: m.cog, hdg: m.hdg, navStatus: m.navStatus });
  }
  return { rows: out.map(o => ({ ...st[o.mmsi], ...o, lastPositionAt: new Date(o.ts).toISOString() })), bad, noTime };
}
export function parseCSV(text) {
  const sep = (text.split('\n')[0].match(/\t/g) || []).length > 2 ? '\t' : ',', rows = []; let c = '', r = [], q = false;
  for (let i = 0; i < text.length; i++) { const x = text[i]; if (q) { if (x === '"') { if (text[i + 1] === '"') { c += x; i++; } else q = false; } else c += x; } else if (x === '"') q = true; else if (x === sep) { r.push(c); c = ''; } else if (x === '\n' || x === '\r') { if (x === '\r' && text[i + 1] === '\n') i++; r.push(c); if (r.some(Boolean)) rows.push(r); r = []; c = ''; } else c += x; }
  r.push(c); if (r.some(Boolean)) rows.push(r); const h = (rows.shift() || []).map(x => x.trim().toLowerCase().replace(/[^a-z]/g, ''));
  return rows.map(r => Object.fromEntries(h.map((k, i) => [k, r[i]])));
}
const ALIAS = { mmsi: ['mmsi'], imo: ['imo', 'imonumber'], name: ['name', 'vesselname', 'shipname'], callsign: ['callsign'], lat: ['lat', 'latitude', 'y'], lon: ['lon', 'lng', 'long', 'longitude', 'x'], sog: ['sog', 'speed'], cog: ['cog', 'course'], hdg: ['hdg', 'heading', 'trueheading'], typeCode: ['typecode', 'vesseltype', 'shiptype', 'type'], length: ['length', 'loa'], beam: ['beam', 'width'], draught: ['draught', 'draft'], destination: ['destination', 'dest'], navStatus: ['navstatus', 'status', 'navigationalstatus'], flag: ['flag'], lastPositionAt: ['lastpositionat', 'timestamp', 'time', 'basedatetime', 'datetime', 'seen', 'receivedat', 'date'] };
export const normalizeRow = r => { const l = {}; for (const k in r) l[k.toLowerCase().replace(/[^a-z]/g, '')] = r[k]; const o = {}; for (const k in ALIAS) for (const a of ALIAS[k]) if (l[a] !== undefined && l[a] !== '') { o[k] = l[a]; break; } let t = o.lastPositionAt; if (t != null) { if (/^\d{10}(\.\d+)?$/.test(t)) t = new Date(+t * 1e3); else if (/^\d{13}$/.test(t)) t = new Date(+t); else { t = String(t).trim().replace(' ', 'T'); t = new Date(/Z|[+-]\d\d:?\d\d$/.test(t) ? t : t + 'Z'); } o.lastPositionAt = isNaN(t) ? null : t.toISOString(); } if (typeof o.imo === 'string') o.imo = o.imo.replace(/\D/g, ''); return o; };
/** ファイルの中身から種類を見分けて VesselState[] にする。時刻のない行は数えて除く（NMEA だけは読み込み時刻を使う） */
export function parseAny(text, fetchedAt = new Date().toISOString()) {
  let rows, kind, bad = 0, noTime = 0; const s = text.trim();
  if (/!(AI|BS|AB|AN|AR|AS|AT|AX|SA)VD[MO]/.test(s.slice(0, 5000))) { const r = parseNMEA(s); rows = r.rows; bad = r.bad; noTime = r.noTime; kind = 'NMEA'; }
  else if (/^[[{]/.test(s)) { let j; try { j = JSON.parse(s); } catch { j = s.split('\n').filter(Boolean).map(l => JSON.parse(l)); } if (j.features) j = j.features.map(f => ({ ...f.properties, lon: f.geometry?.coordinates?.[0], lat: f.geometry?.coordinates?.[1] })); rows = (Array.isArray(j) ? j : j.vessels || j.data || j.rows || []).map(normalizeRow); kind = 'JSON'; }
  else { rows = parseCSV(s).map(normalizeRow); kind = 'CSV'; }
  const list = []; for (const r of rows) { const v = r.lastPositionAt && vessel(r, 'import', fetchedAt); if (v) list.push(v); else bad++; }
  return { kind, list, bad, noTime };
}
