// 優先度つき巡回：1=集中、2=通常、3=背景。昇格はすぐ、降格は1段ずつ、時間をおいて行う
import { nm } from './schema.js';
export const TIER = { 1: ['集中', 60], 2: ['通常', 300], 3: ['背景', 900] };
export const RULES = { score: 70, coolMin: 60, lowQuota: .2, stretch: 4, scanNm: 30, thinNm: 3, thinMin: 60 };
/** いまの状況だけで決める段と理由 @param x {{watch:boolean,score:number,cableStop:boolean,gapReturn:boolean,strait:string,type:string}} */
export function classify(x, R = RULES) { if (x.watch) return [1, '監視リストの高優先']; if (x.cableStop) return [1, 'ケーブル付近で停止']; if (x.gapReturn) return [1, '途絶から復帰した直後']; if (x.score >= R.score) return [1, `異常の点数${x.score}`]; if (x.strait && x.type !== 'unspecified') return [2, x.strait]; return [3, '沖合を航行']; }
export class TierBook {
  constructor(state = {}, R = RULES) { this.s = state; this.R = R; }
  /** 昇格は即時。降格は coolMin 分なにもなければ1段 */
  update(key, x, now = Date.now()) { const [t, why] = classify(x, this.R), o = this.s[key]; if (!o || t <= o.t) { const up = o && t < o.t; this.s[key] = { t, why, at: now, last: o?.last || 0, ...(up ? { from: o.t } : {}) }; return this.s[key]; } if (now - o.at >= this.R.coolMin * 6e4) this.s[key] = { t: o.t + 1, why: `${this.R.coolMin}分なにもなく、1段下げた`, at: now, last: o.last, from: o.t }; return this.s[key]; }
  counts() { const c = { 1: 0, 2: 0, 3: 0 }; for (const k in this.s) c[this.s[k].t]++; return c; }
  prune(now = Date.now(), h = 72) { for (const k in this.s) if (now - Math.max(this.s[k].at, this.s[k].last) > h * 36e5) delete this.s[k]; }
}
/** 残り枠（0〜1）で間隔を伸ばす。不明なときは伸ばさない */
export const breaker = (left, R = RULES) => left != null && left < R.lowQuota;
export const interval = (t, left, R = RULES) => TIER[t][1] * (breaker(left, R) ? t === 3 ? R.stretch : t === 2 && left < R.lowQuota / 2 ? 2 : 1 : 1);
/** 1日の呼び出し枠。相手が残数を返さないので、自分で決めた上限から数える */
export class Quota { constructor(day, s = {}) { this.day = day; this.s = s; } use(n = 1, now = Date.now()) { const d = new Date(now).toISOString().slice(0, 10); if (this.s.d !== d) { this.s.d = d; this.s.n = 0; } this.s.n += n; } left(now = Date.now()) { return this.s.d === new Date(now).toISOString().slice(0, 10) ? Math.max(0, 1 - this.s.n / this.day) : 1; } }
/** 優先度順に、時間が来た仕事だけを返す。tier1 は周りの海域も読む */
export function plan(jobs, state, left, now = Date.now()) { return jobs.filter(j => now - (state[j.id] || 0) >= interval(j.tier, left) * 1e3 - 500).sort((a, b) => a.tier - b.tier || (state[a.id] || 0) - (state[b.id] || 0)); }
/** 背景の船は間引いて残す */
export const keepPoint = (t, prev, v, R = RULES) => t < 3 || !prev || nm(prev.lat, prev.lon, v.lat, v.lon) >= R.thinNm || Date.parse(v.lastPositionAt) - Date.parse(prev.lastPositionAt) >= R.thinMin * 6e4;
