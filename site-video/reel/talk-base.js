#!/usr/bin/env node
// Cuts the talking-head source to the edit list as a 1080x1920 30fps base video with punch-in zooms.
//   node reel/talk-base.js assets/talk/raw.mp4 assets/talk/edl.json assets/talk/base.mp4
const fs = require('fs'); const { execFileSync } = require('child_process'); const F = require('ffmpeg-static');
const [src, edlPath, out] = process.argv.slice(2); const { edl } = JSON.parse(fs.readFileSync(edlPath, 'utf8'));
const f = []; edl.forEach((e, i) => { const [a, b] = e.src; const W = Math.round(1080 * e.zoom / 2) * 2, H = Math.round(1920 * e.zoom / 2) * 2;
  // zoom toward the face (upper-middle of frame)
  f.push(`[0:v]trim=${a}:${b},setpts=PTS-STARTPTS,scale=${W}:${H},crop=1080:1920:${(W - 1080) / 2}:${Math.round((H - 1920) * .3)},setsar=1,fps=30[v${i}]`);
  f.push(`[0:a]atrim=${a}:${b},asetpts=PTS-STARTPTS,afade=t=in:d=0.015,afade=t=out:st=${(b - a - 0.02).toFixed(3)}:d=0.02[a${i}]`); });
f.push(edl.map((e, i) => `[v${i}][a${i}]`).join('') + `concat=n=${edl.length}:v=1:a=1[v][a0]`, `[a0]loudnorm=I=-15:TP=-1.5:LRA=9[a]`);
fs.writeFileSync(out + '.filter', f.join(';\n'));
execFileSync(F, ['-y', '-loglevel', 'error', '-i', src, '-filter_complex_script', out + '.filter', '-map', '[v]', '-map', '[a]', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', out], { stdio: 'inherit' });
console.log('done', out);
