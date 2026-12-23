"""choose.py: which clip belongs where, and which style suits the person.

look_through(folder)   every clip and photo as a row of stills, with what a machine can tell (size, light, shake, people, copies)
match(plan)            each clip beside the words said over it, and what is wrong with the pairing
try_styles(plan)       the same few seconds of the person's own video in every style
"""
import glob, json, math, os, re, subprocess, sys
import cv2, numpy as np
from PIL import Image, ImageDraw
H = {}
PIC = ('jpg', 'jpeg', 'png', 'webp'); VID = ('mp4', 'mov', 'm4v', 'webm'); WRITTEN = ('shows', 'people', 'text', 'tags', 'best', 'skip', 'used')
ext = lambda f: f.lower().rsplit('.', 1)[-1]

# ---------- the clips
def people_in(fr):
    h, w = fr.shape[:2]; z = (320, max(32, round(320 * h / w)))
    if not hasattr(cv2, 'FaceDetectorYN'): return 0
    d = people_in.__dict__.setdefault('d', cv2.FaceDetectorYN.create(os.path.join(H['ROOT'], 'assets', 'models', 'yunet.onnx'), '', z, .75)); d.setInputSize(z)
    r = d.detect(cv2.cvtColor(cv2.resize(fr, z, interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2BGR))[1]; return 0 if r is None else len(r)
def thumb(fr): g = cv2.resize(cv2.cvtColor(fr, cv2.COLOR_RGB2GRAY), (17, 16), interpolation=cv2.INTER_AREA); return (g[:, 1:] > g[:, :-1]).ravel()
def look_through(folder):
    pics = []; out = os.path.join(folder, 'library.json'); old = {x['file']: x for x in H['load'](out)} if os.path.exists(out) else {}; L = []; rows = []; prints = []
    for f in sorted(glob.glob(os.path.join(folder, '**', '*'), recursive=True)):
        rel = os.path.relpath(f, folder).replace('\\', '/'); e = ext(f)
        if e not in PIC + VID or re.match(r'library(_\d+)?\.jpg$', rel) or rel.split('/')[0] in ('raw', 'finished') or '.pieces' in rel: continue
        note = []
        try:
            if e in PIC: fr = H['Still'](f).fr; F = [(0, fr)]; x = dict(file=rel, size=[fr.shape[1], fr.shape[0]])
            else:
                m = H['meta'](f); R = H['Reader'](f, None); F = [(t, R.at(t).copy()) for t in np.linspace(m['dur'] * .06, m['dur'] * .94, 6)]; t = m['dur'] * .5; a, b = [cv2.resize(cv2.cvtColor(R.at(q), cv2.COLOR_RGB2GRAY), (160, 160), interpolation=cv2.INTER_AREA).astype(np.float32) for q in (t, t + .1)]; R.c.release()
                x = dict(file=rel, seconds=round(m['dur'], 1), size=[m['w'], m['h']]); (dx, dy), _ = cv2.phaseCorrelate(a, b)
                if math.hypot(dx, dy) > 3.5: note.append('moves a lot')
                if m['dur'] < 1: note.append('under a second')
        except (SystemExit, OSError, cv2.error) as err: print(f'could not read {rel}: {err}'); continue
        w, h = x['size']; S = [cv2.resize(q, (int(480 * q.shape[1] / max(q.shape[:2])), int(480 * q.shape[0] / max(q.shape[:2]))), interpolation=cv2.INTER_AREA) for _, q in F]
        if w > h: note.append('wide: the sides are cut off')
        if min(w, h) < 700: note.append('small: may look soft')
        if np.median([q.mean() for q in S]) < 45: note.append('dark')
        if np.median([cv2.Laplacian(cv2.cvtColor(q, cv2.COLOR_RGB2GRAY), cv2.CV_32F).var() for q in S]) < 25: note.append('blurry')
        if np.mean([H['COLOUR'].flat(q) for q in S]) > .5: note.append('looks like a screen or a graphic')
        n = max(people_in(q) for _, q in F)
        if n: note.append('1 face' if n == 1 else f'{n} faces')
        k = [thumb(q) for _, q in F]; twin = next((g for g, v in prints if min((p != q).mean() for p in k for q in v) < .1), None); prints.append((rel, k))
        if twin: note.append(f'nearly the same as {twin}')
        o = old.get(rel, {}); L.append({**x, 'machine': note, 'shows': '', 'people': '', 'text': '', 'tags': [], 'best': None, 'skip': '', 'used': [], **{q: o[q] for q in WRITTEN if q in o}})
        if e in PIC: pics.append((len(L), rel, note, fr)); continue
        row = Image.new('RGB', (6 * 184, 344), 'white'); d = ImageDraw.Draw(row); d.text((4, 4), f"{len(L)}. {rel[:70]}  " + f"{x['seconds']} s  " + ', '.join(note), fill='black', font=H['font']('Poppins-Medium', 15))
        for i, (t, q) in enumerate(F):
            z = min(180 / q.shape[1], 310 / q.shape[0]); s = Image.fromarray(cv2.resize(q, (max(1, int(q.shape[1] * z)), max(1, int(q.shape[0] * z))), interpolation=cv2.INTER_AREA)); row.paste(s, (i * 184, 28))
            ImageDraw.Draw(row).text((i * 184 + 4, 30), f'{t:.1f}', fill='#ff0', font=H['font']('Poppins-SemiBold', 16), stroke_width=2, stroke_fill='black')
        rows.append(row.crop((0, 0, row.width, 28 + max(int(q.shape[0] * min(180 / q.shape[1], 310 / q.shape[0])) for _, q in F) + 6)))
    for i in range(0, len(pics), 4):
        row = Image.new('RGB', (6 * 184, 344), 'white'); d = ImageDraw.Draw(row)
        for j, (n, rel, note, q) in enumerate(pics[i:i + 4]): z = min(270 / q.shape[1], 296 / q.shape[0]); row.paste(Image.fromarray(cv2.resize(q, (max(1, int(q.shape[1] * z)), max(1, int(q.shape[0] * z))), interpolation=cv2.INTER_AREA)), (j * 276, 42)); d.text((j * 276 + 4, 4), f'{n}. {rel[-28:]}', fill='black', font=H['font']('Poppins-Medium', 15)); d.text((j * 276 + 4, 23), ', '.join(note)[:44], fill='#666', font=H['font']('Poppins-Medium', 12))
        rows.append(row)
    if not L: H['die']('no clips or photos in that folder yet')
    json.dump(L, open(out, 'w', encoding='utf8'), ensure_ascii=False, indent=1); [os.remove(f) for f in glob.glob(os.path.join(folder, 'library_*.jpg'))]; names = []
    for i in range(0, len(rows), 5):
        pg = rows[i:i + 5]; sh = Image.new('RGB', (pg[0].width, sum(r.height for r in pg)), 'white'); [sh.paste(r, (0, sum(q.height for q in pg[:j]))) for j, r in enumerate(pg)]; names.append(os.path.join(folder, f'library_{i // 5 + 1}.jpg')); sh.save(names[-1], quality=88)
    gone = set(old) - {x['file'] for x in L}; todo = sum(not x['shows'] and not x['skip'] for x in L)
    print(f"{len(L)} items, {todo} still to describe -> {out}\nLook at every page: " + ', '.join(names) + (f'\nno longer there: {", ".join(sorted(gone))}' if gone else ''))

# ---------- do they belong together?
def library_of(path, cache):
    """the note written about this clip, from the library.json beside it or above it"""
    d = os.path.dirname(os.path.abspath(path))
    for _ in range(4):
        q = os.path.join(d, 'library.json')
        if os.path.exists(q):
            if q not in cache: cache[q] = {x['file']: x for x in H['load'](q)}
            return cache[q].get(os.path.relpath(os.path.abspath(path), d).replace('\\', '/')), q
        d = os.path.dirname(d)
    return None, None
FITS = ('exact', 'idea', 'mood')
def match(p, words, show=True):
    """-> the problems. Each: (serious?, text)"""
    bad = []; libs = {}; used = {}; rows = []; seen = []
    for x in p.shots:
        if x.get('card') == 'wall': continue
        for y in [x] + x.get('layers', []):
            if y.get('src') in (None, 'voice'): continue
            a = x['at'] + (y.get('at', 0) if y is not x else 0); b = x['at'] + y['to'] if y is not x and 'to' in y else x['end']; f = p.f(y['src']); n, _ = library_of(f, libs); seen.append(os.path.abspath(f))
            said = ' '.join(w['w'] for w in words if a - .15 <= w['a'] < b - .1); at = f'{a:.1f} s, {os.path.basename(f)}'; fit = y.get('fits'); why = y.get('why', '')
            rows.append((a, b, said, os.path.basename(f), (n or {}).get('shows', ''), fit or '?', why))
            if not n or not n.get('shows'): bad.append((1, f'{at}: nobody has written down what this clip shows. Run "library" on its folder, look at it, fill in "shows"'))
            elif n.get('skip'): bad.append((1, f'{at}: marked as not to be used: {n["skip"]}'))
            if fit not in FITS or not why: bad.append((1, f'{at}: say how it belongs: "fits" (exact, idea or mood) and "why". If there is no honest why, take it out'))
            if n and n.get('people') and y.get('people') != 'ok': bad.append((1, f'{at}: it shows {n["people"]}, while this is said: "{said[:90]}". Would viewers think it is about them? If that is fine, set "people": "ok"; if not, take it out'))
            if n and n.get('best') and ext(f) in VID:
                s, e = y.get('in', 0), y.get('in', 0) + (b - a) * y.get('speed', 1)
                if s < n['best'][0] - .15 or e > n['best'][1] + .15: bad.append((0, f'{at}: plays {s:.1f} to {e:.1f} s, but the good part is {n["best"][0]} to {n["best"][1]}'))
            if ext(f) in VID:
                e = y.get('in', 0) + (b - a) * y.get('speed', 1); long = H['meta'](f)['dur']
                if e > long + .1: bad.append((1, f'{at}: the clip ends after {long:.1f} s but the shot needs it until {e:.1f}'))
            k = (os.path.abspath(f), round(y.get('in', 0)))
            if k in used: bad.append((0, f'{at}: the same moment is already used at {used[k]:.1f} s'))
            used.setdefault(k, a)
    mood = [r for r in rows if r[5] == 'mood']
    if len(mood) > 1 and len(mood) > len(rows) / 4: bad.append((0, f'{len(mood)} of {len(rows)} clips are only there for mood. Keep the best one or two; the face is better than a filler'))
    if show:
        for a, b, said, f, shows, fit, why in rows: print(f'{a:6.1f}-{b:<6.1f}{fit:6} "{said[:80]}"\n              {f}: {shows or "NOT DESCRIBED"}\n              why: {why or "-"}')
        rest = [(k, v) for q, l in libs.items() for k, v in l.items() if os.path.abspath(os.path.join(os.path.dirname(q), k)) not in seen]
        if rest: print('Left out (tell the person, with the reason):\n' + '\n'.join(f"  {k}: {v.get('skip') or v.get('shows') or 'not described'}" for k, v in rest))
        if not rows: print('no clips or photos in this plan, only the recording')
    return bad

# ---------- one taste of every style
def split(ws, n):
    """the words said, in n parts of about the same length, breaking where the person breathes"""
    out = []; ws = list(ws)
    for k in range(n, 1, -1):
        want = len(ws) / k; c = [i for i in range(1, len(ws) - k + 2) if want * .5 <= i <= want * 1.6] or [max(1, round(want))]
        i = max(c, key=lambda i: (ws[i]['a'] - ws[i - 1]['b']) * 3 + (.6 if re.search(r'[.?!,]$', ws[i - 1]['w']) else 0) - abs(i - want) * .12) if len(ws) > 1 else 1; out.append(ws[:i]); ws = ws[i:]
    return [w for w in out + [ws] if w]
def cap(s): return ' '.join(w[:1].upper() + w[1:] for w in s.split())          # .title() would write I'Ve
def taste(name, p, W, dur, key):
    """a small plan that makes this style's own moves on whatever is being said"""
    P = split(W, 3); at = [max(0, w[0]['a'] - .03) for w in P] + [dur]; at[0] = 0; V = lambda t, **k: dict(at=round(t, 2), src='voice', **k); m = lambda i, **k: dict(at=round(P[i][0]['a'], 2), to=round(at[i + 1] - .04, 2), **k)
    txt = lambda ws: ' '.join(w for w in (p.spell(q) if 'moment' in p.st else re.sub(r'[^\w\'%$£€-]+', '', q['w']) for q in ws) if w); big = lambda ws: max((re.sub(r"[^\w'-]", '', q['w']) for q in ws), key=lambda w: (w.lower() in key, len(w)))
    def two(ws): t = txt(ws).split(); h = max(1, len(t) // 2); return ' '.join(t[:h]), ' '.join(t[h:])
    if len(P) < 3: return dict(shots=[V(0, move='push')])
    if name == 'quiet-tech': a, b = two(P[0][:6]); return dict(shots=[V(0, move='push', captions=False), V(at[1], caption_y=.76), V(at[2], move='push', caption_y=.76)], titles=[dict(at=.1, to=round(at[1] - .05, 2), y=.14, **{'in': 'fade'}, lines=[dict(text=cap(a), size=92), dict(text=cap(b), w='light', size=74)] if b else [dict(text=cap(a), size=92)])])
    if name == 'straight-talk': a, b = two(P[0][:7]); return dict(shots=[V(0), V(at[2], move='push')], titles=[dict(at=.1, to=round(at[2] - .05, 2), y=.13, cursor=True, cps=15, lines=[dict(text=a.lower()), dict(text=b.lower())] if b else [dict(text=a.lower())])])
    if name == 'big-idea': return dict(shots=[V(0, move='push'), dict(at=round(at[1], 2), card='blank', color='#0B4DF5', captions=True), V(at[2], move='punch')])
    if name == 'main-character': return dict(shots=[V(0, move='push'), V(at[1]), V(at[2], enter='zoom')], moments=[m(0, behind=True, look='violet'), m(2, behind=True, look='glow')])
    if name == 'golden-hour': return dict(shots=[V(0, move='push'), V(at[1], enter='leak'), V(at[2], move='push')], moments=[m(0), m(2, look='yellow')])
    if name == 'highlighter': return dict(shots=[V(0), V(at[1], move='punch'), V(at[2])], moments=[m(0), m(2, look='strip')])
    if name == 'night-shift': return dict(shots=[V(0, move='push'), dict(at=round(at[1], 2), card='blank', pattern='grid', captions=True, caption_y=.74, caption=dict(box=dict(color='#9A4A17', pad=.18, radius=.14), shadow=None), layers=[dict(src='voice', box=[.1, .2, .8, .46], radius=26, shadow=True, enter='up')]), V(at[2], move='punch')], moments=[m(2, look='amber')])
    if name == 'street-poster': return dict(shots=[V(0), V(at[1], look='bw'), V(at[2], move='push')], moments=[m(0, behind=True, takes=False, text=f'*{big(P[0])}*'), m(2, behind=True, takes=False, text=f'*{big(P[2])}*')])
    return dict(shots=[V(0, move='push'), V(at[1]), V(at[2], move='push')], **(dict(moments=[m(0)]) if 'moment' in p.st else {}))
def window(p, start, long):
    """a stretch that starts and ends where the person pauses"""
    W = p.words0; a = min((w['a'] for i, w in enumerate(W) if w['a'] >= start - .05 and (not i or re.search(r'[.?!]$', W[i - 1]['w']) or w['a'] - W[i - 1]['b'] > .2)), default=0); ends = [w['b'] for i, w in enumerate(W) if a + long * .7 <= w['b'] <= a + long * 1.35]
    if not ends: return a, min(p.voice_len, a + long)
    G = {w['b']: (W[i + 1]['a'] - w['b'] if i + 1 < len(W) else 1) + (1 if re.search(r'[.?!]$', w['w']) else 0) for i, w in enumerate(W)}; b = max(ends, key=lambda e: G[e] - abs(e - a - long) * .08); return max(0, a - .05), min(p.voice_len, b + .12)
def try_styles(o):
    raw = H['load'](o.plan); p = H['Plan'](o.plan); out = o.out or os.path.join(p.dir, 'styles'); os.makedirs(out, exist_ok=True)
    if not raw.get('voice') or not p.words0: H['die']('trying styles needs a video of someone talking')
    a, b = window(p, o.start, o.long) if o.end is None else (max(0, o.start), min(o.end, p.voice_len)); seg = []; b > a or H['die']('--to has to be later than --from')
    for (x, y), t in zip(p.seg, p.off):
        lo, hi = max(a, t), min(b, t + y - x)
        if hi - lo > .04: seg.append([round(x + lo - t, 3), round(x + hi - t, 3)])
    D = H['style_dirs'](); T = {k: H['load'](os.path.join(d, 'style.json')) for k, d in D.items()}; names = [H['find_style'](s) for s in o.styles.split(',')] if o.styles else [k for k in sorted(D, key=lambda k: T[k].get('number', 99)) if not T[k].get('unfinished')]; raw['emphasis'] = [k.strip() for k in o.key.split(',')] if o.key else raw.get('emphasis', []); key = {k.lower() for k in raw['emphasis']}; made = []
    ab = lambda f: os.path.abspath(p.f(f)); jobs = []
    for n in names:
        st = T.get(n) or H['die'](f"no style '{n}'"); q = dict(style=n, v=2, voice=ab(raw['voice']), words=ab(raw['words']), fps=raw.get('fps', 30), size=[720, 1280], segments=seg, shots=[dict(at=0, src='voice')], **{k: raw[k] for k in ('fix', 'keep_case', 'emphasis') if k in raw}, colour={k: v for k, v in raw.get('colour', {}).items() if k == 'voice'}, measured={k: v for k, v in raw.get('measured', {}).items() if k == 'voice'})
        if raw.get('voice_sound'): q['voice_sound'] = ab(raw['voice_sound'])
        f = os.path.join(out, f'{n}.json'); json.dump(q, open(f, 'w', encoding='utf8')); r = H['Plan'](f); q.update(taste(n, r, r.words0, r.dur, key)); old = f + '.done'; json.dump(q, open(f, 'w', encoding='utf8'), ensure_ascii=False, indent=1); jobs.append((n, st, f, old))
    import time; t0 = time.time(); live = []; todo = []
    for n, st, f, done in jobs:
        v = f[:-5] + '.mp4'; made.append((n, st, v)); q = H['load'](f); q.pop('measured', None)
        if not (os.path.exists(done) and os.path.exists(v) and open(done, encoding='utf8').read() == json.dumps(q, sort_keys=True)): todo.append((st, f, v, done, json.dumps(q, sort_keys=True)))
    print(f'{b - a:.0f} s of the video in {len(jobs)} styles' + (f', {len(jobs) - len(todo)} already done' if len(todo) < len(jobs) else ''), flush=True); env = dict(os.environ, OMP_NUM_THREADS='1', REEL_THREADS='1')
    try:
        while todo or live:                                  # several styles at the same time, one worker each
            while todo and len(live) < H['room']() and not (o.seconds and time.time() - t0 > o.seconds):
                j = todo.pop(0); live.append((subprocess.Popen([sys.executable, os.path.join(H['HERE'], 'reel.py'), 'render', j[1], '--out', j[2], '--jobs', '1'], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE), j))
            for w in live[:]:
                if w[0].poll() is None: continue
                live.remove(w); st, f, v, done, mark = w[1]
                if w[0].returncode: H['die'](f"{st['name']}: " + w[0].stderr.read().decode(errors='replace').strip()[-500:])
                open(done, 'w', encoding='utf8').write(mark); print(f"  {st.get('number', '-')} {st['name']}", flush=True)
            if not live and todo and o.seconds and time.time() - t0 > o.seconds: print(f'NOT FINISHED ({len(jobs) - len(todo)} of {len(jobs)} styles). Run the same command again to carry on.'); return
            time.sleep(.1)
    finally:
        for w in live: w[0].terminate()
    tiles = []; inp = []; fil = []                            # the name goes on a strip above, so it hides nothing
    for i, (n, st, v) in enumerate(made):
        t = Image.new('RGB', (720, 110), '#111111'); d = ImageDraw.Draw(t); d.text((30, 55), f"{st.get('number', '★')}  {st['name']}", font=H['font']('Poppins-Bold', 52), fill='#FFFFFF', anchor='lm'); g = os.path.join(out, f'{n}.png'); t.save(g); inp += ['-i', v, '-i', g]; fil.append(f'[{2 * i}:v]pad=720:1390:0:110[p{i}];[p{i}][{2 * i + 1}:v]overlay=0:0,setsar=1[v{i}];')
        c = H['Reader'](v, None); R = [cv2.resize(c.at((b - a) * z), (252, 448), interpolation=cv2.INTER_AREA) for z in (.17, .9)]; c.c.release()
        s = Image.new('RGB', (516, 500), '#111111'); s.paste(Image.fromarray(np.hstack(R)), (6, 46)); ImageDraw.Draw(s).text((12, 23), f"{st.get('number', '★')}  {st['name']}", font=H['font']('Poppins-Bold', 24), fill='white', anchor='lm'); tiles.append(s)
    sh = Image.new('RGB', (2 * 516 if len(tiles) < 5 else 4 * 516, math.ceil(len(tiles) / (2 if len(tiles) < 5 else 4)) * 500), '#111111'); c = sh.width // 516; [sh.paste(s, (i % c * 516, i // c * 500)) for i, s in enumerate(tiles)]; pic = os.path.join(out, 'pick-a-style.jpg'); sh.save(pic, quality=90)
    film = os.path.join(out, 'pick-a-style.mp4'); n = len(made); H['run'](['-v', 'error', *inp, '-filter_complex', ''.join(fil) + ''.join(f'[v{i}][{2 * i}:a]' for i in range(n)) + f'concat=n={n}:v=1:a=1[v][a]', '-map', '[v]', '-map', '[a]', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', 21, '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', film])
    print(f'{film}: {n} styles, {b - a:.0f} s each, the same words in every one\n{pic}')
