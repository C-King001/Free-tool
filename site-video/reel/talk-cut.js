#!/usr/bin/env node
// Builds the edit for a talking-head video: cut pauses (jump cuts), alternate punch-in zoom, map words to output time.
//   node reel/talk-cut.js assets/talk/words_med.json assets/talk/edl.json
const fs = require('fs');
const [inp, out] = process.argv.slice(2);
const FIX = { cloud: 'Claude', charge: 'Chat', 'GPT': 'GPT', rules: 'roles', called: 'cold', mecha: 'Mercor', um: null, 'um,': null, uh: null };
let words = [];
for (const s of JSON.parse(fs.readFileSync(inp, 'utf8'))) for (const [a, b, w] of s.w) words.push({ a, b, w });
// word fixes (merge "charge GPT" -> "ChatGPT")
const fixed = [];
for (let i = 0; i < words.length; i++) { const x = words[i]; const key = x.w.toLowerCase().replace(/[.,?!]/g, '');
  if (key === 'charge' && words[i + 1] && /^gpt/i.test(words[i + 1].w)) { fixed.push({ a: x.a, b: words[i + 1].b, w: 'ChatGPT' + words[i + 1].w.replace(/^gpt/i, '') }); i++; continue; }
  if (key === 'um' || key === 'uh') continue;
  if (key in FIX && FIX[key]) { fixed.push({ ...x, w: x.w.replace(new RegExp(key, 'i'), FIX[key]) }); continue; }
  fixed.push(x); }
words = fixed;
// keep intervals: merge words whose gap is under 0.42s
const GAP = 0.42, PRE = 0.06, POST = 0.12;
const segs = []; let cur = null;
for (const x of words) { if (cur && x.a - cur.b < GAP) cur.b = x.b; else { if (cur) segs.push(cur); cur = { a: x.a, b: x.b }; } }
segs.push(cur);
// split kept segments further at sentence ends, so the zoom can snap there too (no time removed)
const parts = [];
for (const s of segs) { const a0 = Math.max(0, s.a - PRE), b0 = s.b + POST; let a = a0;
  for (const x of words) if (x.b > a + 2.2 && x.b < b0 - 1.2 && x.a >= s.a && /[.?!]$/.test(x.w)) { const cut = x.b + .05; parts.push([a, cut]); a = cut; }
  parts.push([a, b0]); }
let t = 0, z = 1;
const snap = x => Math.round(x * 30) / 30;   // cut on frame boundaries so audio and video cuts are identical (no drift)
const edl = parts.map(([a0, b0], i) => { const a = snap(a0), b = snap(b0); const len = b - a;
  if (i > 0 && len > 1.0) z = z === 1 ? 1.14 : 1;   // alternate punch-in
  const e = { src: [+a.toFixed(3), +b.toFixed(3)], out: +t.toFixed(3), zoom: z }; t += len; return e; });
// map words to output time
const mapT = st => { for (const e of edl) if (st >= e.src[0] - 1e-6 && st <= e.src[1] + 1e-6) return e.out + st - e.src[0]; return null; };
const ow = words.map(x => ({ a: +mapT(x.a).toFixed(3), b: +mapT(x.b).toFixed(3), w: x.w }));
fs.writeFileSync(out, JSON.stringify({ duration: +t.toFixed(3), edl, words: ow }));
console.log(`segments ${edl.length}, ${t.toFixed(1)}s (was ${words[words.length - 1].b.toFixed(1)}s)`);
