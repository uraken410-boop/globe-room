// 新しいデータ元のひな形。このファイルを写して id と parse を書きかえ、config.json の sources に1行足す
// 形の例：{ "id": { "label": "名前", "every": 30, "profile": ["local","public"], "env": "鍵の環境変数名", "staleMin": 120 } }
import { http, txt } from '../lib.mjs'; import { check } from '../../site/osint/quality.js';
export const RULES = { id: [x => !!x, '番号がない'], t: [x => isFinite(Date.parse(x)) && Date.parse(x) < Date.now() + 6e5, '時刻が読めないか未来'], lat: [x => typeof x === 'number' && Math.abs(x) <= 90, '緯度が範囲の外'], lon: [x => typeof x === 'number' && Math.abs(x) <= 180, '経度が範囲の外'] };
/** 応答 → 共通の形。通信をしないので、見本データだけで試せる */
export const parse = (j, fetchedAt = new Date().toISOString()) => (j.items || []).map(x => ({ id: String(x.id ?? ''), t: x.time, lat: Number(x.lat), lon: Number(x.lon), title: txt(x.title), status: txt(x.status), source: 'template', fetchedAt, dataQuality: 'delayed' }));
export const split = L => { const ok = [], bad = []; for (const x of L) { const why = check(x, RULES); if (why.length) bad.push({ why, rec: x }); else ok.push(x); } return { ok, bad }; };
export default { id: 'template', async run({ env, out, store, state, quarantine }) {
  const st = state.template = state.template || {}, r = await http('https://example.com/api/items', { tag: st.tag = st.tag || {}, headers: env.TEMPLATE_API_KEY ? { Authorization: 'Bearer ' + env.TEMPLATE_API_KEY } : {} }); if (!r) return { msg: '変化なし', keep: true };
  const { ok, bad } = split(parse(await r.json())); quarantine('template', bad); const added = store.add('template', 'template', ok.map(x => [x.id, new Date(x.t).toISOString(), x])); out.write('template.json', { t: Date.now(), credit: '出典の表示', list: ok }); return { count: ok.length, added, bad: bad.length };
} };
