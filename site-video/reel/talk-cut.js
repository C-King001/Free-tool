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
// voice energy (10ms hops) from the source audio, used to put cut points where the sound really starts and stops
const wav = fs.readFileSync(require('path').join(require('path').dirname(inp), 'audio.wav')); const pcm = new Int16Array(wav.buffer, wav.byteOffset + 44, (wav.length - 44) >> 1);
const HOP = 160, env = []; for (let i = 0; i + HOP < pcm.length; i += HOP) { let q = 0; for (let j = 0; j < HOP; j++) q += pcm[i + j] ** 2; env.push(Math.sqrt(q / HOP)); }
const srt = [...env].sort((x, y) => x - y), THR = srt[Math.floor(srt.length * .25)] * 3 + 150;
const loud = t => (env[Math.round(t * 100)] || 0) > THR;
const onset = t => { let x = t; for (let k = 0; k < 40 && x > 0; k++, x -= .01) if (!loud(x - .01) && !loud(x - .02) && !loud(x - .03)) break; return x; };   // walk back to silence
const offset = t => { let x = t; for (let k = 0; k < 40; k++, x += .01) if (!loud(x) && !loud(x + .01) && !loud(x + .02)) break; return x; };            // walk forward to silence
// keep intervals: merge words whose gap is under 0.5s
const GAP = 0.5, PRE = 0.12, POST = 0.12;
const segs = []; let cur = null;
for (const x of words) { if (cur && x.a - cur.b < GAP) cur.b = x.b; else { if (cur) segs.push(cur); cur = { a: x.a, b: x.b }; } }
segs.push(cur);
// segment edges at the real voice onset/offset plus breathing room (never clip a syllable or the mouth getting ready)
const parts = segs.map(g => [Math.max(0, onset(g.a) - PRE), offset(g.b) + POST]);
for (let i = 1; i < parts.length; i++) if (parts[i][0] < parts[i - 1][1]) { const m = (parts[i][0] + parts[i - 1][1]) / 2; parts[i - 1][1] = m; parts[i][0] = m; }
// inside long stretches, also change the zoom in natural breathing pauses (mouth closed), never mid-word
const split = [];
for (const [a, b] of parts) { let s0 = a;
  for (let i = 1; i < words.length; i++) { const g0 = words[i - 1].b, g1 = words[i].a; if (g0 < s0 + 2.5 || g1 > b - 2.5 || g1 - g0 < .22) continue;
    let q = null; for (let x = g0; x < g1; x += .01) if (!loud(x) && !loud(x + .01)) { q = x + .01; break; } if (q == null) continue;
    split.push([s0, q]); s0 = q; }
  split.push([s0, b]); }
parts.length = 0; parts.push(...split);
let t = 0, z = 1;
const snap = x => Math.round(x * 30) / 30;   // cut on frame boundaries so audio and video cuts are identical (no drift)
const edl = parts.map(([a0, b0], i) => { const a = snap(a0), b = snap(b0); const len = b - a;
  if (i > 0) z = z === 1 ? 1.12 : 1;   // zoom changes only at cuts and breathing pauses
  const e = { src: [+a.toFixed(3), +b.toFixed(3)], out: +t.toFixed(3), zoom: z }; t += len; return e; });
// map words to output time
const mapT = st => { for (const e of edl) if (st >= e.src[0] - 1e-6 && st <= e.src[1] + 1e-6) return e.out + st - e.src[0]; return null; };
const ow = words.map(x => ({ a: +mapT(x.a).toFixed(3), b: +mapT(x.b).toFixed(3), w: x.w }));
fs.writeFileSync(out, JSON.stringify({ duration: +t.toFixed(3), edl, words: ow }));
console.log(`segments ${edl.length}, ${t.toFixed(1)}s (was ${words[words.length - 1].b.toFixed(1)}s)`);
