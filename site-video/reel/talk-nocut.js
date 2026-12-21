#!/usr/bin/env node
// Edit list with NO cuts: the whole take, untouched timing. The zoom changes only inside breathing pauses
// (mouth closed), which never moves picture against sound.   node reel/talk-nocut.js words.json audio.wav out.json
const fs = require('fs'); const [inp, wavPath, out] = process.argv.slice(2);
const words = []; for (const s of JSON.parse(fs.readFileSync(inp, 'utf8'))) for (const [a, b, w] of s.w) words.push({ a, b, w });
const wav = fs.readFileSync(wavPath); const pcm = new Int16Array(wav.buffer, wav.byteOffset + 44, (wav.length - 44) >> 1);
const HOP = 160, env = []; for (let i = 0; i + HOP < pcm.length; i += HOP) { let q = 0; for (let j = 0; j < HOP; j++) q += pcm[i + j] ** 2; env.push(Math.sqrt(q / HOP)); }
const srt = [...env].sort((x, y) => x - y), THR = srt[Math.floor(srt.length * .25)] * 3 + 150; const loud = t => (env[Math.round(t * 100)] || 0) > THR;
const END = pcm.length / 16000; const cutsAt = []; let last = 0;
for (let i = 1; i < words.length; i++) { const g0 = words[i - 1].b, g1 = words[i].a; if (g0 < last + 3 || g1 - g0 < .25) continue;
  for (let x = g0; x < g1; x += .01) if (!loud(x) && !loud(x + .01) && !loud(x + .02)) { const c = Math.round((x + .01) * 30) / 30; cutsAt.push(c); last = c; break; } }
const edges = [0, ...cutsAt, Math.floor(END * 30) / 30]; let z = 1;
const edl = edges.slice(0, -1).map((a, i) => { if (i) z = z === 1 ? 1.12 : 1; return { src: [a, edges[i + 1]], out: a, zoom: z }; });
fs.writeFileSync(out, JSON.stringify({ duration: edges[edges.length - 1], edl, words: words.map(w => ({ a: w.a, b: w.b, w: w.w })) }));
console.log(`no cuts: ${edl.length} zoom changes, ${edges[edges.length - 1].toFixed(1)}s`);
