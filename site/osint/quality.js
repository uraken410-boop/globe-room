// 品質ゲート：保存の直前に通す。形の検査、時刻の矛盾、転載のまとめ、物理的におかしい値の印。画面と収集側の両方で使う
import { QUALITY, nm } from './schema.js';
const H = 36e5, iso = s => typeof s === 'string' && /^\d{4}-\d\d-\d\dT\d\d:\d\d(:\d\d(\.\d+)?)?(Z|[+-]\d\d:\d\d)$/.test(s) && isFinite(Date.parse(s)), num = (x, a, b) => typeof x === 'number' && x >= a && x <= b;
/** 小さな検査器。rules は {項目:[条件, 説明]} */
export const check = (o, rules) => Object.entries(rules).filter(([k, [f]]) => { try { return !f(o?.[k], o); } catch { return true; } }).map(([k, [, t]]) => `${k}：${t}`);
export const VESSEL = { lat: [x => num(x, -90, 90), '緯度が範囲の外'], lon: [x => num(x, -180, 180), '経度が範囲の外'], lastPositionAt: [iso, '時刻がISO形式でない'], fetchedAt: [iso, '取得時刻がISO形式でない'], source: [x => typeof x === 'string' && x, 'データ元がない'], dataQuality: [x => x in QUALITY, '品質の印がない'], key: [x => typeof x === 'string' && x, '識別できる番号も名前もない'] };
export const PIN = { id: [x => typeof x === 'string' && x, '番号がない'], at: [x => iso(x) || /^\d{4}-\d\d-\d\d$/.test(x), '日時の形が違う'], lat: [x => num(x, -90, 90), '緯度が範囲の外'], lon: [x => num(x, -180, 180), '経度が範囲の外'], r: [x => num(x, 0, 600), '誤差の円がない'], url: [x => /^https?:\/\//.test(x), '元のURLがない'], quote: [x => typeof x === 'string' && x.length > 3, '根拠の抜粋がない'], src: [x => !!x, '情報源がない'] };
/** 未来の時刻を直すか外す。ちょうど9時間ぶん進んでいれば、日本時間をUTCと取り違えたとみなして直す */
export function fixTime(t, now = Date.now(), slack = 10 * 6e4) { if (!isFinite(t)) return { ok: false, why: '時刻が読めない' }; if (t <= now + slack) return { ok: true, t }; if (t - 9 * H <= now + slack && t - 9 * H > now - 3 * H) return { ok: true, t: t - 9 * H, fixed: '日本時間とUTCの取り違えを直した' }; return { ok: false, why: '未来の時刻' }; }
/** 陸の多角形。海岸線の誤差があるため、四方約6kmも陸のときだけ「陸の上」とする */
export class Land { constructor(coast) { this.p = coast.p.map((l, i) => { const b = coast.b?.[i]; let x0 = 999, y0 = 999, x1 = -999, y1 = -999; for (let j = 0; j < l.length; j += 2) { x0 = Math.min(x0, l[j]); x1 = Math.max(x1, l[j]); y0 = Math.min(y0, l[j + 1]); y1 = Math.max(y1, l[j + 1]); } return [x0, y0, x1, y1, l, b]; }); }
  at(la, lo) { for (const [x0, y0, x1, y1, l] of this.p) { if (lo < x0 || lo > x1 || la < y0 || la > y1) continue; let c = false; for (let i = 0, j = l.length - 2; i < l.length; j = i, i += 2) if ((l[i + 1] > la) !== (l[j + 1] > la) && lo < (l[j] - l[i]) * (la - l[i + 1]) / (l[j + 1] - l[i + 1]) + l[i]) c = !c; if (c) return true; } return false; }
  deep(la, lo, d = .055) { return this.at(la, lo) && this.at(la + d, lo) && this.at(la - d, lo) && this.at(la, lo + d) && this.at(la, lo - d); } }
/** @returns {{ok:object[],bad:{why:string[],rec:object}[],flags:number,fixed:number}} 物理的におかしい値は消さず anomalyFlag を付ける */
export function gateVessels(list, { land = null, now = Date.now(), prev = null } = {}) {
  const ok = [], bad = [], seen = new Set(); let flags = 0, fixed = 0, dup = 0;
  for (const v0 of list) { let v = v0; const e = check(v, VESSEL); if (e.length) { bad.push({ why: e, rec: v }); continue; } const t = fixTime(Date.parse(v.lastPositionAt), now); if (!t.ok) { bad.push({ why: [t.why], rec: v }); continue; } if (t.fixed) { fixed++; v = { ...v, lastPositionAt: new Date(t.t).toISOString(), timeFixed: t.fixed }; }
    const k = `${v.source}|${v.mmsi || v.key}|${v.lastPositionAt}`; if (seen.has(k)) { dup++; continue; } seen.add(k); const f = []; if (land?.deep(v.lat, v.lon)) f.push('land'); if (v.sog > 60) f.push('speed'); const p = prev?.get?.(v.key); if (p) { const h = (Date.parse(v.lastPositionAt) - Date.parse(p.lastPositionAt)) / H, d = nm(p.lat, p.lon, v.lat, v.lon); if (h > 0 && d > 3 && d / h > 60) f.push('jump'); } if (f.length) { flags++; v = { ...v, anomalyFlag: f }; } ok.push(v); }
  return { ok, bad, flags, fixed, dup };
}
export const FLAGS = { land: '陸の上の位置（川や運河の船のこともある）', speed: '船では出ない速さ', jump: '前の位置から遠すぎる' };
// ---- 文の重複。文字の3つ組で SimHash を作り、近いものを1件に束ねる
const clean = s => String(s).normalize('NFKC').toLowerCase().replace(/https?:\S+/g, '').replace(/[\s、。,.「」『』()（）\-—:：;"'“”’!?]/g, ''), grams = s => { const t = clean(s), o = new Set(); for (let i = 0; i + 3 <= t.length; i++) o.add(t.slice(i, i + 3)); return o; };
const h64 = s => { let a = 0xcbf29ce484222325n; for (const c of s) { a ^= BigInt(c.codePointAt(0)); a = BigInt.asUintN(64, a * 0x100000001b3n); } return a; };
export function simhash(s) { const w = new Int32Array(64); for (const g of grams(s)) { const h = h64(g); for (let i = 0; i < 64; i++) w[i] += h >> BigInt(i) & 1n ? 1 : -1; } let r = 0n; for (let i = 0; i < 64; i++) if (w[i] > 0) r |= 1n << BigInt(i); return r.toString(16).padStart(16, '0'); }
export const hamming = (a, b) => { let x = BigInt('0x' + a) ^ BigInt('0x' + b), n = 0; while (x) { n += Number(x & 1n); x >>= 1n; } return n; };
export const jaccard = (a, b) => { const A = grams(a), B = grams(b); let n = 0; for (const g of A) if (B.has(g)) n++; return n / (A.size + B.size - n || 1); };
const day = x => Date.parse(x.at.length === 10 ? x.at + 'T03:00:00Z' : x.at);
/** 同じ出来事か：文がほぼ同じ、または 日付・場所・船（種類）が合う */
export const same = (a, b) => hamming(a.hash, b.hash) <= 7 || jaccard(a.title + a.quote, b.title + b.quote) > .5 || Math.abs(day(a) - day(b)) <= 1.2 * 24 * H && a.lat != null && b.lat != null && nm(a.lat, a.lon, b.lat, b.lon) < 25 && (a.ships.some(s => b.ships.includes(s)) || !(a.ships.length && b.ships.length) && jaccard(a.title, b.title) > .22);
/** 転載を束ねる。信頼度の高い順、次に早い順で親を選び、sourceCount と sources を持たせる */
export function cluster(items) { const L = [...items].sort((a, b) => (a.rank || 'F').localeCompare(b.rank || 'F') || (a.pub || a.at).localeCompare(b.pub || b.at)), out = []; for (const x of L) { const s = [{ src: x.src, url: x.url, rank: x.rank }], p = out.find(o => same(o, x)); if (p) { if (!p.sources.some(y => y.url === x.url)) p.sources.push(...s); p.sourceCount = new Set(p.sources.map(y => y.src)).size; p.ships = [...new Set([...p.ships, ...x.ships])]; } else out.push({ ...x, sources: s, sourceCount: 1 }); } return out; }
