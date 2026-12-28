#!/usr/bin/env python3
"""react.py: "watch this, then my opinion". One person introduces somebody else's clip, watches beside it, comes back to talk about it.

  words <me.mp4> --out me.json  (that one is reel.py words)
  draft me.json --me me.mp4 --clip clip.mp4 --out react.json [--split 19] [--drop 3-5] [--listen reaction.mp4]
  preview react.json [--at 1,4.2,50 | --every 3]
  render react.json --out final.mp4 [--seconds 40]      (--seconds: stop in time, run again to carry on)

How to fill in react.json: references/react.md
"""
import argparse, functools, glob, hashlib, json, math, os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reel as E
from reel import np, cv2, Image, ImageDraw, SR, die, rgb
W, H = 1080, 1920
WHITE = (255, 255, 255)
io = E.smooth
def ez(q): q = min(1, max(0, q)); return 1 - (1 - q) ** 4

# ---------- the plan
class Plan:
    def __init__(s, path):
        s.p = p = E.load(path); s.dir = os.path.dirname(os.path.abspath(path)); s.fps = p.get('fps', 30); r = lambda v: round(v * s.fps) / s.fps
        bad = set(p) - {'me', 'clip', 'words', 'fps', 'parts', 'headline', 'key', 'fix', 'colour', 'page', 'accent', 'font', 'corner', 'clip_words', 'whoosh', 'crop', 'zooms', 'caption_y'}
        if bad: die(f"react.json: no setting {', '.join(sorted(bad))}. See references/react.md")
        for k in ('me', 'clip', 'words', 'parts'):
            if not p.get(k): die(f'react.json needs "{k}"')
        for k in ('me', 'clip'):
            if not os.path.exists(s.f(p[k])): die(f'cannot find {p[k]}')
        s.parts = []; t = 0
        for i, x in enumerate(p['parts']):
            x = dict(x); x['at'] = t; bad = set(x) - {'me', 'clip', 'big', 'headline', 'beside', 'at'}
            if bad or ('me' in x) == ('clip' in x): die(f'part {i + 1}: write either "me": [[from, to], ...] or "clip": [from, to]' + (f". No setting {', '.join(sorted(bad))}" if bad else ''))
            if 'me' in x:
                x['seg'] = []
                for a, b in x['me']:
                    if b - a < .1: die(f'part {i + 1}: {a} to {b} is not a piece of the recording')
                    x['seg'].append((t, a, a + r(b - a))); t = r(t + r(b - a))
            else:
                a, b = x['clip']; x['len'] = r(b - a)
                if b > E.meta(s.f(p['clip']))['dur'] + .1: die(f'part {i + 1}: the clip is only {E.meta(s.f(p["clip"]))["dur"]:.2f} s long')
                if x['len'] < .5: die(f'part {i + 1}: the clip has to play for longer than half a second')
                t = r(t + x['len'])
            x['end'] = t; s.parts.append(x)
        s.dur = t
        for i, x in enumerate(s.parts):
            x['before'] = s.parts[i - 1] if i else None; x['after'] = s.parts[i + 1] if i + 1 < len(s.parts) else None; x['see'] = []
            for g in x.get('beside', []) if 'clip' in x else []:
                a = g.get('at', 0); a = x['end'] + a if a < 0 else x['at'] + a; src = g.get('src', p['me']); left = E.meta(s.f(src))['dur'] - .1 - g['in']; b = min(x['end'], a + min(left, g.get('for', 1e9)))
                if a < x['at'] - .01 or b - a < .6: die(f'part {i + 1}: a "beside" of {b - a:.1f} s does not fit in the clip or the recording')
                x['see'].append(dict(a=a, b=b, src=src, into=g['in'], open=a < x['at'] + .05 and bool(x['before']) and 'me' in x['before'], close=b > x['end'] - .05 and bool(x['after']) and 'me' in x['after']))
        s.words = E.load(s.f(p['words'])); s.cw = E.load(s.f(p['clip_words'])) if p.get('clip_words') else []
    def f(s, v): return v if os.path.isabs(v) else os.path.join(s.dir, v)
    def part(s, t): return next((x for x in s.parts if x['at'] - 1e-6 <= t < x['end'] - 1e-6), s.parts[-1])

def key(w): return ''.join(c for c in w.lower() if c.isalnum())

# ---------- drawing
class Artist:
    def __init__(s, p):
        s.p = p; s.R = {}; q = p.p; s.accent = rgb(q.get('accent', '#FFD640')); s.font = q.get('font', 'Outfit-700'); s.key = {key(w) for w in q.get('key', [])}; s.fix = {key(a): b for a, b in q.get('fix', {}).items()}
        c = np.array(rgb(q.get('page', '#131014')), np.float32); y, x = np.mgrid[0:H, 0:W]; g = np.exp(-(((x - 540) / 700.) ** 2 + ((y - 900) / 900.) ** 2)); s.page = np.clip(c + g[..., None] * (np.array([26, 14, 30]) if c.mean() < 90 else 0) + .5, 0, 255).astype(np.uint8)
        C = q.get('colour', {}); s.col = {k: C.get(k, {}) for k in ('me', 'clip')}; s.lut = {k: E.colour_lut(v) for k, v in s.col.items()}
        r0 = s.read(q['clip']).at((p.parts and next((x['clip'][0] for x in p.parts if 'clip' in x), 0)) + .1); h, w = r0.shape[:2]; l, t, r, b = q.get('crop', [0, 0, 0, 0]); s.cut = np.array([w * l, h * t, w * (1 - l - r), h * (1 - t - b)])
        if min(s.cut[2:]) < 40: die('crop leaves nothing of the clip. It is how much to take off: [left, top, right, bottom], 0 to 1')
        a = s.cut[2] / s.cut[3]; cw = min(920, 1227 * a); ch = cw / a; s.card = np.array([540 - cw / 2, 372, cw, ch, 44.]); left = 1770 - (372 + ch); s.below = left > 520
        if s.below:
            cap = 150 if p.cw else 0; wh = min(760, left - 60 - cap); s.win = np.array([540 - wh * .4, 372 + ch + 60 + cap, wh * .8, wh, 40.])
        else: s.win = np.array([690 if q.get('corner', 'right') == 'right' else 87, 372 + ch - 261, 303, 404, 34.]); s.win[1] = min(s.win[1], 1366)
        s.clip_y = 372 + ch + 96 if s.below else 372 + ch * .8
        s.spot = {}; s.rows = s.captions(); s.big = {id(x): s.question(x) for x in p.parts if x.get('big')}
    def read(s, src):
        if src not in s.R: s.R[src] = E.Reader(s.p.f(src), None)
        return s.R[src]
    def where(s, src):
        """the middle of the face in this recording (x, y, height), measured once"""
        if src not in s.spot:
            R = s.read(src); n = min(R.length, 60); F = [f for f in (E.face(R.at(t)) for t in np.linspace(.3, n - .3, 7)) if f]
            s.spot[src] = tuple(np.median([((a + c) / 2, (b + d) / 2, d - b, d) for a, b, c, d in F], 0)) if F else (.5, .42, .3, .57)
        return s.spot[src]
    def track(s, src):
        f = os.path.abspath(s.p.f(src)); st = os.stat(f); d = os.path.join(os.path.expanduser('~'), '.reel-editor', 'cache'); os.makedirs(d, exist_ok=True)
        if src not in s.__dict__.setdefault('T', {}): s.T[src] = E.SKIN.Track(f, os.path.join(d, hashlib.sha1(f'{f}{st.st_size}{st.st_mtime_ns}face1'.encode()).hexdigest()[:16] + '.face.json'), os.path.join(E.ROOT, 'assets', 'models', 'yunet.onnx'), lambda: E.Reader(f, None))
        return s.T[src]
    def tone(s, src, hz):
        T = s.track(src); k = f'tone {hz:g}'
        if k not in T.saved:
            V = []; R = s.read(src)
            for t in np.linspace(.3, min(R.length, 90) - .3, 12):
                fr = R.at(t); fr = E.SKIN.haze(fr, hz) if hz else fr; q = T.look(fr); v = E.SKIN.tone_of(fr, E.SKIN.scale(q, fr.shape[1], fr.shape[0])) if q else None
                if v: V.append(v)
            T.saved[k] = [round(float(v), 2) for v in np.median(V, 0)] if V else None; tmp = f'{T.store}.{os.getpid()}'; json.dump(T.saved, open(tmp, 'w')); os.replace(tmp, T.store)
        return T.saved[k]
    def shot(s, src, t, who='me'):
        """one picture of a recording, colours corrected"""
        c = s.col[who]; fr = s.read(src).at(t); h, w = fr.shape[:2]; k = 1.3 * max(W / w, H / h)
        if k < .95: fr = cv2.resize(fr, (round(w * k), round(h * k)), interpolation=cv2.INTER_AREA)
        if c.get('haze'): fr = E.SKIN.haze(fr, c['haze'])
        if c.get('face') and who == 'me' and hasattr(cv2, 'FaceDetectorYN'):
            q = s.track(src).at(t); n = s.tone(src, c.get('haze', 0)) if q is not None else None
            if n: fr = E.SKIN.retouch(fr, E.SKIN.scale(q, fr.shape[1], fr.shape[0]), n, c['face'])
        return E.apply_grade(np.ascontiguousarray(fr), *s.lut[who])
    def crops(s, fr, src, z=1.0):
        """what is seen of a recording full screen, and in the small window"""
        h, w = fr.shape[:2]; x, y, fh, _ = s.where(src); vh = min(h, w * H / W) / z; vw = vh * W / H; vy = min(max(y * h - vh * .43, 0), h - vh); full = np.array([min(max(x * w - vw / 2, 0), w - vw), vy if h * W > w * H * 1.02 or z > 1 else 0, vw, vh]); a = s.win[2] / s.win[3]; bh = min(h, w / a, fh * h * 2.5); bw = bh * a
        return full, np.array([min(max(x * w - bw / 2, 0), w - bw), min(max(y * h - bh * .52, 0), h - bh), bw, bh])
    def place(s, dst, im, box, crop, border=0., shadow=0.):
        """a part of a picture (x, y, w, h) in a box (x, y, w, h, corner)"""
        x, y, w, h, r = box; cx, cy, cw, ch = crop; x0, y0, x1, y1 = max(0, int(x - border - 2)), max(0, int(y - border - 2)), min(W, int(x + w + border + 3)), min(H, int(y + h + border + 3))
        if x1 - x0 < 2 or y1 - y0 < 2: return dst
        k = w / cw; M = np.float32([[k, 0, x - cx * k - x0], [0, h / ch, y - cy * h / ch - y0]])
        if k < .8: n = im.shape; im = cv2.resize(im, None, fx=k * 1.25, fy=k * 1.25, interpolation=cv2.INTER_AREA); M[0, 0] *= n[1] / im.shape[1]; M[1, 1] *= n[0] / im.shape[0]      # shrink cleanly first
        f = cv2.warpAffine(im, M, (x1 - x0, y1 - y0), flags=cv2.INTER_LANCZOS4 if k > 1 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        if k > 1.05: a = min(.45, (k - 1) * .5); f = cv2.addWeighted(f, 1 + a, cv2.GaussianBlur(f, (0, 0), min(2.4, .95 * k)), -a, 0)      # an enlarged picture gets its edges back
        out = dst.copy()
        if r <= .5 and w >= W - 1: out[y0:y1, x0:x1] = f; return out
        if shadow > 0:
            m = np.zeros((H // 8, W // 8), np.float32); a, b, c, d = [int(round(v / 8)) for v in (x, y + 14, x + w, y + h + 14)]; m[max(0, b):max(0, d), max(0, a):max(0, c)] = 1; m = cv2.resize(cv2.GaussianBlur(m, (0, 0), 3), (W, H)); X0, Y0, X1, Y1 = max(0, x0 - 80), max(0, y0 - 70), min(W, x1 + 80), min(H, y1 + 95)
            out[Y0:Y1, X0:X1] = (out[Y0:Y1, X0:X1] * (1 - .5 * shadow * m[Y0:Y1, X0:X1, None])).astype(np.uint8)
        o = out[y0:y1, x0:x1].astype(np.float32)
        if border > .3: m = corner(x - x0, y - y0, w, h, r, border, x1 - x0, y1 - y0); o = o * (1 - m) + 255 * m
        m = corner(x - x0, y - y0, w, h, r, 0, x1 - x0, y1 - y0); out[y0:y1, x0:x1] = (o * (1 - m) + f * m + .5).astype(np.uint8); return out
    def text(s, dst, rows, y, size, al=1., shadow=True):
        """rows of (word, colour, how visible), centred, from y down"""
        if al <= 0: return dst
        k = (tuple(tuple(r) for r in rows), round(y), size, shadow); hit = getattr(s, 'last', (None,))
        if hit[0] == k: _, y0, a, m, d = hit
        else:
            f = E.font(s.font, size); y0 = max(0, int(y - 40)); h = min(H - y0, int(len(rows) * size * 1.14 + 100)); im = Image.new('RGBA', (W, h), (0, 0, 0, 0)); D = ImageDraw.Draw(im); sp = D.textlength(' ', font=f)
            for i, r in enumerate(rows):
                x = (W - sum(D.textlength(w, font=f) for w, _, _ in r) - sp * (len(r) - 1)) / 2
                for w, c, v in r:
                    if v > 0: D.text((x, y - y0 + i * size * 1.14 + (1 - v) * 14), w, font=f, fill=tuple(c) + (int(255 * v),))
                    x += D.textlength(w, font=f) + sp
            a = np.asarray(im, np.float32); m = a[..., 3:] / 255; d = np.clip(.55 * cv2.GaussianBlur(a[..., 3], (0, 0), 12) / 255 + .35 * cv2.GaussianBlur(a[..., 3], (0, 0), 3) / 255, 0, .75)[..., None] if shadow else 0
            s.last = (k, y0, a, m, d)
        out = dst.copy(); o = out[y0:y0 + len(a)].astype(np.float32) * (1 - d * al); out[y0:y0 + len(a)] = (o * (1 - m * al) + a[..., :3] * m * al + .5).astype(np.uint8); return out
    # ---------- words
    def said(s, x):
        """the words of a part with their times on the final timeline"""
        o = []
        for w in s.p.words:
            t = s.fix.get(key(w['w']), w['w'])
            if not t: continue
            for q, a, b in x['seg']:
                m = w['a'] + min(.08, (w['b'] - w['a']) / 2)
                if a - .3 <= m < b and w['b'] > a + .04: o.append((t, max(q, q + w['a'] - a) - .03, q + min(w['b'], b) - a, key(t) in s.key)); break
        return o
    def width(s, ws, size): f = E.font(s.font, size); return f.getlength(' '.join(ws))
    def lines(s, ws, size, most, longest=99):
        L = [[]]
        for w in ws:
            if L[-1] and (s.width([q[0] for q in L[-1]] + [w[0]], size) > most or len(L[-1]) >= longest): L.append([])
            L[-1].append(w)
        return L
    def even(s, ws, size, most):
        """rows of about the same width, so no word is left alone on the last one"""
        L = s.lines(ws, size, most); n = len(L)
        for m in range(int(most), 200, -12):
            T = s.lines(ws, size, m)
            if len(T) > n or max(s.width([q[0] for q in l], size) for l in T) > most: break
            L = T
        return L
    def captions(s):
        G = []
        def group(ws, kind, cuts=()):
            P = [[]]; size, most = (88, 800) if kind == 'me' else (66, min(860, s.card[2] - 60))
            for w in ws:                                        # a phrase ends at a pause, a cut, a comma or a full stop
                q = P[-1]
                if q and (w[1] - q[-1][2] > .32 or q[-1][0][-1] in '.?!,;:' or any(q[-1][1] < c - .05 <= w[1] for c in cuts)): P.append([])
                P[-1].append(w)
            for q in P:                                         # long phrases in even parts, so no word is left alone
                for k in range(max(1, math.ceil(len(q) / 5)), len(q) + 1):
                    C = [list(v) for v in np.array_split(np.arange(len(q)), k)]
                    if all(len(s.lines([q[i] for i in c], size, most)) <= 2 for c in C): break
                else: C = [[i] for i in range(len(q))]
                for c in C if q else []: g = [q[i] for i in c]; g[-1] = (g[-1][0].rstrip(',;:'),) + g[-1][1:]; G.append((g, kind))
        for x in s.p.parts:
            if 'me' in x and not x.get('big'): group(s.said(x), 'me', [q for q, _, _ in x['seg'][1:]])
            elif 'clip' in x and s.p.cw: a, b = x['clip']; group([(s.fix.get(key(w['w']), w['w']), x['at'] + max(0, w['a'] - a) - .03, x['at'] + w['b'] - a, key(w['w']) in s.key) for w in s.p.cw if a - .05 <= w['a'] < b - .05], 'clip')
        o = []
        for i, (g, kind) in enumerate(G):
            x = s.p.part(g[0][1] + .04); nxt = G[i + 1][0][0][1] if i + 1 < len(G) else 1e9; o.append(dict(a=g[0][1], b=min(x['end'], nxt, g[-1][2] + 1.0), kind=kind, rows=s.even(g, 88 if kind == 'me' else 66, 800 if kind == 'me' else min(860, s.card[2] - 60))))
        return o
    def question(s, x):
        w = s.said(x)
        if not w: die('a "big" part has no words in it')
        w[0] = (w[0][0][:1].upper() + w[0][0][1:],) + w[0][1:]
        for z in (92, 80, 68, 58, 48):
            L = s.even(w, z, 880)
            if len(L) * z * 1.14 <= 330: return L, z
        die('a "big" part is one short question or sentence. Put the rest in a normal part')
    def headline(s, x): h = x.get('headline', s.p.p.get('headline', '')); return h if isinstance(h, str) else ''
    def top(s, o, x, al):
        h = s.headline(x)
        if not h or al <= 0: return o
        L = []; on = False
        for l in h.split('\n'):
            r = []
            for w in l.split():
                if w[0] == '*': on = True; w = w[1:]
                off = w.rstrip('.,?!').endswith('*'); w = w.replace('*', ''); r.append((w, s.accent if on else WHITE, 1)); on = on and not off
            if r: L.append(r)
        z = 84
        while z > 44 and (max(s.width([w for w, _, _ in r], z) for r in L) > 940 or len(L) * z * 1.14 > 215): z -= 4
        return s.text(o, L, 350 - len(L) * z * 1.14 - 18, z, al, False)
    # ---------- one frame
    def me(s, x, t):
        """the person full screen"""
        n, (q, a, b) = [(i, g) for i, g in enumerate(x['seg']) if g[0] <= t + 1e-6][-1]; z = (1.09 if n % 2 and s.p.p.get('zooms', True) else 1.0) + .012 * (t - q); fr = s.shot(s.p.p['me'], a + t - q); return fr, *s.crops(fr, s.p.p['me'], z)
    def frame(s, t):
        x = s.p.part(t); FULL = np.array([0, 0, W, H, 0.])
        if 'me' in x and not x.get('big'):
            fr, full, _ = s.me(x, t); o = s.place(s.page, fr, FULL, full)
        elif 'me' in x:
            fr, full, _ = s.me(x, t); L, z = s.big[id(x)]; a = ez((t - x['at']) / .55) if x['before'] else 1.; h, w = fr.shape[:2]; fx, fy, fh, _ = s.where(s.p.p['me']); ch = min(h, w / .75 * .944); cw = ch * .75; k = 1 + .01 * (t - x['at']); c = np.array([min(max(fx * w - cw / k / 2, 0), w - cw / k), min(max(fy * h - ch / k * .47, 0), h - ch / k), cw / k, ch / k]); box = np.array([80, 444, 920, 920 / .75, 44.])
            o = s.place(s.page, fr, FULL + (box - FULL) * a, full + (c - full) * a)
            o = s.text(o, [[(w, s.accent if e else WHITE, round(io((t - q) / .12), 2)) for w, q, _, e in r] for r in L], 404 - len(L) * z * 1.14, z, 1., False)
        else:
            u = t - x['at']; fr = s.shot(s.p.p['clip'], x['clip'][0] + u, 'clip'); k = fr.shape[1] / s.read(s.p.p['clip']).fr.shape[1]; o = s.place(s.page, fr, s.card, s.cut * k)
            opens = any(g['open'] for g in x['see']); shut = any(g['close'] for g in x['see'])
            o = s.top(o, x, (io((u - .15) / .35) if opens else 1.) * (1 - io((t - x['end'] + .45) / .2) if shut else 1.))
            o = s.caption(o, t, 'clip')                         # under the person's window, never over their face
            for g in x['see']:
                if not g['a'] - 1e-6 <= t < g['b'] + 1e-6: continue
                fr = s.shot(g['src'], g['into'] + t - g['a']); full, small = s.crops(fr, g['src']); away = np.array([0, H - s.win[1] + 40, 0, 0, 0]) if s.below else np.array([480 if s.win[0] > 540 else -480, 0, 0, 0, 0]); box, c, b = s.win, small, 1.
                if g['open'] and t < g['a'] + .6: a = ez((t - g['a']) / .55); box = FULL + (s.win - FULL) * a; c = full + (small - full) * a; b = a
                elif not g['open']: box = box + away * (1 - ez((t - g['a']) / .5))
                if g['close'] and t > g['b'] - .5: a = io((t - g['b'] + .5) / .5); box = box + (FULL - box) * a; c = c + (full - c) * a; b = min(b, 1 - a)
                elif not g['close'] and g['b'] < x['end'] - .05: box = box + away * io((t - g['b'] + .4) / .4)
                o = s.place(o, fr, box, c, 6 * b, b)
        return s.caption(o, t, 'me')
    def caption(s, o, t, kind):
        c = [c for c in s.rows if c['kind'] == kind and c['a'] <= t < c['b']]
        if c:
            c = c[-1]; n = len(c['rows']); y = s.p.p.get('caption_y'); d = s.where(s.p.p['me'])[3] * H if c['kind'] == 'me' else 0; size = 88 if c['kind'] == 'me' else 66
            y = y * H if y and c['kind'] == 'me' else min(1500, max(1440, d + 70)) if c['kind'] == 'me' else s.clip_y
            o = s.text(o, [[(w, s.accent if e else WHITE, round(io((t - q) / .1), 2)) for w, q, _, e in r] for r in c['rows']], y - (n - 1) * size * .5, size)
        return o
@functools.lru_cache(maxsize=12)
def _corner(x, y, w, h, r, e, cw, ch):
    m = np.zeros((ch, cw), np.uint8); X0, Y0, X1, Y1 = x - e * 16, y - e * 16, x + w + e * 16, y + h + e * 16; R = r + e * 16
    for a, b, c, d in ((X0 + R, Y0, X1 - R, Y1), (X0, Y0 + R, X1, Y1 - R)): cv2.fillConvexPoly(m, np.array([[a, b], [c, b], [c, d], [a, d]], np.int32), 255, cv2.LINE_AA, 4)
    for c in ((X0 + R, Y0 + R), (X1 - R, Y0 + R), (X0 + R, Y1 - R), (X1 - R, Y1 - R)): cv2.circle(m, (int(c[0]), int(c[1])), int(R), 255, -1, cv2.LINE_AA, 4)
    return m.astype(np.float32)[..., None] / 255
def corner(x, y, w, h, r, e, cw, ch): return _corner(*[int(round(v * 16)) for v in (x, y, w, h, r)], round(e, 1), cw, ch)

# ---------- sound
def loud(x):
    """how loud speech is, the way the apps measure it"""
    e = subprocess.run([E.FF, '-hide_banner', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', 'ebur128', '-f', 'null', '-'], input=x.astype(np.float32).tobytes(), capture_output=True).stderr.decode(errors='replace')
    try: v = float(e.rsplit('I:', 1)[1].split()[0])
    except (IndexError, ValueError): return None
    return v if v > -65 else None
def cleaned(path):
    """the voice: rumble and hiss down, quiet words up"""
    x = E.audio(path); v = loud(x)
    if v is None: die('the recording of the person has no speech in it')
    r = subprocess.run([E.FF, '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', f'volume={-19 - v:.1f}dB,highpass=f=80,afftdn=nr=10:nf=-48,equalizer=f=250:t=q:w=1:g=-1.5,equalizer=f=3500:t=q:w=1:g=2,acompressor=threshold=-20dB:ratio=3:attack=8:release=120:makeup=1.6,alimiter=limit=0.8:level=false', '-ar', str(SR), '-ac', '1', '-f', 'f32le', '-'], input=x.tobytes(), capture_output=True)
    if r.returncode: die('could not clean the voice: ' + r.stderr.decode(errors='replace')[-300:])
    return level_with(x, np.frombuffer(r.stdout, np.float32))
def level_with(x, y):
    """the cleaning filters answer a little late (about 35 ms): find out how much and take it away, so the voice stays on the lips"""
    n = min(len(x), len(y), 40 * SR); m = 1 << int(np.ceil(np.log2(2 * n))); q = np.fft.irfft(np.fft.rfft(y[:n], m) * np.conj(np.fft.rfft(x[:n], m)), m); d = int(np.argmax(np.abs(q[:SR // 5])))
    return np.concatenate([y[d:], np.zeros(d, np.float32)]).astype(np.float32)
def mix(p, out):
    N = int(round(p.dur * SR)); y = np.zeros(N, np.float32); v = cleaned(p.f(p.p['me'])); c = E.audio(p.f(p.p['clip']))
    def put(x, at, g, fi=.012, fo=.012):
        x = x.copy() * g; a, b = min(int(fi * SR), len(x) // 2), min(int(fo * SR), len(x) // 2)
        if a: x[:a] *= np.linspace(0, 1, a)
        if b: x[-b:] *= np.linspace(1, 0, b)
        i = max(0, int(round(at * SR))); x = x[:N - i]; y[i:i + len(x)] += x
    M = [v[int(a * SR):int(b * SR)] for x in p.parts if 'me' in x for _, a, b in x['seg']]; C = [c[int(x['clip'][0] * SR):int((x['clip'][0] + x['len']) * SR)] for x in p.parts if 'clip' in x]
    g = {}
    for k, L in (('me', M), ('clip', C)): l = loud(np.concatenate(L)) if L else None; g[k] = 10 ** ((-15 - l) / 20) if l is not None else 0
    for x in p.parts:
        if 'me' in x:
            for q, a, b in x['seg']: put(v[int(a * SR):int(b * SR)], q, g['me'])
        elif g['clip']: put(C.pop(0), x['at'], g['clip'], .004, .1)
    if p.p.get('whoosh', True):
        w = E.SFX.whoosh().astype(np.float32)
        for x in p.parts:
            if x['before'] and x.get('big'): put(w, x['at'] - .12, .09)
            for s in x['see']: put(w, s['a'] - .15, .1 if s['open'] else .07); put(w, s['b'] - .42, .1 if s['close'] else .05)
    r = subprocess.run([E.FF, '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', 'volume=0.7dB,alimiter=limit=0.84:level=false', '-ac', '2', out], input=y.tobytes(), capture_output=True)
    if r.returncode: die('could not write the sound')

# ---------- commands
def quiet(path):
    """stretches where somebody speaks, in seconds, from the sound itself (speech models are often half a second off after a pause)"""
    x = E.audio(path, 16000); n = 320; x = x[:len(x) // n * n].reshape(-1, n); d = 20 * np.log10(np.sqrt((x ** 2).mean(1)) + 1e-7); lo, hi = np.percentile(d, [10, 90]); on = d > max(lo + min(16, (hi - lo) * .45), hi - 32); o = []
    for i, v in enumerate(on):
        if not v: continue
        a, b = i * .02, i * .02 + .02
        if o and a - o[-1][1] < .2: o[-1][1] = b
        else: o.append([a, b])
    return [v for v in o if v[1] - v[0] > .07]
def cmd_draft(o):
    Q = E.load(o.words); drop = set()
    for r in (o.drop or '').split(','):
        if r: a, _, b = r.partition('-'); drop |= set(range(int(a), int(b or a) + 1))
    for f in (o.me, o.clip): E.warn_quality(f)
    S = quiet(o.me); D = E.meta(o.me)['dur']; T = []; seg = []; home = []
    if not S: die('no speech found in the recording')
    for a, b in S:                                              # pieces of speech with only short breaths in them
        if T and a - T[-1][1] <= o.pause: T[-1][1] = b
        else: T.append([a, b])
    for i, w in enumerate(Q):                                   # each word belongs to the piece it is mostly in, and starts no earlier than its sound
        k = max(range(home[-1] if home else 0, len(T)), key=lambda k: min(w['b'], T[k][1]) - max(w['a'], T[k][0])); a, b = T[k]; n = Q[i + 1]['a'] if i + 1 < len(Q) else 1e9
        if k + 1 < len(T) and b - w['a'] < .22 and w['b'] - b > .15 and T[k + 1][0] + .05 < n: k += 1; a, b = T[k]      # written down before the pause, said after it
        home.append(k)
        if w['a'] < a: w['a'] = round(a, 3); w['b'] = max(w['b'], round(a + .1, 3))
    json.dump(Q, open(o.words, 'w', encoding='utf8'), ensure_ascii=False, indent=0)
    keep = [i for i in range(len(Q)) if i not in drop]
    for i in keep:
        a, b = T[home[i]]; first, last = i == 0 or home[i - 1] != home[i], i + 1 == len(Q) or home[i + 1] != home[i]; lo, hi = a if first else Q[i]['a'], b if last else Q[i]['b']
        if seg and seg[-1][2] == i - 1 and not first: seg[-1][1] = hi; seg[-1][2] = i
        else: seg.append([lo, hi, i, i])
    if not seg: die('no words left')
    gaps = [(seg[k + 1][0] - seg[k][1], k) for k in range(len(seg) - 1)]
    if o.split is not None: k = next((k for k in range(len(seg)) if seg[k][3] >= o.split), None)
    else: k = max(gaps)[1] + 1 if gaps and max(gaps)[0] > 1.2 else None
    if k is None or k == 0: die('no long pause found between the introduction and the opinion. Say which word number starts the opinion: --split 19')
    pad = lambda i: [round(max(0, seg[i][0] - .06, (seg[i - 1][1] + .02 if i else 0)), 2), round(min(D - .05, seg[i][1] + .12, (seg[i + 1][0] - .02 if i + 1 < len(seg) else D)), 2)]
    A = [pad(i) for i in range(k)]; B = [pad(i) for i in range(k, len(seg))]; L = E.meta(o.clip)['dur'] - .05; still = seg[k][0] - seg[k - 1][1]; side = []
    if o.listen: side = [{'in': 0, 'src': o.listen, 'at': 0}]
    elif still > 1.2:
        a = A[-1][1]; side.append({'in': a, 'at': 0, 'for': round(min(3.8, still - .35), 2)})
        if L > 9 and still > 1.4: d = round(min(2.2, still - .3), 2); side.append({'in': round(B[0][0] - d, 2), 'at': -d})
    if L <= 9: side = side[:1]
    parts = [{'me': A}, {'clip': [0, round(L, 2)], 'beside': side}, {'me': B}]; c = len(seg) - 1; txt = lambda c: ' '.join(Q[i]['w'] for i in keep if i >= seg[c][3])
    while c > k and seg[c][0] - seg[c - 1][1] < .55 and Q[seg[c - 1][2]]['w'][-1] not in '.?!': c -= 1
    if c > k and len(txt(c)) < 70 and len(txt(c).split()) > 2: parts[2]['me'] = B[:c - k]; parts.append({'me': B[c - k:], 'big': True})
    base = os.path.dirname(os.path.abspath(o.out)); rel = lambda p: os.path.relpath(os.path.abspath(p), base).replace('\\', '/')
    for s in side:
        if 'src' in s: s['src'] = rel(s['src'])
    m = E.meta(o.me); f = m['fps']; R = E.Reader(o.me, None); C = E.suggest_colour([R.at(t).copy() for t in np.linspace(.3, D - .3, 6)]); C = {a: round(b / 2, 3) for a, b in C.items() if abs(b) > .02}
    plan = dict(me=rel(o.me), clip=rel(o.clip), words=rel(o.words), fps=min((24, 25, 30), key=lambda v: abs(v - (f / 2 if f > 45 else f))), headline='Watch this, then\nhear *my opinion*', key=[], fix={}, crop=[0, 0, 0, 0], colour={'me': C, 'clip': {}}, parts=parts)
    if os.path.exists(o.out) and not o.force: die(f'{o.out} exists. Use --force to start it over.')
    json.dump(plan, open(o.out, 'w', encoding='utf8'), ensure_ascii=False, indent=1); p = Plan(o.out); print(f'{o.out}: {p.dur:.1f} s')
    for x in p.parts: print(f"{x['at']:6.1f}  " + ('clip' + (f", you beside it at " + ' and '.join(f"{g['a']:.1f}-{g['b']:.1f}" for g in x['see']) if x['see'] else '') if 'clip' in x else ('BIG  ' if x.get('big') else 'you  ') + ' '.join(w['w'] for w in Q if any(a <= w['a'] + .04 < b for _, a, b in x['seg']))))
    if still <= 1.2 and not o.listen: print('no silent stretch: the person cannot be shown watching. A recording of them watching (--listen) fixes that')
    print('Now look at both videos and set clip end, crop, headline and key: references/react.md')
def cmd_preview(o):
    p = Plan(o.plan); A = Artist(p); out = o.out or os.path.join(p.dir, 'preview'); os.makedirs(out, exist_ok=True)
    T = [float(v) for v in o.at.split(',')] if o.at else list(np.arange(.5, p.dur, o.every)) if o.every else sorted({round(t, 2) for x in p.parts for t in (x['at'] + .25, (x['at'] + x['end']) / 2, x['end'] - .2)} | {round(g[k] + d, 2) for x in p.parts for g in x['see'] for k, d in (('a', 1.2), ('b', -.8))}); I = []
    if not o.at and not o.every: T = [t for i, t in enumerate(T) if not i or t - T[i - 1] > .3]
    for t in T:
        if not 0 <= t < p.dur: continue
        f = A.frame(round(t * p.fps) / p.fps); cv2.imwrite(os.path.join(out, f'{t:06.2f}.jpg'), f[..., ::-1], [1, 92]); s = cv2.resize(f, (270, 480), interpolation=cv2.INTER_AREA); cv2.putText(s, f'{t:.2f}', (8, 24), 0, .6, (0, 0, 0), 4); cv2.putText(s, f'{t:.2f}', (8, 24), 0, .6, (255, 255, 0), 1); I.append(s)
    if not I: die('no moment of the video to show')
    I += [I[0] * 0] * (-len(I) % 7 if len(I) > 7 else 0); n = min(7, len(I)); cv2.imwrite(os.path.join(out, 'sheet.jpg'), np.vstack([np.hstack(I[k:k + n]) for k in range(0, len(I), n)])[..., ::-1], [1, 90]); print(f"{len(T)} stills -> {os.path.join(out, 'sheet.jpg')}")
def cmd_render(o):
    p = Plan(o.plan)
    if o.piece:
        cv2.setNumThreads(1); a, b = map(int, o.piece.split('-')); A = Artist(p); tmp = o.out + '.part.mp4'
        e = subprocess.Popen([E.FF, '-hide_banner', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(p.fps), '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:v', 'libx264', '-threads', '2', '-preset', 'medium', '-crf', '13', tmp], stdin=subprocess.PIPE)
        for i in range(a, b): e.stdin.write(A.frame(i / p.fps).tobytes())
        e.stdin.close()
        if e.wait(): die('a piece of the video could not be written')
        os.replace(tmp, o.out); return
    t0 = time.time(); d = os.path.splitext(o.out)[0] + '.pieces'; os.makedirs(d, exist_ok=True); n = int(round(p.dur * p.fps)); step = int(3 * p.fps); P = [(a, min(n, a + step)) for a in range(0, n, step)]
    F = [p.f(v) for v in [p.p['me'], p.p['clip'], p.p['words'], p.p.get('clip_words')] + [g['src'] for x in p.parts for g in x['see']] if v] + sorted(glob.glob(os.path.join(E.HERE, '*.py')))
    k = hashlib.sha1(json.dumps([p.p, [os.path.getmtime(f) for f in F]], sort_keys=True).encode()).hexdigest(); kf = os.path.join(d, 'key'); name = lambda i: os.path.join(d, f'{i:04d}.mp4')
    if not (os.path.exists(kf) and open(kf).read() == k):
        for f in glob.glob(os.path.join(d, '*.mp4')): os.remove(f)
        open(kf, 'w').write(k)
    A = Artist(p)                                              # converts HDR, follows the face: once, before the work is shared out
    if p.p.get('colour', {}).get('me', {}).get('face') and hasattr(cv2, 'FaceDetectorYN'):
        for src, a, b in [(p.p['me'], a, b) for x in p.parts if 'me' in x for _, a, b in x['seg']] + [(g['src'], g['into'], g['into'] + g['b'] - g['a']) for x in p.parts for g in x['see']]:
            T = A.track(src)
            for b_ in range(int(a / T.S), int(b / T.S) + 1):
                T.block(b_)
                if o.seconds and time.time() - t0 > o.seconds: print('NOT FINISHED (0%). Run the same command again to carry on.'); return
            A.tone(src, p.p['colour']['me'].get('haze', 0))
    todo = [i for i in range(len(P)) if not os.path.exists(name(i))]; live = []; env = dict(os.environ, OMP_NUM_THREADS='1'); jobs = o.jobs or E.room(); print(f'{p.dur:.0f} s of video in {len(P)} pieces, {jobs} at a time' + (f', {len(P) - len(todo)} already done' if len(todo) < len(P) else ''), flush=True); late = lambda: o.seconds and time.time() - t0 > o.seconds
    try:
        while live or (todo and not late()):
            while todo and len(live) < jobs and not late(): i = todo.pop(0); live.append((subprocess.Popen([sys.executable, os.path.abspath(__file__), 'render', o.plan, '--out', name(i), '--piece', f'{P[i][0]}-{P[i][1]}'], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE), i))
            for w in live[:]:
                if w[0].poll() is None: continue
                live.remove(w)
                if w[0].returncode: die(w[0].stderr.read().decode(errors='replace').strip()[-600:] or 'a piece of the video failed')
                print(f'  {sum(os.path.exists(name(i)) for i in range(len(P))) / len(P):.0%}', flush=True)
            time.sleep(.1)
    finally:
        for w in live: w[0].kill()
    if todo: print(f'NOT FINISHED ({1 - len(todo) / len(P):.0%}). Run the same command again to carry on.'); return
    wav, lst = os.path.join(d, 'mix.wav'), os.path.join(d, 'list.txt'); mix(p, wav); open(lst, 'w').write(''.join(f"file '{i:04d}.mp4'\n" for i in range(len(P))))
    E.run(['-v', 'error', '-f', 'concat', '-safe', 0, '-i', lst, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', o.out])
    for f in [name(i) for i in range(len(P))] + [wav, lst, kf]: os.remove(f)
    try: os.rmdir(d)
    except OSError: pass
    print(f'{o.out}: {p.dur:.1f} s, {W}x{H}, {p.fps} fps, made in {time.time() - t0:.0f} s')

if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf8')
    P = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); S = P.add_subparsers(dest='cmd', required=True)
    q = S.add_parser('draft'); q.add_argument('words'); q.add_argument('--me', required=True); q.add_argument('--clip', required=True); q.add_argument('--out', default='react.json'); q.add_argument('--split', type=int, help='number of the word where the opinion starts'); q.add_argument('--drop', help='word numbers to leave out'); q.add_argument('--listen', help='a recording of the person watching the clip'); q.add_argument('--pause', type=float, default=.5, help='longest pause to keep'); q.add_argument('--force', action='store_true')
    q = S.add_parser('preview'); q.add_argument('plan'); q.add_argument('--at'); q.add_argument('--every', type=float); q.add_argument('--out')
    q = S.add_parser('render'); q.add_argument('plan'); q.add_argument('--out', required=True); q.add_argument('--seconds', type=float); q.add_argument('--jobs', type=int); q.add_argument('--piece')
    o = P.parse_args(); E.PATIENCE = getattr(o, 'seconds', None); globals()['cmd_' + o.cmd](o)
