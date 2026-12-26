// 共通の形 VesselState と、識別番号の検査、名寄せ、距離の計算
/** @typedef {{key:string,mmsi:string,imo:string,name:string,callsign:string,flag:string,mid:string,type:string,typeGuess:boolean,typeCode:number,lat:number,lon:number,sog:number|null,cog:number|null,hdg:number|null,navStatus:number|null,length:number,beam:number,draught:number|null,destination:string,tags:string[],source:string,feed:string,fetchedAt:string,lastPositionAt:string,dataQuality:'live'|'delayed'|'inferred'|'mock',sources:string[]}} VesselState */
export const TYPES = {
  roro: ['Ro-Ro', '#d59bff', 'box'], cargo: ['貨物船', '#6fe08a', 'ship'], container: ['コンテナ', '#3ecfb2', 'box'], tanker: ['タンカー', '#ff8a5c', 'ship'],
  passenger: ['旅客船', '#6cb8ff', 'round'], fishing: ['漁船', '#ffb8e6', 'dart'], service: ['作業船・公船', '#5fe3f2', 'round'], pleasure: ['個人の船', '#c4c9cc', 'dart'],
  offshore: ['海洋開発', '#ffd166', 'box'], military: ['軍艦', '#ffffff', 'dart'], unspecified: ['不明', '#93a39f', 'ship'],
};
export const QUALITY = { live: ['ライブ', '#45e3a1'], delayed: ['遅れ', '#ffd166'], inferred: ['推定・補完', '#c9a7ff'], mock: ['練習用', '#ff5d8f'], 'local-live': ['手元の受信', '#7ef0ff'] };
export const SOURCES = { openwaters: 'Open Waters AIS', gfw: 'Global Fishing Watch', import: '取り込み', mock: '練習用データ', local: '手元の受信機' };
export const MIDS = { 412: 'CN', 413: 'CN', 414: 'CN', 416: 'TW', 477: 'HK', 453: 'MO', 431: 'JP', 432: 'JP', 440: 'KR', 441: 'KR', 445: 'KP', 273: 'RU', 548: 'PH', 574: 'VN', 533: 'MY', 525: 'ID', 563: 'SG', 564: 'SG', 565: 'SG', 566: 'SG', 567: 'TH', 351: 'PA', 352: 'PA', 353: 'PA', 354: 'PA', 355: 'PA', 356: 'PA', 357: 'PA', 370: 'PA', 371: 'PA', 372: 'PA', 373: 'PA', 374: 'PA', 636: 'LR', 637: 'LR', 538: 'MH', 338: 'US', 366: 'US', 367: 'US', 368: 'US', 369: 'US', 235: 'GB', 232: 'GB', 233: 'GB', 419: 'IN', 503: 'AU', 215: 'MT', 229: 'MT', 248: 'MT', 249: 'MT', 256: 'MT', 209: 'CY', 210: 'CY', 212: 'CY', 311: 'BS', 308: 'BS', 309: 'BS', 511: 'PW', 518: 'CK', 341: 'KN', 667: 'SL', 671: 'TG', 677: 'TZ', 620: 'KM', 613: 'CM', 457: 'MN', 514: 'KH', 515: 'KH' };
const R = Math.PI / 180;
export const nm = (a, b, c, d) => { const s = Math.sin((c - a) * R / 2) ** 2 + Math.cos(a * R) * Math.cos(c * R) * Math.sin((d - b) * R / 2) ** 2; return 2 * 3440.065 * Math.asin(Math.min(1, Math.sqrt(s))); };
export const bearing = (a, b, c, d) => (Math.atan2(Math.sin((d - b) * R) * Math.cos(c * R), Math.cos(a * R) * Math.sin(c * R) - Math.sin(a * R) * Math.cos(c * R) * Math.cos((d - b) * R)) / R + 360) % 360;
export const dest = (la, lo, dNm, br) => { const d = dNm / 3440.065, a = la * R, b = br * R, y = Math.asin(Math.sin(a) * Math.cos(d) + Math.cos(a) * Math.sin(d) * Math.cos(b)); return [y / R, lo + Math.atan2(Math.sin(b) * Math.sin(d) * Math.cos(a), Math.cos(d) - Math.sin(a) * Math.sin(y)) / R]; };
export const adiff = (a, b) => Math.abs((a - b + 540) % 360 - 180);
export const imoOK = s => /^\d{7}$/.test(s) && [...s.slice(0, 6)].reduce((t, c, i) => t + c * (7 - i), 0) % 10 === +s[6];
export const mmsiOK = s => /^[2-7]\d{8}$/.test(s);
export const age = (v, now = Date.now()) => now - Date.parse(v.lastPositionAt);

const MIL = /\b(NAVY|NAVAL|WAR ?SHIPS?|MILITARY|JMSDF|JS [A-Z]+|USS|USNS|ROKS|ROCS|ROCN|PLAN|HMS|HMAS|BRP)\b|海軍|军舰/i;
const GOV = /\b(COAST ?GUARD|JCG|USCGC?|KCG|PCG|POLICE|PATROL|CUSTOMS|MARITIME SAFETY|FISHER(Y|IES) (PATROL|SUPERVISION)|GOV(ERN)?MENT|MUGUNGHWA)\b|COASTGUARD|海上保安/i;
const CCG = /(CHI[A-Z]*AN? ?|CN ?)?(COAST ?GUARD|HAI ?JING|CCG|海警)[ -]?(\d{4,5})\b/i;
const CGOV = /HAI ?XUN|海巡|YU ?ZHENG|渔政|漁政|HAI ?JIAN|海监|海監|ZHONG ?GUO ?(YU ?ZHENG|HAI ?JIAN)|MIN ?JIAO/i;
const SURVEY = /XIANG ?YANG ?HONG|向[阳陽]紅|向阳红|HAI ?YANG ?(DI ?ZHI|SHI ?YOU)|海洋地[质質]|TAN ?SUO|探索|SHI ?YAN|实验|實驗|KE ?XUE|科学|DONG ?FANG ?HONG|JIA ?GENG|YUE ?ZHAN|DA ?YANG ?(YI|HAO|\d)|SURVEY|RESEARCH|LAN ?SE ?TAN ?SUO|NAN ?FENG/i;
export const TAGS = { ccg: '海警', cgov: '中国の公船', survey: '海洋調査船', custom: '登録タグ' };

/** 船種を11分類にする。名前から推測したときは guess=true */
export function classify(code, name = '') {
  const c = +code || 0, n = name.toUpperCase();
  if (c === 35 || MIL.test(n)) return ['military', false];
  if (/\bRO-?RO\b|HIGHWAY|CAR CARRIER|VEHICLE/.test(n)) return ['roro', true];
  if (/OFFSHORE|FPSO|\bRIG\b|PLATFORM|HAI ?YANG ?SHI ?YOU|DRILL/.test(n)) return ['offshore', true];
  if (c >= 70 && c < 80) return /\b(EVER|MSC|MAERSK|CMA CGM|COSCO|OOCL|HMM|ONE|YM|WAN HAI|SITC|KMTC|TS|SINOTRANS|CONTAINER|EXPRESS|CNC|SEASPAN|HYUNDAI)\b/.test(n) ? ['container', true] : ['cargo', false];
  if (c >= 80 && c < 90) return ['tanker', false];
  if (c >= 60 && c < 70 || c >= 40 && c < 50) return ['passenger', false];
  if (c === 30) return ['fishing', false];
  if (c === 36 || c === 37) return ['pleasure', false];
  if (c >= 31 && c <= 34 || c >= 50 && c < 60) return ['service', false];
  if (CCG.test(n) || CGOV.test(n) || SURVEY.test(n)) return ['service', true];
  return ['unspecified', false];
}
/** 地図に入れない船。理由を返す（空なら入れる） */
export function excluded(v) {
  const cn = v.mid === '412' || v.mid === '413' || v.mid === '414' || v.flag === 'CN';
  if (v.source === 'mock') return '';
  if (v.type === 'military') return '軍';
  if ((GOV.test(v.name) || v.typeCode === 55 || /^JS ?|\bPL[HM]?\d/.test(v.name)) && !cn) return '中国以外の公船';
  if (v.type === 'pleasure' || v.type === 'fishing' && v.length > 0 && v.length < 24) return '個人・小さな船';
  return '';
}
export function autoTags(v) {
  const t = [], cn = v.flag === 'CN' || /^41[234]/.test(v.mmsi) || v.source === 'mock', n = v.name || '';
  if (cn && (CCG.test(n) || v.typeCode === 55)) t.push('ccg'); else if (cn && CGOV.test(n)) t.push('cgov');
  if (SURVEY.test(n)) t.push('survey');
  return t;
}
export const hull = n => (CCG.exec(n || '') || [])[3] || '';
/** どのデータ元の値も、この関数を通して VesselState にする */
export function vessel(o, source, fetchedAt = new Date().toISOString(), liveMs = 15 * 6e4) {
  const lat = +o.lat, lon = +o.lon, t = Date.parse(o.lastPositionAt);
  if (!isFinite(lat) || !isFinite(lon) || Math.abs(lat) > 90 || Math.abs(lon) > 180 || !isFinite(t) || !(lat || lon)) return null;
  const num = (x, hi) => x == null || x === '' || !isFinite(+x) || +x >= hi ? null : +x, mmsi = o.mmsi ? String(o.mmsi).padStart(9, '0') : '', imo = imoOK(String(o.imo || '')) ? String(o.imo) : '';
  const name = String(o.name || '').replace(/@+.*$/, '').trim(), [type, guess] = classify(o.typeCode ?? o.type, name), mid = mmsi.slice(0, 3);
  if (!mmsi && !imo && !name) return null;
  const v = { key: '', mmsi, imo, name, callsign: String(o.callsign || '').trim(), flag: o.flag || MIDS[mid] || '', mid, type, typeGuess: guess, typeCode: +(o.typeCode ?? o.type) || 0, lat, lon, sog: num(o.sog, 102.3), cog: num(o.cog, 360), hdg: num(o.hdg ?? o.heading, 360), navStatus: num(o.navStatus ?? o.nav_status, 15), length: +o.length || 0, beam: +o.beam || 0, draught: num(o.draught, 25.6), destination: String(o.destination || '').trim(), tags: [], source, feed: o.feed || '', fetchedAt, lastPositionAt: new Date(t).toISOString(), dataQuality: source === 'mock' ? 'mock' : source === 'local' ? 'local-live' : source === 'gfw' ? 'inferred' : source === 'openwaters' && Date.parse(fetchedAt) - t <= liveMs ? 'live' : 'delayed', sources: [source] };
  v.key = (source === 'mock' ? 'mock:' : '') + (imo ? 'imo:' + imo : mmsi ? 'mmsi:' + mmsi : 'name:' + name);
  v.tags = autoTags(v);
  return v;
}
/** IMO を主、MMSI を仮の鍵にして重ねる。新しい位置を採用し、練習用は決して混ぜない */
export function merge(map, list) {
  const byMmsi = new Map(); for (const v of map.values()) if (v.mmsi) byMmsi.set((v.source === 'mock' ? 'm' : '') + v.mmsi, v.key);
  for (const v of list) {
    const id = (v.source === 'mock' ? 'm' : '') + v.mmsi, k0 = v.mmsi && byMmsi.get(id); let o = map.get(v.key) || (k0 && map.get(k0));
    if (!o) { map.set(v.key, v); if (v.mmsi) byMmsi.set(id, v.key); continue; }
    const newer = Date.parse(v.lastPositionAt) >= Date.parse(o.lastPositionAt), a = newer ? v : o, b = newer ? o : v, m = { ...b, ...a };
    for (const f of ['name', 'callsign', 'imo', 'flag', 'length', 'beam', 'destination', 'typeCode', 'draught']) if (!m[f]) m[f] = b[f];
    if (a.type === 'unspecified' && b.type !== 'unspecified') { m.type = b.type; m.typeGuess = b.typeGuess; }
    m.sources = [...new Set([...o.sources, ...v.sources])]; m.tags = [...new Set([...a.tags, ...b.tags])];
    m.key = (m.source === 'mock' ? 'mock:' : '') + (m.imo ? 'imo:' + m.imo : m.mmsi ? 'mmsi:' + m.mmsi : m.key.replace('mock:', ''));
    map.delete(o.key); map.set(m.key, m); if (m.mmsi) byMmsi.set(id, m.key);
  }
  return map;
}
/** 最接近の距離（海里）と時刻（分） */
export function cpa(a, b) {
  if (a.sog == null || b.sog == null || a.cog == null || b.cog == null) return null;
  const k = Math.cos(a.lat * R) * 60, x = (b.lon - a.lon) * k, y = (b.lat - a.lat) * 60, vx = b.sog * Math.sin(b.cog * R) - a.sog * Math.sin(a.cog * R), vy = b.sog * Math.cos(b.cog * R) - a.sog * Math.cos(a.cog * R), q = vx * vx + vy * vy, t = q < 1e-4 ? 0 : Math.max(0, -(x * vx + y * vy) / q);
  return { nm: Math.hypot(x + vx * t, y + vy * t), min: t * 60 };
}
