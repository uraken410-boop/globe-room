import test from 'node:test'; import assert from 'node:assert/strict'; import { judge } from '../watchdog.mjs';
const N = 1e12, H = 36e5;
test('見張り：止まったとき1回、戻ったとき1回だけ', () => { const s = {}; assert.equal(judge(s, N - H, N), null); assert.match(judge(s, N - 2.5 * H, N).title, /止まって/); assert.equal(judge(s, N - 3.5 * H, N), null); assert.match(judge(s, N - 6e5, N).title, /再開/); assert.equal(judge(s, N - 6e5, N), null); });
test('見張り：1回読めないだけでは知らせない', () => { const s = {}; assert.equal(judge(s, null, N), null); assert.equal(judge(s, null, N), null); assert.match(judge(s, null, N).title, /確かめられ/); assert.equal(judge(s, null, N), null); });
