// 波と風：海峡と港の沖の点だけをまとめて1回で取る。時刻は UTC を明示
import { http } from '../lib.mjs';
export default { id: 'marine', async run({ cfg, out, use }) {
  const P = cfg.points, q = `latitude=${P.map(p => p[1])}&longitude=${P.map(p => p[2])}&past_days=3&forecast_days=2&timezone=UTC`, get = async u => { const j = await (await http(u, { tries: 2 })).json(); return Array.isArray(j) ? j : [j]; }; use(P.length);
  const W = await get(`https://marine-api.open-meteo.com/v1/marine?${q}&hourly=wave_height,wave_period,wave_direction`); let N = null, note = ''; try { use(P.length); N = await get(`https://api.open-meteo.com/v1/forecast?${q}&hourly=wind_speed_10m,wind_gusts_10m,wind_direction_10m&wind_speed_unit=kn`); } catch (e) { note = `風は取れず（${e.message}）`; }
  const old = out.read('marine.json', null), r1 = x => x == null ? null : Math.round(x * 10) / 10, g = P.map(([n, la, lo], i) => ({ n, lat: la, lon: lo, t0: W[i].hourly.time[0] + 'Z', wave: W[i].hourly.wave_height.map(r1), per: W[i].hourly.wave_period.map(r1), wind: N ? N[i].hourly.wind_speed_10m.map(r1) : old?.g?.[i]?.wind || null, gust: N ? N[i].hourly.wind_gusts_10m.map(r1) : null, windT0: N ? N[i].hourly.time[0] + 'Z' : old?.g?.[i]?.windT0 || null }));
  out.write('marine.json', { t: Date.now(), tz: 'UTC', credit: 'Open-Meteo.com（CC BY 4.0）', g }); return { count: g.length, msg: note };
} };
