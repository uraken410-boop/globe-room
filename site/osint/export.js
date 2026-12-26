// 書き出し。元の WGS84 の列は必ず残し、必要なら UTM・MGRS の列を足す
import { columns } from './coords.js';
const cell = v => { let s = v == null ? '' : String(v); if (typeof v === 'string' && /^[=+\-@\t\r]/.test(s)) s = "'" + s; return /[",\n\r]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s; };
const row = (r, geo) => ({ ...r, ...(geo ? columns(r.lat, r.lon) : {}) });
export function csv(rows, geo) { const L = rows.map(r => row(r, geo)); if (!L.length) return ''; const k = Object.keys(L[0]); return '\ufeff' + [k.join(','), ...L.map(r => k.map(x => cell(r[x])).join(','))].join('\r\n') + '\r\n'; }
/** lines=true なら、点に加えて id ごとの線も入れる */
export function geojson(rows, geo, lines) { const f = rows.map(r => { const { lat, lon, ...q } = row(r, geo); return { type: 'Feature', geometry: { type: 'Point', coordinates: [lon, lat] }, properties: { lat, lon, ...q } }; }); if (lines) { const g = new Map(); for (const r of rows) (g.get(r.id) || g.set(r.id, []).get(r.id)).push(r); for (const [id, L] of g) if (L.length > 1) f.push({ type: 'Feature', geometry: { type: 'LineString', coordinates: L.map(r => [r.lon, r.lat]) }, properties: { id, name: L[0].name, source: L[0].source, from: L[0].time, to: L[L.length - 1].time } }); } return JSON.stringify({ type: 'FeatureCollection', features: f }); }
