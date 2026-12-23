"""The bigger moves: words that build into a cluster as they are said, pages, marks drawn by hand, badges, light leaks, the wall of clips.
reel.py hands its own helpers over in `bind`."""
import difflib, math, re
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFilter
H = {}
def bind(**k): H.update(k)
def die(m): H['die'](m)
STOP = set("a an the and or but so if of to in on at by for from with as is am are was were be been being it its i im ive ill you your youre he she we they them his her our their this that these those there here not no do does did dont can could would should will just very really have has had get got go what when where who why how than then too also into about up out all any some more most only because cant wont isnt arent didnt doesnt wasnt going over let take takes make makes like know think say said says see need want wants tell being doing done them okay yeah well still even much many every same such thing things while after before again always never here".split())
bare = lambda w: re.sub(r"[^\w$£€%]+", '', w).lower()

# ---------- moments: which words, in which rows
def rows_of(words, key, small_chars):
    """[{t,a}] + set of key words -> rows [(is_key, [word])]: each big word on its own row, small words around it"""
    rows = []
    for w in words:
        k = bare(w['t']) in key
        if not rows or rows[-1][0] != k or (not k and len(' '.join(x['t'] for x in rows[-1][1])) + 1 + len(w['t']) > small_chars): rows.append((k, []))
        rows[-1][1].append(w)
    return rows
def pick_key(ws, em):
    hit = {bare(w['t']) for w in ws} & em
    if hit: return hit
    c = [w for w in ws if bare(w['t']) not in STOP and len(bare(w['t'])) > 3]
    return {bare(max(c, key=lambda w: (len(bare(w['t'])) + .1 * ws.index(w)))['t'])} if c and len(ws) > 2 else set()
def written(text, said, t0):
    """text with *big words* and line breaks, timed on the words that were really said"""
    rows = []; flat = []
    for line in text.split('\n'):
        for i, part in enumerate(line.split('*')):
            if part.strip(): r = (i % 2 == 1, [dict(t=w, a=None) for w in part.split()]); rows.append(r); flat += r[1]
    for m in difflib.SequenceMatcher(None, [bare(w['t']) for w in flat], [bare(w['w']) for w in said], autojunk=False).get_matching_blocks():
        for i in range(m.size): flat[m.a + i]['a'] = said[m.b + i]['a']
    last = None
    for i, w in enumerate(flat):                          # words nobody said follow the ones before them
        if w['a'] is None: w['a'] = t0 if last is None else last + .09
        w['a'] = max(w['a'], t0); last = w['a']
    return rows
def build(plan):
    """-> list of moments, and the words they take away from the captions"""
    c = plan.st.get('moment'); out = []; used = set()
    P = sorted(plan.p.get('moments', []), key=lambda m: m['at'])
    if P and not c: die("this style has no 'moment' settings, so it cannot use moments")
    fix = lambda w: plan.spell(w)
    for i, m in enumerate(P):
        to = m.get('to') or min([plan.shot(m['at'])['end']] + [n['at'] for n in P[i + 1:] if n['at'] > m['at']])
        said = [w for w in plan.words if m['at'] - .06 <= w['a'] < to - .02]; used |= {id(w) for w in said} if m.get('takes', True) else set()
        if 'text' in m: rows = written(m['text'], said, m['at'])
        else:
            ws = [dict(t=fix(w), a=w['a']) for w in said]; ws = [w for w in ws if w['t']]
            if not ws: die(f"moment at {m['at']}: nothing is said there. Give it a text")
            rows = [(False, ws)] if m.get('look') == 'paragraph' else rows_of(ws, {bare(k) for k in m.get('key', [])} or pick_key(ws, plan.em), c.get('small_chars', 18))
        out.append(dict(m, to=to, rows=rows))
    if c and c.get('every') and plan.p.get('captions', True):
        cuts = [x['at'] for x in plan.shots]; cur = []; L = []
        for w in plan.words:
            if id(w) in used:
                if cur: L.append(cur); cur = []
                continue
            t = fix(w)
            if not t: continue
            if cur and (len(cur) >= c.get('max_words', 6) or w['a'] - cur[-1]['b'] > .45 or any(cur[0]['a'] + .12 < k <= w['a'] + .05 for k in cuts)): L.append(cur); cur = []
            cur.append(dict(t=t, a=w['a'], b=w['b']))
            if re.search(r'[.?!;:]$', w['w']) or (w['w'].endswith(',') and len(cur) > 2): L.append(cur); cur = []
        if cur: L.append(cur)
        for i, g in enumerate(L):
            n = min([L[i + 1][0]['a']] if i + 1 < len(L) else [plan.dur]); n = min([n] + [m['at'] for m in out if m['at'] > g[0]['a'] and 'rows' in m and not m.get('auto')]); b = g[-1]['b']; to = n if n - b < c.get('hold', .6) else b + .3
            to = min([to] + [k for k in cuts if k > g[0]['a'] + .2 and k >= b - .1]); x = plan.shot(g[0]['a'] + .06)
            if x.get('captions', 'card' not in x or x['card'] in ('blank', 'wall')) is False: continue
            q = dict(at=g[0]['a'], to=to, rows=rows_of(g, pick_key(g, plan.em), c.get('small_chars', 18)), auto=True)
            q.update({k[8:]: x[k] for k in ('caption_x', 'caption_y') if k in x}); out.append(q)
    return out, used

def sprite(t, f, tr, col, shadow, glow):
    """one word as a small picture -> (ink mask, under-picture or None, left pad, baseline)"""
    z = f.size; pad = int(z * .45) + 4; w = int(H['text_width'](t, f, tr)) + 2 * pad; h = int(z * 1.5) + 2 * pad; base = pad + int(z * 1.02)
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); H['draw_text'](ImageDraw.Draw(im), pad, base, t, f, tr, (255, 255, 255, 255)); ink = im.getchannel('A'); under = None
    for s in ([dict(glow, y=0)] if glow else []) + ([shadow] if shadow else []):
        a = Image.new('L', (w, h), 0); a.paste(ink, (0, round(s.get('y', .03) * z))); a = np.asarray(a.filter(ImageFilter.GaussianBlur(max(.1, s.get('blur', .1) * z)))).astype(np.float32) / 255 * s.get('opacity', .5) * 1.4
        a = np.minimum(a, 1)[..., None]; c = np.array(H['rgb'](s.get('color', '#000000')), np.float32) * a; under = (c, a) if under is None else (c + under[0] * (1 - a), a + under[1] * (1 - a))
    return np.asarray(ink).astype(np.float32) / 255, under, pad, base
def lay_out(R, m, light):
    """places every word once; everything after this is only drawing"""
    c = R.st['moment']; look = m.get('look'); u = R.u; W, Hh = R.W, R.H
    sm = dict(c['small']); key = dict(c['key'])
    if look and look not in ('paragraph',):
        if look not in c.get('looks', {}): die(f"moment at {m['at']}: this style's looks are " + ', '.join(['paragraph', *c.get('looks', {})]))
        v = c['looks'][look]; key.update(v.get('key', {k: x for k, x in v.items() if k != 'small'})); sm.update(v.get('small', {}))
    if light: sm.update(c.get('on_light', {}).get('small', {})); key.update(c.get('on_light', {}).get('key', {}))
    for k in ('color', 'font', 'size', 'fill', 'box'):
        if k in m: key[k] = m[k]
    if 'small_color' in m: sm['color'] = m['small_color']
    if 'small_size' in m: sm['size'] = m['small_size']
    rows = m['rows']; para = look == 'paragraph'
    if para:
        sm.update(c.get('paragraph', {})); f = H['font'](sm['font'], sm['size'] * u); mx = m.get('width', .78) * W; flat = [(k, w) for k, r in rows for w in r]; rows = [(False, [])]; wd = 0
        em = {bare(k) for k in m.get('key', [])} | R.p.em
        for k, w in flat:
            tw = H['text_width'](w['t'], f, sm['tracking']) + f.size * .26
            if wd + tw > mx and rows[-1][1]: rows.append((False, [])); wd = 0
            rows[-1][1].append(dict(w, em=k or bare(w['t']) in em)); wd += tw
    fonts = lambda k: H['font']((key if k else sm)['font'], (key if k else sm)['size'] * u)
    gap = lambda k: (key if k else sm)['size'] * u * (key if k else sm).get('space', .24)
    cased = lambda t, k: {'upper': t.upper(), 'lower': t.lower() if t not in R.p.keeps else t}.get((key if k else sm).get('case'), t)
    rows = [(k, [dict(w, t=cased(w['t'], k)) for w in r]) for k, r in rows]
    wide = lambda k, r, z=1: sum(H['text_width'](w['t'], fonts(k), (key if k else sm)['tracking']) for w in r) + gap(k) * (len(r) - 1)
    big = [wide(k, r) for k, r in rows if k]; lim = m.get('width', c.get('max_w', .86)) * W
    if big and max(big) > lim: key['size'] *= lim / max(big)
    small_ = [wide(k, r) for k, r in rows if not k]
    if small_ and max(small_) > lim: sm['size'] *= lim / max(small_)
    ws = [wide(k, r) for k, r in rows]; full = max(ws); cx, cy = m.get('x', c.get('x', .5)) * W, m.get('y', c['y']) * Hh; al = m.get('align', 'left' if para else c.get('align', 'stagger')); st = c.get('stagger', [.12, .8]); seen = False
    y = 0; ys = []; prev = None
    for k, r in rows:                                     # rows sit close: the small line touches the top of the big one
        z = (key if k else sm)['size'] * u; tall = k and (key.get('case') == 'upper' or all(w['t'] == w['t'].upper() for w in r))
        lead = (key if k else sm).get('leading', (1.12 if key.get('box') else .84) if k else 1.0) * (sm.get('para_leading', 1.28) if para else 1)
        y += z * lead * (.93 if tall else 1) + (.2 * key['size'] * u if prev and not k and any(ch in 'gjpqy' for w in prev for ch in w['t']) and key.get('case') != 'upper' else 0); ys.append(y); prev = r if k else None
    top = cy - (y + (key if rows[0][0] else sm)['size'] * u * .25) / 2; out = []; n = 0
    for (k, r), w_, yy in zip(rows, ws, ys):
        s = key if k else sm; f = fonts(k); seen = seen or k; slack = full - w_
        x = cx - full / 2 + (slack / 2 if al == 'center' else 0 if al == 'left' else slack * (st[1] if seen and not k else st[0]))
        if al == 'left' and 'x' in m: x = cx
        for w in r:
            col = s['color'] if not w.get('em') else c.get('paragraph', {}).get('key_color', key['color'])
            ink, under, pad, base = sprite(w['t'], f, s['tracking'], col, s.get('shadow'), s.get('glow'))
            out.append(dict(a=w['a'], n=n, k=k, x=x, y=top + yy, ink=ink, under=under, pad=pad, base=base, col=np.array(H['rgb'](col), np.float32), fill=s.get('fill'), z=f.size, w=H['text_width'](w['t'], f, s['tracking']), box=s.get('box'), t=w['t'], s=s)); n += 1
            x += H['text_width'](w['t'], f, s['tracking']) + gap(k)
    return out
def blend(fr, x, y, col, a, mask=None):
    """premultiplied colour and alpha, clipped to the frame"""
    h, w = a.shape[:2]; x, y = int(round(x)), int(round(y)); x0, y0, x1, y1 = max(0, x), max(0, y), min(fr.shape[1], x + w), min(fr.shape[0], y + h)
    if x1 <= x0 or y1 <= y0: return
    c, al = col[y0 - y:y1 - y, x0 - x:x1 - x], a[y0 - y:y1 - y, x0 - x:x1 - x]
    if mask is not None: k = 1 - mask[y0:y1, x0:x1][..., None]; c = c * k; al = al * k
    r = fr[y0:y1, x0:x1]; fr[y0:y1, x0:x1] = np.clip(r * (1 - al) + c + .5, 0, 255).astype(np.uint8)
def metal(cols, h, w, x, t):
    """a slow sheen: colours travel across the letters"""
    C = np.array([H['rgb'](c) for c in cols] + [H['rgb'](cols[0])], np.float32); yy, xx = np.mgrid[0:h, 0:w]; p = ((xx + x + yy * .5) / 430. - t * .28) % 1 * (len(cols)); i = p.astype(int) % len(cols); f = (p - np.floor(p))[..., None]; f = f * f * (3 - 2 * f); return C[i] * (1 - f) + C[i + 1] * f
def draw_moment(R, fr, m, t, mask):
    c = R.st['moment']; k = ('m', id(m))
    if k not in R.cache:
        x = R.p.shot(m['at'] + .05); cy = m.get('y', c['y']); a = R.raw[int(max(0, cy - .07) * R.H):int((cy + .07) * R.H), int(.2 * R.W):int(.8 * R.W)]
        W_ = R.cache[k] = lay_out(R, m, m.get('light', bool(c.get('on_light')) and a.size > 0 and (a.min(2) > 170).mean() > .7))
        a, b = min(w['y'] - w['z'] * .8 for w in W_) / R.H, max(w['y'] + w['z'] * .12 for w in W_) / R.H
        if 'y' not in m and 'card' not in x:                 # finds its own place: off the face, or tucked behind the head
            y = H['clear_of_face'](R.faces(x, m['at'], min(m['to'], x['end'])), (a + b) / 2, (b - a) / 2, m.get('behind')); d = y - (a + b) / 2; a += d; b += d
            for w in W_: w['y'] += d * R.H
        R.cache[('span', id(m))] = (a, b)
    q = m['to'] - t; out = m.get('out', c.get('out', 'cut')); off = 0; ok = 1
    if out == 'fade': ok = min(1, max(0, q / .2))
    elif out == 'whip' and q < .16: off = -(1 - q / .16) ** 2 * R.W * 1.1
    elif out not in ('cut', 'whip'): die(f"moment at {m['at']}: out is cut, fade or whip")
    for w in R.cache[k]:
        e = t - w['a'] + 1e-6
        if e < 0: continue
        how = m.get('in', c.get('key_in' if w['k'] else 'in', 'fade')); L = c.get('in_s', .14) * (1.5 if w['k'] else 1); g = min(1, (e + 1 / R.p.fps) / L); s = 1 - (1 - g) ** 3; op, dy, dx, sc, ink, wipe = min(1, g * 1.15), 0, 0, 1, w['ink'], None; under = w['under']
        if how == 'cut': op = 1
        elif how == 'rise': dy = (1 - s) * .35 * w['z']
        elif how == 'drop': dy = -(1 - s) * (.55 if w['k'] else .7) * w['z']
        elif how == 'pop': sc = .72 + .28 * s if g < 1 else 1
        elif how == 'wipe': wipe = s; op = 1
        elif how == 'flicker':                             # the word tries on a few fonts, then settles
            F = c.get('flicker', []); i = int(e / .1); op = 1
            if w['k'] and F and i < len(F):
                kk = (k, w['n'], i)
                if kk not in R.cache:
                    f = H['font'](F[i], w['z']); f = H['font'](F[i], w['z'] * min(1.05, w['w'] / max(1, H['text_width'](w['t'], f, 0)))); R.cache[kk] = sprite(w['t'], f, 0, None, w['s'].get('shadow'), w['s'].get('glow')) + (H['text_width'](w['t'], f, 0),)
                ink, under, pad, base, tw = R.cache[kk]; w = dict(w, pad=pad, base=base, x=w['x'] + (w['w'] - tw) / 2)
        elif how != 'fade': die(f"moment at {m['at']}: in is cut, fade, rise, drop, pop, wipe or flicker")
        op *= ok; x, y = w['x'] - w['pad'] + dx + off, w['y'] - w['base'] + dy; b = w['box']
        if b:                                             # the strip runs in behind the word
            p = min(1, max(0, (e - b.get('delay', .06)) / .26)); p = 1 - (1 - p) ** 3; q_ = b.get('pad', .1) * w['z']; bw = int((w['w'] + 2 * q_) * p); bh = int(w['z'] * b.get('h', .98))
            if bw > 2:
                bx = w['x'] - q_ + off + ((w['w'] + 2 * q_) - bw if b.get('from') == 'right' else 0); M = Image.new('L', (bw, bh), 0); ImageDraw.Draw(M).rounded_rectangle([0, 0, bw - 1, bh - 1], b.get('radius', 0) * w['z'], fill=255); A = np.asarray(M).astype(np.float32)[..., None] / 255 * op; blend(fr, bx, w['y'] - w['z'] * b.get('up', .84), A * np.array(H['rgb'](b['color']), np.float32), A, mask)
        a = ink[..., None] * op; col = a * (metal(w['fill'], *ink.shape, x, t) if w['fill'] else w['col'])
        if under is not None: uc, ua = under; col = uc * op * (1 - a) + col; a = ua * op * (1 - a) + a
        if wipe is not None: n = int(a.shape[1] * wipe); a = a[:, :n]; col = col[:, :n]
        if sc != 1: h2, w2 = max(1, int(a.shape[0] * sc)), max(1, int(a.shape[1] * sc)); y += (a.shape[0] - h2) / 2; x += (a.shape[1] - w2) / 2; a = cv2.resize(a, (w2, h2))[..., None]; col = cv2.resize(col, (w2, h2))
        if off: n = int(min(R.W * .4, abs(off) * .5)) | 1; a = cv2.blur(a, (n, 1))[..., None]; col = cv2.blur(col, (n, 1))
        if a.shape[1]:
            hide = mask if w['k'] or not any(v['k'] and v['y'] < w['y'] for v in R.cache[k]) else None      # a small line under the big word stays in front
            if hide is not None and w['k'] and g >= 1:         # how much of the big word can still be read?
                x0, y0 = int(max(0, x)), int(max(0, y)); z = hide[y0:y0 + a.shape[0], x0:x0 + a.shape[1]]; v = a[:z.shape[0], :z.shape[1], 0]; h = float((v * z).sum() / max(1, v.sum()))
                if h > R.hidden.get(id(m), (0,))[0]: R.hidden[id(m)] = (h, m['at'], w['t'], t)
            blend(fr, x, y, col, a, hide)
    return fr

# ---------- pages
def page(R, x):
    """a page to put words, photos and screens on: plain, grid, paper, spot (light in the middle)"""
    k = ('page', id(x))
    if k in R.cache: return R.cache[k].copy()
    W, Hh = R.W, R.H; kind = x.get('pattern', 'plain'); col = x.get('color', {'grid': '#F4F5F7', 'paper': '#D6D6D4', 'spot': '#EDEBDC'}.get(kind, R.st['card']['cta']['color'])); fr = np.empty((Hh, W, 3), np.float32); fr[:] = H['rgb'](col); yy, xx = np.mgrid[0:Hh, 0:W].astype(np.float32); d = np.hypot((xx - W / 2) / W, (yy - Hh / 2) / Hh); rng = np.random.default_rng(3)
    if kind == 'grid':
        im = np.zeros((Hh, W), np.uint8); n = x.get('cells', 9); st = W / n
        for i in range(-1, n + 2):
            y = np.linspace(-9, Hh + 9, 60); px = i * st + st * .35 + 7 * R.u * np.sin(y / Hh * 5 + i * 1.3); cv2.polylines(im, [np.stack([px, y], 1).astype(np.int32)], False, 255, max(1, round(2 * R.u)), cv2.LINE_AA)
        for i in range(-1, int(Hh / st) + 2):
            p = np.linspace(-9, W + 9, 60); py = i * st + st * .5 + 7 * R.u * np.sin(p / W * 5 + i); cv2.polylines(im, [np.stack([p, py], 1).astype(np.int32)], False, 255, max(1, round(2 * R.u)), cv2.LINE_AA)
        a = im[..., None] / 255. * .62; fr = fr * (1 - a) + np.array(H['rgb'](x.get('line', '#7DB4E6'))) * a; fr *= (1 - .16 * np.clip(d - .25, 0, 1))[..., None]
    elif kind == 'paper':
        n = cv2.resize(rng.normal(0, 1, (Hh // 3, W // 40)).astype(np.float32), (W, Hh), interpolation=cv2.INTER_CUBIC) + cv2.GaussianBlur(rng.normal(0, 1, (Hh, W)).astype(np.float32), (0, 0), 1.5) * 2; fr += n[..., None] * 2.2
    elif kind == 'spot': fr *= (1 - .55 * np.clip((d - .22) / .45, 0, 1) ** 1.5)[..., None]; fr += rng.normal(0, 1.2, (Hh, W, 1))
    elif kind != 'plain': die(f"shot at {x['at']}: pattern is plain, grid, paper or spot")
    R.cache[k] = np.clip(fr, 0, 255).astype(np.uint8); return R.cache[k].copy()
def wall(R, x, t):
    """starts close on one clip and pulls back until the whole wall of them shows"""
    q = t - x['at']; L = x['end'] - x['at']; C = x['clips']; n = x.get('cols', 4); rows = math.ceil(len(C) / n); g = round(6 * R.u); cw = R.W // n; ch = int(cw * R.H / R.W); W, Hh = cw * n, ch * max(rows, n); big = np.zeros((Hh, W, 3), np.uint8); e = q / max(.1, min(L, x.get('pull_s', 1.6))); e = min(1, e); e = e * e * (3 - 2 * e)
    z = n * (1 - e) + e; home = x.get('from', (min(rows, n) // 2) * n + n // 2); hx, hy = (home % n + .5) / n, (home // n + .5) / max(rows, n); S = []
    for i in range(n * max(rows, n)):
        c = C[i % len(C)]; c = {'src': c} if isinstance(c, str) else c; k = ('wall', id(x), i % len(C))
        if k not in R.cache: R.cache[k] = R.clip(c)
        r, cc = i // n * ch, i % n * cw
        if (i % len(C)) not in [s[0] for s in S]: raw = R.cache[k].at(c.get('in', 0) + q); s = H['frame_to'](raw, cw - g, ch - g, 1, .5, .5, 'cover'); S.append((i % len(C), s))
        big[r + g // 2:r + g // 2 + ch - g, cc + g // 2:cc + g // 2 + cw - g] = next(s[1] for s in S if s[0] == i % len(C))
    vw, vh = W / z, Hh / z; x0 = min(max(hx * W - vw / 2, 0), W - vw); y0 = min(max(hy * Hh - vh / 2, 0), Hh - vh); return cv2.warpAffine(big, np.float32([[R.W / vw, 0, -x0 * R.W / vw], [0, R.H / vh, -y0 * R.H / vh]]), (R.W, R.H), flags=cv2.INTER_LINEAR)

# ---------- marks drawn by hand
def path(m):
    x, y, w, h = m.get('box', [0, 0, 1, 1]); s = np.linspace(0, 1, 70); k = m['kind']; P = lambda *p: np.array(p, float)
    if k == 'line': return [smooth_line(P(*m['points']))]
    if k == 'underline': return [np.stack([x + w * s, y + h * (.5 - .35 * np.sin(s * 3.1) + .2 * s)], 1)]
    if k == 'arc': return [np.stack([x + w * s, y + h - h * np.sin(s * math.pi)], 1)]
    if k == 'squiggle': return [np.stack([x + w * s, y + h / 2 + h / 2 * np.sin(s * math.pi * 2 * m.get('waves', 4))], 1)]
    if k == 'circle': a = -2.2 + s * 6.9; r = 1 + .05 * s; return [np.stack([x + w / 2 + w / 2 * r * np.cos(a), y + h / 2 + h / 2 * r * np.sin(a)], 1)]
    if k == 'check': return [P([x, y + h * .55], [x + w * .36, y + h], [x + w, y])]
    if k == 'cross': return [P([x, y], [x + w, y + h]), P([x + w, y], [x, y + h])]
    if k == 'arrow':
        a, b = P(*m['points'])[0], P(*m['points'])[-1]; mid = (a + b) / 2 + np.array([-(b - a)[1], (b - a)[0]]) * m.get('bend', .25); c = np.stack([(1 - s) ** 2 * a[i] + 2 * (1 - s) * s * mid[i] + s ** 2 * b[i] for i in (0, 1)], 1); return [c, 'head']
    die(f"mark at {m['at']}: kind is underline, arc, squiggle, circle, check, cross, line or arrow")
def smooth_line(p, n=90):
    if len(p) < 3: return p
    d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))]); s = np.linspace(0, d[-1], n); q = np.stack([np.interp(s, d, p[:, i]) for i in (0, 1)], 1); ker = np.ones(9) / 9; e = np.pad(q, ((4, 4), (0, 0)), 'edge'); q[1:-1] = np.stack([np.convolve(e[:, i], ker, 'valid') for i in (0, 1)], 1)[1:-1]; return q
def draw_mark(R, fr, m, t, mask):
    q = t - m['at']; e = min(1, (q + 1 / R.p.fps) / m.get('draw_s', .35)); S = path(m); head = S[-1] is not None and isinstance(S[-1], str); S = [s for s in S if not isinstance(s, str)]; wd = m.get('w', 9) * R.u; a = np.zeros((R.H, R.W), np.uint8); k = np.array([R.W, R.H]); F = 16
    for i, s in enumerate(S):
        p = min(1, max(0, e * len(S) - i)); s = s * k
        if p <= 0: continue
        d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(s, axis=0).T))]); L = d[-1] * p; cut = s[d < L].tolist() + [[np.interp(L, d, s[:, 0]), np.interp(L, d, s[:, 1])]]; s2 = np.array(cut)
        if len(s2) > 1: cv2.polylines(a, [np.round(s2 * F).astype(np.int32)], False, 255, max(1, round(wd)), cv2.LINE_AA, 4)
        if head and p >= 1:
            v = s[-1] - s[-6]; g = math.atan2(v[1], v[0])
            for da in (2.5, -2.5): cv2.line(a, tuple(int(z * F) for z in s[-1]), tuple(int(z * F) for z in s[-1] + 5 * wd * np.array([math.cos(g + da), math.sin(g + da)])), 255, max(1, round(wd)), cv2.LINE_AA, 4)
    col = np.array(H['rgb'](m.get('color', R.st.get('mark_color', '#FFFFFF'))), np.float32); A = a.astype(np.float32) / 255
    if m.get('glow'): g = np.clip(cv2.GaussianBlur(A, (0, 0), 14 * R.u) * 1.6, 0, 1) * .8; A = np.maximum(A, g)
    A = A[..., None] * min(1, max(0, (m.get('to', 1e9) - t) / .12)); ys = np.nonzero(A.any((1, 2)))[0]
    if mask is not None and m.get('behind'): A = A * (1 - mask[..., None])
    if len(ys): s = slice(ys[0], ys[-1] + 1); fr[s] = np.clip(fr[s] * (1 - A[s]) + col * A[s] + .5, 0, 255).astype(np.uint8)
    return fr
def badge(R, fr, po, t):
    """a number in a ring with a thread down to the head and its label beside it; or a pill with a glowing edge"""
    q = t - po['at']; e = min(1, (q + 1 / R.p.fps) / .3); e = 1 - (1 - e) ** 3; u = R.u; cx, cy = po.get('x', .5) * R.W, po.get('y', .17) * R.H; im = Image.new('RGBA', (R.W, R.H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); font = H['font']; F = R.st.get('badge_font', 'Poppins-SemiBold')
    if po['kind'] == 'badge':
        r = 64 * u * e; ln = po.get('thread', 90) * u * e; d.line([cx, cy + r, cx, cy + r + ln], fill=(255, 255, 255, 230), width=max(1, round(4 * u))); d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(60, 60, 78, 205), outline=(255, 255, 255, 235), width=max(1, round(5 * u)))
        d.text((cx, cy), str(po['number']), font=font(F, 72 * u * e + 1), fill=(255, 255, 255, 255), anchor='mm'); n = int(max(0, q - .25) * 26)
        if po.get('text'): d.text((cx + r + 16 * u, cy), po['text'][:n], font=font(F, 40 * u), fill=(255, 255, 255, 255), anchor='lm')
    else:
        f = font(F, po.get('size', 40) * u); w = f.getlength(po['text']) / 2 + 34 * u; h = po.get('size', 40) * u * .95; w = h + (w - h) * min(1, max(0, (q - .12) / .22)); c = H['rgb'](po.get('color', '#FFD21E')); g = Image.new('RGBA', im.size, c + (0,)); ImageDraw.Draw(g).rounded_rectangle([cx - w, cy - h, cx + w, cy + h], h, outline=c + (255,), width=max(2, round(8 * u))); im = g.filter(ImageFilter.GaussianBlur(12 * u)); d = ImageDraw.Draw(im)
        d.rounded_rectangle([cx - w, cy - h, cx + w, cy + h], h, fill=H['rgb'](po.get('bg', '#0B0B0D')) + (255,), outline=c + (255,), width=max(1, round(4 * u)))
        if q > .3: d.text((cx, cy), po['text'], font=f, fill=po.get('ink', '#FFFFFF'), anchor='mm')
    return H['over'](fr, np.asarray(im), min(1, q / .12 + .2) * min(1, max(0, (po['to'] - t) / .12)))

# ---------- light and film
def leak(R, fr, k, side):
    """orange light spills over the cut. k runs -1..1, the cut sits at 0"""
    s = max(0, 1 - abs(k)) ** 1.3; h, w = 96, 54; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); p = (xx / w if side else 1 - xx / w) - k * .9 + .12 * np.sin(yy / h * 6 + 1); a = np.exp(-(p - .45) ** 2 / .09) + .5 * np.exp(-(p - .15) ** 2 / .02); C = np.stack([a * 1.15, a * .5 + a ** 3 * .25, a * .12 + a ** 4 * .15], 2) * s * 1.25; C = np.clip(cv2.resize(C, (R.W, R.H), interpolation=cv2.INTER_CUBIC), 0, 1)
    return (255 - (255 - fr.astype(np.float32)) * (1 - C)).astype(np.uint8)
def film(R, fr, g, k):
    """soft light round the bright parts and darker corners. Never lifts the blacks"""
    if g.get('bloom') and k:
        s = cv2.resize(fr, (R.W // 8, R.H // 8), interpolation=cv2.INTER_AREA).astype(np.float32); lum = s.mean(2, keepdims=True); s = cv2.GaussianBlur(s * np.clip((lum - 150) / 80, 0, 1), (0, 0), R.W / 8 * .03); b = cv2.resize(np.clip(s * g['bloom'] * k, 0, 255).astype(np.uint8), (R.W, R.H)); fr = cv2.subtract(cv2.add(fr, b, dtype=cv2.CV_16U), cv2.multiply(fr, b, scale=1 / 255, dtype=cv2.CV_16U)); fr = cv2.convertScaleAbs(fr)
    v = g.get('vignette', 0) * k
    if v:
        if 'vig' not in R.cache: yy, xx = np.mgrid[0:R.H, 0:R.W].astype(np.float32); d = np.hypot((xx / R.W - .5) * 1.1, (yy / R.H - .5) * 1.05); R.cache['vig'] = np.dstack([(255 * (1 - np.clip((d - .32) / .45, 0, 1) ** 1.4 * v)).astype(np.uint8)] * 3)
        fr = cv2.multiply(fr, R.cache['vig'], scale=1 / 255)
    return fr
def tint(fr, how):
    """bw, or a colour: shadows black, mids that colour, highlights near white"""
    l = cv2.cvtColor(fr, cv2.COLOR_RGB2GRAY)
    if how == 'bw': l = cv2.convertScaleAbs(l, alpha=1.08, beta=-8); return cv2.cvtColor(l, cv2.COLOR_GRAY2RGB)
    c = np.array(H['rgb'](how), np.float32); x = np.arange(256)[:, None] / 255.; lut = np.where(x < .6, c * (x / .6), c + (255 - c) * (x - .6) / .4 * .8); return np.clip(lut, 0, 255).astype(np.uint8)[l]
