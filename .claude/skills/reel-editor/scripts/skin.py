"""skin.py: haze, faces and light.

haze(fr, k)                 takes the milky glow of a smudged lens or low sun out of a picture
Track                       where the face is, for every moment of a recording, steady from frame to frame (saved, so it is worked out once)
retouch(fr, q, tone, k)     evens the light and colour on a face, softens blemishes and shine. Pores, features and shape stay
light(fr, m, q, g, ...)     background steps back, soft light on the person, coloured light on the shoulders
The rules are built in: the face is only ever evened towards that person's OWN middle tone, measured from their recording. Never lighter, never another colour.
"""
import json, os
import cv2, numpy as np
def sm(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def blur(x, s):
    """a soft blur that stays quick when it is wide"""
    k = max(1, int(s / 5)); h, w = x.shape[:2]
    if k == 1 or min(h, w) < 8 * k: return cv2.GaussianBlur(x, (0, 0), max(.3, float(s)))
    return cv2.resize(cv2.GaussianBlur(cv2.resize(x, (w // k, h // k), interpolation=cv2.INTER_AREA), (0, 0), s / k), (w, h))
LUM = np.array([.2126, .7152, .0722], np.float32)
TO = ((np.arange(256) / 255.) ** 2.2).astype(np.float32)
_back = (np.power(np.arange(65536) / 65535., 1 / 2.2) * 255).astype(np.float32)
def haze(fr, k):
    """k 0 to 1. The glow is worked out from the bright areas around each point, so real blacks come back and bright parts stay"""
    h, w = fr.shape[:2]; u = w / 1080; q = cv2.LUT(cv2.resize(cv2.max(cv2.max(fr[..., 0], fr[..., 1]), fr[..., 2]), (270, round(270 * h / w)), interpolation=cv2.INTER_AREA), TO)
    v = cv2.resize(cv2.GaussianBlur(q, (0, 0), 38) * .5 + cv2.GaussianBlur(q, (0, 0), 9) * .5, (w, h)) * (.22 * k); x = cv2.LUT(fr, TO)
    v = cv2.merge([v, v, v]); y = cv2.divide(cv2.subtract(x, v), cv2.subtract(np.ones_like(v), v), scale=65535, dtype=cv2.CV_16U); y = _back[y]       # below black is cut to black here
    n = cv2.GaussianBlur(y, (0, 0), 2.2 * u); c = .55 * k; return cv2.convertScaleAbs(cv2.max(cv2.addWeighted(y, 1 + c, n, -c, 0), 0))

# ---------- where the face is
class Track:
    """faces of one recording in blocks of 4 seconds, 15 looks a second, kept in a file. at(t): x, y, w, h, eyes, nose, mouth corners (0 to 1), how sure"""
    S, HZ = 4.0, 15
    def __init__(s, path, store, model, reader): s.store, s.model, s.reader, s.B, s.net = store, model, reader, {}, None; s.saved = json.load(open(store)) if os.path.exists(store) else {}
    def look(s, fr):
        h, w = fr.shape[:2]; k = 480 / max(h, w); z = (max(32, round(w * k)), max(32, round(h * k)))
        if s.net is None: s.net = cv2.FaceDetectorYN.create(s.model, '', z, .6)
        s.net.setInputSize(z); r = s.net.detect(cv2.cvtColor(cv2.resize(fr, z, interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2BGR))[1]
        if r is None: return None
        q = max(r, key=lambda v: v[2] * v[3])[:14].astype(float); q[0::2] /= z[0]; q[1::2] /= z[1]; return [round(float(v), 5) for v in q]
    def block(s, b):
        k = str(b)
        if k not in s.saved:
            R = s.reader(); o = []
            for i in range(int(s.S * s.HZ)):
                t = b * s.S + i / s.HZ
                if t > R.length: o.append(None); continue
                o.append(s.look(R.at(t)))
            R.c.release(); s.saved[k] = o; tmp = f'{s.store}.{os.getpid()}'; json.dump(s.saved, open(tmp, 'w')); os.replace(tmp, s.store)
        return s.saved[k]
    def cover(s, a, b): [s.block(k) for k in range(max(0, int(a / s.S)), int(b / s.S) + 1)]
    def at(s, t):
        b = max(0, int(t / s.S))
        if b not in s.B:                                    # the neighbours come along, so nothing jumps between blocks
            n = int(s.S * s.HZ); V = [v for k in (b - 1, b, b + 1) for v in (s.saved.get(str(k)) or [None] * n if k != b else s.block(b))]; on = np.array([v is not None for v in V], np.float32)
            if not on.any(): s.B[b] = None
            else:
                i = np.arange(len(V)); A = np.array([v or [0] * 14 for v in V]); g = np.exp(-.5 * (np.arange(-4, 5) / 1.3) ** 2); g /= g.sum(); f = lambda y: np.convolve(np.pad(y, 4, 'edge'), g, 'valid')
                s.B[b] = np.stack([f(np.interp(i, i[on > 0], A[on > 0, c])) for c in range(14)] + [f(on)], 1)
        T = s.B[b]
        if T is None: return None
        p = min(len(T) - 1.001, max(0, (t - (b - 1) * s.S) * s.HZ)); i = int(p); q = T[i] * (1 - p + i) + T[i + 1] * (p - i); return q if q[14] > .05 else None
def scale(q, w, h): q = np.array(q, float); q[0:14:2] *= w; q[1:14:2] *= h; return q

# ---------- the face
def maps(R, x0, y0, q, tone=None):
    """how much of each point is skin, how much is a feature to protect (eyes, brows, nose, mouth, beard)"""
    x, y, w, h = q[:4]; yy, xx = np.mgrid[y0:y0 + R.shape[0], x0:x0 + R.shape[1]].astype(np.float32); cx, cy = x + w / 2, y + h / 2; e = (q[4:6] + q[6:8]) / 2; d = max(4., float(np.hypot(*(q[6:8] - q[4:6])))); mo = (q[10:12] + q[12:14]) / 2
    ell = lambda px, py, rx, ry, a, b: 1 - sm(np.hypot((xx - px) / rx, (yy - py) / ry), a, b); lean = float(np.clip((cx - q[8]) / w, -.12, .12))    # a turned head shows more of one side
    core = ell(cx + lean * w * .5, cy + .06 * h, w * .54, h * .52, .84, 1.08); lab = cv2.cvtColor(R, cv2.COLOR_RGB2LAB); lum = blur(R.max(2), w * .02)
    if tone is None: near = sm(blur(R[..., 0] - R[..., 2], w * .03), 0, .06)
    else: dl = blur(np.hypot(lab[..., 1] - tone[1], lab[..., 2] - tone[2]), w * .025); near = 1 - sm(dl, 11, 22); core *= (1 - sm(dl, 20, 32)) * (1 - sm(lab[..., 0] - tone[0], 42, 58))      # not the wall behind a turned head, not a word printed over the face
    wide = ell(cx, cy, w * .66, h * .68, .86, 1.06) * near; neck = (1 - sm(np.abs(xx - cx) / (w * .55), .7, 1.)) * sm(yy, cy + .2 * h, cy + .45 * h) * (1 - sm(yy, cy + .85 * h, cy + 1.05 * h)) * near * .7
    s = np.maximum(np.maximum(core, wide), neck * sm(lum, .10, .36)); s = np.clip(blur(s.astype(np.float32), w * .022), 0, 1); s *= 1 - (1 - sm(lum, .07, .24)) * sm(yy, cy + .22 * h, cy + .40 * h)      # beard and the shadow under the jaw stay dark
    f = np.zeros_like(s); chin = mo + (mo - q[8:10]) * np.array([.9, .95])
    for (px, py), rx, ry in ((q[4:6] - [0, .10 * d], .40, .34), (q[6:8] - [0, .10 * d], .40, .34), (mo, .58, .34), (q[8:10] + [0, .10 * d], .36, .18), (chin, .62, .42)): f = np.maximum(f, ell(px, py, rx * d, ry * d, .65, 1.1))
    return lab, s.astype(np.float32), f.astype(np.float32), d, xx, yy
def room(fr, q): x, y, w, h = q[:4]; H, W = fr.shape[:2]; return slice(int(max(0, y - .45 * h)), int(min(H, y + 1.6 * h))), slice(int(max(0, x - .55 * w)), int(min(W, x + 1.55 * w)))
def tone_of(fr, q):
    """this person's own skin in this picture: Lab, the middle value"""
    b = room(fr, q); R = fr[b].astype(np.float32) / 255
    if min(R.shape[:2]) < 24: return None
    lab, s, f, *_ = maps(R, b[1].start, b[0].start, q); k = (s > .8) & (f < .2); return np.median(lab[k], 0).tolist() if k.sum() > 60 else None
def retouch(fr, q, tone, k):
    """k 0 to 1: .5 is a light touch, .9 is as far as it stays natural"""
    e, d = (q[4:6] + q[6:8]) / 2, max(1., float(np.hypot(*(q[6:8] - q[4:6])))); turned = abs(float(q[8] - e[0])) / d       # from the side there is too little face to even out
    b = room(fr, q); k = k * float(np.clip(q[14] * 1.2 - .1, 0, 1)) * float(sm(q[2] / fr.shape[1], .07, .13)) * float(1 - sm(turned, .55, .95)); full = fr[b]
    if k < .02 or min(full.shape[:2]) < 24: return fr
    z = min(1., 80 / d); h, w_ = full.shape[:2]; small = full if z == 1 else cv2.resize(full, (round(w_ * z), round(h * z)), interpolation=cv2.INTER_AREA)      # worked out small, added to the full picture: quick, and every pore stays
    R = small.astype(np.float32) / 255; q = np.array(q, float); q[0:14:2] = (q[0:14:2] - b[1].start * np.array([1, 0, 1, 1, 1, 1, 1])) * z; q[1:14:2] = (q[1:14:2] - b[0].start * np.array([1, 0, 1, 1, 1, 1, 1])) * z
    lab, s, f, d, xx, yy = maps(R, 0, 0, q, tone); w = s * (1 - .93 * f) + 1e-4; W = {}; keep = 1 - f; L0 = lab[..., 0]
    def near(v, z):
        if z not in W: W[z] = np.maximum(blur(w, z), 1e-4)
        return blur(v * w, z) / W[z]
    a, c1, c2 = near(L0, d * .022), near(L0, d * .11), near(L0, d * .42); mid, big = a - c1, c1 - c2           # spots and shine / cheeks and folds / the light itself
    low = tone[0] + (c2 - tone[0]) * np.where(c2 > tone[0], .92, .74); L = L0 + keep * mid * (np.where(mid > 0, .36, .46) - 1) + (1 - .45 * f) * (big * (np.where(big > 0, .72, .80) - 1) + low - c2) - keep * .22 * (L0 - a)
    in_ = (s > .5) & (f < .3); L -= max(0., float(np.median(L[in_]) - np.median(L0[in_]))) if in_.sum() > 60 else 0                # evened, never lightened
    o = lab.copy(); o[..., 0] = L0 + (L - L0) * s * k
    for c in (1, 2): v = lab[..., c]; vl, vs = near(v, d * .30), near(v, d * .03); n = tone[c] + (vl - tone[c]) * .42 + (vs - vl) * (.5 * keep + f) + (v - vs) * (.55 + .45 * f); o[..., c] = v + (n - v) * s * k
    e = np.zeros_like(L0); lid = np.zeros_like(L0)
    for p in (q[4:6], q[6:8]): e = np.maximum(e, 1 - sm(np.hypot((xx - p[0]) / (.27 * d), (yy - p[1]) / (.14 * d)), .5, 1.1)); lid = np.maximum(lid, 1 - sm(np.hypot((xx - p[0]) / (.42 * d), (yy - p[1] + .08 * d) / (.30 * d)), .6, 1.1))
    o[..., 0] += k * (e * np.minimum(L0 - blur(L0, d * .10), 0) * .3 - lid * sm(np.hypot(lab[..., 1], lab[..., 2]), 4, 12) * np.maximum(o[..., 0] - tone[0] - 7, 0) * .6)              # clearer eyes, calmer lids; the white of the eye is left alone
    D = (cv2.cvtColor(o, cv2.COLOR_LAB2RGB) - R) * 255; D = D if z == 1 else cv2.resize(D, (w_, h), interpolation=cv2.INTER_LINEAR); out = fr.copy(); out[b] = np.clip(full + D + .5, 0, 255).astype(np.uint8); return out

# ---------- light on the scene
def light(fr, m, q, g, col):
    """g: back (background deeper and richer), key (soft light on the face), rim (coloured light on the shoulders), all 0 to 1. Light multiplies what is there, so blacks stay black"""
    H, W = fr.shape[:2]; u = W / 1080; c = fr
    if g.get('back'):
        l = cv2.cvtColor(cv2.cvtColor(fr, cv2.COLOR_RGB2GRAY), cv2.COLOR_GRAY2RGB); d = cv2.LUT(cv2.addWeighted(fr, 1.22, l, -.22, 0), ((np.arange(256) / 255.) ** 1.45 * 255).astype(np.float32)); z = (1 - blur(m, 2.5 * u)) * float(g['back']); c = cv2.blendLinear(d, fr.astype(np.float32), z, 1 - z)
    if not (g.get('key') or g.get('rim')): return c if c is fr else cv2.convertScaleAbs(c)
    h, w = H // 4, W // 4; v = u / 4; m = cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA); yy, xx = np.mgrid[0:h, 0:w].astype(np.float32) * 4; k = np.ones((h, w, 3), np.float32); add = np.zeros((h, w, 3), np.float32)      # soft light has no detail, so it is worked out small
    if g.get('key'): x, y, b, a = q[:4] if q is not None else (W * .3, H * .25, W * .4, H * .25); e = np.exp(-(((xx - x - .4 * b) / (.75 * b)) ** 2 + ((yy - y - .42 * a) / (.85 * a)) ** 2)) * m * .28 * g['key']; k *= 1 + e[..., None] * np.array([1.04, .99, .90], np.float32)
    if g.get('rim'):
        chin = q[1] + q[3] * .95 if q is not None else H * .4; e = np.clip(m - blur(cv2.warpAffine(m, np.float32([[1, 0, 0], [0, 1, 22 * v]]), (w, h), borderMode=cv2.BORDER_REPLICATE), 30 * v) * m - .05, 0, 1) * np.clip((yy - chin) / (160 * u), 0, 1)      # never on the face or the hair
        e = e[..., None] * g['rim'] * (np.array(col, np.float32) / 255); k *= 1 + 1.1 * e; add = 42 * e * .4 * m[..., None]
    c = cv2.multiply(c, cv2.resize(k, (W, H)), dtype=cv2.CV_32F); return cv2.convertScaleAbs(cv2.add(c, cv2.resize(add, (W, H))) if g.get('rim') else c)
def burst(fr, k, col): return np.clip(fr * (1 + k * np.array(col, np.float32) / 255) + .5, 0, 255).astype(np.uint8)
