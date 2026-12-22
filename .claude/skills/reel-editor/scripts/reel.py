#!/usr/bin/env python3
"""reel.py: the engine every style runs on. Each style is a folder in styles/ (style.json = numbers, style.md = taste).

  check                                         is everything installed?
  styles                                        list the styles
  words <video|audio> --out words.json          write down what is said, with a time for every word
  draft <words.json> --voice <file> --style style-1 --out plan.json     cut the pauses, start a plan
  script <plan.json>                            the edited script, with its times on the final timeline
  preview <plan.json> --at 1,3.5,8 | --every 1  contact sheet of the edit (look before rendering)
  render <plan.json> --out final.mp4 [--draft]  the finished reel
  study <video|link> --out folder [--from 0 --to 60]    take a reference video apart to make a new style
"""
import argparse, glob, json, math, os, re, shutil, subprocess, sys, wave
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
def die(m): sys.exit('STOP: ' + m)
try:
    import cv2, numpy as np
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
except ImportError as e: die(f'{e.name} is not installed. Run setup.py first, then use the Python it prints.')
sys.path.insert(0, HERE); import sfx as SFX
SR = 48000

def ffmpeg():
    if shutil.which('ffmpeg'): return 'ffmpeg'
    try: import imageio_ffmpeg; return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception: die('ffmpeg is missing. Run setup.py.')
FF = ffmpeg()
def run(a, **k):
    r = subprocess.run([FF, '-hide_banner', '-nostdin', '-y', *map(str, a)], capture_output=True, **k)
    if r.returncode: die('ffmpeg: ' + r.stderr.decode(errors='replace')[-700:])
    return r
def load(p):
    try: return json.load(open(p, encoding='utf8'))
    except FileNotFoundError: die(f'cannot find {p}')
    except json.JSONDecodeError as e: die(f'{p} has a typo at line {e.lineno}: {e.msg}')
def audio(path, sr=SR, ch=1):
    r = run(['-v', 'error', '-i', path, '-vn', '-ac', ch, '-ar', sr, '-f', 'f32le', '-'])
    return np.frombuffer(r.stdout, np.float32).copy()
def meta(path):
    c = cv2.VideoCapture(path)
    if not c.isOpened(): die(f'cannot open {path}')
    fps = c.get(cv2.CAP_PROP_FPS) or 30; n = c.get(cv2.CAP_PROP_FRAME_COUNT); w, h = c.get(3), c.get(4); c.release()
    return dict(fps=fps, dur=n / fps, w=int(w), h=int(h))
def rgb(h): h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
def ease(x): x = min(1, max(0, x)); return 1 - (1 - x) ** 3

# ---------- words
def cmd_words(o):
    from faster_whisper import WhisperModel
    a = audio(o.file, 16000)
    try: m = WhisperModel(o.model, compute_type='int8')
    except Exception as e: die(f'the speech model could not download ({type(e).__name__}). It needs internet the first time.')
    n = 1600; r = np.sqrt((a[:len(a) // n * n].reshape(-1, n) ** 2).mean(1)); a = np.clip(a * min(20, .1 / (np.percentile(r, 90) + 1e-5)), -1, 1)   # quiet phone audio
    if o.lang == 'auto':                                       # judge the language on the loud part, not on a silent start
        loud = np.repeat(r > np.percentile(r, 90) * .15, n); lang, pr, _ = m.detect_language(a[:len(loud)][loud])
        o.lang = lang; print(f'Language: {lang} ({pr:.0%} sure). Wrong? Name it, e.g. --lang en')
    segs, info = m.transcribe(a, word_timestamps=True, language=o.lang, condition_on_previous_text=False)
    W = [dict(a=round(w.start, 3), b=round(w.end, 3), w=w.word.strip()) for s in segs for w in s.words]
    if not W: die('no speech found in this file.')
    json.dump(W, open(o.out, 'w', encoding='utf8'), ensure_ascii=False, indent=0)
    print(f'{len(W)} words, language {info.language} -> {o.out}')
    for i, w in enumerate(W): print(f"[{i}]{w['w']}", end='\n' if w['w'][-1] in '.?!' else ' ')
    print()

# ---------- plan
def style_of(name):
    d = os.path.join(ROOT, 'styles', name)
    if not os.path.isdir(d): die(f"no style '{name}'. There is: " + ', '.join(sorted(os.listdir(os.path.join(ROOT, 'styles')))))
    return load(os.path.join(d, 'style.json'))
def cmd_styles(o):
    for d in sorted(glob.glob(os.path.join(ROOT, 'styles', '*', 'style.json'))):
        s = load(d); print(f"{os.path.basename(os.path.dirname(d))}: {s['name']} - {s['for']}")
def cmd_draft(o):
    W = load(o.words); st = style_of(o.style); gap = st['cut']['max_pause']; pad = st['cut']['pad']; drop = set()
    for r in (o.drop or '').split(','):
        if r: a, _, b = r.partition('-'); drop |= set(range(int(a), int(b or a) + 1))
    if drop and max(drop) >= len(W): die(f'--drop goes past the last word ({len(W) - 1})')
    seg = []; prev = None
    for i, w in enumerate(W):
        if i in drop: prev = None; continue
        lo = max(0, w['a'] - pad, W[i - 1]['b'] if i else 0)
        hi = min(w['b'] + pad, W[i + 1]['a']) if i + 1 < len(W) else w['b'] + pad * 2
        if prev is not None and w['a'] - prev <= gap: seg[-1][1] = round(hi, 3)
        else: seg.append([round(lo, 3), round(hi, 3)])
        prev = w['b']
    base = os.path.dirname(os.path.abspath(o.out)); rel = lambda p: os.path.relpath(os.path.abspath(p), base).replace('\\', '/')
    isvid = not o.voice.lower().endswith(('.wav', '.mp3', '.m4a', '.aac', '.ogg', '.flac'))
    plan = dict(style=o.style, voice=rel(o.voice), words=rel(o.words), segments=seg, fix={}, keep_case=[], captions=True,
                shots=[dict(at=0, src='voice' if isvid else 'PUT-A-CLIP-HERE.mp4')], titles=[], flashes=[], popups=[], sfx=[], music=None)
    if os.path.exists(o.out) and not o.force: die(f'{o.out} exists. Use --force to start it over.')
    json.dump(plan, open(o.out, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    print(f'{o.out}: {len(seg)} pieces, {sum(b - a for a, b in seg):.1f} s (the recording is {W[-1]["b"]:.1f} s)'); cmd_script(argparse.Namespace(plan=o.out))

class Plan:
    def __init__(s, path, check=True):
        s.p = load(path); s.dir = os.path.dirname(os.path.abspath(path)); s.st = style_of(s.p['style'])
        for k, v in (s.p.get('override') or {}).items():
            if isinstance(v, dict) and isinstance(s.st.get(k), dict): s.st[k].update(v)
            else: s.st[k] = v
        s.W, s.H = s.p.get('size', [1080, 1920]); s.fps = s.p.get('fps', s.st['fps']); s.u = s.W / 1080
        s.seg = s.p['segments']; s.off = []; t = 0
        for a, b in s.seg:
            if b <= a: die(f'segment [{a}, {b}] is empty')
            s.off.append(t); t += b - a
        s.voice_len = t; s.dur = t + s.p.get('tail', 0)
        s.words = []
        for w in load(s.f(s.p['words'])):
            for (a, b), o in zip(s.seg, s.off):
                m = (w['a'] + w['b']) / 2
                if a <= m < b: s.words.append(dict(a=max(0, w['a'] - a) + o, b=min(w['b'], b) - a + o, w=w['w'])); break
        s.words.sort(key=lambda w: w['a'])
        s.shots = sorted(s.p['shots'], key=lambda x: x['at'])
        if not s.shots or s.shots[0]['at'] > .001: die('the first shot must start at 0')
        for i, x in enumerate(s.shots):
            x['end'] = s.shots[i + 1]['at'] if i + 1 < len(s.shots) else s.dur
            if check and 'src' in x and x['src'] != 'voice' and not os.path.exists(s.f(x['src'])): die(f"shot at {x['at']}: cannot find {x['src']}")
        s.caps = s.captions()
    def f(s, p): return p if os.path.isabs(p) else os.path.join(s.dir, p)
    def src_time(s, t):
        i = max(k for k, o in enumerate(s.off) if o <= t + 1e-6); return min(s.seg[i][0] + t - s.off[i], s.seg[i][1] + 5)
    def shot(s, t): return [x for x in s.shots if x['at'] <= t + 1e-6][-1]
    def captions(s):
        if not s.p.get('captions', True): return []
        c = s.st['caption']; fix = {k.lower(): v for k, v in s.p.get('fix', {}).items()}
        keep = {k.lower(): k for k in s.p.get('keep_case', []) + ['I', "I'm", "I've", "I'll", "I'd"]}
        keep.update({v.lower(): v for v in fix.values()})
        cuts = [x['at'] for x in s.shots]; out = []; cur = []
        def flush():
            if cur: out.append(dict(a=cur[0]['a'], b=cur[-1]['b'], text=' '.join(x['t'] for x in cur))); cur.clear()
        for w in s.words:
            bare = re.sub(r'^[^\w$£€%]+|[^\w%]+$', '', w['w']); end = bool(re.search(r'[.,?!;:]$', w['w'])); low = bare.lower()
            t = fix.get(low, bare)
            if t == '' : continue
            t = keep.get(t.lower(), t.lower() if c['lowercase'] else t)
            if cur and (len(cur) >= c['max_words'] or len(' '.join(x['t'] for x in cur)) + 1 + len(t) > c['max_chars'] or w['a'] - cur[-1]['b'] > .4
                        or any(cur[0]['a'] + .12 < k <= w['a'] + .05 for k in cuts)): flush()
            cur.append(dict(w, t=t))
            if end: flush()
        flush()
        for i, x in enumerate(out):                       # hold each one until the next, so the screen never blinks
            n = out[i + 1]['a'] if i + 1 < len(out) else s.dur; end = n if n - x['b'] < c['hold'] else x['b'] + .15
            x['b'] = min([end] + [k for k in cuts if x['b'] - .1 <= k and k > x['a'] + .2])   # never hangs over into the next shot
        return out

def cmd_script(o):
    p = Plan(o.plan, check=False); print(f'Edited length {p.dur:.1f} s. Times below are on the FINAL timeline (use them for shots, titles, sfx).'); line = []
    for w in p.words:
        line.append(w)
        if w['w'][-1] in '.?!' or w is p.words[-1]: print(f"{line[0]['a']:6.2f}  " + ' '.join(f"{x['w']}" + (f"@{x['a']:.2f}" if i % 3 == 0 else '') for i, x in enumerate(line))); line = []

# ---------- drawing
_fonts = {}
def font(w, size):
    k = (w, round(size))
    if k not in _fonts:
        for f in (w, os.path.join(ROOT, 'assets', 'fonts', w + '.ttf')):
            if os.path.exists(f): _fonts[k] = ImageFont.truetype(f, k[1]); break
        else: die(f'no font {w} in assets/fonts')
    return _fonts[k]
def text_width(t, f, tr): return sum(f.getlength(c) for c in t) + tr * f.size * (len(t) - 1)
def draw_text(d, x, y, t, f, tr, fill):
    """letter by letter with tracking, keeping the font's own kerning; x is the left edge, y the baseline"""
    for i, c in enumerate(t):
        d.text((x, y), c, font=f, fill=fill, anchor='ls')
        x += (f.getlength(t[i:i + 2]) - f.getlength(t[i + 1]) if i + 1 < len(t) else 0) + tr * f.size
def text_block(lines, W, H, cx, cy, u, align='center', glow=0, max_w=.86):
    """lines: [{text, font, size, color, tracking, leading, gap}] -> RGBA picture the size of the frame"""
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); rows = []; y = 0
    scale = min(1, *(max_w * W / max(1, text_width(l['text'], font(l['font'], l['size'] * u), l['tracking'])) for l in lines))
    for i, l in enumerate(lines):
        f = font(l['font'], l['size'] * u * scale); y += f.size * l.get('leading', 1) + (l.get('gap', 0) * u if i else 0); rows.append((l, f, y))
    top = rows[0][1].size * .28; off = cy * H - (y + top) / 2
    for l, f, by in rows:
        w = text_width(l['text'], f, l['tracking']); x = cx * W - (w / 2 if align == 'center' else 0)
        draw_text(d, x, by + off, l['text'], f, l['tracking'], rgb(l['color']) + (255,))
    if glow:
        g = im.filter(ImageFilter.GaussianBlur(glow * u)); g.putalpha(g.getchannel('A').point(lambda v: int(v * .7))); im = Image.alpha_composite(g, im)
    return np.asarray(im)
def over(fr, im, op=1.0, mask=None):
    ys, xs = np.nonzero(im[..., 3].any(1))[0], np.nonzero(im[..., 3].any(0))[0]
    if not len(ys): return fr
    s = (slice(ys[0], ys[-1] + 1), slice(xs[0], xs[-1] + 1)); a = im[s][..., 3:].astype(np.float32) / 255 * op
    if mask is not None: a = a * (1 - mask[s][..., None])
    fr[s] = (fr[s] * (1 - a) + im[s][..., :3] * a + .5).astype(np.uint8); return fr

_net = None
def subject(fr):
    """0..1 mask of the main person or object"""
    global _net
    if _net is None:
        import onnxruntime as ort; ort.set_default_logger_severity(3)
        _net = ort.InferenceSession(os.path.join(ROOT, 'assets', 'models', 'u2netp.onnx'), providers=['CPUExecutionProvider'])
    x = cv2.resize(fr, (320, 320), interpolation=cv2.INTER_AREA).astype(np.float32); x /= max(x.max(), 1)
    x = ((x - [.485, .456, .406]) / [.229, .224, .225]).transpose(2, 0, 1)[None].astype(np.float32)
    m = _net.run(None, {_net.get_inputs()[0].name: x})[0][0, 0]; m = (m - m.min()) / (m.max() - m.min() + 1e-6)
    m = cv2.resize(m, (fr.shape[1], fr.shape[0]), interpolation=cv2.INTER_CUBIC); return np.clip((m - .35) / .3, 0, 1).astype(np.float32)

def grade_lut(g, k):
    if not g or not k: return None
    x = np.linspace(0, 1, 256); lut = np.zeros((256, 1, 3), np.uint8)
    for i, c in enumerate('rgb'):
        lo, hi, gm = g[c]; y = lo + (hi - lo) * x ** gm; lut[:, 0, i] = np.clip((x * (1 - k) + y * k) * 255 + .5, 0, 255)
    return lut
def apply_grade(fr, lut, sat):
    fr = cv2.LUT(fr, lut)
    if sat != 1:
        g = cv2.cvtColor(cv2.cvtColor(fr, cv2.COLOR_RGB2GRAY), cv2.COLOR_GRAY2RGB); fr = cv2.addWeighted(fr, sat, g, 1 - sat, 0)
    return fr

class Reader:
    """reads one clip forward at the frames we ask for"""
    def __init__(s, path, box):
        s.c = cv2.VideoCapture(path)
        if not s.c.isOpened(): die(f'cannot open {path}')
        s.fps = s.c.get(cv2.CAP_PROP_FPS) or 30; s.i = -1; s.fr = None; s.img = None; s.box = box; s.path = path
    def at(s, t):
        n = max(0, int(round(t * s.fps)))
        if s.i > n or n - s.i > 90: s.c.set(cv2.CAP_PROP_POS_FRAMES, n); s.i = n - 1
        while s.i < n:
            if not s.c.grab(): break
            s.i += 1; s.fr = None
        if s.fr is None:
            ok, f = s.c.retrieve()
            if ok: s.fr = cv2.cvtColor(f, cv2.COLOR_BGR2RGB); s.last = s.fr
            else: s.fr = getattr(s, 'last', None)
        if s.fr is None: die(f'{s.path} has no picture at {t:.2f} s')
        return s.fr
class Still:
    def __init__(s, path): s.fr = np.asarray(Image.open(path).convert('RGB'))
    def at(s, t): return s.fr
def frame_to(fr, W, H, zoom, cx, cy, fit):
    h, w = fr.shape[:2]
    if fit == 'contain':
        k = min(W / w, H / h) * zoom; r = cv2.resize(fr, (max(1, int(w * k)), max(1, int(h * k))), interpolation=cv2.INTER_AREA); out = np.zeros((H, W, 3), np.uint8); out[:] = fr[2, 2]
        rh, rw = min(H, r.shape[0]), min(W, r.shape[1]); y, x = (H - rh) // 2, (W - rw) // 2; out[y:y + rh, x:x + rw] = r[(r.shape[0] - rh) // 2:][:rh, (r.shape[1] - rw) // 2:][:, :rw]; return out
    k = max(W / w, H / h) * zoom; vw, vh = W / k, H / k; x = min(max(cx * w - vw / 2, 0), w - vw); y = min(max(cy * h - vh / 2, 0), h - vh)
    M = np.float32([[k, 0, -x * k], [0, k, -y * k]])
    return cv2.warpAffine(fr, M, (W, H), flags=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)

class Renderer:
    def __init__(s, plan):
        s.p = plan; s.st = plan.st; s.src = {}; s.cache = {}; s.trk = {}
        s.W, s.H, s.u = plan.W, plan.H, plan.u
        for t in plan.p.get('titles', []) + plan.p.get('popups', []): t.setdefault('to', plan.shot(t['at'])['end'])
    def reader(s, x):
        k = id(x)
        if k not in s.src:
            path = s.p.f(s.p.p['voice'] if x['src'] == 'voice' else x['src'])
            s.src[k] = Still(path) if path.lower().endswith(('.jpg', '.jpeg', '.png', '.webp')) else Reader(path, None)
        return s.src[k]
    def picture(s, x, t):
        q = t - x['at']; L = max(.01, x['end'] - x['at'])
        if 'card' in x: return s.card(x, q)
        T = s.p.src_time(t) if x['src'] == 'voice' else x.get('in', 0) + q * x.get('speed', 1)
        mv = x.get('move', 'none'); z = x.get('zoom', 1.0); M = s.st['move']; blur = x.get('blur', 0)
        if mv == 'push': z *= 1 + M['push'] * q / L
        elif mv == 'pull': z *= 1 + M['push'] * (1 - q / L)
        elif mv in ('punch', 'punch_out'):
            e = ease((q - x.get('move_at', 0)) / M['punch_s']); z *= 1 + M['punch'] * (e if mv == 'punch' else 1 - e)
        elif mv != 'none': die(f"shot at {x['at']}: no move '{mv}' (none, push, pull, punch, punch_out)")
        fr = frame_to(s.reader(x).at(T), s.W, s.H, z, x.get('cx', .5), x.get('cy', .5), x.get('fit', 'cover'))
        g = x.get('grade', s.p.p.get('grade', s.st['grade']['strength']))
        key = ('lut', g); lut = s.cache.setdefault(key, grade_lut(s.st['grade'], g))
        if lut is not None: fr = apply_grade(fr, lut, 1 - (1 - s.st['grade']['sat']) * g)
        if blur: fr = cv2.GaussianBlur(fr, (0, 0), blur * s.u)
        return fr.copy() if not fr.flags.writeable else fr
    def lines(s, ls, role):
        out = []
        for i, l in enumerate(ls):
            d = dict(s.st[role]['big' if l.get('w', 'bold') == 'bold' else 'small']); d.update({k: v for k, v in l.items() if k != 'w'}); out.append(d)
        return out
    def block(s, key, *a, **k):
        if key not in s.cache: s.cache[key] = text_block(*a, **k)
        return s.cache[key]
    def card(s, x, q):
        c = s.st['card'][x['card']] if x['card'] in s.st['card'] else die(f"no card '{x['card']}' in this style"); fr = np.empty((s.H, s.W, 3), np.uint8); fr[:] = rgb(x.get('color', c['color']))
        if x['card'] == 'number':
            n = dict(c['number'], text=str(x['number'])); over(fr, s.block(('n', id(x)), [n], s.W, s.H, .5, c['number']['y'], s.u))
            if q >= x.get('text_at', c['text_delay']):
                ls = [dict(c['text'], text=t) for t in x['text'].split('\n')]; over(fr, s.block(('nt', id(x)), ls, s.W, s.H, .5, c['text']['y'] + .035 * (len(ls) - 1), s.u))
        else:
            for i, b in reversed(list(enumerate(x['beats']))):
                if q >= b.get('at', 0):
                    ls = ([dict(c['small'], text=b['small'])] if b.get('small') else []) + ([dict(c['big'], text=b['big'])] if b.get('big') and q >= b.get('big_at', b.get('at', 0)) else [])
                    # the small line keeps its place when the big word lands under it
                    if ls: over(fr, s.block(('cta', id(x), i, len(ls)), ls, s.W, s.H, .5, c['y'] + (.021 if len(ls) > 1 else 0), s.u))
                    break
        return fr
    def track(s, ti, x, t):
        """how the scene around a title has moved since it appeared (pins the words to the wall)"""
        T = s.trk.setdefault(id(ti), dict(M=np.eye(3), t=None, prev=None)); k = .5
        g = cv2.resize(cv2.cvtColor(s.raw, cv2.COLOR_RGB2GRAY), None, fx=k, fy=k)
        if T['prev'] is not None and t > T['t']:
            m = np.zeros_like(g); cy, cx = ti.get('y', .36) * g.shape[0], ti.get('x', .5) * g.shape[1]; H, W = g.shape
            c = (T['M'] @ [cx / k, cy / k, 1])[:2] * k; m[int(max(0, c[1] - H * .2)):int(max(1, c[1] + H * .2)), int(max(0, c[0] - W * .45)):int(max(1, c[0] + W * .45))] = 255
            a = cv2.goodFeaturesToTrack(T['prev'], 250, .01, 6, mask=m)
            if a is not None and len(a) > 7:
                b, ok, _ = cv2.calcOpticalFlowPyrLK(T['prev'], g, a, None, winSize=(25, 25)); ok = ok.ravel() == 1
                if ok.sum() > 7:
                    A, _ = cv2.estimateAffinePartial2D(a[ok], b[ok], ransacReprojThreshold=1.5)
                    if A is not None: A[:, 2] /= k; T['M'] = np.vstack([A, [0, 0, 1]]) @ T['M']
        T['prev'], T['t'] = g, t; return T['M']
    def title(s, fr, ti, t, mask):
        c = s.st['title']; q = t - ti['at']; how = ti.get('in', c['in']); f = round(q * s.p.fps)
        op = ti.get('opacity', c['opacity'])
        if how == 'fade': op *= min(1, (q + 1 / s.p.fps) / c['fade_s'])
        elif how == 'flicker': op *= c['flicker'][min(f, len(c['flicker']) - 1)]
        elif how != 'cut': die(f"title at {ti['at']}: in is cut, fade or flicker")
        im = s.block(('t', id(ti)), s.lines(ti['lines'], 'title'), s.W, s.H, ti.get('x', .5), ti.get('y', c['y']), s.u, align=ti.get('align', 'center'), glow=ti.get('glow', 0))
        M = np.eye(3)
        if ti.get('slant'):                                  # lean the baseline along the wall, letters stay upright
            sl = math.tan(math.radians(ti['slant'])); M = np.array([[1, 0, 0], [sl, 1, -sl * ti.get('x', .5) * s.W], [0, 0, 1]], float)
        if ti.get('track'): M = s.track(ti, None, t) @ M
        if not np.allclose(M, np.eye(3)):
            pm = im.astype(np.float32); pm[..., :3] *= pm[..., 3:] / 255; pm = cv2.warpAffine(pm, M[:2], (s.W, s.H), flags=cv2.INTER_LINEAR)
            a = np.maximum(pm[..., 3:], 1e-3); pm[..., :3] = np.clip(pm[..., :3] * 255 / a, 0, 255); im = pm.astype(np.uint8)
        return over(fr, im, op, mask if ti.get('behind') else None)
    def popup(s, fr, po, t):
        k = ('p', id(po))
        if k not in s.cache:
            u = s.u; w, h = int(620 * u), int(150 * u); pad = int(60 * u); im = Image.new('RGBA', (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
            g = Image.new('RGBA', im.size, (255, 255, 255, 0)); ImageDraw.Draw(g).rounded_rectangle([pad, pad, pad + w, pad + h], 46 * u, fill=(255, 255, 255, 170)); im = g.filter(ImageFilter.GaussianBlur(18 * u))
            d = ImageDraw.Draw(im); d.rounded_rectangle([pad, pad, pad + w, pad + h], 46 * u, fill=(253, 253, 253, 255)); r = 48 * u; cx, cy = pad + 78 * u, pad + h / 2
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=rgb(po.get('color', '#7C8FC4')) + (255,)); d.text((cx, cy), po['title'][0].upper(), font=font('Poppins-Medium', 50 * u), fill='white', anchor='mm')
            tx = pad + 150 * u; d.text((tx, cy - 24 * u), po['title'], font=font('Poppins-SemiBold', 33 * u), fill='#161616', anchor='lm'); d.text((pad + w - 32 * u, cy - 24 * u), po.get('when', 'now'), font=font('Poppins-Regular', 24 * u), fill='#8a8a8a', anchor='rm')
            b = po['body']; f = font('Poppins-Regular', 29 * u)
            while f.getlength(b) > w - 185 * u: b = b.rstrip('…')[:-1] + '…'
            d.text((tx, cy + 22 * u), b, font=f, fill='#222222', anchor='lm'); im = im.rotate(po.get('rot', 0), expand=True, resample=Image.BICUBIC)
            full = Image.new('RGBA', (s.W, s.H), (0, 0, 0, 0)); full.paste(im, (int(po.get('x', .5) * s.W - im.width / 2), int(po.get('y', .3) * s.H - im.height / 2))); s.cache[k] = np.asarray(full)
        return over(fr, s.cache[k], min(1, (t - po['at'] + 1 / s.p.fps) / .17))
    def caption(s, fr, t, x):
        if x.get('captions', 'card' not in x) is False: return fr
        c = s.st['caption']; hit = [k for k in s.p.caps if k['a'] <= t + 1e-6 < k['b']]
        if not hit: return fr
        k = hit[-1]; y = x.get('caption_y', s.p.p.get('caption_y', c['y'])); cx = x.get('caption_x', .5)
        if ('ink', k['a'], y) not in s.cache:                # light words, unless what is behind them is light
            w = text_width(k['text'], font(c['font'], c['size'] * s.u), c['tracking']); a = s.raw[int((y - .015) * s.H):int((y + .015) * s.H), int(max(0, cx * s.W - w / 2)):int(cx * s.W + w / 2)]
            s.cache[('ink', k['a'], y)] = c['dark'] if a.size and (a.mean(2) > 165).mean() > .5 else c['color']
        ink = x.get('caption_color', s.cache[('ink', k['a'], y)])
        im = s.block(('c', k['text'], y, cx, ink), [dict(text=k['text'], font=c['font'], size=c['size'], color=ink, tracking=c['tracking'])], s.W, s.H, cx, y, s.u)
        return over(fr, im)
    def frame(s, t):
        x = s.p.shot(t); fr = s.picture(x, t); s.raw = fr
        now = lambda k: [e for e in s.p.p.get(k, []) if e['at'] <= t + 1e-6 < e.get('to', e['at'] + s.st['flash']['s'])]
        tis, fl = now('titles'), now('flashes'); mask = subject(fr) if fl or any(i.get('behind') for i in tis) else None
        if tis: s.raw = fr.copy()
        for ti in tis: fr = s.title(fr, ti, t, mask)
        for e in fl:                                        # the subject turns into a cream cut-out, darkest details survive
            col = np.array(rgb(s.st['flash']['color']), np.float32); m = np.ones(fr.shape[:2], np.float32) if e.get('whole') else mask
            if e.get('detail'): lum = s.raw.mean(2); m = m * np.clip((lum - 40) / 50, .25, 1)
            fr = (fr * (1 - m[..., None]) + col * m[..., None]).astype(np.uint8)
        for po in now('popups'): fr = s.popup(fr, po, t)
        return s.caption(fr, t, x)

def cmd_preview(o):
    p = Plan(o.plan); R = Renderer(p); out = o.out or os.path.join(p.dir, 'preview'); os.makedirs(out, exist_ok=True)
    ts = [float(v) for v in o.at.split(',')] if o.at else list(np.arange(0, p.dur - .02, o.every or max(.5, p.dur / 24)))
    ts = [min(t, p.dur - 1 / p.fps) for t in ts]; tiles = []; tw = 270; th = int(tw * p.H / p.W)
    for t in ts:
        warm = [max(0, i['at']) for i in p.p.get('titles', []) if i.get('track') and i['at'] < t < i['to']]
        for w in warm:                                       # a pinned title has to be followed from its first frame
            R.trk.clear()
            for k in np.arange(w, t, 1 / p.fps): R.frame(k)
        f = Image.fromarray(R.frame(round(t * p.fps) / p.fps)); f.save(os.path.join(out, f'{t:06.2f}.jpg'), quality=92)
        s = f.resize((tw, th)); ImageDraw.Draw(s).text((8, 6), f'{t:.2f}', fill='#ff0', font=font('Poppins-SemiBold', 20), stroke_width=2, stroke_fill='black'); tiles.append(s)
    c = min(8, len(tiles)); sh = Image.new('RGB', (c * (tw + 6), math.ceil(len(tiles) / c) * (th + 6)), 'white')
    for i, f in enumerate(tiles): sh.paste(f, (i % c * (tw + 6), i // c * (th + 6)))
    sh.save(os.path.join(out, 'sheet.jpg'), quality=88); print(f"{len(ts)} stills -> {os.path.join(out, 'sheet.jpg')}")

# ---------- sound
def db(x): return 10 ** (x / 20)
def mix(p, out):
    n = int(math.ceil(p.dur * SR)); v = audio(p.f(p.p['voice'])); y = np.zeros(n, np.float32); fd = int(.006 * SR); m = p.st['mix']
    for (a, b), o in zip(p.seg, p.off):
        c = v[int(a * SR):int(b * SR)].copy(); k = min(fd, len(c) // 2)
        if k: c[:k] *= np.linspace(0, 1, k); c[-k:] *= np.linspace(1, 0, k)
        i = int(round(o * SR)); c = c[:n - i]; y[i:i + len(c)] += c
    act = np.abs(y) > .01; ref = np.sqrt((y[act] ** 2).mean()) if act.any() else .1; y *= .1 / max(ref, 1e-4)   # voice at a known level, the rest sits under it
    def lay(sig, at, gain):
        i = int(round(at * SR)); sig = sig[max(0, -i):]; i = max(0, i); sig = sig[:max(0, n - i)]; y[i:i + len(sig)] += sig * gain
    for e in p.p.get('sfx', []):
        nm = e['name']; own = [f for f in glob.glob(os.path.join(p.dir, 'sfx', nm + '.*'))] or ([p.f(nm)] if os.path.exists(p.f(nm)) and os.path.isfile(p.f(nm)) else [])
        if own: s = audio(own[0])
        elif nm in SFX.NAMES: s = SFX.NAMES[nm](e['len']) if 'len' in e else SFX.NAMES[nm]()
        else: die(f"no sound '{nm}'. Built in: {', '.join(SFX.NAMES)}, or a file in sfx/")
        if 'len' in e: s = s[:int(e['len'] * SR)]
        s = s / (np.abs(s).max() + 1e-9); at = e['at'] - (len(s) / SR if nm == 'riser' else len(s) / SR * .55 if nm == 'whoosh' and not own else 0)   # a riser ends on the moment, a whoosh peaks on it
        lay(s.astype(np.float32), at, .1 * 3 * db(m['sfx_db'] + e.get('gain', 0)))
    mu = p.p.get('music')
    if mu:
        mu = {'src': mu} if isinstance(mu, str) else mu; s = audio(p.f(mu['src']))[int(mu.get('in', 0) * SR):]; s = np.tile(s, math.ceil(n / max(1, len(s))))[:n]; s = s / (np.sqrt((s ** 2).mean()) + 1e-6)
        env = np.minimum(1, np.minimum(np.arange(n) / (.3 * SR), (n - np.arange(n)) / (1.2 * SR))); lay((s * env).astype(np.float32), 0, .1 * db(m['music_db'] + mu.get('gain', 0)))
    y = np.tanh(y * .9) if np.abs(y).max() > 1 else y
    with wave.open(out, 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(y, -1, 1) * 32767).astype('<i2').tobytes())
def cmd_render(o):
    p = Plan(o.plan)
    if o.draft: p.W, p.H, p.u = p.W // 4 * 2, p.H // 4 * 2, p.u * (p.W // 4 * 2) / p.W
    R = Renderer(p); n = int(round(p.dur * p.fps)); wav = os.path.splitext(o.out)[0] + '.mix.wav'; os.makedirs(os.path.dirname(os.path.abspath(o.out)), exist_ok=True); mix(p, wav)
    a = ['-hide_banner', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{p.W}x{p.H}', '-r', p.fps, '-i', '-', '-i', wav, '-af', f"loudnorm=I={p.st['mix']['lufs']}:TP=-1.5:LRA=11", '-ar', SR, '-ac', 2,
         '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:v', 'libx264', '-preset', 'veryfast' if o.draft else 'medium', '-crf', 26 if o.draft else 17, '-c:a', 'aac', '-b:a', '256k', '-t', f'{n / p.fps:.4f}', '-movflags', '+faststart', o.out]
    e = subprocess.Popen([FF, *map(str, a)], stdin=subprocess.PIPE)
    try:
        for i in range(n):
            e.stdin.write(R.frame(i / p.fps).tobytes())
            if i % (p.fps * 5) == 0: print(f'  {i / p.fps:.0f} / {p.dur:.0f} s', flush=True)
        e.stdin.close()
    except BrokenPipeError: pass
    if e.wait(): die('the video could not be written')
    os.remove(wav); print(f'{o.out}: {n / p.fps:.1f} s, {p.W}x{p.H}, {p.fps} fps')

# ---------- study a reference
def cmd_study(o):
    os.makedirs(o.out, exist_ok=True); src = o.file
    if src.startswith('http'):
        src = os.path.join(o.out, 'reference.mp4'); a = [sys.executable, '-m', 'yt_dlp', '--no-playlist', '-f', 'bv*[height<=1920]+ba/b', '--merge-output-format', 'mp4', '-o', src]
        if shutil.which('node'): a += ['--js-runtimes', 'node']
        if subprocess.run(a + [o.file]).returncode or not os.path.exists(src): die('that link would not download. Save the video and give me the file.')
    m = meta(src); a, b = o.start, min(o.end or m['dur'], m['dur']); c = cv2.VideoCapture(src); c.set(cv2.CAP_PROP_POS_MSEC, a * 1000); prev = None; cuts = []; px = []; i = 0
    small = (96, 170) if m['h'] > m['w'] else (170, 96); tw = 216 if m['h'] > m['w'] else 384; th = int(tw * m['h'] / m['w']); tiles = []; nxt = a
    while True:
        ok, f = c.read(); t = a + i / m['fps']; i += 1
        if not ok or t >= b: break
        g = cv2.resize(f, small, interpolation=cv2.INTER_AREA); h = cv2.cvtColor(g, cv2.COLOR_BGR2HSV).astype(int)
        if prev is not None and np.abs(h - prev).mean() > o.threshold and (not cuts or t - cuts[-1] > .1): cuts.append(round(t, 2))
        prev = h
        if t >= nxt - 1e-6:
            nxt += 1 / o.fps; px.append(g[::3, ::3].reshape(-1, 3)); s = cv2.resize(f, (tw, th), interpolation=cv2.INTER_AREA); cv2.putText(s, f'{t:.2f}', (6, 22), 0, .6, (0, 0, 0), 4); cv2.putText(s, f'{t:.2f}', (6, 22), 0, .6, (0, 255, 255), 1); tiles.append(s)
    cols = 8 if m['h'] > m['w'] else 5; per = cols * 4; tag = f'{a:g}-{b:g}s_{o.fps:g}fps'
    for k in range(0, len(tiles), per):
        pg = tiles[k:k + per]; sh = np.full((math.ceil(len(pg) / cols) * (th + 6), cols * (tw + 6), 3), 255, np.uint8)
        for j, s in enumerate(pg): y, x = j // cols * (th + 6), j % cols * (tw + 6); sh[y:y + th, x:x + tw] = s
        cv2.imwrite(os.path.join(o.out, f'sheet_{tag}_{k // per + 1:02d}.jpg'), sh)
    P = np.concatenate(px).astype(np.float32); P = P[np.random.default_rng(0).choice(len(P), min(40000, len(P)), replace=False)]
    _, lab, cen = cv2.kmeans(P, 10, None, (3, 30, 1), 2, cv2.KMEANS_PP_CENTERS); share = np.bincount(lab.ravel(), minlength=10) / len(P)
    col = [('#%02X%02X%02X' % tuple(int(v) for v in cen[k][::-1]), round(float(share[k]) * 100, 1)) for k in np.argsort(-share)]; d = b - a
    r = dict(file=src, size=[m['w'], m['h']], fps=round(m['fps'], 2), studied=[a, round(b, 2)], cuts=cuts, cuts_per_minute=round(len(cuts) / d * 60, 1), average_shot=round(d / (len(cuts) + 1), 2), colours=col)
    json.dump(r, open(os.path.join(o.out, f'study_{tag}.json'), 'w'), indent=1); print(json.dumps(r)); print(f'{math.ceil(len(tiles) / per)} sheets in {o.out}')

def cmd_check(o):
    import importlib; ok = True
    for m in ('numpy', 'cv2', 'PIL', 'onnxruntime', 'faster_whisper'):
        try: importlib.import_module(m); print('ok  ' + m)
        except Exception as e: ok = False; print(f'MISSING  {m} ({e})')
    subject(np.zeros((64, 64, 3), np.uint8)) if ok else None; font('Poppins-Medium', 20); print('ok  ffmpeg, fonts, cut-out model' if ok else 'Run setup.py'); sys.exit(0 if ok else 1)

if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf8')
    P = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); S = P.add_subparsers(dest='cmd', required=True)
    S.add_parser('check'); S.add_parser('styles')
    q = S.add_parser('words'); q.add_argument('file'); q.add_argument('--out', default='words.json'); q.add_argument('--model', default='small'); q.add_argument('--lang', default='en', help='en, yo, fr... or auto')
    q = S.add_parser('draft'); q.add_argument('words'); q.add_argument('--voice', required=True); q.add_argument('--style', required=True); q.add_argument('--out', default='plan.json'); q.add_argument('--drop', help='word numbers to leave out, e.g. 0-6,20-31'); q.add_argument('--force', action='store_true')
    q = S.add_parser('script'); q.add_argument('plan')
    q = S.add_parser('preview'); q.add_argument('plan'); q.add_argument('--at'); q.add_argument('--every', type=float); q.add_argument('--out')
    q = S.add_parser('render'); q.add_argument('plan'); q.add_argument('--out', required=True); q.add_argument('--draft', action='store_true')
    q = S.add_parser('study'); q.add_argument('file'); q.add_argument('--out', required=True); q.add_argument('--from', dest='start', type=float, default=0); q.add_argument('--to', dest='end', type=float); q.add_argument('--fps', type=float, default=2); q.add_argument('--threshold', type=float, default=22)
    o = P.parse_args(); globals()['cmd_' + o.cmd](o)
