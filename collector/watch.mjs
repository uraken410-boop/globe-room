// 手元の受信ログの取り込み。追加された分だけを読み、位置を記録して、再起動しても二重に読まない
// AIS（NMEA / CSV / JSONL）、ADS-B（aircraft.json）、文字起こし（.json .srt .txt）。外へは送らない
import fs from 'node:fs'; import path from 'node:path'; import { parseAny } from '../site/osint/nmea.js'; import { vessel, excluded } from '../site/osint/schema.js'; import { gateVessels } from '../site/osint/quality.js'; import { geocode } from '../site/osint/intel.js'; import { civil, row } from './plugins/adsb.mjs'; import { sha } from './lib.mjs';
/** 軍の通信に使われる帯や周波数は取り込まない（kHz） */
export const blocked = k => k >= 225000 && k <= 399950 || [4724, 6739, 8992, 11175, 13200, 15016].some(f => Math.abs(k - f) < 2);
export const nameMeta = n => { const d = /(20\d{6})[_-]?(\d{6})Z?/.exec(n), f = /(\d+(?:\.\d+)?)\s*(k|m)hz/i.exec(n), m = /(?:^|[_\-. ])(USB|LSB|NFM|WFM|FM|AM|CW|FT8|FSK|ALE|HFDL|FAX)(?=[_\-. ]|$)/i.exec(n); return { t: d ? Date.parse(`${d[1].slice(0, 4)}-${d[1].slice(4, 6)}-${d[1].slice(6)}T${d[2].slice(0, 2)}:${d[2].slice(2, 4)}:${d[2].slice(4)}Z`) : null, freqKhz: f ? +f[1] * (/m/i.test(f[2]) ? 1000 : 1) : null, mode: m ? m[1].toUpperCase() : '' }; };
const event = (o, id) => { const g = geocode(o.text || ''), k = +o.freqKhz || null; return { id, timestampUtc: new Date(o.t).toISOString(), stationName: o.station || '手元の受信機', stationType: 'local', freqKhz: k, mode: o.mode || 'VOICE_ASR', durationSec: o.dur ?? null, snrDb: o.snr ?? null, text: String(o.text || '').slice(0, 2000), summary: '', extractedEntities: { callsigns: [...new Set(String(o.text).match(/\b(?:J[A-S]\d[A-Z]{2,3}|[A-Z]{3}\d{2,4}[A-Z]?)\b/g) || [])].slice(0, 10), locations: g ? [g.name] : [], keywords: String(o.text).match(/MAYDAY|PAN-?PAN|SECURITE|EMERGENCY|遭難|緊急/gi) || [] }, coords: g && g.r <= 40 ? { lat: g.lat, lon: g.lon, precision: 'place-name' } : null, audioRef: null, sourceType: 'local-live', confidence: o.conf ?? null }; };
export function parseTranscript(name, text, mtime) {
  const m = nameMeta(name), t0 = m.t || mtime, b = { freqKhz: m.freqKhz, mode: m.mode }, out = [], add = (o, k) => { if (!String(o.text || '').trim() || blocked(+o.freqKhz)) return; out.push(event(o, 'L' + sha(name + k + o.text).slice(0, 14))); };
  if (/\.srt$/i.test(name)) { for (const c of text.split(/\r?\n\r?\n/)) { const x = /(\d\d):(\d\d):(\d\d)[,.](\d{3})\s*-->\s*(\d\d):(\d\d):(\d\d)[,.](\d{3})\s*\n([\s\S]+)/.exec(c.replace(/\r/g, '')); if (x) { const a = +x[1] * 3600 + +x[2] * 60 + +x[3] + x[4] / 1e3, z = +x[5] * 3600 + +x[6] * 60 + +x[7] + x[8] / 1e3; add({ ...b, t: t0 + a * 1e3, dur: +(z - a).toFixed(1), text: x[9].replace(/\n/g, ' ').trim() }, a); } } return out; }
  if (/\.json$/i.test(name)) { const j = JSON.parse(text); for (const [i, e] of (j.events || j.segments || (Array.isArray(j) ? j : [j])).entries()) { const t = Date.parse(e.timestampUtc || e.timestamp || e.time) || t0 + (+e.start || 0) * 1e3; add({ ...b, ...(e.freqKhz ? { freqKhz: e.freqKhz } : {}), ...(e.mode ? { mode: e.mode } : {}), station: e.stationName, t, dur: e.durationSec ?? (e.end != null ? +(e.end - e.start).toFixed(1) : null), snr: e.snrDb, text: e.text, conf: e.confidence }, i + '|' + t); } return out; }
  for (const [i, l] of text.split(/\r?\n/).entries()) { if (!l.trim()) continue; const d = /^\[?(\d{4}-\d\d-\d\d[T ]\d\d:\d\d(?::\d\d)?)(Z|[+-]\d\d:\d\d)?\]?\s*/.exec(l), f = /(\d+(?:\.\d+)?)\s*(k|m)hz/i.exec(l); add({ ...b, ...(f && !b.freqKhz ? { freqKhz: +f[1] * (/m/i.test(f[2]) ? 1000 : 1) } : {}), t: d ? Date.parse(d[1].replace(' ', 'T') + (d[2] || 'Z')) : t0, text: d ? l.slice(d[0].length) : l }, d ? d[1] : i); } return out;
}
export function makeLocal({ dir, offsets, onChange = () => {} }) {
  fs.mkdirSync(dir, { recursive: true }); const st = offsets;
  const walk = d => fs.readdirSync(d, { withFileTypes: true }).flatMap(e => e.name.startsWith('.') ? [] : e.isDirectory() ? walk(path.join(d, e.name)) : [path.join(d, e.name)]);
  return function scan(now = Date.now()) {
    const out = { ais: [], adsb: [], rf: [], bad: [], excluded: 0 };
    for (const p of walk(dir)) { let s; try { s = fs.statSync(p); } catch { continue; } if (s.size > 5e8) continue; const k = path.relative(dir, p), o = st[k] = st[k] || { off: 0, m: 0, ino: s.ino }, n = path.basename(p); if (s.mtimeMs === o.m && s.size === o.size) continue;
      try {
        if (/aircraft\.json$/i.test(n)) { const j = JSON.parse(fs.readFileSync(p, 'utf8')), t = (j.now || now / 1e3) * 1e3; out.adsb.push(...(j.aircraft || j.ac || []).filter(civil).map(a => row(a, t, 'local', 'local-live'))); }
        else if (/\.(srt|json)$/i.test(n)) { const t = fs.readFileSync(p, 'utf8'), h = sha(t); if (h !== o.h) { o.h = h; const j = /\.json$/i.test(n) ? JSON.parse(t) : null; if (j && (Array.isArray(j) ? j[0]?.mmsi : j.features)) ais(t, out, now); else out.rf.push(...parseTranscript(n, t, s.mtimeMs)); } }
        else if (/\.(nmea|log|txt|csv|jsonl|ndjson|ais)$/i.test(n)) {
          if (s.size < o.off || o.ino !== s.ino) { o.off = 0; o.head = ''; o.tail = ''; o.ino = s.ino; } // 作り直されたファイルは最初から
          const fd = fs.openSync(p, 'r'), len = Math.min(s.size - o.off, 2e7), b = Buffer.alloc(len); fs.readSync(fd, b, 0, len, o.off); fs.closeSync(fd); const e = b.lastIndexOf(10); if (e < 0) { o.m = s.mtimeMs; o.size = s.size; continue; } const t = b.subarray(0, e + 1).toString('utf8'), first = o.off === 0; o.off += e + 1;
          if (/!(AI|BS|AB|AN)VD[MO]/.test(t + (o.tail || ''))) { const L = t.trimEnd().split('\n'), z = L.at(-1), q = /VD[MO],(\d),(\d)/.exec(z); ais((o.tail || '') + t, out, now); o.tail = q && +q[2] < +q[1] ? z + '\n' : ''; }
          else if (/\.csv$/i.test(n)) { if (first) o.head = t.split('\n')[0]; ais(first ? t : o.head + '\n' + t, out, now); }
          else if (/^\s*\{/.test(t)) ais(t, out, now); else out.rf.push(...parseTranscript(n, t, s.mtimeMs));
          if (o.off < s.size - 1 && len === 2e7) continue;
        } } catch (x) { out.bad.push({ why: ['読めないファイル：' + String(x.message).slice(0, 80)], rec: { file: k } }); }
      o.m = s.mtimeMs; o.size = s.size; } for (const k in st) if (!fs.existsSync(path.join(dir, k))) delete st[k]; if (out.ais.length || out.adsb.length || out.rf.length) onChange(out); return out;
  };
}
function ais(text, out, now) { const r = parseAny(text), L = r.list.map(v => vessel({ ...v, lastPositionAt: v.lastPositionAt, typeCode: v.typeCode }, 'local', new Date(now).toISOString())).filter(Boolean), ok = L.filter(v => !excluded(v)); out.excluded += L.length - ok.length; const g = gateVessels(ok, { now }); out.ais.push(...g.ok); out.bad.push(...g.bad); }
