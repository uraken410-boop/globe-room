// UTM / MGRS の格子。見えている範囲だけを、ズームに合わせた間隔で線にする
import { tm, tmInv, bandOf, sq } from './coords.js';
export const stepFor = z => z < 5.6 ? 0 : z < 8.6 ? 1e5 : z < 12 ? 1e4 : z < 15.2 ? 1e3 : 100;
/** @returns {{major:number[][][],minor:{c:number[][],w:number}[],labels:{t:string,lo:number,la:number,k:string}[],step:number}} */
export function grid([w, s, e, n], zoom) {
  const step = stepFor(zoom), major = [], minor = [], labels = []; s = Math.max(-80, s); n = Math.min(84, n); if (n <= s) return { major, minor, labels, step }; const my = n - (n - s) * .29, mx = w + (e - w) * .06;
  for (let lo = Math.ceil(w / 6) * 6; lo <= e; lo += 6) { major.push([[lo, s], [lo, n]]); const z = ((Math.floor((lo + 180) / 6) % 60) + 60) % 60 + 1; labels.push({ t: `${z === 1 ? 60 : z - 1}｜${z}　東経${lo}°`.replace(/東経-(\d+)/, '西経$1'), lo, la: my, k: 'z' }); }
  for (let la = Math.ceil(s / 8) * 8; la <= Math.min(n, 72); la += 8) { major.push([[w, la], [e, la]]); labels.push({ t: `${bandOf(la)}／${la > -80 ? bandOf(la - .01) : '—'}　${la < 0 ? '南' : '北'}緯${Math.abs(la)}°`, lo: mx, la, k: 'b' }); }
  if (!step) return { major, minor, labels, step };
  for (let z0 = Math.floor((w + 180) / 6); z0 <= Math.floor((e + 180) / 6 - 1e-9); z0++) {
    const zone = ((z0 % 60) + 60) % 60 + 1, off = z0 * 6 - 180 - (zone * 6 - 186), a = Math.max(w, z0 * 6 - 180), b = Math.min(e, z0 * 6 - 174); if (b - a < 1e-6) continue; let e0 = 1e9, e1 = -1e9, n0 = 1e9, n1 = -1e9;
    for (let i = 0; i < 9; i++) for (const [la, lo] of [[s, a + (b - a) * i / 8], [n, a + (b - a) * i / 8], [s + (n - s) * i / 8, a], [s + (n - s) * i / 8, b]]) { const [x, y] = tm(la, lo - off, zone); e0 = Math.min(e0, x); e1 = Math.max(e1, x); n0 = Math.min(n0, y); n1 = Math.max(n1, y); }
    if ((e1 - e0) / step > 90 || (n1 - n0) / step > 120) continue; const K = 14, cut = (f, v) => { let c = [], q = null; const end = () => { if (c.length > 1) minor.push({ c, w: v % (step * 10) ? 0 : 1 }); c = []; }; for (let i = 0; i <= K; i++) { const [la, l0] = f(i / K), lo = l0 + off, inn = lo >= a - 1e-9 && lo <= b + 1e-9; if (q && inn !== q.inn) { const x = lo < a || q.lo < a ? a : b, t = (x - q.lo) / (lo - q.lo); c.push([x, q.la + (la - q.la) * t]); if (!inn) end(); } if (inn) c.push([lo, la]); q = { la, lo, inn }; } end(); };
    for (let x = Math.ceil(e0 / step) * step; x <= e1; x += step) cut(t => tmInv(x, n0 + (n1 - n0) * t, zone), x); for (let y = Math.ceil(n0 / step) * step; y <= n1; y += step) cut(t => tmInv(e0 + (e1 - e0) * t, y, zone), y);
    // 名前：100kmは2文字、それより細かいときは2文字と桁
    const nx = (e1 - e0) / step, ny = (n1 - n0) / step, ev = Math.max(1, Math.ceil(Math.sqrt(nx * ny / 22))); for (let i = Math.floor(e0 / step); i <= e1 / step; i++) for (let j = Math.floor(n0 / step); j <= n1 / step; j++) { if (((i % ev) + ev) % ev || ((j % ev) + ev) % ev) continue; const x = (i + .5) * step, y = (j + .5) * step, [la, l0] = tmInv(x, y, zone), lo = l0 + off; const gap = step * .45 / 111320 / Math.cos(la * Math.PI / 180); if (lo <= a + (a > w ? gap : 0) || lo >= b - (b < e ? gap : 0) || la <= s || la >= n) continue; const id = sq(zone, x, y < 0 ? y + 1e7 : y), d = Math.log10(1e5 / step), g = v => String(Math.floor((((v % 1e5) + 1e5) % 1e5) / step)).padStart(d, '0'); if (id) labels.push({ t: d ? `${id} ${g(x)} ${g(y)}` : `${zone}${bandOf(la)} ${id}`, lo, la, k: 's' }); }
  }
  return { major, minor, labels: labels.slice(0, 70), step };
}
