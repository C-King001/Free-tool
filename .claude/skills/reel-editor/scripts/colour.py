"""colour.py: measures how a video is coloured, and carries that look to someone else's footage.

measure(frames)            numbers only: how dark, how bright, which tint sits in the darks, middles and brights, how strong the colours are, the skin's own tone
fit(source, look, k)       one colour table that moves the source towards the look
The rules are built in: blacks are never lifted, skin is never lightened or recoloured, whites stay believable.
"""
import math
import cv2, numpy as np
from PIL import Image, ImageFilter
PC = [1, 10, 25, 50, 75, 90, 99]; N = 33
def lab(x): return cv2.cvtColor(np.clip(x, 0, 1).astype(np.float32).reshape(-1, 1, 3), cv2.COLOR_RGB2Lab).reshape(-1, 3)
def unlab(x): return np.clip(cv2.cvtColor(x.astype(np.float32).reshape(-1, 1, 3), cv2.COLOR_Lab2RGB).reshape(-1, 3), 0, 1)
def zones(L): s = np.clip((45 - L) / 30, 0, 1); h = np.clip((L - 55) / 30, 0, 1); return s, 1 - s - h, h
def skinny(p):
    """0 to 1: how much a colour could be skin, from very dark to very light. Wide on purpose: it protects"""
    C = np.hypot(p[:, 1], p[:, 2]); a = np.degrees(np.arctan2(p[:, 2], p[:, 1])); up = lambda v, lo, hi: np.clip((v - lo) / (hi - lo), 0, 1)
    return up(a, 15, 32) * (1 - up(a, 72, 88)) * up(C, 4, 10) * (1 - up(C, 52, 68)) * up(p[:, 0], 6, 15)
def flat(fr):
    """a page, a card or a screen recording, not something filmed"""
    s = cv2.resize(fr, (96, 160), interpolation=cv2.INTER_AREA).reshape(-1, 3) >> 3; _, n = np.unique(s, axis=0, return_counts=True); n = np.sort(n)[::-1]; return n[:2].sum() / len(s) > .42
def measure(frames, face=None):
    """frames: RGB pictures. face: a function that finds a face. None if there is nothing filmed in them"""
    P, K = [], []
    for fr in frames:
        if flat(fr): continue
        k = 360 / max(fr.shape[:2]); s = cv2.GaussianBlur(cv2.resize(fr, None, fx=k, fy=k, interpolation=cv2.INTER_AREA), (0, 0), 1); f = face(fr) if face else None; h, w = s.shape[:2]
        if f:
            fx, fy = f[2] - f[0], f[3] - f[1]; b = s[max(0, int((f[1] + .3 * fy) * h)):int((f[1] + .78 * fy) * h), max(0, int((f[0] + .2 * fx) * w)):int((f[0] + .8 * fx) * w)]
            if b.size > 300: q = lab(b / 255.); q = q[(q[:, 0] > np.percentile(q[:, 0], 25)) & (q[:, 0] < np.percentile(q[:, 0], 92))]; K.append(np.median(q, 0))
        P.append(lab(s / 255.))
    if not P: return None
    r = lambda v: [round(float(x), 2) for x in v]; M = []
    for p in P:
        if np.hypot(p[:, 1], p[:, 2]).mean() < 2.5: continue                       # black and white
        away = 1 - skinny(p); C = np.hypot(p[:, 1], p[:, 2]); calm = away * np.clip((26 - C) / 12, 0, 1); z = []
        for q in zones(p[:, 0]): g = q * calm; z.append(np.array([*(p[:, 1:] * g[:, None]).sum(0) / max(g.sum(), 1e-6), g.sum() / len(p)]))
        M.append((np.percentile(p[:, 0], PC), np.array(z), (C * away).sum() / max(away.sum(), 1)))
    if not M: return None
    tint = [];
    for i in range(3): W = np.array([m[1][i][2] for m in M]); V = np.array([m[1][i][:2] for m in M]); ok = W > .015; tint.append(r(np.median(V[ok], 0)) if ok.sum() >= max(1, len(M) // 6) else None)
    return dict(light=r(np.median([m[0] for m in M], 0)), tint=tint, strength=round(float(np.median([m[2] for m in M])), 2), skin=r(np.median(K, 0)) if K else None, frames=len(M))
def blend(looks):
    """the shared look of several videos: each counts once, odd ones out don't pull it away"""
    L = [m for m in looks if m]; md = lambda k: [round(float(v), 2) for v in np.median([m[k] for m in L if m[k]], 0)] if any(m[k] for m in L) else None
    t = [[m['tint'][i] for m in L if m['tint'][i]] for i in range(3)]
    return dict(light=md('light'), tint=[[round(float(v), 2) for v in np.median(x, 0)] if x else None for x in t], strength=round(float(np.median([m['strength'] for m in L])), 2), skin=md('skin'), frames=sum(m['frames'] for m in L), videos=len(L))
def fit(src, look, k=.6, tone=1.0):
    """the table, as a Pillow filter. k: how far to go, 0 to 1. tone: how much of the light to follow (less for close-ups and photos)"""
    g = np.linspace(0, 1, N, dtype=np.float32); B, G, R = np.meshgrid(g, g, g, indexing='ij'); rgb = np.stack([R, G, B], -1).reshape(-1, 3); p = lab(rgb).astype(np.float64); o = p.copy(); sk = skinny(p)
    s, t = np.array(src['light'], float), np.array(look['light'], float); want = (t - s) * k * tone; room = np.clip(want * .8, [-10, -12, -13, -13, -12, -10, -7], [0, 2, 4, 6, 7, 7, 5]); d = np.clip(want * .6, [-9, -9, -8, -7, -7, -7, -6], [0, 2, 4, 5, 6, 6, 5])   # darks may only go down
    if src.get('skin'):                                      # whatever happens to the room, the face keeps its own depth
        L = src['skin'][0]; m = float(np.interp(L, s, d)); d = d - (m - np.clip(m, -3.5 * np.clip((L - 30) / 25, .2, 1), .8)) * np.exp(-((s - L) / 24) ** 2)
    xs = np.linspace(0, 100, 401); w = np.hanning(43)[1:-1]; w /= w.sum()
    def curve(d): x = np.concatenate([[0], np.maximum.accumulate(s + np.arange(7) * .01), [100]]); y = np.maximum.accumulate(np.concatenate([[0], np.maximum(0, s + d), [100]])); c = np.convolve(np.pad(np.interp(xs, x, y), 20, mode='reflect', reflect_type='odd'), w, 'valid'); return np.interp(p[:, 0], xs, np.maximum.accumulate(np.clip(c, 0, 100)))
    o[:, 0] = curve(d) * sk + curve(.7 * room + .3 * d) * (1 - sk); off = np.zeros((len(p), 2))
    for q, a, b, lim in zip(zones(p[:, 0]), src['tint'], look['tint'], (10, 9, 9)):
        if a and b: v = (np.array(b) - np.array(a)) * k * 1.15; v *= min(1, lim / max(1e-6, np.hypot(*v))); off += q[:, None] * v
    fade = np.clip(p[:, 0] / 9, 0, 1) * np.clip((100 - p[:, 0]) / 7, 0, 1)      # pure black stays black, pure white stays white
    o[:, 1:] += off * (fade * (1 - .8 * sk))[:, None]; m = np.clip(look['strength'] / max(src['strength'], 4), .7, 1.35); m = 1 + (m - 1) * k; C = np.hypot(p[:, 1], p[:, 2]); m = 1 + (m - 1) * (1 - .8 * sk) * (1 - np.clip((C - 45) / 35, 0, 1) * (m > 1)); o[:, 1:] *= m[:, None]
    return ImageFilter.Color3DLUT(N, unlab(o).astype(np.float32).reshape(-1).tolist())
def cube(path):
    """a .cube file from another app or skill"""
    n, v = None, []
    for l in open(path, encoding='utf8', errors='replace'):
        w = l.split()
        if not w or w[0][0] == '#': continue
        if w[0] == 'LUT_3D_SIZE': n = int(w[1])
        elif w[0][0].isdigit() or w[0][0] in '-.': v += [min(1., max(0., float(q))) for q in w[:3]]
    if not n or n > 65 or len(v) != 3 * n ** 3: raise ValueError('not a 3D .cube file I can read')
    g = np.linspace(0, 1, n, dtype=np.float32); B, G, R = np.meshgrid(g, g, g, indexing='ij'); q = np.stack([R, G, B], -1).reshape(-1, 3); a, b = lab(q), lab(np.array(v, np.float32).reshape(-1, 3)); k = skinny(a)[:, None]
    b = b * (1 - .7 * k) + a * .7 * k; return ImageFilter.Color3DLUT(n, unlab(b).reshape(-1).tolist())          # such files know nothing about faces, so skin follows only a little
def use(fr, table, k=1.0):
    o = np.asarray(Image.fromarray(fr).filter(table)); return o if k >= 1 else cv2.addWeighted(o, k, fr, 1 - k, 0)
