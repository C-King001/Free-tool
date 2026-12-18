#!/usr/bin/env node
// Composites the overlay page (talk.html) over the cut talking-head video, with music under the voice and sound effects.
//   node reel/talk-render.js --base assets/talk/base.mp4 --edl assets/talk/edl.json --out out/ep01.mp4 [--stills 2,47,72] [--from 60 --until 80]
const { chromium } = require('playwright'); const { spawn, execSync, execFileSync } = require('child_process'); const fs = require('fs'), path = require('path');
const args = {}; for (let i = 2; i < process.argv.length; i++) { const a = process.argv[i]; if (a.startsWith('--')) { const v = process.argv[i + 1]; if (v === undefined || v.startsWith('--')) args[a.slice(2)] = true; else { args[a.slice(2)] = v; i++; } } }
const R_ = p => path.resolve(__dirname, p); const F = require('ffmpeg-static'); const FPS = 30;
const BASE = R_(args.base || 'assets/talk/base.mp4'), DATA = JSON.parse(fs.readFileSync(R_(args.edl || 'assets/talk/edl.json'), 'utf8')), OUT = R_(args.out || 'out/ep01.mp4');
// The overlay (titles, cut-ins, captions) is timed against the cue timeline (--cues). When the cut changes, each new
// moment is mapped back to the same moment of speech in the cue timeline, so everything stays on its word.
const CUE = args.cues ? JSON.parse(fs.readFileSync(R_(args.cues), 'utf8')) : DATA;
const toSrc = t => { let e = DATA.edl[0]; for (const x of DATA.edl) if (x.out <= t + 1e-6) e = x; return e.src[0] + (t - e.out); };
const toCue = s => { let best = null, bd = 1e9; for (const x of CUE.edl) { const c = Math.min(Math.max(s, x.src[0]), x.src[1]), d = Math.abs(c - s); if (d < bd) { bd = d; best = x.out + (c - x.src[0]); } } return best; };
const AVS = +(args.avshift || 0) / 1000;   // seconds the sound (and everything timed to it) plays after the picture
const warp = t => toCue(toSrc(Math.max(0, t - AVS)));
const MUSIC = { file: args.music || 'm140.mp3', offset: +(args.moffset || 0), gain: +(args.mgain || 0.11) };
function spki() { const ca = '/root/.ccr/agent-proxy-ca.crt'; return fs.existsSync(ca) ? ['--ignore-certificate-errors-spki-list=' + execSync(`openssl x509 -in ${ca} -pubkey -noout | openssl pkey -pubin -outform der | openssl dgst -sha256 -binary | base64`).toString().trim()] : []; }
(async () => {
  let b; try { b = await chromium.launch({ channel: 'chromium', args: ['--allow-file-access-from-files', ...spki()] }); } catch (e) { b = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH || '/opt/pw-browsers/chromium', args: ['--allow-file-access-from-files', ...spki()] }); }
  const p = await b.newPage({ viewport: { width: 1080, height: 1920 } }); p.on('pageerror', e => console.log('page error:', e.message));
  await p.goto('file://' + R_('talk.html'), { waitUntil: 'load' });
  await p.evaluate(d => window.init(d), CUE);
  await p.evaluate(async () => { await document.fonts.ready; for (const f of ['400 80px "Archivo Black"', '800 40px Inter', '700 30px Inter', '500 30px "JetBrains Mono"']) await document.fonts.load(f);
    await Promise.all([...document.images].map(i => i.complete ? 0 : new Promise(r => { i.onload = i.onerror = r; }))); });
  const shot = async t => { await p.evaluate(t => R(t), warp(t)); return p.screenshot({ type: 'png', omitBackground: true }); };
  fs.mkdirSync(path.dirname(OUT), { recursive: true });
  if (args.stills) {
    for (const s of String(args.stills).split(',').map(Number)) { const ov = OUT.replace(/\.mp4$/, `_ov.png`); fs.writeFileSync(ov, await shot(s));
      const f = OUT.replace(/\.mp4$/, `_${s}s.jpg`); execFileSync(F, ['-y', '-loglevel', 'error', '-ss', String(s), '-i', BASE, '-i', ov, '-filter_complex', 'overlay=0:0', '-frames:v', '1', '-q:v', '3', f]); console.log('wrote', f); }
    await b.close(); return;
  }
  const T0 = +(args.from || 0), T1 = Math.min(DATA.duration, +(args.until || DATA.duration)), dur = T1 - T0;
  // sound effects are timed on the cue timeline too: move each to the new timeline
  const inv = ct => { let best = null, bd = 1e9; for (const x of DATA.edl) { const len = x.src[1] - x.src[0]; for (const k of [0, len]) {} const s = (() => { let e = CUE.edl[0]; for (const y of CUE.edl) if (y.out <= ct + 1e-6) e = y; return e.src[0] + (ct - e.out); })(); const c = Math.min(Math.max(s, x.src[0]), x.src[1]), d = Math.abs(c - s); if (d < bd) { bd = d; best = x.out + (c - x.src[0]); } } return best; };
  const cues = (await p.evaluate(() => window.CUES)).map(c => [inv(c[0]) + AVS, ...c.slice(1)]).filter(c => c[0] >= T0 && c[0] < T1);
  const A = R_('assets/audio');
  const inputs = ['-ss', String(T0), '-t', String(dur), '-i', BASE, '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'png', '-i', '-', '-ss', String(MUSIC.offset + T0), '-t', String(dur), '-i', path.join(A, MUSIC.file)];
  const filt = ['[0:v][1:v]overlay=0:0:format=auto,format=yuv420p[v]', `[2:a]volume=${MUSIC.gain},afade=t=in:d=1,afade=t=out:st=${Math.max(0, dur - 2)}:d=2[mu]`];
  cues.forEach((c, k) => { inputs.push('-i', path.join(A, 'sfx_' + c[1] + '.mp3')); const ms = Math.round((c[0] - T0) * 1000);
    filt.push(`[${k + 3}:a]${c[3] ? `atrim=0:${c[3]},afade=t=out:st=${Math.max(0, c[3] - .15).toFixed(3)}:d=0.15,` : ''}volume=${((c[2] || .4) * (+(args.sfxgain || 1))).toFixed(3)},adelay=${ms}|${ms}[s${k}]`); });
  const vd = Math.round(AVS * 1000); filt.push(`[0:a]adelay=${vd}|${vd}[vo]`);
  filt.push(`[vo][mu]${cues.map((c, k) => `[s${k}]`).join('')}amix=inputs=${cues.length + 2}:normalize=0:duration=first,alimiter=limit=0.95[a]`);
  const ff = spawn(F, ['-y', '-loglevel', 'error', ...inputs, '-filter_complex', filt.join(';'), '-map', '[v]', '-map', '[a]', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-shortest', OUT], { stdio: ['pipe', 'inherit', 'inherit'] });
  const N0 = Math.round(T0 * FPS), N1 = Math.round(T1 * FPS), st = Date.now();
  for (let i = N0; i < N1; i++) { const buf = await shot(i / FPS); if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    if (i % (FPS * 5) === 0) console.log(`  ${(i / FPS).toFixed(0)}s / ${T1.toFixed(0)}s (${((Date.now() - st) / 1000).toFixed(0)}s)`); }
  ff.stdin.end(); await new Promise(r => ff.on('close', r)); await b.close(); console.log('done ->', OUT);
})().catch(e => { console.error(e); process.exit(1); });
