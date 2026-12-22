"""Sound effects made in code (no licences to worry about). A real file in the project's sfx/ folder with the same name wins."""
import numpy as np
SR = 48000
def _t(d): return np.arange(int(SR * d)) / SR
def _noise(n, seed=1): return np.random.default_rng(seed).standard_normal(n)
def _band(x, lo, hi):
    f = np.fft.rfft(x); q = np.fft.rfftfreq(len(x), 1 / SR); f[(q < lo) | (q > hi)] = 0; return np.fft.irfft(f, len(x))
def _norm(x, p=.8): return x / (np.abs(x).max() + 1e-9) * p
def whoosh(d=.45):
    t = _t(d); n = len(t); e = np.exp(-((t - d * .55) / (d * .2)) ** 2)
    return _norm((_band(_noise(n), 200, 900) + _band(_noise(n, 2), 900, 4500) * .5 * (t / d)) * e)
def click(d=.06):
    t = _t(d); return _norm(np.sin(2 * np.pi * 2100 * t) * np.exp(-t * 180) + _band(_noise(len(t)), 1500, 9000) * np.exp(-t * 420) * .5)
def pop(d=.12):
    t = _t(d); return _norm(np.sin(2 * np.pi * (420 * t + 900 * t ** 2)) * np.exp(-t * 38))
def notify(d=.7):
    t = _t(d); a = np.sin(2 * np.pi * 1318 * t) * np.exp(-t * 9); u = np.maximum(t - .11, 0)
    return _norm(a + np.sin(2 * np.pi * 1760 * u) * np.exp(-u * 8) * (t > .11))
def typing(d=1.2):
    out = np.zeros(int(SR * d)); r = np.random.default_rng(4); p = .02
    while p < d - .07:
        k = click(.05) * r.uniform(.5, 1); i = int(p * SR); out[i:i + len(k)] += k; p += r.uniform(.07, .15)
    return _norm(out, .6)
def riser(d=1.6):
    t = _t(d); e = (t / d) ** 2.2 * np.minimum(1, (d - t) / .03)
    return _norm((np.sin(2 * np.pi * (160 * t + 260 * t ** 2 / d)) * .5 + _band(_noise(len(t)), 600, 7000) * .35) * e)
def flash(d=.4):
    t = _t(d); return _norm(_band(_noise(len(t)), 1800, 11000) * np.exp(-t * 26) + np.sin(2 * np.pi * 70 * t) * np.exp(-t * 14) * .8)
def flicker(d=.45):
    t = _t(d); g = sum((np.abs(t - c) < .018) * a for c, a in ((.02, .5), (.1, .8), (.17, .6), (.27, 1)))
    return _norm(_band(_noise(len(t)), 1200, 9000) * g + np.sign(np.sin(2 * np.pi * 110 * t)) * g * .25)
NAMES = dict(whoosh=whoosh, click=click, pop=pop, notify=notify, typing=typing, riser=riser, flash=flash, flicker=flicker)
