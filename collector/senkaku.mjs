// 尖閣の変化を知らせる：新しい領海侵入、隻数の増加、連続日数の途切れ。公表された数と時刻だけを使い、予測や危険度の判定はしない
const DY = 864e5, day = (d, n) => new Date(Date.parse(d + 'T00:00:00Z') + n * DY).toISOString().slice(0, 10), md = d => `${+d.slice(5, 7)}/${+d.slice(8)}`, p2 = n => String(n).padStart(2, '0');
const jst = w => { const d = new Date(Date.parse(w) + 9 * 36e5); return `${d.getUTCMonth() + 1}/${d.getUTCDate()} ${d.getUTCHours()}:${p2(d.getUTCMinutes())}`; }, utc = w => new Date(w).toISOString().slice(5, 16).replace('T', ' ').replace('-', '/');
const PAGE = 'https://uraken410-boop.github.io/globe-room/', okUrl = u => /^https:\/\/[^\s()<>]+$/.test(u || '');
/** 日ごとの記録。公式の表と新聞を分けて持つ（交代の日は、公式だけが入れ替わりの両方を数えるため） */
export function dayMap(J) {
  const M = new Map(), at = d => { if (!M.has(d)) M.set(d, { d }); return M.get(d); }; let end = '';
  for (const k in J.h || {}) for (const [n, c, x] of J.h[k]) { const d = `${k}-${p2(n)}`, m = at(d); m.o = c; if (x) m.ox = x; if (d > end) end = d; }
  for (const y of [...(J.y || [])].sort((a, b) => a.w < b.w ? -1 : 1)) { if (!y.d) continue; const m = at(y.d); if (y.x) { if (!m.x) m.x = y; } else if (y.n) { m.n = y.n; m.s = y.s; m.y = m.y || y; } if (y.k) { m.k = y.k; m.y = m.y || y; } }
  return { M, asof: J.asof && J.asof > end ? J.asof : end };
}
const cnt = m => m && (m.n || m.o) || 0;
/** いま分かっている出来事を、直近 days 日の分だけ返す。同じ出来事の key は、どの出典から分かっても同じになる */
export function senkakuEvents(J, now = Date.now(), days = 10) {
  const { M, asof } = dayMap(J), today = new Date(now + 9 * 36e5).toISOString().slice(0, 10), from = day(today, -days), E = [], here = new Set([...M.values()].filter(m => m.o || m.n || m.x).map(m => m.d)), gone = new Map();
  for (const m of M.values()) if (m.k) { for (let i = 0; i < m.k; i++) here.add(day(m.d, -i)); const g = day(m.d, -m.k); if (!here.has(g)) gone.set(g, m.y); }   // 「○日連続」から、始まりの前の日はいなかったと分かる
  for (const y of J.y || []) if (y.z && !here.has(y.z)) gone.set(y.z, y);
  const first = [...M.keys()].sort()[0]; for (let d = from; d <= asof; d = day(d, 1)) if (d > first && !here.has(d) && !gone.has(d)) gone.set(d, null);
  const official = d => ({ url: J.url, src: '海上保安庁の月の表', w: null, note: `${md(asof)}時点の表` }), news = y => ({ url: y.u, src: '八重山日報', w: y.w });
  for (const m of M.values()) if (m.d >= from && (m.x || m.ox)) {
    const y = m.x, n = y?.n || m.ox || 0, c = [...M.values()].filter(v => v.d.slice(0, 4) === m.d.slice(0, 4) && v.d <= m.d && (v.x || v.ox)).length;
    E.push({ key: `x|${m.d}`, kind: 'intrusion', d: m.d, title: '領海侵入の発表', text: `中国海警局の船${n ? `${n}隻` : ''}が、${md(m.d)}に尖閣諸島の周辺の領海に入ったと発表されました。`, facts: [`${m.d.slice(0, 4)}年に入って${c}日目（この日までの公表分）`, ...(y?.s?.length ? [`船番：${y.s.map(s => '海警' + s).join('、')}`] : [])], ...(y ? news(y) : official(m.d)) });
  }
  const avg = d => { const V = []; for (let i = 1; i <= 30; i++) { const v = cnt(M.get(day(d, -i))); if (v) V.push(v); } return V.length >= 15 ? V.reduce((a, b) => a + b, 0) / V.length : null; };
  const over = (d, n) => { const a = avg(d); return a != null && n >= a * 1.5 && n >= a + 2 ? a : null; }, high = d => { const m = M.get(d); return m ? m.n ? over(d, m.n) != null : over(d, m.o || 0) != null : false; };
  for (let d = from; d <= today; d = day(d, 1)) { if (!high(d)) continue; const m = M.get(d), p = high(day(d, -1)); if (!m.n && !p) continue;   // 公式の表だけの日は、交代で倍に見えることがあるので、2日続いたときだけ
    let s = d; while (high(day(s, -1))) s = day(s, -1); const n = cnt(m), a = over(d, n); if (E.some(e => e.key === `n|${s}`)) continue; E.push({ key: `n|${s}`, kind: 'increase', d, title: '隻数がいつもより多い', text: `${md(d)}に確認された中国海警局の船は${n}隻で、直近30日の平均（${a.toFixed(1)}隻）を大きく上回りました。`, facts: ['数え方の都合（船の交代）で多く見えることもあります', ...(m.s?.length ? [`船番：${m.s.map(x => '海警' + x).join('、')}`] : [])], ...(m.n ? news(m.y) : official(d)) }); }
  for (const [d, y] of gone) { if (d < from || d > today || !here.has(day(d, -1))) continue; let n = 0; for (let q = day(d, -1); here.has(q); q = day(q, -1)) n++; E.push({ key: `b|${d}`, kind: 'break', d, title: '連続日数が途切れた', text: `${md(d)}は、尖閣諸島の接続水域で中国海警局の船が確認されませんでした。${n}日続いていた記録が途切れました。`, facts: ['理由は、この発表からは分かりません'], ...(y ? news(y) : official(d)) }); }
  return E.sort((a, b) => a.d < b.d ? -1 : 1);
}
export function message(e, now = Date.now()) {
  const url = okUrl(e.url) ? e.url : null, L = [`# 尖閣：${e.title}`, '', e.text, '', ...e.facts.map(f => `- ${f}`), `- 発表：${e.w ? `${jst(e.w)}（日本時間、${utc(e.w)} UTC）` : `時刻は不明（${e.note}で確認）`}`, `- 出典：${url ? `[${e.src}](${url})` : e.src}`, '', `[尖閣の画面を開く](${PAGE})`];
  return { schemaVersion: '1.0', kind: 'senkaku', type: e.kind, key: e.key, date: e.d, title: e.title, text: e.text, facts: e.facts, announcedAt: e.w || null, source: { name: e.src, url }, generatedAt: new Date(now).toISOString(), markdown: L.join('\n') };
}
/** 初回と、送り先がない間は、いまある出来事を「知らせ済み」にするだけで送らない */
export async function runSenkaku(J, state, notifier, now = Date.now()) {
  if (!J || !J.h || !J.y) return { sent: 0, why: '尖閣のデータがない' };
  const E = senkakuEvents(J, now), s = state.senkaku, on = notifier.targets().length > 0, seen = s?.seen || {}, first = !s; let sent = 0; state.senkaku = { seen };
  for (const e of E) { if (seen[e.key]) continue; seen[e.key] = now; if (first || !on) continue; const r = await notifier.push(message(e, now), 'senkaku|' + e.key, now, 90 * DY); if (r.sent || r.queued) sent++; }
  for (const k in seen) if (now - seen[k] > 90 * DY) delete seen[k];
  return { sent, events: E.length, why: first ? '初回は送らない' : on ? '' : '送り先がない' };
}
